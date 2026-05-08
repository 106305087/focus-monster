<template>
  <div class="app">

    <!-- ── Top bar ──────────────────────────────── -->
    <header class="top-bar">
      <span class="app-name">Focus Monster</span>
      <div v-if="sessionState !== 'setup'" class="status-tag" :class="statusClass">
        <span class="dot" />{{ statusText }}
      </div>
      <button class="icon-btn" @click="settingsOpen = true" title="Settings">⚙</button>
    </header>

    <!-- ── Main content ──────────────────────────── -->
    <main class="content">

      <!-- ── Setup screen ──────────────────────── -->
      <Transition name="setup">
        <div v-if="sessionState === 'setup'" class="setup-screen">
          <div class="setup-card">
            <div class="card-eyebrow">
              <span class="eyebrow-dot"></span>
              <span class="eyebrow-label">FOCUS MONSTER</span>
            </div>
            <div class="eyebrow-divider"></div>

            <img src="/monster.gif" class="setup-monster" alt="monster" />
            <h2 class="setup-title">Ready to Focus?</h2>
            <p class="setup-sub">Set a session length. The monster will keep an eye on you.</p>

            <div class="duration-picker">
              <button
                class="dur-btn"
                :disabled="focusDuration <= 5"
                @click="adjustDuration(-5)"
              >−5</button>
              <div class="dur-display">
                <span class="dur-value">{{ focusDuration }}</span>
                <span class="dur-unit">min</span>
              </div>
              <button
                class="dur-btn"
                :disabled="focusDuration >= 60"
                @click="adjustDuration(5)"
              >+5</button>
            </div>

            <button class="start-btn" @click="onStart">Start Session</button>
          </div>
        </div>
      </Transition>

      <!-- ── Session screen ────────────────────── -->
      <template v-if="sessionState !== 'setup'">
        <div class="session-card">

          <!-- ── Timer header (top) ──────────────── -->
          <div class="session-header">
            <div class="card-eyebrow">
              <span class="eyebrow-dot"></span>
              <span class="eyebrow-label">{{ sessionHeaderLabel }}</span>
            </div>
            <p v-if="sessionState === 'complete'" class="complete-msg">
              Great work! Take a well-deserved break.
            </p>
            <div class="timer-big">{{ timeLabel }}</div>
          </div>

          <div class="eyebrow-divider"></div>

          <!-- Camera box (hidden via v-show when complete, keeps video ref in DOM) -->
          <div v-show="sessionState !== 'complete'" class="camera-box">
            <video ref="videoEl" class="camera-feed" autoplay muted playsinline />
            <div v-if="cameraError" class="cam-overlay error">
              <strong>Camera unavailable</strong>
              <small>{{ cameraError }}<br/>Allow access and refresh.</small>
            </div>
            <div v-else-if="!isReady" class="cam-overlay loading">
              <div class="spinner" />
              <span>Loading model…</span>
            </div>
            <div v-else-if="isCalibrating" class="cam-overlay calibrating">
              <div class="cal-ring-wrap">
                <svg class="cal-ring" viewBox="0 0 48 48">
                  <circle class="cal-track" cx="24" cy="24" r="20" />
                  <circle
                    class="cal-fill"
                    cx="24" cy="24" r="20"
                    :stroke-dasharray="`${126 * calibrationProgress} 126`"
                  />
                </svg>
                <span class="cal-pct">{{ Math.round(calibrationProgress * 100) }}%</span>
              </div>
              <span class="cal-label">CALIBRATING · SIT NORMALLY</span>
            </div>
            <div v-else-if="sessionState === 'complete'" class="cam-overlay complete">
              Session complete
            </div>
            <div v-else-if="sessionState === 'paused'" class="cam-overlay paused">
              <span class="paused-glyph">II</span>
              <span>Paused</span>
            </div>
            <div v-else-if="pitch === null" class="cam-overlay no-face">
              No face detected
            </div>
            <Transition name="badge">
              <div v-if="phoneVisible" class="phone-badge" :class="{ confirmed: phoneConfirmed }">
                {{ phoneConfirmed ? 'PHONE CONFIRMED' : 'PHONE DETECTED…' }}
              </div>
            </Transition>
          </div><!-- /camera-box -->

          <!-- Restart card (replaces camera on complete) -->
          <div v-if="sessionState === 'complete'" class="restart-box">
            <button class="restart-btn" @click="onStop">End Session</button>
          </div>

          <!-- Signal meters (only when actively monitoring) -->
          <template v-if="isReady && !cameraError && (sessionState === 'running' || sessionState === 'paused')">

            <div v-if="isCalibrating" class="cal-bar-row">
              <span class="cal-bar-label">CALIBRATING BASELINE…</span>
              <div class="cal-bar-track">
                <div class="cal-bar-fill" :style="{ width: (calibrationProgress * 100) + '%' }" />
              </div>
              <span class="cal-bar-pct">{{ Math.round(calibrationProgress * 100) }}%</span>
            </div>

            <div class="meter-section">
              <div class="signal-row">
                <span class="signal-label">HEAD TILT</span>
                <div class="meter-track">
                  <div class="meter-fill" :style="pitchMeterStyle" />
                  <div class="meter-center-line" />
                </div>
                <span class="signal-value" :class="pitchClass">
                  {{ pitch !== null ? pitch.toFixed(1) + '°' : '—' }}
                </span>
              </div>

              <div class="signal-row">
                <span class="signal-label">IDLE TIME</span>
                <div class="meter-track">
                  <div class="meter-fill" :style="idleMeterStyle" />
                </div>
                <span class="signal-value" :class="idleClass">
                  {{ (idleMs / 1000).toFixed(1) + 's' }}
                </span>
              </div>

              <div class="signal-row combined">
                <span class="signal-label">COMBINED</span>
                <div class="meter-track">
                  <div class="meter-fill" :style="phoneMeterStyle" />
                  <div
                    class="meter-threshold-marker"
                    :style="{ left: (config.attentionThreshold * 100) + '%' }"
                  />
                </div>
                <span class="signal-value" :class="phoneScoreClass">
                  {{ phoneScore !== null ? (phoneScore * 100).toFixed(0) + '%' : '—' }}
                </span>
              </div>

              <div class="threshold-note">
                ▲ marker = trigger threshold ({{ Math.round(config.attentionThreshold * 100) }}%) ·
                warning {{ config.warningDuration }}s · sound {{ config.alertDuration }}s
              </div>

              <div v-if="secondsDown > 0" class="countdown-row">
                <div class="countdown-bar-track">
                  <div class="countdown-bar-fill" :style="countdownFillStyle" />
                </div>
                <span class="countdown-text" :class="monsterState">{{ countdownLabel }}</span>
              </div>
            </div>
          </template>

          <!-- ── Bottom action bar ───────────────── -->
          <div v-if="sessionState === 'running' || sessionState === 'paused'" class="session-actions">
            <button
              class="action-btn action-pause"
              @click="sessionState === 'paused' ? onResume() : onPause()"
            >
              {{ sessionState === 'paused' ? '▶ Resume' : '⏸ Pause' }}
            </button>
            <button class="action-btn action-end" @click="showEndConfirm = true">
              End Session
            </button>
          </div>

        </div><!-- /session-card -->
      </template>
    </main>

    <!-- ── End-early confirmation modal ────────────── -->
    <Transition name="modal">
      <div v-if="showEndConfirm" class="modal-overlay" @click.self="showEndConfirm = false">
        <div class="modal-card">
          <h3 class="modal-title">End session early?</h3>
          <p class="modal-body">You still have <strong>{{ timeLabel }}</strong> remaining.</p>
          <div class="modal-actions">
            <button class="modal-btn modal-cancel" @click="showEndConfirm = false">Keep going</button>
            <button class="modal-btn modal-danger" @click="onStop">End now</button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Monster corner ────────────────────────── -->
    <MonsterCorner
      :state="effectiveMonsterState"
      :message="effectiveMessage"
      :progress="warningProgress"
      :session-state="sessionState"
      @dismiss="dismiss"
      @pause="onPause"
      @resume="onResume"
      @stop="onStop"
    />

    <!-- ── Settings panel ────────────────────────── -->
    <SettingsPanel
      :open="settingsOpen"
      :config="config"
      @close="settingsOpen = false"
      @save="onSave"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import MonsterCorner from './components/MonsterCorner.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import { useDetection } from './composables/useDetection.js'
