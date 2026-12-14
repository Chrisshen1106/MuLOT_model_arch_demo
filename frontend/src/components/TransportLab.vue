<script setup>
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { gridCellAtPointer } from '../grid-pointer'
import { Maximize2, Minimize2, Pause, Play } from '@lucide/vue'
import HeatGrid from './HeatGrid.vue'
import TracePair from './TracePair.vue'
import { fmt } from '../lesson'

const LocalMatch = defineAsyncComponent(() => import('./LocalMatch.vue'))

const props = defineProps({
  left: { type: Object, required: true }, right: { type: Object, required: true },
  pair: { type: Object, required: true }, animate: Boolean, capture: String, spatialWeight: Number,
})
const { t } = useI18n()
const mode = ref('image')
const matrixMode = ref('plan')
const zoom = ref(false)
const selectedSource = ref(-1)
const selectedDest = ref(-1)
const frameIndex = ref(-1)
const playing = ref(false)

const hasPlayback = computed(() => props.animate && props.pair.frames.length > 1)
const frame = computed(() => props.pair.frames.at(frameIndex.value))
const matrix = computed(() => matrixMode.value === 'plan' ? frame.value.plan : props.pair.cost)
const sourceCell = computed(() => selectedSource.value < 0
  ? Math.floor(frame.value.plan.indexOf(Math.max(...frame.value.plan)) / 32) : selectedSource.value)
const destCell = computed(() => {
  if (selectedDest.value >= 0) return selectedDest.value
  const row = frame.value.plan.slice(sourceCell.value * 32, (sourceCell.value + 1) * 32)
  return row.indexOf(Math.max(...row))
})
const activeIndex = computed(() => sourceCell.value * 32 + destCell.value)
const modes = ['image', 'ink', 'mass']

function togglePlayback() {
  if (frameIndex.value < 0) frameIndex.value = 0
  playing.value = !playing.value
}

function chooseSource(index) {
  selectedSource.value = index
}

function chooseDestination(index) {
  if (selectedSource.value < 0) {
    const column = Array.from({ length: 32 }, (_, i) => frame.value.plan[i * 32 + index])
    selectedSource.value = column.indexOf(Math.max(...column))
  }
  selectedDest.value = index
}

function chooseMatrix(event) {
  const index = gridCellAtPointer(event, 32, 32)
  if (index < 0) return
  selectedSource.value = Math.floor(index / 32)
  selectedDest.value = index % 32
}

function patchStyle(side, cell) {
  if (!side.src) {
    const value = Math.round(250 - 209 * (side.ink[cell] / Math.max(...side.ink, .0001)) ** .65)
    return { backgroundColor: 'rgb(' + value + ' ' + value + ' ' + value + ')' }
  }
  return { backgroundImage: 'url("' + side.src + '")',
    backgroundPosition: (cell % 8) / 7 * 100 + '% ' + Math.floor(cell / 8) / 3 * 100 + '%' }
}

watch(() => props.pair, () => {
  selectedSource.value = -1
  selectedDest.value = -1
  frameIndex.value = playing.value ? 0 : -1
})

onMounted(() => {
  if (hasPlayback.value && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) togglePlayback()
})
watch([frameIndex, playing, () => props.pair], ([current, running], _, onCleanup) => {
  if (!running || !hasPlayback.value) return
  const count = props.pair.frames.length
  const duration = current === count - 1 ? 2200 : 1700
  const timer = window.setTimeout(() => { frameIndex.value = (current + 1) % count }, duration)
  onCleanup(() => window.clearTimeout(timer))
})
</script>

