# StrongTerm (strong-term)

A Linux terminal emulator styled after Strong Bad checking his emails in Homestar Runner, built with Python 3, GTK3, VTE-2.91, and Cairo vector graphics.

## Features
- Over-the-Shoulder View: Renders the back of Strong Bad's luchador mask head and animated boxing gloves that punch the keyboard as you type.
- Distinct Retro Computers: Authentic hardware silhouettes for the Compy 386 (beige CRT + horizontal PC case), Tandy 400 (heavy trapezoidal all-in-one with rocker switch), and Lappy 486 (boxy clamshell laptop with cylindrical hinge).
- CRT Face Reflection: Toggleable faint reflection of Strong Bad's face on the monitor glass.
- Retro Sound Effects: Synthesized Homestar Runner-style typing clicks/clacks (with on/off toggle) and a BZZT! / DELETED! terminal error bell.
- Resizable Floating CRT: Transparent floating monitor bezel with full edge/corner resizing, scanlines, and optional basement room backdrop.
- Built-in Shell Helpers: Includes sbemail, trogdor, and deleted commands.

## Build and Install (.deb)

```bash
./build_deb.sh
sudo apt install ./strong-term_1.0.0_all.deb
```

## Run Directly

```bash
/usr/bin/python3 src/strong_term.py
```

## Shortcuts
- F2: Switch computer (Compy 386 / Tandy 400 / Lappy 486)
- F3: Print a random Strong Bad Email (sbemail)
- F4: Toggle floating mode vs. basement backdrop
- F5: Toggle typing sound effects on/off
- F6: Toggle Strong Bad CRT screen face reflection
- F11: Toggle maximize
- Ctrl+Shift+C / Ctrl+Shift+V: Copy / Paste
- Ctrl++ / Ctrl+-: Zoom font size
