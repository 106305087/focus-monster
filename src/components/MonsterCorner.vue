<template>
  <div
    class="monster-corner"
    :class="state"
    @mouseenter="hovered = true"
    @mouseleave="hovered = false"
  >
    <!-- Speech bubble -->
    <Transition name="bubble">
      <div v-show="state !== 'idle'" class="bubble">
        <span>{{ message }}</span>
        <div class="bubble-tail" />
      </div>
    </Transition>

    <!-- Early-stop confirmation card -->
    <Transition name="card">
      <div v-if="showConfirm" class="confirm-card">
        <p>End session early?</p>
        <div class="confirm-actions">
          <button class="confirm-btn cancel" @click="showConfirm = false">Cancel</button>
          <button class="confirm-btn end" @click="confirmStop">End now</button>
        </div>
      </div>
    </Transition>

    <!-- Monster row: hover controls + monster avatar -->
    <div class="monster-row">

      <!-- Hover controls (only during an active session) -->
      <Transition name="ctrl">
        <div v-if="inSession && (hovered || showConfirm)" class="hover-controls">
          <button
            class="ctrl-btn"
            :title="sessionState === 'paused' ? 'Resume' : 'Pause'"
            @click="sessionState === 'paused' ? $emit('resume') : $emit('pause')"
          >
            {{ sessionState === 'paused' ? '▶' : '⏸' }}
          </button>
          <button class="ctrl-btn stop-btn" title="Stop session" @click="showConfirm = true">
            ⏹
          </button>
        </div>
      </Transition>

      <!-- Monster avatar -->
      <div
        class="monster-wrap"
        :class="{ clickable: state !== 'idle' && state !== 'complete' }"
        @click="handleClick"
      >
        <div class="progress-ring" v-if="state !== 'idle' && state !== 'complete'">
          <svg viewBox="0 0 80 80">
            <circle class="track" cx="40" cy="40" r="36" />
            <circle
              class="fill"
              cx="40" cy="40" r="36"
              :stroke-dasharray="`${226 * progress} 226`"
            />
          </svg>
        </div>
        <img :src="monsterSrc" class="monster-img" alt="monster" />
        <div v-if="state !== 'idle' && state !== 'complete'" class="dismiss-hint">
          {{ state === 'alert' ? 'CLICK TO DISMISS' : 'LOOKING DOWN…' }}
        </div>
      </div>
    </div>

    <!-- Alert pulse ring -->
    <div v-if="state === 'alert'" class="pulse-ring" />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  state:        { type: String, default: 'idle' },
  message:      { type: String, default: '' },
  progress:     { type: Number, default: 0 },
  sessionState: { type: String, default: 'setup' },
})
const emit = defineEmits(['dismiss', 'pause', 'resume', 'stop'])

const hovered     = ref(false)
const showConfirm = ref(false)

const inSession = computed(() =>
  ['running', 'paused'].includes(props.sessionState)
)

const monsterSrc = computed(() => '/monster.gif')

function handleClick() {
  if (props.state !== 'idle' && props.state !== 'complete') emit('dismiss')
}

function confirmStop() {
  showConfirm.value = false
  emit('stop')
}
</script>

<style scoped>
.monster-corner {
  position: fixed;
  bottom: 24px;
  right: 24px;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
  z-index: 9999;
  user-select: none;
}

/* ── Bubble ────────────────────────────────────────── */
.bubble {
  position: relative;
  background: var(--paper-3);
  color: var(--ink);
  border: 3px solid var(--ink);
  border-radius: var(--r-lg);
  padding: 10px 16px;
  font-family: var(--f-text);
  font-size: 13px;
  font-weight: 600;
  max-width: 220px;
  text-align: center;
  box-shadow: var(--shadow-pop);
  line-height: 1.4;
}
.warning .bubble { background: var(--m-orange); color: var(--ink); }
.alert   .bubble { background: var(--m-red);    color: #fff; }

.bubble-tail {
  position: absolute;
  bottom: -10px;
  left: 50%;
  transform: translateX(-50%);
  width: 0; height: 0;
  border-left: 10px solid transparent;
  border-right: 10px solid transparent;
  border-top: 10px solid var(--ink);
}

.bubble-enter-active, .bubble-leave-active {
  transition: opacity 0.35s ease, transform 0.35s cubic-bezier(0.34,1.56,0.64,1);
}
.bubble-enter-from, .bubble-leave-to { opacity: 0; transform: translateY(10px) scale(0.9); }

/* ── Confirm card ──────────────────────────────────── */
.confirm-card {
  background: var(--paper-card);
  border: 3px solid var(--ink);
  border-radius: var(--r-lg);
  padding: 16px 18px;
  min-width: 200px;
  text-align: center;
  box-shadow: var(--shadow-pop-lg);
}
.confirm-card p {
  margin: 0 0 14px;
  font-family: var(--f-text);
  font-size: 14px; font-weight: 600;
  color: var(--ink);
}
.confirm-actions { display: flex; gap: 8px; justify-content: center; }
.confirm-btn {
  padding: 7px 16px;
  border-radius: var(--r-pill);
  border: 2px solid var(--ink);
  font-family: var(--f-text);
  font-size: 13px; font-weight: 600;
  cursor: pointer;
  box-shadow: var(--shadow-pop);
  transition: transform 80ms, box-shadow 80ms;
  white-space: nowrap;
}
.confirm-btn.cancel { background: var(--paper-3); color: var(--ink); }
.confirm-btn.cancel:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.confirm-btn.cancel:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }
.confirm-btn.end { background: var(--m-red); color: #fff; }
.confirm-btn.end:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.confirm-btn.end:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }

