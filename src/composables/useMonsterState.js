import { ref, watch, computed } from 'vue'

// Timing-based hysteresis thresholds
const ENTER_THRESHOLD = 0.55   // score must exceed this…
const ENTER_DELAY_MS  = 2000   // …for this long before starting timer
const EXIT_THRESHOLD  = 0.35   // score must drop below this…
const EXIT_DELAY_MS   = 1500   // …for this long before stopping timer

export function useMonsterState(phoneScore, config, phoneConfirmed, sessionState) {
  const state          = ref('idle')
  const secondsDown    = ref(0)
  const currentMessage = ref('')
  const inCooldown     = ref(false)

  let timer = null
  let isDown = false
  let enteredAboveAt = null   // timestamp when score first crossed ENTER_THRESHOLD
  let enteredBelowAt = null   // timestamp when score first dropped below EXIT_THRESHOLD

  function randomMessage() {
    const msgs = config.messages
    return msgs[Math.floor(Math.random() * msgs.length)]
  }

  function startTimer() {
    if (timer) return
    timer = setInterval(() => {
      if (inCooldown.value) return
      secondsDown.value++
      if (secondsDown.value === config.warningDuration && state.value === 'idle') {
        state.value = 'warning'
        currentMessage.value = randomMessage()
      }
      if (secondsDown.value >= config.alertDuration && state.value !== 'alert') {
        state.value = 'alert'
        inCooldown.value = true
        setTimeout(() => { inCooldown.value = false }, config.alertDuration * 1000 * 2)
      }
    }, 1000)
  }

  function stopTimer() {
    clearInterval(timer)
    timer = null
    secondsDown.value = 0
    if (!inCooldown.value) state.value = 'idle'
  }

  function dismiss() {
    clearInterval(timer)
    timer = null
    secondsDown.value = 0
    state.value = 'idle'
    inCooldown.value = false
    isDown = false
    enteredAboveAt = null
    enteredBelowAt = null
  }

  watch(phoneScore, (score) => {
    if (score === null) return
    if (sessionState?.value !== 'running') return
    const now = performance.now()

    if (score > ENTER_THRESHOLD) {
      // Reset exit timer — score is high again
      enteredBelowAt = null
      if (!isDown) {
        if (enteredAboveAt === null) enteredAboveAt = now
        if (now - enteredAboveAt >= ENTER_DELAY_MS) {
          isDown = true
          enteredAboveAt = null
          startTimer()
        }
      }
    } else if (score < EXIT_THRESHOLD) {
      // Reset enter timer — score dropped
      enteredAboveAt = null
      if (isDown) {
        if (enteredBelowAt === null) enteredBelowAt = now
        if (now - enteredBelowAt >= EXIT_DELAY_MS) {
          isDown = false
          enteredBelowAt = null
          stopTimer()
        }
      }
    } else {
      // In the dead-band (0.35–0.55): freeze both timers, don't flip state
      enteredAboveAt = null
      enteredBelowAt = null
    }
  })

  // Camera-confirmed phone detection: bypass score hysteresis for entry;
  // dismiss immediately when phone leaves frame.
  if (phoneConfirmed) {
    watch(phoneConfirmed, (confirmed) => {
      if (sessionState?.value !== 'running') return
      if (confirmed && !inCooldown.value) startTimer()
      else if (!confirmed) dismiss()
    })
  }

  const warningProgress = computed(() =>
    state.value === 'idle' ? 0
      : Math.min(secondsDown.value / config.alertDuration, 1)
  )

  return { state, secondsDown, currentMessage, warningProgress, dismiss }
}
