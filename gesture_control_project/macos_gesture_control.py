"""Control the macOS pointer from MediaPipe hand landmarks in TouchDesigner.

Use this file as the callbacks file of an Execute DAT and enable Frame Start.
Set ENABLED to True only after macOS has granted TouchDesigner Accessibility
permission. Moving the index finger into the top-left corner for EMERGENCY_SECONDS
disables pointer control.
"""

import ctypes
import json
import math
import subprocess
import time


# User settings --------------------------------------------------------------

ENABLED = True
HAND_RESULTS_DAT = ""  # Optional absolute path; blank auto-discovers hand_results.
SMOOTHING_MIN = 0.18   # Stable for small hand movements.
SMOOTHING_MAX = 0.62   # Responsive for large hand movements.
RESPONSE_DISTANCE = 0.16
ACTIVE_MARGIN_X = 0.18 # A smaller hand area maps to the full screen width.
ACTIVE_MARGIN_Y = 0.16 # A smaller hand area maps to the full screen height.
PINCH_DISTANCE = 0.055
PINCH_RELEASE_DISTANCE = 0.075
SWIPE_DISTANCE = 0.06
SWIPE_VERTICAL_LIMIT = 0.15
SWIPE_COOLDOWN = 0.8
SWIPE_POSE_GRACE = 0.35
EMERGENCY_SECONDS = 0.7


# CoreGraphics constants and state -------------------------------------------

_MOUSE_DOWN = 1
_MOUSE_UP = 2
_MOUSE_MOVED = 5
_HID_EVENT_TAP = 0
_LEFT_BUTTON = 0
_KEY_LEFT_ARROW = 123
_KEY_RIGHT_ARROW = 124

_core_graphics = None
_core_foundation = None
_screen_width = 0
_screen_height = 0
_pointer_x = None
_pointer_y = None
_pinching = False
_paused = False
_last_open_palm = False
_corner_since = None
_swipe_start = None
_last_swipe_at = float("-inf")
_swipe_last_seen = float("-inf")
_swipe_pose_active = False
_results_dat = None
_reported_error = None


class CGPoint(ctypes.Structure):
	_fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


def _load_core_graphics():
	global _core_graphics, _core_foundation, _screen_width, _screen_height
	if _core_graphics is not None:
		return

	_core_graphics = ctypes.cdll.LoadLibrary(
		"/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics"
	)
	_core_foundation = ctypes.cdll.LoadLibrary(
		"/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
	)
	_core_graphics.CGMainDisplayID.restype = ctypes.c_uint32
	_core_graphics.CGDisplayPixelsWide.argtypes = [ctypes.c_uint32]
	_core_graphics.CGDisplayPixelsWide.restype = ctypes.c_size_t
	_core_graphics.CGDisplayPixelsHigh.argtypes = [ctypes.c_uint32]
	_core_graphics.CGDisplayPixelsHigh.restype = ctypes.c_size_t
	_core_graphics.CGDisplayCopyDisplayMode.argtypes = [ctypes.c_uint32]
	_core_graphics.CGDisplayCopyDisplayMode.restype = ctypes.c_void_p
	_core_graphics.CGDisplayModeGetWidth.argtypes = [ctypes.c_void_p]
	_core_graphics.CGDisplayModeGetWidth.restype = ctypes.c_size_t
	_core_graphics.CGDisplayModeGetHeight.argtypes = [ctypes.c_void_p]
	_core_graphics.CGDisplayModeGetHeight.restype = ctypes.c_size_t
	_core_graphics.CGEventCreateMouseEvent.argtypes = [
		ctypes.c_void_p, ctypes.c_uint32, CGPoint, ctypes.c_uint32
	]
	_core_graphics.CGEventCreateMouseEvent.restype = ctypes.c_void_p
	_core_graphics.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
	_core_foundation.CFRelease.argtypes = [ctypes.c_void_p]

	display = _core_graphics.CGMainDisplayID()
	mode = _core_graphics.CGDisplayCopyDisplayMode(display)
	if mode:
		_screen_width = _core_graphics.CGDisplayModeGetWidth(mode)
		_screen_height = _core_graphics.CGDisplayModeGetHeight(mode)
		_core_foundation.CFRelease(mode)
	if not _screen_width or not _screen_height:
		_screen_width = _core_graphics.CGDisplayPixelsWide(display)
		_screen_height = _core_graphics.CGDisplayPixelsHigh(display)