import { useMonsterState } from './composables/useMonsterState.js'
import { useConfig } from './composables/useConfig.js'
import { usePomodoro } from './composables/usePomodoro.js'

const videoEl      = ref(null)
const settingsOpen = ref(false)
const showEndConfirm = ref(false)

const { config } = useConfig()

const {
  pitch, gazeDown, phoneScore, cameraError, isReady,
  isCalibrating, calibrationProgress,
  idleMs, idleScore, phoneVisible, phoneConfirmed,
  start: detectionStart, stop: detectionStop,
  pause: detectionPause, resume: detectionResume,
} = useDetection()

const {
  focusDuration, sessionState, timeRemaining, breakSeconds, elapsedPct, timeLabel,
  adjustDuration, begin, onCalibrationDone, pause: pomodoroPause,
  resume: pomodoroResume, stop: pomodoroStop,
} = usePomodoro()

const { state: monsterState, secondsDown, currentMessage, warningProgress, dismiss } =
  useMonsterState(phoneScore, config, phoneConfirmed, sessionState)

// ── Camera lifecycle ──────────────────────────────────
let cameraStream = null

async function startCamera() {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({ video: true })
    videoEl.value.srcObject = cameraStream
    await new Promise(res => { videoEl.value.onloadedmetadata = res })
    await detectionStart(videoEl.value)
  } catch (e) {
    cameraError.value = e.message || 'Could not access camera.'
    pomodoroStop()
  }
}