.card-enter-active, .card-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.card-enter-from, .card-leave-to { opacity: 0; transform: translateY(6px) scale(0.96); }

/* ── Monster row ───────────────────────────────────── */
.monster-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* ── Hover controls ────────────────────────────────── */
.hover-controls {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ctrl-btn {
  width: 40px; height: 40px;
  border-radius: var(--r-pill);
  border: 2px solid var(--ink);
  background: var(--paper-3);
  color: var(--ink);
  font-size: 14px;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  box-shadow: var(--shadow-pop);
  transition: transform 80ms, box-shadow 80ms;
}
.ctrl-btn:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.ctrl-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }
.ctrl-btn.stop-btn:hover { color: var(--m-red); }

.ctrl-enter-active, .ctrl-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.ctrl-enter-from, .ctrl-leave-to { opacity: 0; transform: translateX(8px); }

/* ── Monster wrap ──────────────────────────────────── */
.monster-wrap {
  position: relative;
  width: 120px; height: 120px;
  display: flex; align-items: center; justify-content: center;
}
.monster-wrap.clickable { cursor: pointer; }
.monster-wrap.clickable:hover  .monster-img { transform: scale(1.08); }
.monster-wrap.clickable:active .monster-img { transform: scale(0.94); }

.monster-img {
  width: 100px; height: 100px;
  object-fit: contain; border-radius: 50%;
  border: 3px solid var(--ink);
  position: relative; z-index: 1;
  transition: transform 0.15s ease;
}

/* State animations — no glows */
.idle     .monster-img { animation: float  3s    ease-in-out infinite; }
.warning  .monster-img { animation: wobble 0.55s ease-in-out infinite; }
.alert    .monster-img { animation: shake  0.14s ease-in-out infinite; }
.complete .monster-img { animation: float  2.5s  ease-in-out infinite; }

@media (prefers-reduced-motion: reduce) {
  .idle .monster-img, .warning .monster-img,
  .alert .monster-img, .complete .monster-img { animation: none; }
}

/* ── Dismiss hint ──────────────────────────────────── */
.dismiss-hint {
  position: absolute;
  bottom: -22px; left: 50%;
  transform: translateX(-50%);
  font-family: var(--f-mono);
  font-size: 9px; font-weight: 700;
  letter-spacing: .1em; text-transform: uppercase;
  white-space: nowrap;
  color: var(--ink-4);
  pointer-events: none;
}
.alert .dismiss-hint { color: var(--m-red); }

/* ── Progress ring ─────────────────────────────────── */
.progress-ring { position: absolute; inset: 0; z-index: 0; }
.progress-ring svg { width: 100%; height: 100%; transform: rotate(-90deg); }
.progress-ring .track { fill: none; stroke: rgba(20,17,10,0.12); stroke-width: 5; }
.progress-ring .fill  {
  fill: none; stroke: var(--m-orange); stroke-width: 5; stroke-linecap: round;
  transition: stroke-dasharray 0.5s linear;
}
.alert .progress-ring .fill { stroke: var(--m-red); }

/* ── Pulse ring ────────────────────────────────────── */
.pulse-ring {
  position: absolute; bottom: 0; right: 0;
  width: 120px; height: 120px;
  border-radius: 50%;
  border: 3px solid var(--m-red);
  animation: pulse 1s ease-out infinite;
  pointer-events: none;
}

/* ── Keyframes ─────────────────────────────────────── */
@keyframes float  { 0%,100% { transform: translateY(0);    } 50% { transform: translateY(-8px); } }
@keyframes wobble { 0%,100% { transform: rotate(-4deg);    } 50% { transform: rotate(4deg);     } }
@keyframes shake  { 0%,100% { transform: translateX(-3px); } 50% { transform: translateX(3px);  } }
@keyframes pulse  { 0% { transform: scale(1); opacity: 0.8; } 100% { transform: scale(1.6); opacity: 0; } }
</style>
