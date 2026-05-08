# Focus Monster — CLAUDE.md

## Project Overview

Browser-only focus assistant with Pomodoro timer. User sets a session duration, clicks Start, and the webcam monitors for phone use throughout the session. A monster in the bottom-right corner escalates through states when distraction is detected. No backend, no auth — fully static, deployable anywhere.

**Run:**
```bash
npm run dev      # http://localhost:5173
npm run build    # production build → dist/
```

**Stack:** Vue 3 + Vite + `@mediapipe/tasks-vision@0.10.35` (WASM, CDN-loaded)

---

## Design System

The UI follows a **neo-brutalist "sticker-energy"** style defined in `ui-style-guide.md`. All tokens live as CSS custom properties in `src/style.css`.

**Surfaces:** `--paper` `#F4EEDC` · `--paper-2` `#EDE5CB` · `--paper-3` `#FBF6E6` · `--paper-card` `#E9E3CC`

**Ink:** `--ink` `#14110A` (all borders, shadows, primary text) · `--ink-2/3/4` for secondary text

**Accent palette:** `--m-mint` (ok/monitoring) · `--m-orange` (warning) · `--m-red` (alert) · `--m-blue` (progress/calibration) · `--m-green/yellow/purple/pink`

**Shadows:** flat offset only — `--shadow-pop` `4 4 0 0` · `--shadow-pop-lg` `6 6 0 0` · `--shadow-pop-xl` `10 10 0 0`. Never blur, never gradient.

**Fonts:**
- `--f-display`: "Bagel Fat One" — timer, card titles, stepper value
- `--f-text`: "Space Grotesk" — body copy, buttons
- `--f-mono`: "JetBrains Mono" — ALL-CAPS labels, status tags, meters

**Radius scale:** `--r-sm` 8px · `--r-md` 14px · `--r-lg` 22px · `--r-xl` 32px · `--r-pill` 999px

**Button interaction:** hover → `translate(-1px,-1px)` + shadow grows 1px; active → `translate(2px,2px)` + shadow collapses to 1px. Transition 80ms.

Loaded in `index.html` via Google Fonts. Grid background (24px) applied on `body` in `src/style.css`.

---

## Architecture

```
src/
├── App.vue                        # Root: setup screen, session UI, camera lifecycle
├── components/
│   ├── MonsterCorner.vue          # Fixed bottom-right monster + hover controls + confirm card
│   └── SettingsPanel.vue          # Slide-in settings sidebar
└── composables/
    ├── usePomodoro.js             # Session lifecycle + countdown timer
    ├── useDetection.js            # MediaPipe models + idle tracking
    ├── useMonsterState.js         # State machine: idle → warning → alert
    └── useConfig.js               # Reactive config, persisted to localStorage
```

---

### usePomodoro.js

Owns the full session lifecycle. `sessionState` drives what App.vue renders.

| State | Meaning |
|---|---|
| `'setup'` | Duration picker shown, no camera |
| `'calibrating'` | Camera active, 7s baseline running |
| `'running'` | Monitoring active, timer counting down |
| `'paused'` | Timer and rAF loop frozen |
| `'complete'` | Timer hit 0, camera stopped, break timer counting up |

**Key methods:**
- `begin()` — sets state to `'calibrating'`; App.vue then starts camera
- `onCalibrationDone()` — called by App.vue when `isCalibrating` goes false → transitions to `'running'`, starts countdown interval
- `pause()` / `resume()` — freeze/unfreeze interval, toggle state
- `stop()` — full reset to `'setup'`, clears interval, zeroes all timers

**Refs exported:** `focusDuration` (5–60 min, step 5), `sessionState`, `timeRemaining`, `breakSeconds`, `elapsedPct`, `timeLabel`

`timeLabel` shows countdown (`"24:32"`) during session and break time (`"+0:23"`) after completion. The interval keeps running after completion — it switches from decrementing `timeRemaining` to incrementing `breakSeconds`.

---

### useDetection.js

Two MediaPipe models loaded from CDN. **Models load once on first session start and persist** — subsequent sessions reuse them with no reload cost.

- **FaceLandmarker** — runs every rAF frame; extracts head pitch and eye gaze blendshapes
- **ObjectDetector** (EfficientDet-Lite0) — runs every 500ms; detects `"cell phone"` class

**Session lifecycle methods:**
- `start(video)` — calls `reset()` then loads models if needed, starts rAF loop
- `pause()` — cancels rAF, leaves models and state intact
- `resume()` — restarts rAF loop
- `stop()` — cancels rAF, removes event listeners, sets `isReady = false`. Does NOT close models.
- `reset()` — clears all calibration buffers, phone detection state, and all refs (called at start of every new session)

