# ZaaMotion

A GPU-accelerated, self-contained MediaPipe vision plugin for TouchDesigner that runs on Mac and Windows with no additional installation required. Supports real-time hand tracking, face detection, pose estimation, object detection, image segmentation, and image classification — all running locally through an embedded Chromium browser.

The plugin also includes an **interactive cloud particle system** that responds in real time to hand tracking data, creating immersive generative visuals driven by your gestures.

---

## Requirements

- [TouchDesigner](https://derivative.ca/download) 2022 or newer (free non-commercial license works)
- A webcam (720p recommended)
- Windows or macOS

---

## Getting Started

1. Download or clone this repository
2. Open `ZaaMotion.toe`
3. When prompted, select **"Enable External .tox"** — this keeps the file size small
4. Select your webcam from the drop-down menu on the `MediaPipe` component
5. Enable the vision models you want to use and preview the overlays

> **Note:** The plugin runs entirely offline. All ML models are bundled inside TouchDesigner's virtual file system — no internet connection is needed after setup.

---

## Resolution

The plugin currently supports up to **720p input resolution**. Make sure your webcam supports this resolution for best results.

---

## Components

The `/toxes` folder contains all available components. The core component is `MediaPipe.tox`. The rest are helper components for processing and displaying detection results.

### `MediaPipe.tox`
The main component. Launches an embedded Chromium browser to run all MediaPipe vision tasks. Outputs:
- A **DAT** for each vision task (JSON landmark/detection data)
- A **TOP** showing the live video feed with optional overlays

### `face_detector.tox`
Processes face bounding-box detection results. Use this when you only need to know where faces are in the frame.

### `face_tracking.tox`
Processes full facial landmark detection — 468 landmarks per face including iris tracking.

### `hand_tracking.tox`
Processes hand landmark and gesture recognition results. Each detected hand outputs 21 3D landmarks and a recognized gesture label.

### `object_tracking.tox`
Processes object detection results with bounding boxes and confidence scores.

### `pose_tracking.tox`
Processes full-body pose landmark detection — 33 landmarks covering the entire body.

### `image_segmentation.tox`
Keys out segmentation masks. For the cleanest webcam cutout, use the **MultiClass** model inside `MediaPipe.tox`. A toggle is available to show only the background cutout.

### `image_classification.tox`
Classifies the overall content of the image frame with confidence scores.

---

## Interactive Cloud Particles

This project includes a custom `cloudParticles.js` module that generates a GPU-driven particle cloud reacting to live hand tracking data. Particles respond to hand position, velocity, and gestures — making it easy to build expressive, gesture-driven visuals directly inside TouchDesigner.

To use it, enable hand tracking in the `MediaPipe` component and connect the hand DAT output to the cloud particle COMP.

---

## Sending Video from TouchDesigner into MediaPipe

By default, MediaPipe reads directly from your webcam. If you want to send a processed TOP from inside TouchDesigner into the MediaPipe detector, you can use a virtual webcam.

### Windows — SpoutCam

1. Download [SpoutCam](https://github.com/leadedge/SpoutCam/releases) (open-source virtual webcam)
2. Run `SpoutCam Settings.exe` — no installer needed, run it from wherever you unzipped it
3. Set the frame rate and resolution to match your TouchDesigner source
4. Enter `TDSyphonSpoutOut` as the Starting Sender name (this is the default Spout output name in TouchDesigner)
5. Click **Register** to create the virtual webcam
6. Drop a **Syphon Spout Out TOP** into your TouchDesigner project and feed your desired TOP into it
7. In the `MediaPipe` component, select `SpoutCam` as your webcam source

The video should appear with no frames of delay.

**Troubleshooting Spout noise:** If SpoutCam shows only noise, this is usually a multi-GPU issue on laptops. Download the full Spout2 package and use SpoutSettings to force all Spout processes (sender and receiver) onto the same graphics pipeline. This can be done through Windows per-app GPU settings.

### macOS — Syphon + OBS

There is no SpoutCam equivalent on Mac. Use Syphon to send video to OBS, then enable the OBS Virtual Camera and select it as the webcam source in `MediaPipe`.

---

## Control macOS with hand gestures

An optional Execute DAT callback is included at
`td_scripts/hand_tracking/macos_gesture_control.py`. It maps the first detected
hand to macOS pointer actions:

- Index fingertip: move the pointer
- Thumb and index finger pinch: one left click
- Victory/V sign (or three raised fingers with pinky folded) swipe left/right:
  switch macOS desktop/Space
- Open palm: pause or resume control
- Hold the fingertip in the camera's top-left corner: emergency disable

Setup in TouchDesigner:

1. Enable gesture detection on the `MediaPipe` component.
2. Add an **Execute DAT** at project level and set its file to
   `td_scripts/hand_tracking/macos_gesture_control.py`.
3. On the Execute DAT's parameters, enable **Frame Start**.
4. In the script, make sure `ENABLED = True`.
5. In macOS **System Settings > Privacy & Security > Accessibility**, allow
   TouchDesigner to control the computer. Restart TouchDesigner if macOS asks.

The script auto-discovers a DAT named `hand_results`. If a project contains
more than one MediaPipe component, set `HAND_RESULTS_DAT` in the script to the
absolute path of the desired results DAT. Pointer control targets the main
display. Adjust the smoothing, active margins, pinch distances, and swipe
settings near the top of the script to tune the feel. Desktop switching uses
macOS's standard Control+Arrow shortcuts; enable these under **System Settings
> Keyboard > Keyboard Shortcuts > Mission Control**.

---

## Performance Tips

### Realtime CHOP Channels

The `MediaPipe.tox` CHOP output includes useful performance metrics:

| Channel | Description |
|---|---|
| `detectTime` | Time the ML detector took to run (ms) |
| `drawTime` | Time to draw overlays and segmentation (ms) |
| `sourceFrameRate` | Frame rate of the incoming webcam source |
| `realTimeRatio` | Fraction of a frame used for processing (< 1.0 = keeping up) |
| `totalInToOutDelay` | Frame delay introduced by the browser component |
| `isRealTime` | Whether the pipeline is keeping up with the input frame rate |

Use `totalInToOutDelay` with a **Cache TOP** to re-sync your source video with the MediaPipe output TOP when using Spout or Syphon.

### Other Tips

- **Disable unused models** — each active MediaPipe task consumes significant CPU and GPU resources
- **Disable HyperThreading / SMT** on Windows — on Intel CPUs (HyperThreading) or AMD CPUs (SMT), disabling this in your BIOS can improve CPU render times in TouchDesigner by 60–80%

---

## How It Works

MediaPipe runs inside an embedded Chromium browser within TouchDesigner. All ML models are bundled into TouchDesigner's virtual file system so the plugin works fully offline. The web page communicates with TouchDesigner through a local WebSocket server, sending landmark and detection data as JSON. The `.tox` components decode this JSON into usable CHOP/DAT streams.

### Architecture

1. **Web + WebSocket server** — serves the embedded web pages and receives detection data from the browser
2. **Embedded Chromium browser** — runs the MediaPipe JavaScript models with GPU acceleration via WebAssembly
3. **JSON decoders** — each `.tox` file parses the incoming JSON into TouchDesigner-native data streams

---

## Building from Source

The web frontend uses [Node.js](https://nodejs.org/) with Yarn and Vite.

### Setup

```bash
# Install Yarn globally (only needed once)
npm install --global yarn

# Install project dependencies
yarn install
```

### Development

```bash
yarn dev
```

Starts a local dev server on port `5173` with hot reload. To connect it to TouchDesigner:

1. Load the `.toe` file and configure all the settings you want to test
2. Enter the `MediaPipe` COMP
3. Disable the `webbrowser` component (click the X)
4. Copy the URL from the `current_url` DAT
5. Paste it into Chrome and replace the port with `5173` (e.g. `localhost:5173`)
6. Press `F12` to open Chrome DevTools and monitor the console

TouchDesigner and the dev page will communicate via WebSocket while you edit source files live.

You can also debug the production build directly by opening `http://localhost:9222` in Chrome while the project is running in TouchDesigner. Note this will reduce performance since the page renders twice.

### Build

```bash
yarn build
```

Outputs compiled web files to the `_mpdist` folder. When this folder exists, `MediaPipe.tox` serves pages from it instead of the built-in bundle.

### Release

Open `ZaaMotion.toe`, navigate to the layout you want users to see first, then press `Ctrl+Alt+B`. The automated build will:

1. Clean and recreate the `release` folder
2. Run `yarn install` and `yarn build`
3. Embed all `_mpdist` files into the `MediaPipe` COMP virtual file system
4. Export all `.tox` files to `release/toxes`
5. Save the `.toe` to `release/`
6. Zip everything into `release.zip`
7. Show a popup with any build errors

### Version Bumping

```bash
yarn version --patch   # bug fix
yarn version --minor   # new feature
yarn version --major   # breaking change
```
