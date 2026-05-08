<template>
  <Transition name="panel">
    <div v-if="open" class="overlay" @click.self="$emit('close')">
      <div class="panel">
        <div class="panel-header">
          <h2>Settings</h2>
          <button class="close-btn" @click="$emit('close')">✕</button>
        </div>

        <div class="section">
          <label>Sensitivity (pitch threshold)</label>
          <div class="radio-group">
            <button
              v-for="opt in sensitivityOptions"
              :key="opt.label"
              :class="['chip', local.threshold === opt.value && 'active']"
              @click="local.threshold = opt.value"
            >{{ opt.label }}</button>
          </div>
        </div>

        <div class="section">
          <label>Show message after</label>
          <div class="row">
            <input type="range" min="2" max="30" v-model.number="local.warningDuration" />
            <span class="val">{{ local.warningDuration }}s</span>
          </div>
        </div>

        <div class="section">
          <label>Play sound after</label>
          <div class="row">
            <input type="range" min="10" max="120" v-model.number="local.alertDuration" />
            <span class="val">{{ local.alertDuration }}s</span>
          </div>
        </div>

        <div class="section">
          <label>
            <input type="checkbox" v-model="local.soundEnabled" />
            Enable sound
          </label>
          <div class="row" v-if="local.soundEnabled">
            <input type="range" min="0" max="100" v-model.number="soundVolumePct" />
            <span class="val">{{ soundVolumePct }}%</span>
          </div>
        </div>

        <div class="section">
          <label>Custom messages (one per line)</label>
          <textarea
            v-model="messagesText"
            rows="6"
            placeholder="One message per line"
          />
        </div>

        <button class="save-btn" @click="save">Save</button>
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { ref, watch, computed } from 'vue'

const props = defineProps({ open: Boolean, config: Object })
const emit = defineEmits(['close', 'save'])

const sensitivityOptions = [
  { label: 'Low', value: 25 },
  { label: 'Medium', value: 20 },
  { label: 'High', value: 15 },
]

const local = ref({ ...props.config })
watch(() => props.config, (c) => { local.value = { ...c } }, { deep: true })

const soundVolumePct = computed({
  get: () => Math.round(local.value.soundVolume * 100),
  set: (v) => { local.value.soundVolume = v / 100 },
})

const messagesText = computed({
  get: () => local.value.messages.join('\n'),
  set: (v) => {
    const lines = v.split('\n').map(l => l.trim()).filter(Boolean)
    if (lines.length) local.value.messages = lines
  },
})

function save() {
  emit('save', { ...local.value })
  emit('close')
}
</script>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(20,17,10,.55);
  z-index: 10000;
  display: flex;
  justify-content: flex-end;
}

.panel {
  background: var(--paper-card);
  color: var(--ink);
  width: 340px;
  height: 100%;
  overflow-y: auto;
  padding: 28px 24px;
  display: flex;
  flex-direction: column;
  gap: 24px;
  font-family: var(--f-text);
  border-left: 4px solid var(--ink);
  box-shadow: -10px 0 0 0 var(--ink);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.panel-header h2 {
  margin: 0;
  font-family: var(--f-display);
  font-size: 24px;
  color: var(--ink);
}
.close-btn {
  background: var(--paper-2);
  border: 2px solid var(--ink);
  color: var(--ink);
  font-size: 15px;
  cursor: pointer;
  padding: 6px 10px;
  border-radius: var(--r-md);
  box-shadow: var(--shadow-pop);
  transition: transform 80ms, box-shadow 80ms;
  line-height: 1;
}
.close-btn:hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.close-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }

.section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.section label {
  font-family: var(--f-mono);
  font-size: 11px; font-weight: 700;
  letter-spacing: .14em; text-transform: uppercase;
  color: var(--ink-3);
  display: flex; align-items: center; gap: 8px;
}
.section input[type="checkbox"] { accent-color: var(--m-mint); }

.radio-group { display: flex; gap: 8px; flex-wrap: wrap; }
.chip {
  padding: 6px 16px;
  border-radius: var(--r-pill);
  border: 2px solid var(--ink);
  background: var(--paper-3);
  color: var(--ink);
  font-family: var(--f-text);
  font-size: 14px; font-weight: 600;
  cursor: pointer;
  box-shadow: var(--shadow-pop);
  transition: transform 80ms, box-shadow 80ms;
}
.chip.active { background: var(--ink); color: var(--paper); }
.chip:not(.active):hover  { transform: translate(-1px,-1px); box-shadow: 5px 5px 0 0 var(--ink); }
.chip:active { transform: translate(2px,2px); box-shadow: 1px 1px 0 0 var(--ink); }

.row { display: flex; align-items: center; gap: 12px; }
.row input[type="range"] { flex: 1; accent-color: var(--m-blue); }
.val {
  font-family: var(--f-mono);
  font-size: 13px; font-weight: 700;
  color: var(--ink); min-width: 36px; text-align: right;
}

textarea {
  background: var(--paper-2);
  border: 2px solid var(--ink);
  border-radius: var(--r-lg);
  color: var(--ink);
  padding: 10px 12px;
  font-family: var(--f-text);
  font-size: 13px;
  resize: vertical;
  outline: none;
  transition: box-shadow 80ms;
}
textarea:focus { box-shadow: var(--shadow-pop); }

.save-btn {
  padding: 13px;
  background: var(--ink);
  color: var(--paper);
  border: 3px solid var(--ink);
  border-radius: var(--r-pill);
  font-family: var(--f-text);
  font-size: 15px; font-weight: 600;
  cursor: pointer;
  box-shadow: var(--shadow-pop-lg);
  transition: transform 80ms, box-shadow 80ms;
}
.save-btn:hover  { transform: translate(-1px,-1px); box-shadow: 7px 7px 0 0 var(--ink); }
.save-btn:active { transform: translate(2px,2px);  box-shadow: 1px 1px 0 0 var(--ink); }

.panel-enter-active, .panel-leave-active { transition: opacity 0.25s ease; }
.panel-enter-active .panel, .panel-leave-active .panel {
  transition: transform 0.3s cubic-bezier(0.4,0,0.2,1);
}
.panel-enter-from, .panel-leave-to { opacity: 0; }
.panel-enter-from .panel, .panel-leave-to .panel { transform: translateX(100%); }
</style>
