# Flapperz

![Flapperz](docs/screenshots/flapperz.png)

**Flapperz** is an arcade tap-to-flap game instrument for Akai MPC standalone hardware, by **GreasyCratez**.

Press **any MPC pad**, **any keyboard key**, or **tap anywhere on the screen** to flap through scrolling green pipes, earn Bronze/Silver/Gold/Platinum medals, and chase high scores — complete with synthesized retro arcade sound effects.

## Features

- **Universal Controls:** Any MPC pad (any bank/scale/octave), any keyboard key, OR tapping anywhere in the playfield flaps the bird.
- **Smooth Flight & Scrolling Pipes:** The bird and the 3D green pipes glide in small steps, sent to the screen 60 times a second, with 5 gap heights and rising speed (`L1`–`L9`).
- **Compact Red 7-Segment LED HUD:** Glowing red LED **SCORE**, **SPEED LVL**, and **BEST** bar across the top of the playfield — no big banner while flying.
- **5 Full-Screen Views:** Main Menu, Playfield (with hover-until-first-flap Ready prompt), High Scores (Top 5 LED leaderboard saved in state), Options (Difficulty, Audio Mode, SFX Volume), and Game Over (Score, Best, Medal, New High Score badge).
- **Synthesized Arcade Audio:** Real-time wing-flap whoosh, two-tone score coin ding, level-up chime, crash smack, and victory fanfare (Param 0 = Master Volume).

## Installation (Akai MPC Standalone)

Requires **MPC OS 3.10.1 or later** with **Preferences → Enhancements (Beta) → Enable Enhancements** and **External Plugin Support** turned on.

1. Copy `GreasyCratez - VST - Flapperz` into a `VST2 Plugins` folder on an internal or external MPC drive.
2. Restart the MPC and load **Flapperz** from **External Plugins** onto a Plugin Track.

> **Note:** As an instrument plugin, Flapperz does **not** run on the MPC Sample (which supports effects only).

## Status & Testing

- **PC / Simulator:** Built for native + `arm32` + `arm64`, validated, unit tests pass, `host_sim` passes, `preset_report_check` passes, `logo_check` passes.
- **Hardware:** 0.2.0 was tested on an MPC Key 61 (MPC OS 3.11.0.12), 2026-12-25. How many of the 60 updates a second the MPC really draws is not measured. The 64-bit build has not been run on a 64-bit MPC.

## Changes

- **0.2.0** (2026-12-25): much smoother picture. Pipes glide instead of jumping a whole column, the bird is updated 60 times a second instead of 18, and each update redraws only small parts of the screen. The bird now has to be clear of the pipe as drawn. Saved high scores are kept.
- **0.1.0** (2026-12-20): first release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## License

MIT — Copyright (c) 2026 GreasyCratez. Includes the Akai MPC Plugin SDK framework (MIT). Fonts: Bangers, Archivo Black, Barlow Semi Condensed, Silkscreen (SIL Open Font License 1.1).