function stopCamera() {
  detectionStop()
  cameraStream?.getTracks().forEach(t => t.stop())
  cameraStream = null
  if (videoEl.value) videoEl.value.srcObject = null
}

// ── Session controls ──────────────────────────────────
async function onStart() {
  showEndConfirm.value = false
  begin()           // sessionState → 'calibrating'
  await startCamera()
}

function onStop() {
  showEndConfirm.value = false
  stopCamera()
  pomodoroStop()    // sessionState → 'setup'
  dismiss()
}

function onPause() {
  detectionPause()
  pomodoroPause()   // sessionState → 'paused'
}

function onResume() {
  detectionResume()
  pomodoroResume()  // sessionState → 'running'
}

// When calibration finishes, transition pomodoro to 'running'
watch(isCalibrating, (calibrating) => {
  if (!calibrating && sessionState.value === 'calibrating') {
    onCalibrationDone()
  }
})

// Stop camera when session completes
watch(sessionState, (s) => {
  if (s === 'complete') stopCamera()
})

// ── Sound ─────────────────────────────────────────────
function playMonsterSound(volume = 0.8) {
  try {
    const ctx = new AudioContext()
    const t = ctx.currentTime
    const sounds = [
      { type: 'sawtooth', f0: 80,  f1: 40,  gain: volume * 0.6, delay: 0,    dur: 0.7 },
      { type: 'square',   f0: 320, f1: 160, gain: volume * 0.4, delay: 0.05, dur: 0.4 },
    ]
    sounds.forEach(({ type, f0, f1, gain, delay, dur }) => {
      const osc = ctx.createOscillator()
      const g   = ctx.createGain()
      osc.type = type
      osc.frequency.setValueAtTime(f0, t + delay)
      osc.frequency.exponentialRampToValueAtTime(f1, t + delay + dur)
      g.gain.setValueAtTime(gain, t + delay)
      g.gain.exponentialRampToValueAtTime(0.001, t + delay + dur)
      osc.connect(g); g.connect(ctx.destination)
      osc.start(t + delay); osc.stop(t + delay + dur)
    })
    setTimeout(() => ctx.close(), 1200)
  } catch {}
}

