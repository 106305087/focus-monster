import { reactive, watch } from 'vue'

const STORAGE_KEY = 'focus-monster-config'

const defaults = {
  warningDuration: 5,
  alertDuration: 30,
  threshold: 20,           // head-pitch degrees (still used for pitch bar colouring)
  attentionThreshold: 0.35, // combined phoneScore 0–1 that triggers the monster
  soundEnabled: true,
  soundVolume: 0.8,
  messages: [
    "Hey!! Eyes on the screen! 👀",
    "I see you sneaking a peek at your phone...",
    "Your phone will still be there later. FOCUS!",
    "Put. The. Phone. DOWN. 👾",
    "I WILL haunt you until you focus, human!",
    "Back to work! The internet isn't going anywhere!",
  ],
}

function load() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved) return { ...defaults, ...JSON.parse(saved) }
  } catch {}
  return { ...defaults }
}

export function useConfig() {
  const config = reactive(load())

  watch(config, (val) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(val))
  }, { deep: true })

  return { config }
}
