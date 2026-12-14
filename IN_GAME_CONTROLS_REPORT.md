# In-game settings, pause menu and wave controls

Date: 15 December 2026. Base: `b6c8b21` (asset map chapter 2,3,4,5).

## What changed for the player

| Control | Behaviour |
| --- | --- |
| Settings gear | Right of the Audio button: same size, frame, hover, click sound and tooltip ("Pause and open gameplay settings."). Opens the same menu as ESC. |
| Pause menu | GAME PAUSED / GAMEPLAY SETTINGS: Damage Numbers ON/OFF, CONTINUE, RESTART LEVEL, RETURN TO LEVEL MENU. Dark metal with antique gold, icons, hover and press states. Restart and leave ask first ("RESTART LEVEL? / Your current mission progress will be lost." and "LEAVE LEVEL?"). |
| Damage numbers | ON by default. OFF clears the numbers on screen and creates no new ones. Visual only: damage is identical. Saved with the audio settings in local storage. |
| Play / Next Wave | PLAY starts wave 1. During combat the button reads NEXT WAVE and calls the next wave at once. Enemies on the field and the earlier wave's pending spawns stay. One-second guard against double clicks; at most three unresolved waves; no bonus Gold for calling early. FINAL WAVE when nothing is left to call. |
| Speed | Its own button: 1x → 2x → 4x → 1x. Pause keeps it; Tactical Fusion slows down temporarily and returns to the chosen speed. Music is not accelerated. |
| Auto | Its own button: AUTO OFF / AUTO ON with a repeat icon, default OFF. Starts the next wave one game second after every wave is resolved; never calls early. Turning it off cancels a pending start. Next Wave still works while it is on. |
| Wave counter | Highest started wave / total, and an "N ACTIVE WAVES" tab when waves overlap. All texts in English and Indonesian. |

The order in the footer is Archive, Play/Next Wave on the bottom row and Speed, Auto above it.
In Stage 1-4 (evacuation) there is no Auto button and no wave counter; Speed takes the whole row and Play reads SURVIVE.

## Design decisions

- Compared with Bloons TD 6 (separate play/fast-forward, auto-start) and Kingdom Rush (calling a wave early). We kept our own look and rules: no early-call Gold bonus, and a limit of three overlapping waves.
- A boss wave cannot be called early. It starts only when the field is clear, so the boss entrance scene is never interrupted.
- Auto waits 1 s instead of the old 5 s intermission.
- A new mission or a restart always begins at 1x with Auto OFF.
- Stage 1-4 keeps the teammate's story flow: the evacuation starts by itself when the crew intro ends (`tools/outpost-story-sequence.js`), not with PLAY. Chapter 1 story was not changed.

## Architecture

- `tools/wave-control-runtime.js` (`scene.__waveControl`): one place for speed, Auto, the call cooldown, the active-wave limit and the button state (`play`, `next`, `limit`, `boss`, `story`, `final`, `survival`, `ended`). It derives the old `WaveMode` variable for the code that still reads it, and owns the simulation stepper (4x = two sub-steps per frame) that used to live in the developer cheats.
- `tools/nova-wave-manager.js`: the newest wave keeps the old fields; earlier unresolved waves live in `state.earlier`. Each enemy is tagged with its wave. `settle()` resolves every wave once, pays its completion Gold once, and keeps `LastRewardedWave` as the highest wave with everything before it cleared, whatever order the waves end in. Play, Next Wave, Space (idle only), story starts and Auto share one start path.
- Refineries snapshot each wave when it starts and pay at most once per wave, also out of order.
- `tools/pause-menu-runtime.js` drives the menu, confirms, restart (fresh launch of the same level) and leave. `tools/audio-runtime.js` draws the gear and stores the damage-number setting; `tools/enemy-healthbar-runtime.js` obeys it.

## Tests actually run (preview build, Edge)

| Test | Result |
| --- | --- |
| `tools/wave-controls-qa.js --levels` (2-1, every control clicked) | 111 checks, 0 console errors. Gear and ESC open one menu; pause freezes; tooltips; Play starts exactly wave 1; double click ignored; Next Wave keeps enemies and pending spawns; no Gold for calling; limit of three; every scheduled enemy of three waves spawned; wave 3 resolved first pays its kills and reward once; each wave completed once; refinery paid once per wave and nothing for calling; 1x/2x/4x move enemies the same distance per game second; 4x = 4000 ms game time per real second; Fusion slows down and restores 4x; all Auto cases; Archive changes nothing; damage numbers off clears and creates none, saved, survives restart and level changes; restart during two overlapping waves at 4x with Auto on equals a fresh entry and keeps progress and discoveries; same damage with numbers on and off; final wave: starting it does not win, clearing everything does, nothing spawns afterwards. |
| `--mode=special` (1-4, 1-5, 2-5, 3-5, 4-5, 5-5) | 86 checks. 1-4: no Auto, no counter, no second wave, countdown follows the battle clock at 1x and 4x, pause freezes countdown and spawns, authored roster, restart resets the five minutes, survivors and speed. Each boss level: the boss wave cannot be called early, Auto starts it on a clear field, restart during the boss fight is clean. |
| `--mode=stress` (5-2, three waves at 4x, 12 max towers, 3 fusions, 2 refineries) | 18 checks. 132 of 132 scheduled enemies appeared once, up to 62 at once; each wave ended once with one refinery payout. Frame time with numbers ON median 8.0 ms, p95 10.6 ms, max 14.6 ms; OFF median 9.2, p95 11.3, max 13.8 ms. |
| Pictures (`--mode=shots`, `shots-id`, 1024x600 window) | HUD, two active waves, tooltips, pause menu, restart confirm, 1024x768 / 960x540 / 1920x1080, 1-4, English and Indonesian. No overlaps found. |
| Existing suite (33 runs) | 30 pass. The three failures are unchanged from before this work (`chapter-boss-runtime`, `hit-feedback-qa`, `creatures-nova`: old Chapter 1 expectations). `stage-progression-qa` and `signal-junction-combat-qa` now press the new Speed button and pass (84, 84, 101 checks). |
| Locks | `check-nova-lock.py` and `check-chapter1-lock.py` OK. |

Not tested: real window minimize/restore by the operating system, and a full campaign played by a person.

## Remaining issues

- `tools/stage-1-4-evacuation-qa.js` fails at its first check (intro title and line count). It last passed on 12 December; the 1-4 story was rewritten on 14 December. Not caused by these controls.
- The 1-4 panel heading "EVACUATION IN PROGRESS / MISSION STARTING" is not translated to Indonesian (existing text).