watch(monsterState, (s, prev) => {
  if (s === 'alert' && prev !== 'alert' && config.soundEnabled)
    playMonsterSound(config.soundVolume)
})

// ── Settings ──────────────────────────────────────────
function onSave(c) { Object.assign(config, c) }

// ── Monster state overrides ───────────────────────────
const COMPLETE_MESSAGES = [
  "Amazing work! Time for a break 🎉",
  "Session done! You crushed it 🌟",
  "Great focus! Go recharge 🧃",
]
const completionMessage = COMPLETE_MESSAGES[Math.floor(Math.random() * COMPLETE_MESSAGES.length)]

const effectiveMonsterState = computed(() => {
  if (sessionState.value === 'complete') return 'complete'
  if (sessionState.value !== 'running')  return 'idle'
  return monsterState.value
})

const effectiveMessage = computed(() => {
  if (sessionState.value === 'complete') return completionMessage
  return currentMessage.value
})

// ── Status bar ────────────────────────────────────────
const statusText = computed(() => {
  if (cameraError.value)                      return 'Camera error'
  if (sessionState.value === 'calibrating')   return `Calibrating… ${Math.round(calibrationProgress.value * 100)}%`
  if (sessionState.value === 'paused')        return '⏸ Paused'
  if (sessionState.value === 'complete')      return '🎉 Session complete!'
  if (monsterState.value === 'alert')         return '🚨 LOOK UP!'
  if (monsterState.value === 'warning')       return '⚠️ Warning'
  if (pitch.value === null)                   return 'No face'
  return '✅ Monitoring'
})
const statusClass = computed(() => ({
  error:   !!cameraError.value,
  warning: monsterState.value === 'warning'  && sessionState.value === 'running',
  alert:   monsterState.value === 'alert'    && sessionState.value === 'running',
  ok:      sessionState.value === 'running'  && monsterState.value === 'idle',
  paused:  sessionState.value === 'paused',
  complete: sessionState.value === 'complete',
}))

const sessionStateLabel = computed(() => ({
  calibrating: 'Calibrating…',
  running:     'Focusing',
  paused:      'Paused',
  complete:    'Session complete!',
}[sessionState.value] ?? ''))

const sessionHeaderLabel = computed(() => ({
  calibrating: 'CALIBRATING · SIT NORMALLY',
  running:     'DEEP WORK IN PROGRESS',
  paused:      'SESSION PAUSED',
  complete:    'SESSION COMPLETE',
}[sessionState.value] ?? 'FOCUS SESSION'))

// ── Meter styles ──────────────────────────────────────
const pitchMeterStyle = computed(() => {
  if (pitch.value === null) return { width: '50%', background: '#45475a' }
  const pct = 50 + Math.min(Math.max(pitch.value / 40, -1), 1) * 50
  const color = pitch.value > config.threshold ? '#f38ba8'
    : pitch.value > config.threshold - 5 ? '#f9e2af' : '#a6e3a1'
  return { width: `${pct}%`, background: color }
})
const idleMeterStyle = computed(() => {
  const pct   = idleScore.value * 100
  const color = idleScore.value > 0.5 ? '#f38ba8' : idleScore.value > 0.3 ? '#f9e2af' : '#a6e3a1'
  return { width: `${pct}%`, background: color }
})
const phoneMeterStyle = computed(() => {
  if (phoneScore.value === null) return { width: '0%', background: '#45475a' }
  const pct = Math.min(phoneScore.value * 100, 100)
  const thr = config.attentionThreshold
  const color = phoneScore.value > thr ? '#f38ba8'
    : phoneScore.value > thr - 0.05 ? '#f9e2af' : '#cba6f7'
  return { width: `${pct}%`, background: color }
})
const pitchClass = computed(() => {
  if (pitch.value === null) return ''
  return pitch.value > config.threshold ? 'red' : pitch.value > config.threshold - 5 ? 'yellow' : 'green'
})
const idleClass = computed(() =>
  idleScore.value > 0.5 ? 'red' : idleScore.value > 0.3 ? 'yellow' : 'green'
)
const phoneScoreClass = computed(() => {
  if (phoneScore.value === null) return ''
  const thr = config.attentionThreshold
  return phoneScore.value > thr ? 'red' : phoneScore.value > thr - 0.05 ? 'yellow' : 'green'
})