**Signals produced:**
| Ref | Description |
|---|---|
| `pitch` | Smoothed head pitch in degrees (positive = looking down) |
| `pitchNorm` | `clamp((pitch - baselinePitch) / 30°, 0, 1)` |
| `idleMs` | ms since last mouse/keyboard/scroll event |
| `idleScore` | `clamp((idleMs - 3000) / 7000, 0, 1)` |
| `phoneScore` | Combined posture score (see formula below) |
| `phoneVisible` | Phone currently in camera frame |
| `phoneConfirmed` | Phone visible continuously for 3s |
| `isCalibrating` | True during 7s baseline window |
| `calibrationProgress` | 0–1 progress through calibration |

**Score formula:**
```js
activityGate = clamp(idleMs / 3000, 0, 1)   // 0 when active → collapses score immediately
phoneScore   = 0.75 * pitchNorm * activityGate + 0.25 * idleScore
```
Moving the mouse drives `activityGate` → 0, collapsing the pitch contribution and triggering exit from alert state.

**Calibration:** 7s window. Median pitch stored as `baselinePitch`. All pitch values become deltas from this baseline. One-shot per session — runs again on each new session start.

**Phone camera detection:** EfficientDet-Lite0, confidence threshold 0.3. Miss tolerance = 3 consecutive misses (~1.5s) before declaring phone gone — prevents brief motion from resetting the 3s confirmation window.

**Idle tracking:** Listens to `mousemove`, `mousedown`, `keydown`, `scroll`, `touchstart` on `window`. Added in `start()`, removed in `stop()`.

---

### useMonsterState.js

Accepts `(phoneScore, config, phoneConfirmed, sessionState)`.

**All watchers return early if `sessionState !== 'running'`** — no alerts fire during calibration, pause, or completion.

Watches `phoneScore` with timing-based hysteresis:
- **Entry:** score > 0.55 sustained for 2s → `startTimer()`
- **Exit:** score < 0.35 sustained for 1.5s → `stopTimer()`
- **Dead-band:** 0.35–0.55 → freeze both pending timers

Timer ticks every 1s:
- At `warningDuration` (default 5s) → state = `'warning'`
- At `alertDuration` (default 30s) → state = `'alert'` + 60s cooldown

Also watches `phoneConfirmed` (camera path):
- `true` → `startTimer()` immediately, bypassing score hysteresis
- `false` → `dismiss()` immediately (phone put down → full reset)

---

### MonsterCorner.vue

Props: `state`, `message`, `progress`, `sessionState`
Emits: `dismiss`, `pause`, `resume`, `stop`

**States (neo-brutalist styling, no glows):**
- `'idle'` — float animation
- `'warning'` — wobble animation, orange speech bubble shown
- `'alert'` — shake animation, red speech bubble, pulse ring, progress ring
- `'complete'` — float animation, speech bubble shown (gentle message)

**Hover controls** (only shown when `sessionState` is `'running'` or `'paused'`):
- Mouse enters monster area → two pill buttons fade in to the left
- `⏸`/`▶` button → emits `pause` or `resume` depending on current `sessionState`
- `⏹` button → shows inline confirmation card above monster

**Confirmation card** (appears above monster row on ⏹ click):
- "End session early?" with Cancel and "End now" buttons
- Cancel → hides card; End now → emits `stop`

**Click on monster body** → emits `dismiss` (only when state is `warning` or `alert`)

---

### App.vue

**Camera lifecycle** (managed in App.vue, not onMounted):
```js
let cameraStream = null

startCamera()  // called by onStart() — requests getUserMedia, attaches stream, calls detectionStart()
stopCamera()   // called by onStop() and watch(sessionState, 'complete') — stops tracks, detaches stream
```

Camera is never auto-started on page load. It only activates when user clicks Start.

**Session flow in App.vue:**
1. User sets duration → clicks Start → `onStart()` → `pomodoro.begin()` + `startCamera()`
2. `isCalibrating` watch fires when calibration ends → `pomodoro.onCalibrationDone()` → state `'running'`
3. `onPause()` → `detectionPause()` + `pomodoroPause()`
4. `onResume()` → `detectionResume()` + `pomodoroResume()`
5. `onStop()` → `stopCamera()` + `pomodoroStop()` + `dismiss()` → back to `'setup'`
6. Timer hits 0 → pomodoro sets state `'complete'` → `watch(sessionState)` calls `stopCamera()`

**`effectiveMonsterState` computed:**
- `'complete'` → forces monster to `'complete'` state
- not `'running'` → forces monster to `'idle'`
- otherwise → uses `monsterState` from `useMonsterState`

**Session screen layout (session-card):**

```
┌─────── session-card ──────────────────────────┐
│  · DEEP WORK IN PROGRESS  (dynamic eyebrow)   │
│  [Great work!...]  (only when complete)        │
│              24:32   (timer-big, display font) │
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│  [camera feed]  / [End Session button]         │
│  [signal meters]  (running/paused only)        │
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│  [⏸ Pause]              [End Session]          │
└───────────────────────────────────────────────┘
```