def _post_mouse_event(event_type, x, y):
	_load_core_graphics()
	event = _core_graphics.CGEventCreateMouseEvent(
		None, event_type, CGPoint(x, y), _LEFT_BUTTON
	)
	if event:
		_core_graphics.CGEventPost(_HID_EVENT_TAP, event)
		_core_foundation.CFRelease(event)


def _post_control_arrow(key_code):
	"""Switch Space with the key sequence accepted by macOS on this machine."""
	script = """tell application "System Events"
	key down control
	key code {key_code}
	key up control
end tell""".format(key_code=key_code)
	result = subprocess.run(
		["/usr/bin/osascript", "-e", script],
		capture_output=True,
		text=True,
		timeout=3,
	)
	if result.returncode:
		raise RuntimeError(result.stderr.strip() or "desktop shortcut failed")


def _find_results_dat():
	global _results_dat
	if _results_dat is not None and _results_dat.valid:
		return _results_dat

	if HAND_RESULTS_DAT:
		_results_dat = op(HAND_RESULTS_DAT)
	else:
		matches = root.findChildren(name="hand_results", type=DAT, maxDepth=8)
		_results_dat = matches[0] if matches else None
	return _results_dat


def _clamp_map(value, margin):
	usable = 1.0 - (2.0 * margin)
	return max(0.0, min(1.0, (value - margin) / usable))


def _smoothing_for_distance(dx, dy):
	normalized_distance = math.hypot(
		dx / max(_screen_width, 1), dy / max(_screen_height, 1)
	)
	mix = min(1.0, normalized_distance / RESPONSE_DISTANCE)
	return SMOOTHING_MIN + (SMOOTHING_MAX - SMOOTHING_MIN) * mix


def _distance(a, b):
	return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def _gesture_name(results):
	gestures = results.get("gestures") or []
	if not gestures or not gestures[0]:
		return ""
	return gestures[0][0].get("categoryName", "")


def _finger_extended(landmarks, tip, pip):
	wrist = landmarks[0]
	return _distance(landmarks[tip], wrist) > _distance(landmarks[pip], wrist) + 0.035


def _three_finger_position(landmarks):
	"""Return the center of a two/three-finger swipe pose."""
	index_up = _finger_extended(landmarks, 8, 6)
	middle_up = _finger_extended(landmarks, 12, 10)
	ring_up = _finger_extended(landmarks, 16, 14)
	pinky_up = _finger_extended(landmarks, 20, 18)
	if not index_up or not middle_up or pinky_up:
		return None
	tips = (8, 12, 16) if ring_up else (8, 12)
	return (
		sum(landmarks[index]["x"] for index in tips) / len(tips),
		sum(landmarks[index]["y"] for index in tips) / len(tips),
	)


def _swipe_palm_position(landmarks):
	palm = (0, 5, 9, 13, 17)
	return (
		sum(landmarks[index]["x"] for index in palm) / len(palm),
		sum(landmarks[index]["y"] for index in palm) / len(palm),
	)


def _debug_swipe(message):
	with open("/private/tmp/mediapipe_gesture_debug.log", "a") as log_file:
		log_file.write(str(time.time()) + " " + message + "\n")


def _handle_three_finger_swipe(landmarks, gesture_name):
	global _swipe_start, _last_swipe_at, _swipe_last_seen, _swipe_pose_active
	now = time.monotonic()
	geometry_pose = _three_finger_position(landmarks) is not None
	is_swipe_pose = gesture_name == "Victory" or geometry_pose
	if not is_swipe_pose:
		if now - _swipe_last_seen > SWIPE_POSE_GRACE:
			_swipe_start = None
			_swipe_pose_active = False
		return False

	position = _swipe_palm_position(landmarks)
	_swipe_last_seen = now
	if not _swipe_pose_active:
		_debug_swipe("pose acquired: " + (gesture_name or "geometry"))
		_swipe_pose_active = True
	if now - _last_swipe_at < SWIPE_COOLDOWN:
		return True
	if _swipe_start is None:
		_swipe_start = position
		return True

	dx = position[0] - _swipe_start[0]
	dy = position[1] - _swipe_start[1]
	if abs(dy) > SWIPE_VERTICAL_LIMIT:
		_swipe_start = position
	elif abs(dx) >= SWIPE_DISTANCE and abs(dx) > abs(dy) * 1.8:
		# Match the user's visible, mirrored camera movement.
		key_code = _KEY_LEFT_ARROW if dx < 0 else _KEY_RIGHT_ARROW
		_post_control_arrow(key_code)
		print("Gesture desktop swipe " + ("left" if dx < 0 else "right"))
		_debug_swipe("trigger " + ("left" if dx < 0 else "right"))
		_last_swipe_at = now
		_swipe_start = None
	return True


