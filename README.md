# Dance Robot

> **Alpha — v0.4.121.** Early, actively developed version. Expect rough edges and breaking changes.

An interactive **LEGO SPIKE Prime humanoid dance robot** controlled by real-time body tracking. A webcam tracks your movements with [MediaPipe](https://developers.google.com/mediapipe) pose detection, and the robot mirrors them over Bluetooth Low Energy (BLE). Theme: **Music Carnivals**.

Created by **Povilas P.** for **MTKC** ([mtkc.lt](https://www.mtkc.lt)).

---

## Topics

| | |
|---|---|
| [How it works](#how-it-works) | What the app does and how the pieces connect |
| [Use without a robot (demo mode)](#use-without-a-robot-demo-mode) | Try everything with only a webcam — no LEGO hub needed |
| [Use with the SPIKE Prime robot](#use-with-the-spike-prime-robot) | Full live control over Bluetooth |
| [Setup (one time)](#setup-one-time) | Install Python, dependencies, and (robot only) the hub program |
| [Features](#features) | Track Movement, Robot Dance Show, Dance Together |
| [Hardware & build](#hardware--build) | Motor layout and robot construction (robot mode only) |
| [Launchers & shortcuts](#launchers--shortcuts) | One-click `.bat` files and desktop shortcuts (Windows) |
| [Controls](#controls) | Keyboard and mouse |
| [Project structure](#project-structure) | Folder layout |
| [License](#license) | Educational use only (non-commercial) |

---

## How it works

The project has three parts that work together:

```
Webcam app (webcam/)  →  BLE bridge (ble/)  →  Hub program (pybricks/)
     PC                         PC                    SPIKE Prime
```

1. **Webcam app** (`webcam/main.py`) — the main program you run. It opens a fullscreen window, reads your webcam, detects your body pose, draws the UI, plays music, and decides what motor angles to send.

2. **BLE bridge** (`ble/ble_server.py`) — started automatically in robot mode. It scans for your hub by name, connects over Bluetooth, waits for you to press the hub button, then forwards motor commands from the app to the hub.

3. **Hub program** (`pybricks/hub_program.py`) — uploaded once to the SPIKE Prime via [Pybricks](https://pybricks.com/). It receives commands (`AL`, `AR`, `LL`, `LR`, `W` for arms, legs, waist) and moves the motors.

### Startup flow

**Robot mode**

1. You launch `python -m webcam.main` from the project folder (with `pose_env` active).
2. The app starts the BLE bridge in the background.
3. The bridge finds the hub by Bluetooth name and connects.
4. The screen shows **HUB Connected** — you press the **main button** on the hub.
5. You pick a language, then the main menu opens.

**Demo mode** (`--demo`)

1. You launch `python -m webcam.main --demo`.
2. No Bluetooth, no hub — the app skips straight to the menu.
3. Whenever the app would send a motor command, it **prints it to the terminal** instead (e.g. `[DEMO SEND] M,90,45,30,30,0`).

### Three modes (both robot and demo)

After language selection you get the same three options:

| Mode | What happens |
|------|--------------|
| **Track Movement** | Your pose is tracked live. Arm, leg, and waist angles are computed from your body and sent to the robot (or printed in demo). Includes calibration, distance compensation, and a left/right mirror toggle (**M**). |
| **Robot Dance Show** | Pick a choreography — the robot performs a pre-programmed dance synced to generated carnival/samba music. |
| **Dance Together** | A rhythm-game style mode: on-screen guides show target poses in time with the music. Match them to score points while the robot dances the same routine. |

### Motor commands

All five motors are updated together in one batch message: `M,left_arm,right_arm,left_leg,right_leg,waist`. The app smooths pose data, compensates for how far you are from the camera, and only sends when values change enough — so movement stays responsive without flooding Bluetooth.

---

## Use without a robot (demo mode)

Use demo mode if you **do not have a SPIKE Prime**, or want to test tracking and UI before connecting hardware.

### Requirements

- **Laptop** with **Bluetooth** and **webcam**
- Python 3.11+ and the project dependencies (see [Setup](#setup-one-time), steps 1–4 only — **skip the hub step**)

No LEGO hub or Pybricks setup needed. Bluetooth is not used in demo mode, but the same laptop spec works for both versions.

### What works in demo

Everything in the app — language selection, all three modes, music, calibration, scoring in Dance Together. The only difference is that motor commands appear in your terminal as `[DEMO SEND] ...` instead of moving a physical robot.

### Launch

From the project folder, with the virtual environment active:

```bash
source pose_env/Scripts/activate
python -m webcam.main --demo
```

Or double-click **`Launch Dance Robot (Demo).bat`** (see [Launchers & shortcuts](#launchers--shortcuts)).

The screen shows **Demo Mode Ready**, then the language and main menus open as usual.

---

## Use with the SPIKE Prime robot

Use robot mode for **live control** — your movements drive the physical robot over Bluetooth.

### Requirements

**Hardware**

- **LEGO SPIKE Prime** hub (with [Pybricks](https://pybricks.com/) firmware)
- **5× SPIKE Prime motors** — small or medium
- **LEGO Technic / building parts** to construct the humanoid (beams, liftarms, pins, axles, gears, frames — whatever your design needs)
- **Suggested Technic elements:** 15-unit and longer liftarms/beams for limbs and torso, pin connectors, axle joiners, and gear or friction-fit joints for waist twist and limb hinges
- **Laptop** with **Bluetooth** and **webcam**

**Software**

- Python 3.11+ and project dependencies ([Setup](#setup-one-time))
- One-time hub program upload ([One-time hub setup](#one-time-hub-setup) below)

Each session: hub powered on with **Bluetooth light blinking** (see [Each session](#each-session) below).

### One-time hub setup

Do this once after [Setup](#setup-one-time) steps 1–4:

1. Open [Pybricks Code](https://code.pybricks.com/) and connect to your hub.
2. Upload `pybricks/hub_program.py` and **run it once** to confirm it works, then stop it.
3. Set the hub's **Bluetooth name** to match `HUB_NAME` in `ble/ble_server.py` (currently `"MTKC Burys"`). If your hub already has a different name, change `HUB_NAME` in that file instead.

You do **not** start the hub program manually each session — just turn the hub on.

### Each session

1. **Turn on the robot.** Do **not** launch the hub program on the SPIKE Prime. The **Bluetooth light should be blinking**.
2. On the PC:

```bash
source pose_env/Scripts/activate
python -m webcam.main
```

3. The app connects and shows **HUB Connected**. **Press the main button** on the hub. The menu opens when the hub is ready.

### Troubleshooting

**Hub not found?** The Bluetooth name on the hub and `HUB_NAME` in `ble/ble_server.py` must match exactly (see [One-time hub setup](#one-time-hub-setup) above).

**Left/right reversed?** Press **M** in the app (or click the on-screen mirror box) — no rewiring needed.

Or double-click **`Launch Dance Robot.bat`** (see [Launchers & shortcuts](#launchers--shortcuts)).

---

## Setup (one time)

1. **Get the project** — clone or download into a folder of your choice, e.g. `C:\Projects\dance-robot`.

2. **Install Python 3.11+.**

3. **Create a virtual environment** in the project folder (named `pose_env`, which the launchers expect):

```bash
python -m venv pose_env
```

4. **Activate it, then install dependencies:**

```bash
source pose_env/Scripts/activate
pip install -r requirements.txt
```

Other shells: PowerShell `.\pose_env\Scripts\Activate.ps1` · Command Prompt `pose_env\Scripts\activate.bat` · macOS/Linux `source pose_env/bin/activate`

5. **Robot mode only — hub program.** See [One-time hub setup](#one-time-hub-setup) under **Use with the SPIKE Prime robot**. Demo users can skip this step.

Music tracks in `webcam/assets/music/` are generated automatically on first launch (or run `python -m webcam.music_gen` to regenerate).

> **Always activate `pose_env` before launching.** Run `python -m webcam.main` (or `--demo`) from the project root with the environment active.

---

## Features

- **Track Movement** — the robot mirrors your arms, legs, and waist live, with distance compensation so it stays responsive whether you're near or far from the camera.
- **Robot Dance Show** — pre-programmed, beat-synced choreographies, each with its own generated soundtrack.
- **Dance Together** — a Dance Revolution-style rhythm game: follow on-screen movement guides in time with the music to score points while the robot dances along.
- **Original generated music** — carnival/samba tracks are synthesized procedurally (no copyright concerns) and matched to each dance's BPM.
- **English / Lithuanian** UI with full Unicode text rendering.
- **Fullscreen StepMania-inspired menus** with mouse and keyboard support.
- **Left/right mirror toggle** so the robot's sides can be swapped to whatever feels natural.

---

## Hardware & build

*Robot mode only — see **Requirements** under [Use with the SPIKE Prime robot](#use-with-the-spike-prime-robot) for the full parts list.*

You need:

### Motor layout

| Motor | Default port | Drives | Movement |
|-------|--------------|--------|----------|
| Waist | A | torso | **twist only** (left/right rotation) |
| Right arm | C | right arm | raise / lower |
| Left arm | D | left arm | raise / lower |
| Right leg | E | right leg | knee / leg lift |
| Left leg | F | left leg | knee / leg lift |

Build guidelines:

- **2 motors for the legs**, **2 for the arms**, **1 for the waist**.
- The **waist motor only twists** — it does not bend or lean.
- You can use **any motors** and change ports in `pybricks/hub_program.py`.
- **Every motor must be at angle 0 when the program starts.** Set each joint to your neutral pose (arms down, legs straight, torso forward) before the hub program runs — startup calls `reset_angle(0)` on all motors.
- Arms: `0–180°`, legs: `-20–90°`, waist: `-30–30°`. Adjust limits in `pybricks/hub_program.py` to match your build.

---

## Launchers & shortcuts

### One-click launchers (Windows)

Two batch files activate `pose_env` and start the app. Double-click from the project folder:

| File | Mode |
|------|------|
| `Launch Dance Robot.bat` | Robot / live |
| `Launch Dance Robot (Demo).bat` | Demo (no hub) |

They `cd` into their own folder, so they work as long as they sit next to `pose_env` in the project root.

### Desktop shortcuts

Put shortcuts to the `.bat` files on your desktop for quick access. **Shortcuts store an absolute path** — if you move the project, recreate or repoint them:

- Right-click `Launch Dance Robot.bat` → **Show more options → Send to → Desktop (create shortcut)**. Repeat for the demo launcher.
- Or edit an existing shortcut: **Properties** → update **Target** and **Start in** to your project path.

> `.lnk` files are **not in the repo** (they only work on the machine that created them). Create your own after placing the project in its final folder.

---

## Controls

| Key | Action |
|-----|--------|
| Arrows / W / S | Navigate menus |
| Enter / Space | Confirm |
| Mouse | Hover + click menu items |
| Space | Calibrate / pause / resume (in modes) |
| **M** | Toggle robot left/right mirroring |
| `[` / `]` | Adjust speed (Dance Together) |
| ESC | Back / exit |

---

## Project structure

```
webcam/        Main app: UI, tracking, menus, modes, i18n, audio, music generation
dance/         Choreography data and the Robot Dance Show player
ble/           BLE server that bridges the PC and the LEGO hub
pybricks/      Program that runs on the SPIKE Prime hub
```

---

## License

Released under the [Educational and Non-Commercial Use License](LICENSE).

You may use, modify, and share this project **only for learning and teaching** (including classroom use, clubs, and educational robotics events). **Commercial use and any use for profit are not permitted** without separate written permission from the copyright holder. See [LICENSE](LICENSE) for full terms.