const countdownFillStyle = computed(() => ({
  width: `${Math.min(secondsDown.value / config.alertDuration * 100, 100)}%`
}))
const countdownLabel = computed(() => {
  if (monsterState.value === 'alert')   return '🚨 Monster triggered!'
  if (monsterState.value === 'warning') return `⚠️ ${secondsDown.value}s — monster's watching…`
  return `${secondsDown.value}s`
})
</script>

<style scoped>
.app {
  height: 100vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  color: var(--ink);
  font-family: var(--f-text);
}

/* ── Top bar ─────────────────────────────────────── */
.top-bar {
  display: flex; align-items: center; gap: 14px;
  padding: 14px 24px;
  background: var(--paper-3);
  border-bottom: 2px solid var(--ink);
  position: sticky; top: 0; z-index: 20;
}
.app-name {
  font-family: var(--f-display);
  font-size: 20px; color: var(--ink); margin-right: auto; letter-spacing: -.01em;
}

/* Status tag */
.status-tag {
  display: inline-flex; align-items: center; gap: 7px;
  padding: 5px 12px; border-radius: var(--r-pill);
  font-family: var(--f-mono); font-size: 11px; font-weight: 700;
  letter-spacing: .12em; text-transform: uppercase;
  border: 2px solid var(--ink); box-shadow: var(--shadow-pop);
  background: var(--m-mint); color: #fff;
}
.status-tag.ok       { background: var(--m-mint); color: #fff; }
.status-tag.warning  { background: var(--m-orange); color: var(--ink); }
.status-tag.alert    { background: var(--m-red); color: #fff; animation: blink 0.5s step-end infinite; }
.status-tag.error    { background: var(--m-red); color: #fff; }
.status-tag.paused   { background: var(--ink); color: var(--paper); }
.status-tag.complete { background: var(--m-mint); color: #fff; }
.dot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; flex-shrink: 0; }
@keyframes blink { 50% { opacity: 0.3; } }

.icon-btn {
  background: var(--paper-3); border: 2px solid var(--ink); border-radius: var(--r-md);
  padding: 8px 12px; font-size: 16px; cursor: pointer;
  box-shadow: var(--shadow-pop); transition: transform 80ms, box-shadow 80ms;
  color: var(--ink); line-height: 1;
}
.icon-btn:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.icon-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }

/* ── Layout ──────────────────────────────────────── */
.content {
  flex: 1; min-height: 0; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  padding: 12px 24px;
  overflow: hidden;
}

/* ── Shared card frame ───────────────────────────── */
.setup-card,
.session-card {
  width: min(640px, 94vw);
  background: var(--paper-card);
  border: 4px solid var(--ink);
  border-radius: var(--r-xl);
  box-shadow: var(--shadow-pop-xl);
  display: flex; flex-direction: column; align-items: center;
  gap: 14px; text-align: center;
}
.setup-card   { padding: 32px 56px 48px; }
.session-card { padding: 20px 32px 24px; flex: 1; min-height: 0; max-height: 100%; }

/* Card eyebrow */
.card-eyebrow { display: flex; align-items: center; gap: 10px; align-self: stretch; }
.eyebrow-dot  { width: 10px; height: 10px; border-radius: 50%; background: var(--ink); flex-shrink: 0; }
.eyebrow-label {
  font-family: var(--f-mono); font-size: 11px; font-weight: 700;
  letter-spacing: .14em; text-transform: uppercase; color: var(--ink-3);
}
.eyebrow-divider { align-self: stretch; border-top: 2px dashed var(--ink-4); margin: 0; }

/* ── Setup screen ────────────────────────────────── */
.setup-screen { display: flex; align-items: center; justify-content: center; width: 100%; }
.setup-monster { width: 90px; height: 90px; object-fit: contain; border-radius: 50%; border: 3px solid var(--ink); }
.setup-title { margin: 0; font-family: var(--f-display); font-size: clamp(32px, 5vw, 48px); color: var(--ink); letter-spacing: -.005em; }
.setup-sub { margin: -8px 0 0; font-size: 15px; color: var(--ink-3); text-wrap: pretty; }

/* Duration stepper */
.duration-picker { display: flex; align-items: center; gap: 20px; }
.dur-btn {
  min-width: 72px; height: 52px; border-radius: var(--r-md);
  border: 3px solid var(--ink); background: var(--paper-3); color: var(--ink);
  font-family: var(--f-display); font-size: 22px; cursor: pointer;
  box-shadow: var(--shadow-pop); transition: transform 80ms, box-shadow 80ms;
}
.dur-btn:hover:not(:disabled)  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.dur-btn:active:not(:disabled) { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }
.dur-btn:disabled { opacity: .35; cursor: not-allowed; box-shadow: none; }
.dur-display { display: flex; flex-direction: column; align-items: center; min-width: 80px; }
.dur-value { font-family: var(--f-display); font-size: clamp(72px, 10vw, 96px); color: var(--ink); line-height: .9; letter-spacing: -.01em; }
.dur-unit  { font-family: var(--f-text); font-size: 16px; color: var(--ink-3); margin-top: 6px; }

.start-btn {
  padding: 14px 48px; border-radius: var(--r-pill); border: 3px solid var(--ink);
  background: var(--ink); color: var(--paper);
  font-family: var(--f-text); font-size: 16px; font-weight: 600;
  cursor: pointer; box-shadow: var(--shadow-pop-lg);
  transition: transform 80ms, box-shadow 80ms; white-space: nowrap;
}
.start-btn:hover  { transform: translate(-1px,-1px); box-shadow: 7px 7px 0 0 var(--ink); }
.start-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }

.setup-enter-active { transition: opacity 0.3s ease, transform 0.3s ease; }
.setup-leave-active { transition: opacity 0.2s ease; }
.setup-enter-from   { opacity: 0; transform: translateY(16px); }
.setup-leave-to     { opacity: 0; }

/* ── Session header (timer at top) ───────────────── */
.session-header {
  align-self: stretch;
  display: flex; flex-direction: column; align-items: flex-start; gap: 6px;
  text-align: left;
}
.timer-big {
  font-family: var(--f-display);
  font-size: clamp(48px, 8vw, 64px);
  color: var(--ink);
  line-height: 1;
  letter-spacing: -.01em;
  align-self: center;
}
/* ── Camera box ──────────────────────────────────── */
.camera-box {
  width: 100%; flex: 1; min-height: 100px;
  border-radius: var(--r-xl); overflow: hidden; position: relative;
  background: var(--ink); border: 4px solid var(--ink);
  box-shadow: var(--shadow-pop-lg);
}
.camera-feed { width: 100%; height: 100%; object-fit: cover; transform: scaleX(-1); display: block; }
.cam-overlay {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 10px; font-size: 14px; font-weight: 600;
  text-align: center; padding: 16px;
}
.cam-overlay.error      { background: rgba(244,238,220,.92); color: var(--m-red); }
.cam-overlay.loading    { background: rgba(244,238,220,.88); color: var(--ink); }
.cam-overlay.no-face    { background: rgba(244,238,220,.55); color: var(--ink-3); }
.cam-overlay.calibrating { background: rgba(244,238,220,.88); color: var(--ink); gap: 8px; }
.cal-label { font-family: var(--f-mono); font-size: 11px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--ink-2); }
.cam-overlay.paused { background: rgba(20,17,10,.78); color: var(--paper); }
.paused-glyph { font-family: var(--f-display); font-size: 48px; line-height: 1; }
.cam-overlay.complete { background: rgba(244,238,220,.80); color: var(--m-mint); }

