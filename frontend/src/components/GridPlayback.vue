<script setup>
import { computed, onMounted, onUnmounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Pause, Play, RotateCcw, StepBack, StepForward } from '@lucide/vue'

const props = defineProps({ columns: Number, last: Number, cellDuration: Number })
const { columns, last } = props
const { t } = useI18n()
const index = defineModel('index', { type: Number, required: true })
const cell = computed(() => ({ x: index.value % columns, y: Math.floor(index.value / columns) }))
const position = computed(() => t('arch.mff.location', { row: cell.value.y + 1, column: cell.value.x + 1 }))
const speed = defineModel('speed', { type: Number, required: true })
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
const playing = defineModel('playing', { type: Boolean, required: true })
const msPerCell = props.cellDuration ?? 6600 / columns
let frame, previous, elapsedMs = 0

function tick(now) {
  if (previous != null) elapsedMs += Math.min(80, now - previous) * speed.value
  previous = now
  const toRowEnd = columns - 1 - index.value % columns
  if (props.cellDuration) {
    // Allow a full multiplication cycle for each cell, including the last one.
    if (elapsedMs >= msPerCell) {
      elapsedMs -= msPerCell
      if (index.value === last) playing.value = false
      else index.value++
    }
  } else if (index.value === 0 || toRowEnd === 0) {
    // Hold the starting corner and both sides of a row break in the convolution scan.
    const holdMs = index.value === 0 ? 600 : Math.max(180, msPerCell)
    if (elapsedMs >= holdMs) {
      elapsedMs = 0
      index.value++
    }
  } else {
    const steps = Math.floor(elapsedMs / msPerCell)
    elapsedMs -= steps * msPerCell
    index.value += Math.min(steps, toRowEnd)
  }
  if (playing.value) frame = requestAnimationFrame(tick)
}

function run() {
  cancelAnimationFrame(frame)
  previous = undefined
  elapsedMs = 0
  if (playing.value) frame = requestAnimationFrame(tick)
}
function seek(value) {
  playing.value = false
  index.value = Math.max(0, Math.min(last, value))
}
function restart() {
  index.value = 0
  if (playing.value) run()
  else playing.value = true
}
function togglePlayback() {
  if (!playing.value && index.value === last) restart()
  else playing.value = !playing.value
}
function motionChanged() {
  if (reducedMotion.matches) playing.value = false
}

watch(index, value => {
  if (value === last && !props.cellDuration) playing.value = false
})
watch(playing, run)
onMounted(() => {
  reducedMotion.addEventListener('change', motionChanged)
  motionChanged()
  run()
})
onUnmounted(() => {
  cancelAnimationFrame(frame)
  reducedMotion.removeEventListener('change', motionChanged)
})
</script>

<template>
  <div class="scan-controls">
    <button type="button" class="scan-play" :aria-label="t(playing ? 'arch.mff.pause' : 'arch.mff.play')"
      :title="t(playing ? 'arch.mff.pause' : 'arch.mff.play')" @click="togglePlayback">
      <component :is="playing ? Pause : Play" :size="16" fill="currentColor" />
    </button>
    <button type="button" :aria-label="t('arch.mff.restart')" :title="t('arch.mff.restart')" @click="restart">
      <RotateCcw :size="16" />
    </button>
    <button type="button" :aria-label="t('arch.mff.prev')" :title="t('arch.mff.prev')" :disabled="index === 0"
      @click="seek(index - 1)"><StepBack :size="16" /></button>
    <button type="button" :aria-label="t('arch.mff.next')" :title="t('arch.mff.next')" :disabled="index === last"
      @click="seek(index + 1)"><StepForward :size="16" /></button>
    <input type="range" min="0" :max="last" :value="index" :aria-label="t('arch.mff.seek')" :aria-valuetext="position"
      :style="{ '--progress': index / last * 100 + '%' }" @input="seek($event.target.valueAsNumber)"
      @keydown.up.prevent="seek(index - columns)" @keydown.down.prevent="seek(index + columns)" />
    <code>{{ position }}</code>
    <select v-model="speed" :aria-label="t('arch.mff.speed')">
      <option v-for="rate in [.25, .5, 1, 2, 4]" :key="rate" :value="rate">{{ rate }}×</option>
    </select>
  </div>
</template>

<style scoped>
.scan-controls {
  display: flex; align-items: center; gap: 5px; flex-wrap: wrap; padding: 7px 9px;
  background: #fffefa; border: 1px solid #d9e3db; border-radius: 9px;
}
.scan-controls button {
  display: inline-grid; place-items: center; width: 32px; height: 32px; border-radius: 50%;
  border: 0; color: var(--scan-ink); background: transparent; padding: 0;
}
.scan-controls button:hover:not(:disabled) { background: #e0ebe4; }
.scan-controls .scan-play { background: var(--scan-ink); color: #fff; }
.scan-controls .scan-play:hover { color: var(--scan-ink); }
.scan-controls input {
  appearance: none; min-width: 0; flex: 1; margin-inline: 6px; height: 24px; cursor: pointer; accent-color: var(--scan-ink);
  background: linear-gradient(to right, #2b796b var(--progress), #dce6df var(--progress)) center / 100% 5px no-repeat;
}
.scan-controls input::-webkit-slider-thumb {
  appearance: none; width: 14px; height: 14px; background: #226957; border: 2px solid white;
  border-radius: 50%; box-shadow: 0 0 0 1px #226957;
}
.scan-controls code { font-size: .77rem; text-align: center; min-width: 21ch; }
.scan-controls select { font: .79rem var(--mono); color: var(--scan-ink); min-height: 30px; padding-inline: 7px 22px; }
@container (max-width: 690px) {
  .scan-controls { justify-content: space-between; }
  .scan-controls input { flex: 1 0 95%; order: 1; }
  .scan-controls code { min-width: 0; }
}
@container (max-width: 560px) {
  .scan-controls { gap: 2px; padding: 5px; }
  .scan-controls button { width: 29px; height: 29px; }
  .scan-controls code { font-size: .71rem; }
  .scan-controls select { padding-inline: 4px 16px; font-size: .72rem; background-position: right 1px center; }
}
@container (max-width: 350px) {
  .scan-controls code { order: 2; width: 100%; }
}
</style>
