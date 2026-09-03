# Legacy Git LFS-bestanden

De oorspronkelijke publieke repository
`Jeymsbond97/mediapipe-touchdesigner` verwijst in zijn geschiedenis en huidige
checkout naar Git LFS-objecten die niet meer op de upstreamserver bestaan.
Daardoor zijn de pointerbestanden onder `src/mediapipe/models/` en de oude
rootmap `toxes/` niet bruikbaar en kunnen ze niet naar een nieuwe GitHub-
repository worden overgezet.

De private beginsnapshot laat deze kapotte legacy-pointers daarom weg. Het
actuele, zelfstandige TouchDesigner-project staat in
`gesture_control_project/`; de grote `MediaPipe.tox` en `virtualFile.vfs`
daarin zijn wel als volledige Git LFS-objecten opgenomen.

De oorspronkelijke commitgeschiedenis blijft lokaal bewaard op de branch
`legacy-main` en is publiek terug te vinden via de remote `upstream`.
