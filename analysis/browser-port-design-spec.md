# UCFighter Browser Port Design Spec

Date: 2026-05-30
Source binary analyzed: LegacyApp/UCFighter.exe
Reverse-engineering tooling: Ghidra 12.1 headless

## 1. Executive Summary

This document defines a practical migration path from the legacy Windows desktop game to a browser game hosted on GitHub Pages.

The legacy executable is a 32-bit PE desktop game that relies on Direct3D 8, DirectInput 8, and DirectSound/WinMM. The browser port should keep gameplay behavior and content while replacing platform-specific systems with web-native systems (Canvas/WebGL, Web Audio, keyboard input events, static asset loading).

## 2. Reverse-Engineering Findings

### 2.1 Binary and runtime profile

- Executable: `LegacyApp/UCFighter.exe`
- File size: 352,256 bytes
- Architecture: x86 PE32 (`Machine=0x014C`, `OptionalHeaderMagic=0x010B`)
- Approx. discovered function count in Ghidra analysis: 1144
- Approx. imported external functions: 115

### 2.2 Imported system APIs (evidence)

Core runtime imports discovered in Ghidra:

- D3D8.DLL: `Direct3DCreate8`
- DINPUT8.DLL: `DirectInput8Create`
- DSOUND.DLL: `DirectSoundCreate8`
- USER32.DLL: `CreateWindowExA`, `RegisterClassExA`, `PeekMessageA`, `DispatchMessageA`, `SetTimer`
- GDI32.DLL: text and drawing helpers (`DrawTextA` path via USER32/GDI usage)
- WINMM.DLL: `mmioOpenA`, `mmioRead`, related WAV parsing/loading

Interpretation:

- Rendering: Direct3D-era sprite/background pipeline.
- Input: polling/DirectInput keyboard handling.
- Audio: WAV playback through DirectSound + mmio loaders.
- Windowing/game loop: Win32 message pump with timer/update loop.

### 2.3 Embedded/constant game content strings (evidence)

Static strings include explicit content path references:

- UI and screens: `preloading.bmp`, `intro.bmp`, `credits.bmp`, `help.bmp`, `paused.bmp`, `ucfighter.bmp`, `uclogo.bmp`
- Level presentation: `levelData/background1.bmp`, `background2.bmp`, `background3.bmp`, `round1.bmp`, `round2.bmp`, `round3.bmp`, `fight.bmp`, `victory.bmp`, bars and player markers
- Character animation atlases: `playerData/{rob|geoff|trev}/{Stance,Walk,Attack1..4,Block,Defeat,Fatality,Victory}.bmp`
- Audio: `intro.wav`, round/fight/selection WAV files, player hurt/agony WAV files
- Error text: `Error creating DirectSound object.`, `Error - Failed to create Direct3D device`

Interpretation:

- The game is data-driven by file naming conventions and simple folder layout.
- Character and match flow are likely scripted by deterministic sprite-state transitions.

## 3. Target Browser Architecture

## 3.1 Platform constraints

- Host must be static-only (GitHub Pages), so no server logic.
- Game should run entirely client-side.
- Save/settings should use `localStorage` only.

## 3.2 Technical stack

Recommended stack:

- Rendering: HTML5 Canvas 2D first (WebGL optional later)
- Runtime language: TypeScript
- Build tooling: Vite (static output to `dist`)
- Audio: Web Audio API (decode WAV into `AudioBuffer`)
- Input: keyboard events + fixed input map
- Deployment: GitHub Actions to GitHub Pages

Why Canvas 2D first:

- The source game appears sprite/bitmap heavy.
- Pixel-accurate composition is straightforward.
- Lower complexity than early WebGL while preserving legacy look.

## 3.3 High-level modules

- `AssetCatalog`: maps logical IDs to file paths
- `AssetLoader`: image/audio preload and decode
- `GameStateMachine`: screen and match state transitions
- `Renderer2D`: layered scene draw (bg, fighters, UI, overlays)
- `Animator`: frame stepping for sprite-strip animations
- `CombatSystem`: attack/block/hit resolution and health logic
- `AudioSystem`: one-shot SFX + music state
- `InputSystem`: key states, edge-triggered actions
- `PersistedSettings`: volume, keybinds, misc options

## 4. State and Screen Model