<template>
  <div class="transport-lab">
    <div class="control-line">
      <div class="segmented" :aria-label="t('image')">
        <button v-for="option in modes" :key="option" type="button" :aria-pressed="mode === option" @click="mode = option">{{ t(option) }}</button>
      </div>
      <div class="transport-controls">
        <button v-if="hasPlayback" type="button" class="button button-small button-outline" @click="togglePlayback">
          <component :is="playing ? Pause : Play" :size="15" aria-hidden="true" />{{ t(playing ? 'pause' : 'play') }}
        </button>
        <button class="button button-small button-outline" type="button" :aria-pressed="zoom" @click="zoom = !zoom">
          <Minimize2 v-if="zoom" :size="15" /><Maximize2 v-else :size="15" />{{ t(zoom ? 'zoomOut' : 'zoom') }}
        </button>
      </div>
    </div>
    <p class="cell-prompt">{{ capture ? t('lab.local.' + mode) : t('lab.pickInk') }}</p>
    <TracePair v-bind="{ left, right, mode, zoom }" :plan="frame.plan" :source="selectedSource"
      :destination="selectedDest" :highlight-source="sourceCell" :highlight-dest="destCell" interactive :inspect="Boolean(capture)"
      :continuous="hasPlayback && playing" :paused="hasPlayback && !playing"
      @select="chooseSource" @select-destination="chooseDestination" />
    <div class="transport-result" :data-step="frame.step">
      <div><strong>{{ t('localDistance') }}</strong><b>{{ fmt(frame.cost) }}</b></div>
      <p>{{ t('detail.transportResult', { step: frame.step }) }}</p>
    </div>
    <div class="ink-inspector" :aria-live="playing ? 'off' : 'polite'">
      <dl v-for="(item, i) in [{ side: left, cell: sourceCell }, { side: right, cell: destCell }]" :key="i" class="ink-readout">
        <div><dt>{{ t(i ? 'destinationCell' : 'sourceCell') }}</dt><dd>{{ t('cell', { n: item.cell + 1 }) }}</dd></div>
        <div><dt>{{ t('ink') }}</dt><dd>{{ fmt(item.side.ink[item.cell], 5) }}</dd></div>
        <div><dt>{{ t('lab.inkWeight') }} <i>{{ i ? 'bⱼ' : 'aᵢ' }}</i></dt>
          <dd><strong>{{ fmt(item.side.mass[item.cell] * 100, item.side.mass[item.cell] < 0.0001 ? 4 : 2) }}%</strong>
            <small>{{ fmt(item.side.mass[item.cell], 6) }}</small></dd></div>
      </dl>
    </div>
    <div class="transport-details">
      <div class="mini-card matrix-card">
        <div class="segmented">
          <button type="button" :aria-pressed="matrixMode === 'plan'" @click="matrixMode = 'plan'">{{ t('planMatrix') }}</button>
          <button type="button" :aria-pressed="matrixMode === 'cost'" @click="matrixMode = 'cost'">{{ t('costMatrix') }}</button>
        </div>
        <div class="matrix-pointer" :class="{ draggable: capture }" @pointerdown="chooseMatrix"
          @pointermove="capture && chooseMatrix($event)">
          <HeatGrid :values="matrix" :columns="32" :rows="32" :label="t(matrixMode === 'plan' ? 'planMatrix' : 'costMatrix')" />
          <i :style="{ top: sourceCell / 32 * 100 + '%', left: destCell / 32 * 100 + '%' }" />
        </div>
        <template v-if="capture">
          <small>{{ t('lab.local.matrix') }}</small>
          <small>{{ t('lab.local.' + matrixMode) }}</small>
        </template>
      </div>
      <div class="mini-card selected-pair">
        <div class="control-line">
          <strong>{{ t('cell', { n: sourceCell + 1 }) }} <span class="quiet">→</span> {{ t('cell', { n: destCell + 1 }) }}</strong>
          <button v-if="selectedSource >= 0" type="button" class="text-button" @click="selectedSource = selectedDest = -1">{{ t('showAll') }}</button>
        </div>
        <div v-if="zoom" class="patch-pair">
          <span :style="patchStyle(left, sourceCell)" />
          <span :style="patchStyle(right, destCell)" />
          <HeatGrid v-if="!capture && left.descriptors" :values="left.descriptors.slice(sourceCell * 8, sourceCell * 8 + 8)"
            :rows="1" signed :label="t('descriptorView')" />
          <HeatGrid v-if="!capture && right.descriptors" :values="right.descriptors.slice(destCell * 8, destCell * 8 + 8)"
            :rows="1" signed :label="t('descriptorView')" />
        </div>
        <div class="cell-inputs">
          <label>{{ t('sourceCell') }} <input type="number" min="1" max="32" :value="sourceCell + 1"
            @change="chooseSource(Math.max(0, Math.min(31, Math.round(Number($event.target.value)) - 1)))" /></label>
          <label>{{ t('destinationCell') }} <input type="number" min="1" max="32" :value="destCell + 1"
            @change="chooseDestination(Math.max(0, Math.min(31, Math.round(Number($event.target.value)) - 1)))" /></label>
        </div>
        <LocalMatch v-if="capture" v-bind="{ capture, left, right, spatialWeight }"
          :source="sourceCell" :destination="destCell" :cost="pair.cost[activeIndex]"
          @select="chooseSource" @select-destination="chooseDestination" />
        <dl class="stat-list">
          <div><dt>{{ t('planMass') }}</dt><dd>{{ fmt(frame.plan[activeIndex], 6) }}</dd></div>
          <div><dt>{{ t('matchCost') }}</dt><dd>{{ fmt(pair.cost[activeIndex], 5) }}</dd></div>
          <div><dt>{{ t('lab.cellContribution') }}</dt><dd>{{ fmt(frame.plan[activeIndex] * pair.cost[activeIndex], 7) }}</dd></div>
        </dl>
      </div>
    </div>
  </div>
</template>

<style scoped>
.transport-controls { display: flex; flex-wrap: wrap; gap: 6px; }
.matrix-pointer.draggable { touch-action: none; user-select: none; }
.matrix-card small { line-height: 1.45; }
</style>