def _disable_at_safety_corner(index_tip):
	global ENABLED, _corner_since
	in_corner = index_tip["x"] < 0.06 and index_tip["y"] < 0.06
	if not in_corner:
		_corner_since = None
		return False
	if _corner_since is None:
		_corner_since = time.monotonic()
	elif time.monotonic() - _corner_since >= EMERGENCY_SECONDS:
		ENABLED = False
		print("Gesture pointer disabled: emergency corner activated")
		return True
	return False


def update():
	"""Read the newest MediaPipe result and perform at most one pointer update."""
	global _pointer_x, _pointer_y, _pinching, _paused, _last_open_palm
	global _reported_error, _swipe_start

	if not ENABLED:
		return

	try:
		results_dat = _find_results_dat()
		if results_dat is None or not results_dat.text.strip():
			return
		payload = json.loads(results_dat.text)
		results = payload.get("gestureResults", {})
		all_landmarks = results.get("landmarks") or []
		if not all_landmarks or len(all_landmarks[0]) < 21:
			_pinching = False
			_swipe_start = None
			return

		landmarks = all_landmarks[0]
		index_tip = landmarks[8]
		thumb_tip = landmarks[4]
		if _disable_at_safety_corner(index_tip):
			return

		gesture_name = _gesture_name(results)
		# Give an intentional swipe pose priority over pause detection.
		if _handle_three_finger_swipe(landmarks, gesture_name):
			return

		open_palm = gesture_name == "Open_Palm"
		if open_palm and not _last_open_palm:
			_paused = not _paused
			print("Gesture pointer " + ("paused" if _paused else "resumed"))
		_last_open_palm = open_palm
		if _paused:
			_pinching = False
			_swipe_start = None
			return

		# MediaPipe already reports coordinates in the displayed camera direction.
		_load_core_graphics()
		target_x = _clamp_map(index_tip["x"], ACTIVE_MARGIN_X) * (_screen_width - 1)
		target_y = _clamp_map(index_tip["y"], ACTIVE_MARGIN_Y) * (_screen_height - 1)
		if _pointer_x is None:
			_pointer_x, _pointer_y = target_x, target_y
		else:
			dx = target_x - _pointer_x
			dy = target_y - _pointer_y
			smoothing = _smoothing_for_distance(dx, dy)
			_pointer_x += dx * smoothing
			_pointer_y += dy * smoothing
		_post_mouse_event(_MOUSE_MOVED, _pointer_x, _pointer_y)

		pinch_distance = _distance(index_tip, thumb_tip)
		if not _pinching and pinch_distance <= PINCH_DISTANCE:
			_post_mouse_event(_MOUSE_DOWN, _pointer_x, _pointer_y)
			_post_mouse_event(_MOUSE_UP, _pointer_x, _pointer_y)
			_pinching = True
		elif _pinching and pinch_distance >= PINCH_RELEASE_DISTANCE:
			_pinching = False
		_reported_error = None
	except Exception as error:
		message = str(error)
		if message != _reported_error:
			print("Gesture pointer error: " + message)
			_reported_error = message


# Execute DAT callbacks -------------------------------------------------------

def onStart():
	return


def onCreate():
	return


def onExit():
	return


def onFrameStart(frame):
	update()
	return


def onFrameEnd(frame):
	return


def onPlayStateChange(state):
	return


def onDeviceChange():
	return


def onProjectPreSave():
	return


def onProjectPostSave():
	return
