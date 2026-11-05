# StrongTerm (`strong-term`) Implementation & Status

## Direct YouTube Marathon Overhaul (`https://www.youtube.com/watch?v=QUOk5Cftpa4`)

All visual geometry, colors, animations, prompts, overlays, and audio clips have been rebuilt directly from extracted frames and the full 10-hour subtitle timeline of the YouTube marathon (`https://www.youtube.com/watch?v=QUOk5Cftpa4`):

1. **Direct Frame & Pixel Measurements**:
   - Sampled exact normalized coordinates and RGB palettes from `Tandy 400` (`00:00:49`, `00:21:22`, `00:45:43`), `Compy 386` (`00:57:25`, `00:57:40`, `01:13:05`, `04:24:00`), and `Lappy 486` (`04:28:00`, `04:28:20`, `08:04:52`).
   - Replaced the non-canonical miniature desktop keyboard and bare arms with the authentic close-up camera framing: Strong Bad's large smooth crimson-maroon head dome in the lower-right foreground (`cx = 0.685W`, `rx = 0.332W`, `ry = 0.475H`) with darker outer crescent rim shading.
   - Rebuilt the CRT face reflection at full-screen proportions (`88%` screen height) with wide gull-wing silver V-horns, teal forehead shield, glowing green eyes with dual specular catchlights and squinting/blinking eyelids, black cheek lobes with grey lower contour, and dark red muzzle.
   - Added Lappy 486's in-screen blue gradient `subject:` bar (dynamically synced to terminal title / active email) and interactive bottom `[R]eply  [F]orward  [D]elete` bar.
   - Added animated `The Paper` (tractor-feed dot-matrix banner) and `New Paper` (Lappy 486 inkjet sheet) top overlays (`F8` / `thepaper`), plus full-screen `DELETED!!`, `BALEETED!`, `FLAGRANT SYSTEM ERROR`, and `A SPLODE!` CRT flashes.
   - Moved window and feature controls out of the monitor bezel into the classic 22px Homestar Runner bottom navigation strip.
   - Added Smart Auto-Peek when the VTE cursor enters the lower-right area behind Strong Bad's head dome.

2. **Verified YouTube Marathon Audio Clips**:
   - Extracted 15 authentic WAV clips directly from the YouTube audio stream using exact VTT subtitle timestamps (`00:00:04.0`, `00:00:48.2`, `00:21:20.2`, `00:21:33.5`, `00:41:28.5`, `00:45:34.0`, `00:57:23.5`, `01:04:08.0`, `01:04:48.0`, `01:13:02.5`, `01:13:06.8`, `01:13:43.0`, `04:23:57.0`, `04:27:56.5`, `08:04:35.5`).
