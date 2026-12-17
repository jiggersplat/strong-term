# StrongTerm (`strong-term`)

A Linux terminal emulator modeled pixel-for-pixel after Strong Bad's computer screens in the *Strong Bad Email 1–200 Marathon* (`https://www.youtube.com/watch?v=QUOk5Cftpa4`), built with Python 3, GTK3, VTE-2.91, and Cairo vector graphics.

## Features

- **Pixel-Faithful Retro Computer Hardware (Measured from the YouTube Video)**:
  - **Tandy 400** (Emails #1–#40): Cream-beige outer housing with slightly arched top edge, thick dark charcoal barrel-curved CRT surround with white inner highlight line, phosphor lime-green text (`a> █`), 4 tilted green raster scanlines, bottom-left 3D rainbow star, dual 3D angled cylindrical contrast knobs, and chunky left rubber foot.
  - **Compy 386** (Emails #41–#118): Bowed warm-beige outer CRT monitor case, light-grey front bezel panel with crisp black rounded border, recessed dark-grey 3D screen rim, crisp white text (`a> _`), `COMPY 386` lower-left badge, and two-tiered stepped pedestal base with left swivel disc.
  - **Lappy 486** (Emails #119–#200+): Wide olive-tan clamshell laptop with teal-blue outer lid edge, top ridge bar, wide 4-way mitered inward bevels, in-screen blue gradient `subject:` header bar, interactive bottom `[R]eply  [F]orward  [D]elete` action bar, circular green power LED, bold white `Lappy 486` badge, center-left hinge block, and `///////` diagonal cooling vents.
- **Authentic Computer Room & Homestar Runner Stage**:
  - Starts by default in Strong Bad's computer room with the slate-blue (Tandy) or royal-blue (Compy/Lappy) wall, diagonal light band, two-tone olive-brown desk at `80.5%` height, rounded black stage border, and the classic 22px Homestar Runner bottom navigation strip (`model(F2)  sbemail(F3)  paper(F8)  deleted  room(F4)  sfx:on(F5)  face(F6)  peek(F7)  _  []  x`).
- **Video-Accurate Over-the-Shoulder View & Auto-Peek**:
  - Strong Bad's large smooth crimson-maroon head dome sits in the lower-right foreground with authentic two-tone crescent rim shading and subtle typing head bobs.
  - **Smart Auto-Peek (`F7`, Mouse Hover, or Cursor Position)**: Whenever the mouse hovers over Strong Bad's head, `F7` is toggled, or your terminal cursor enters the lower-right region behind his head, Strong Bad smoothly fades to `22%` translucency so terminal text is 100% readable while typing.
- **Full-Screen CRT Face Reflection (`F6`)**:
  - Faithful CRT glass reflection spanning the center of the screen: gull-wing silver V-horn brow piece, teal-blue forehead shield, glowing green eyes with dual specular catchlights and animated blinking/squinting eyelids, black cheek lobes with grey rim contour, and dark red muzzle.
- **Interactive Cartoon Overlays (`The Paper`, `New Paper`, `DELETED!!`, `FLAGRANT SYSTEM ERROR`)**:
  - **The Paper / New Paper (`F8` or `thepaper`)**: Rolls down the tractor-feed continuous-form green-bar dot-matrix banner (`>>The End<<`) on Tandy 400 / Compy 386, or the sleek inkjet `New Paper` sheet with `@` stack and Strong Bad wax seal on Lappy 486!
  - **Full-Screen CRT Alert Flashes (`rm`, `deleted`, `virus`, `asplode`)**: Flashes the solid green `DELETED!!` screen on Tandy 400, solid blue `DELETED!!` / `BALEETED!` screen on Compy/Lappy, or the `FLAGRANT SYSTEM ERROR / Computer over. / Virus = Very Yes.` blue screen!
- **Authentic YouTube Marathon Audio (`F5`)**:
  - Real audio clips extracted directly from `https://www.youtube.com/watch?v=QUOk5Cftpa4` at verified subtitle timestamps (`DELETED!`, `BALEETED!`, `DELTEATED!`, `Preeeeow!`, `New Paper` inkjet, `Compy 386` chime, `Lappy 486` startup, `Tandy 400` explosion, `Virus = Very Yes`, `The system is down!`, `Scroll buttons`).
  - Procedural vintage mechanical keyboard click/clack synthesis for every keystroke.

## Extracting Authentic YouTube Marathon Sounds

```bash
# On Linux / Ubuntu / WSL:
./gather_resources.sh

# Or directly with Python:
python3 extract_resources.py

# On Windows:
gather_resources.bat
```

## Build and Install (`.deb`)

```bash
./build_deb.sh
sudo apt install ./strong-term_1.0.0_all.deb
```

## Run Directly

```bash
/usr/bin/python3 src/strong_term.py
```

## Shortcuts

- `F2`: Switch computer (`Compy 386` / `Tandy 400` / `Lappy 486`)
- `F3`: Read a random Strong Bad Email (`sbemail`) and drop down `The Paper`
- `F4`: Toggle computer room backdrop vs. floating monitor mode
- `F5`: Toggle typing & voice sound effects on/off
- `F6`: Toggle Strong Bad CRT screen face reflection
- `F7`: Toggle Strong Bad Ghost / Peek mode
- `F8`: Drop down / retract `The Paper` (or `New Paper` on Lappy 486)
- `F9` / `Ctrl+,`: Open Settings dialog (dimensions, font size, head scale, CRT scrollbar toggle, audio volumes)
- `F11`: Toggle maximize
- `Ctrl+Shift+C` / `Ctrl+Insert`: Copy
- `Ctrl+Shift+V` / `Shift+Insert`: Paste
- `Ctrl++` / `Ctrl+-` / `Ctrl+0`: Zoom font size
- `Ctrl + Mouse Wheel`: Zoom font size in / out
- `Mouse Wheel / Trackpad`: Scroll through terminal scrollback history
- `Shift+PageUp` / `Shift+PageDown`: Scroll terminal history one full page up / down
- `Shift+Home` / `Shift+End`: Scroll to top of terminal history / jump to prompt
- `Shift+Up` / `Shift+Down`: Scroll terminal history one line up / down

## CLI Options

- `-c, --computer {compy386,tandy400,lappy486}`: Select initial retro computer model
- `-e, --command CMD`: Run a specific command inside the terminal
- `-w, --working-directory DIR`: Set initial working directory
- `--backdrop` / `--no-backdrop`: Toggle computer room wall and desk backdrop
- `--scrollbar` / `--no-scrollbar`: Enable or disable the retro CRT scrollbar
- `--scrollback-lines N`: Set scrollback history line limit (default: 10,000)
- `--self-test`: Run offscreen Cairo rendering and theme verification self-test

## Disclaimer

StrongTerm is an unofficial, non-commercial fan project. It is not affiliated with, endorsed by, or sponsored by The Brothers Chaps or homestarrunner.com. Strong Bad, Homestar Runner, Trogdor, Compy 386, Lappy 486, Tandy 400 and all related characters, names, artwork and audio are the property of their respective owners.

## License

The source code is released under the MIT License (see `LICENSE`). The license does not cover any Homestar Runner characters, artwork or audio.