/* Phone badge */
.phone-badge {
  position: absolute; top: 12px; left: 12px;
  border: 2px solid var(--ink); font-family: var(--f-mono); font-size: 10px; font-weight: 700;
  letter-spacing: .12em; text-transform: uppercase; padding: 4px 10px;
  border-radius: var(--r-pill); box-shadow: var(--shadow-pop);
  background: var(--m-orange); color: var(--ink); pointer-events: none;
}
.phone-badge.confirmed { background: var(--m-red); color: #fff; }
.badge-enter-active, .badge-leave-active { transition: opacity 0.3s ease; }
.badge-enter-from, .badge-leave-to { opacity: 0; }

/* Calibration ring */
.cal-ring-wrap { position: relative; width: 56px; height: 56px; }
.cal-ring { width: 56px; height: 56px; transform: rotate(-90deg); }
.cal-track { fill: none; stroke: rgba(20,17,10,0.15); stroke-width: 5; }
.cal-fill  { fill: none; stroke: var(--m-blue); stroke-width: 5; stroke-linecap: round; transition: stroke-dasharray 0.4s linear; }
.cal-pct { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-family: var(--f-mono); font-size: 10px; font-weight: 700; color: var(--ink); }
.spinner { width: 26px; height: 26px; border: 3px solid var(--paper-2); border-top-color: var(--ink); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* ── Complete message (in session header) ────────── */
.complete-msg {
  margin: 0; align-self: center;
  font-size: 15px; font-weight: 600; color: var(--ink-2);
  text-align: center; text-wrap: pretty;
}

/* ── Restart box (complete state) ────────────────── */
.restart-box { width: 100%; display: flex; align-items: center; justify-content: center; }
.restart-btn {
  padding: 12px 36px; border-radius: var(--r-pill); border: 3px solid var(--ink);
  background: var(--ink); color: var(--paper); font-family: var(--f-text); font-size: 15px; font-weight: 600;
  cursor: pointer; box-shadow: var(--shadow-pop); transition: transform 80ms, box-shadow 80ms;
}
.restart-btn:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.restart-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }

/* ── Calibration bar ─────────────────────────────── */
.cal-bar-row { width: 100%; display: flex; align-items: center; gap: 10px; }
.cal-bar-label { font-family: var(--f-mono); font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: .14em; color: var(--ink-3); white-space: nowrap; }
.cal-bar-track { flex: 1; height: 6px; background: var(--paper-2); border-radius: var(--r-sm); overflow: hidden; border: 1px solid var(--ink-4); }
.cal-bar-fill  { height: 100%; background: var(--m-blue); transition: width 0.4s linear; }
.cal-bar-pct   { font-family: var(--f-mono); font-size: 11px; font-weight: 700; color: var(--m-blue); min-width: 34px; text-align: right; }

/* ── Signal meters ───────────────────────────────── */
.meter-section { width: 100%; display: flex; flex-direction: column; gap: 7px; }
.signal-row    { display: flex; align-items: center; gap: 10px; }
.signal-row.combined { margin-top: 4px; }
.signal-label { font-family: var(--f-mono); font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: .14em; color: var(--ink-3); min-width: 72px; flex-shrink: 0; }
.meter-track { flex: 1; height: 10px; background: var(--paper-2); border-radius: var(--r-sm); border: 2px solid var(--ink); position: relative; overflow: visible; }
.meter-fill { height: 100%; border-radius: var(--r-sm); transition: width 0.1s ease, background 0.2s; }
.meter-center-line { position: absolute; top: 0; bottom: 0; left: 50%; width: 2px; background: var(--ink-4); transform: translateX(-50%); pointer-events: none; }
.meter-threshold-marker { position: absolute; bottom: -14px; transform: translateX(-50%); font-size: 10px; color: var(--ink); pointer-events: none; }
.meter-threshold-marker::after { content: '▲'; }
.signal-value { font-family: var(--f-text); font-size: 14px; font-weight: 600; min-width: 52px; text-align: right; transition: color 0.2s; color: var(--ink); }
.signal-value.green  { color: var(--m-mint); }
.signal-value.yellow { color: var(--m-orange); }
.signal-value.red    { color: var(--m-red); }
.threshold-note { font-family: var(--f-mono); font-size: 10px; color: var(--ink-4); font-weight: 700; margin-top: 4px; letter-spacing: .05em; }

/* ── Countdown ───────────────────────────────────── */
.countdown-row { display: flex; align-items: center; gap: 10px; margin-top: 4px; }
.countdown-bar-track { flex: 1; height: 6px; background: var(--paper-2); border-radius: var(--r-sm); border: 1px solid var(--ink-4); overflow: hidden; }
.countdown-bar-fill  { height: 100%; background: var(--m-orange); transition: width 0.5s linear; }
.countdown-text { font-family: var(--f-mono); font-size: 11px; font-weight: 700; white-space: nowrap; color: var(--m-orange); text-transform: uppercase; letter-spacing: .08em; }
.countdown-text.alert { color: var(--m-red); }

/* ── Bottom action bar ───────────────────────────── */
.session-actions {
  align-self: stretch;
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  border-top: 2px dashed var(--ink-4);
  padding-top: 12px;
}
.action-btn {
  padding: 10px 22px; border-radius: var(--r-pill);
  border: 3px solid var(--ink);
  font-family: var(--f-text); font-size: 14px; font-weight: 600;
  cursor: pointer; white-space: nowrap;
  box-shadow: var(--shadow-pop); transition: transform 80ms, box-shadow 80ms;
}
.action-btn:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.action-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }
.action-pause { background: var(--paper-3); color: var(--ink); }
.action-end   { background: var(--paper-3); color: var(--ink); }