**Session header label** (`sessionHeaderLabel` computed) switches by state:
- `calibrating` → `"CALIBRATING · SIT NORMALLY"`
- `running` → `"DEEP WORK IN PROGRESS"`
- `paused` → `"SESSION PAUSED"`
- `complete` → `"SESSION COMPLETE"`

**End Session flow:**
- During `running`/`paused`: clicking "End Session" sets `showEndConfirm = true` → centered modal overlay appears with time remaining shown, "Keep going" (cancel) and "End now" buttons
- Clicking outside the modal also dismisses it
- When session completes naturally (timer hits 0): no modal — state moves to `'complete'` and the action bar hides

**Session complete UI:**
- Camera box hidden (`v-show`); `<video>` stays in DOM for next session
- "Great work! Take a well-deserved break." shown in the session header above the timer
- Timer shows break time counting up (`+0:23`)
- Single "End Session" button (calls `onStop()` directly, no confirm needed)
- No progress bar shown on complete screen

---

### useConfig.js

Reactive config, auto-saved to `localStorage`. Defaults:
```js
{ warningDuration: 5, alertDuration: 30, threshold: 20,
  attentionThreshold: 0.35, soundEnabled: true, soundVolume: 0.8, messages: [...] }
```

---

## Current Progress

### Working
- Pomodoro session flow: setup → calibrating → running → paused → complete → setup
- Duration picker (5–60 min, 5-min steps), large display-font timer, break timer after completion
- Camera only starts on session Start; stream properly stopped on session end/complete
- 7-second baseline calibration (resets each session), progress ring overlay on camera
- Head pitch detection: forehead [10,9,8] → chin [152,175] landmarks, rolling median smoothing
- Mouse/keyboard idle tracking with `activityGate` for immediate exit on activity
- Camera phone detection: 3s confirmation window, 3-miss tolerance, 0.3 confidence threshold
- Monster hover controls: ⏸/▶ and ⏹ buttons fade in on hover; ⏹ shows inline confirm card
- `'complete'` monster state: float animation, completion message in speech bubble
- Detection paused during `paused`/`complete`/`calibrating` states (sessionState guard)
- Full alert state machine: idle → warning → alert with countdown, sound, dismiss
- Phone detected → alert; phone put down → auto-dismiss
- Settings panel (thresholds, durations, sound, custom messages)
- Signal meters: Head tilt, Idle time, Combined score (only shown during running/paused)
- Bottom action bar: Pause/Resume + End Session (running/paused only)
- End-early confirmation modal overlay (shows time remaining, dismiss by clicking outside)
- Neo-brutalist UI: paper backgrounds, ink borders, hard flat shadows, display/body/mono fonts

### Abandoned
- Desktop Python/PyQt6 version — abandoned due to macOS-specific window management issues

---

## Known Issues

1. **False positives from head-down non-phone activities** — reading a book, writing on paper, eating at desk produce high `pitchNorm` + `idleScore`. Indistinguishable from phone use.

2. **Upright phone use not detected by posture** — camera phone detection (Mechanism 2) is the only coverage for eye-level phone use.

3. **Calibration baseline drift** — baseline is fixed for the session. Long sessions see posture drift.

4. **Multi-monitor idle false positive** — `idleMs` accumulates if user works on a different machine/screen.

5. **Camera phone detection accuracy** — EfficientDet-Lite0 degrades when phone is partially occluded, at sharp angles, or in low light.

6. **Alert cooldown doesn't block camera re-trigger** — `startTimer()` called during cooldown runs the interval but `inCooldown` blocks state changes. Silently ignored.

---

## Next Steps (suggested)

- **Session summary screen** — show total distraction time, number of alerts, focus score after session
- **Re-calibration button** — let user manually re-run 7s calibration mid-session
- **Tune phone detection model** — test EfficientDet-Lite2 for better accuracy (~2× slower)
- **Multi-monitor awareness** — cross-platform activity signal or active display detection
- **Notification when complete** — browser Notification API to alert user even if tab is in background

---

## Session Handoff

Active codebase is the **web app** under `src/`. Ignore Python files at project root — abandoned desktop version.

Run `npm run dev` to start. `npm run build` outputs to `dist/`.

**Key files for logic:** `useDetection.js` (all detection), `useMonsterState.js` (alert state machine), `usePomodoro.js` (session lifecycle). `App.vue` is mostly wiring and camera management.

**Key files for UI:** `src/style.css` (all CSS tokens), `src/App.vue` (session layout), `src/components/MonsterCorner.vue`, `src/components/SettingsPanel.vue`. Design spec in `ui-style-guide.md`.

WASM and model weights load from CDN on first session — takes 3–5s. Browser-cached on subsequent visits. Second session within the same tab reuses already-loaded models instantly.