Proposed browser state machine:

1. `BOOT`
2. `PRELOAD`
3. `INTRO`
4. `MAIN_MENU`
5. `CHAR_SELECT_P1`
6. `CHAR_SELECT_P2`
7. `ROUND_INTRO`
8. `FIGHT_ACTIVE`
9. `ROUND_RESULT`
10. `MATCH_RESULT`
11. `CREDITS`
12. `HELP`
13. `PAUSED`

Transition drivers:

- Input events (select/back/pause/attack/block)
- Timers (round intro banners, KO pause)
- Health/round counters

## 5. Data and Asset Strategy

## 5.1 Source asset layout mapping

Keep legacy folder structure in web assets to minimize migration risk:

- `public/data/levelData/*`
- `public/data/playerData/{geoff,rob,trev}/*`
- `public/data/music/*`

Use lowercase-normalized aliases in a manifest to avoid case issues on web hosts.

## 5.2 Sprite metadata extraction

Legacy names suggest sprite strips/atlases. Build metadata per action:

- frame width/height
- frame count
- frame duration
- hitbox/hurtbox per frame (initially coarse boxes)
- optional attack window metadata

Create `characters.json` and `stages.json`.

## 5.3 Audio policy

- Decode WAV once at preload
- Keep in memory as `AudioBuffer`
- Use gain nodes for global/music/sfx volume

## 6. Gameplay Porting Plan

## 6.1 Milestone 1: Vertical slice

- One stage
- Two characters
- Core loop: stance/walk/attack/block/hit/KO
- Basic round timer and health bars

Exit criteria:

- At least one full playable round in browser at stable frame pacing.

## 6.2 Milestone 2: Feature parity baseline

- All three characters
- Character select UI
- Round announcer flow (`Round1`, `Round2`, `Round3`, `Fight`, `Victory` cues)
- Pause/help/credits screens

Exit criteria:

- Complete local 2-player flow replicates legacy content sequence.

## 6.3 Milestone 3: Polish and hosting

- Responsive canvas scaling for desktop/mobile viewports
- Input remapping UI
- Audio mixer settings persistence
- GitHub Pages release workflow

Exit criteria:

- Public URL with reproducible build/deploy pipeline.

## 7. GitHub Pages Deployment Spec

Repository structure:

- `web/` app root
- `web/public/data/...` copied legacy assets
- `web/src/...` TypeScript runtime

Deployment flow:

1. Build with `vite build`.
2. Publish `dist/` to Pages using GitHub Actions.
3. Use `base` config for repo pages if not user/org root.

Required workflow behavior:

- Trigger on push to `main`.
- Cache npm dependencies.
- Upload artifact and deploy via `actions/deploy-pages`.

## 8. Reverse-Engineering Risks and Mitigations

- Unknown combat formulas and timing constants.
  - Mitigation: tune by observed behavior and optionally add replay testing.
- Ambiguous animation slicing from BMP strips.
  - Mitigation: create tooling to visualize frames and annotate metadata quickly.
- Legacy file case inconsistencies (for example `block.bmp` vs `Block.bmp`).
  - Mitigation: enforce canonical path mapping in manifest.
- Potential legal/IP considerations if distribution scope changes.
  - Mitigation: keep rights ownership documented and preserve original attribution where needed.

## 9. Recommended Next Technical Actions

1. Scaffold `web/` Vite + TypeScript project.
2. Copy assets into `web/public/data` exactly once, then lock with checksum list.
3. Implement a preload screen and render `intro.bmp` as the first validation checkpoint.
4. Build a frame-strip inspector utility for character BMPs.
5. Implement fight loop with deterministic fixed timestep (`delta` accumulator).

## 10. Appendix: Evidence Snapshot

From headless Ghidra output:

- Program language: `x86/little/32/default`
- External imports include:
  - `D3D8.DLL::Direct3DCreate8`
  - `DINPUT8.DLL::DirectInput8Create`
  - `DSOUND.DLL::DirectSoundCreate8`
- Detected content paths include:
  - `levelData/background1.bmp`
  - `playerData/rob/Attack1.bmp`
  - `playerData/geoff/Fatality.bmp`
  - `playerData/trev/Walk.bmp`
  - `levelData/round1.wav`
  - `intro.wav`