/* ── End-early modal ─────────────────────────────── */
.modal-overlay {
  position: fixed; inset: 0; z-index: 10001;
  background: rgba(20,17,10,.55);
  display: flex; align-items: center; justify-content: center;
  padding: 24px;
}
.modal-card {
  width: min(400px, 94vw);
  background: var(--paper-card);
  border: 4px solid var(--ink);
  border-radius: var(--r-xl);
  box-shadow: var(--shadow-pop-xl);
  padding: 40px 40px 32px;
  display: flex; flex-direction: column; align-items: center;
  gap: 16px; text-align: center;
}
.modal-title {
  margin: 0;
  font-family: var(--f-display);
  font-size: clamp(28px, 5vw, 36px);
  color: var(--ink);
  letter-spacing: -.005em;
}
.modal-body {
  margin: 0; font-size: 15px; color: var(--ink-3); line-height: 1.5;
}
.modal-body strong { color: var(--ink); }
.modal-actions { display: flex; gap: 10px; margin-top: 8px; }
.modal-btn {
  padding: 11px 28px; border-radius: var(--r-pill);
  border: 3px solid var(--ink);
  font-family: var(--f-text); font-size: 15px; font-weight: 600;
  cursor: pointer; white-space: nowrap;
  box-shadow: var(--shadow-pop); transition: transform 80ms, box-shadow 80ms;
}
.modal-btn:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.modal-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }
.modal-cancel { background: var(--paper-3); color: var(--ink); }
.modal-danger { background: var(--m-red);   color: #fff; }

.modal-enter-active { transition: opacity 0.18s ease; }
.modal-leave-active { transition: opacity 0.15s ease; }
.modal-enter-from, .modal-leave-to { opacity: 0; }
.modal-enter-active .modal-card { transition: transform 0.18s cubic-bezier(0.34,1.56,0.64,1); }
.modal-leave-active .modal-card { transition: transform 0.15s ease; }
.modal-enter-from .modal-card   { transform: scale(0.92) translateY(8px); }
.modal-leave-to   .modal-card   { transform: scale(0.96); }

/* ── Mobile ──────────────────────────────────────── */
@media (max-width: 640px) {
  .setup-card   { padding: 24px 20px 32px; }
  .session-card { padding: 16px 14px 20px; }
  .duration-picker { gap: 12px; }
  .start-btn { width: 100%; }
  .content { padding: 8px 12px; }
  .session-actions { flex-wrap: wrap; }
}
</style>
