import { ref, computed } from 'vue'

const MIN_DURATION = 5
const MAX_DURATION = 60
const STEP         = 5

export function usePomodoro() {
  const focusDuration = ref(25)   // minutes
  const sessionState  = ref('setup') // 'setup'|'calibrating'|'running'|'paused'|'complete'
  const timeRemaining = ref(0)    // seconds (counts down during session)
  const breakSeconds  = ref(0)    // seconds (counts up after session completes)

  let countdownTimer = null

  const elapsedPct = computed(() => {
    const total = focusDuration.value * 60
    return total > 0 ? 1 - timeRemaining.value / total : 0
  })

  const timeLabel = computed(() => {
    if (sessionState.value === 'complete') {
      const m = Math.floor(breakSeconds.value / 60)
      const s = breakSeconds.value % 60
      return `+${m}:${String(s).padStart(2, '0')}`
    }
    const m = Math.floor(timeRemaining.value / 60)
    const s = timeRemaining.value % 60
    return `${m}:${String(s).padStart(2, '0')}`
  })

  function adjustDuration(delta) {
    focusDuration.value = Math.min(MAX_DURATION, Math.max(MIN_DURATION, focusDuration.value + delta))
  }

  // Called when user clicks Start — transitions to calibrating
  function begin() {
    timeRemaining.value = focusDuration.value * 60
    sessionState.value  = 'calibrating'
  }

  // Called by App.vue when isCalibrating goes false
  function onCalibrationDone() {
    if (sessionState.value !== 'calibrating') return
    sessionState.value = 'running'
    _startCountdown()
  }

  function _startCountdown() {
    clearInterval(countdownTimer)
    countdownTimer = setInterval(() => {
      if (sessionState.value === 'complete') {
        breakSeconds.value++
      } else if (timeRemaining.value <= 0) {
        sessionState.value = 'complete'
        breakSeconds.value = 0
      } else {
        timeRemaining.value--
      }
    }, 1000)
  }

  function pause() {
    if (sessionState.value !== 'running') return
    clearInterval(countdownTimer)
    countdownTimer = null
    sessionState.value = 'paused'
  }

  function resume() {
    if (sessionState.value !== 'paused') return
    sessionState.value = 'running'
    _startCountdown()
  }

  function stop() {
    clearInterval(countdownTimer)
    countdownTimer = null
    sessionState.value  = 'setup'
    timeRemaining.value = 0
    breakSeconds.value  = 0
  }

  return {
    focusDuration, sessionState, timeRemaining, breakSeconds, elapsedPct, timeLabel,
    adjustDuration, begin, onCalibrationDone, pause, resume, stop,
  }
}
