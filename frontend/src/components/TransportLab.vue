<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Maximize2, Minimize2, Pause, Play, RotateCcw } from '@lucide/vue'
import HeatGrid from './HeatGrid.vue'
import LocalMatch from './LocalMatch.vue'
import TracePair from './TracePair.vue'
import { fmt } from '../lesson'

const props = defineProps({
  left: { type: Object, required: true }, right: { type: Object, required: true },
  pair: { type: Object, required: true }, animate: Boolean, spatialWeight: Number,
})
const { t } = useI18n()
const hasFeatures = computed(() => Boolean(props.left.features && props.right.features))
const ranges = computed(() => {
  if (!hasFeatures.value) return undefined
  const { left, right } = props
  const peak = key => Math.max(...left.features[key], ...right.features[key])
  return { conv3: peak('conv3'), head: peak('head'),
    tokens: Math.max(...left.features.tokens.flat().map(Math.abs), ...right.features.tokens.flat().map(Math.abs)) }
})
const mode = ref(hasFeatures.value ? 'conv3' : 'image')
const matrixMode = ref('plan')
const zoom = ref(false)
const selectedSource = ref(-1)
const selectedDest = ref(-1)
const preparation = [
  { id: 'conv3', shape: '384 × 34 × 51', ms: 3400 },
  { id: 'head', shape: '64 × 34 × 51', ms: 3200 },
  { id: 'tokens', shape: '32 × 64', ms: 3600 },
  { id: 'cost', shape: '32 × 32', ms: 3400 },
]
const stages = [...preparation, { id: 'plan' }]
const candidate = ref(-1)
const scanning = computed(() => candidate.value >= 0 && candidate.value < 32)
const replay = ref(0)
const phase = ref(hasFeatures.value ? 'conv3' : 'plan')
const transporting = computed(() => phase.value === 'plan')
const frameIndex = ref(-1)
const playing = ref(false)
const holding = ref(false)
let remainingMs

const hasPlayback = computed(() => props.animate && props.pair.frames.length > 1)
const tileMode = computed(() => transporting.value ? mode.value : phase.value === 'cost' ? 'tokens' : phase.value)
const linkMode = computed(() => transporting.value ? 'plan' : phase.value === 'cost' ? 'cost' : 'none')
const frame = computed(() => props.pair.frames.at(frameIndex.value))
const matrix = computed(() => matrixMode.value === 'plan' ? frame.value.plan : props.pair.cost)
// Keep the same example throughout extraction, comparison and all Sinkhorn frames.
const sourceCell = computed(() => {
  if (selectedSource.value >= 0) return selectedSource.value
  if (hasFeatures.value) return props.pair.cell.i
  return Math.floor(frame.value.plan.indexOf(Math.max(...frame.value.plan)) / 32)
})
const destCell = computed(() => {
  if (scanning.value) return candidate.value
  if (selectedDest.value >= 0) return selectedDest.value
  if (hasFeatures.value && selectedSource.value < 0) return props.pair.cell.j
  const row = frame.value.plan.slice(sourceCell.value * 32, (sourceCell.value + 1) * 32)
  return row.indexOf(Math.max(...row))
})
const costRow = computed(() => props.pair.cost.slice(sourceCell.value * 32, (sourceCell.value + 1) * 32))
const activeIndex = computed(() => sourceCell.value * 32 + destCell.value)
const modes = computed(() => hasFeatures.value ? ['conv3', 'tokens', 'image', 'ink', 'mass'] : ['image', 'ink', 'mass'])
const modeLabels = { conv3: 'lab.flow.conv3', tokens: 'descriptors' }
const finished = computed(() => transporting.value && frameIndex.value === props.pair.frames.length - 1)

function resetMotion() {
  holding.value = false
  remainingMs = undefined
  candidate.value = -1
}

function goTo(id, run = false) {
  resetMotion()
  playing.value = run
  phase.value = id
  matrixMode.value = id === 'plan' ? 'plan' : 'cost'
  frameIndex.value = id === 'plan' && run ? 0 : -1
  if (hasFeatures.value) mode.value = 'conv3'
}

function restart() {
  replay.value++
  goTo('conv3', true)
}

function viewMode(option) {
  if (!transporting.value) goTo('plan')
  mode.value = option
}

function togglePlayback() {
  holding.value = playing.value
  if (!playing.value && hasFeatures.value && finished.value && remainingMs == null) frameIndex.value = 0
  if (transporting.value && frameIndex.value < 0) frameIndex.value = 0
  playing.value = !playing.value
}

function pauseSelection() {
  if (!hasFeatures.value) return
  playing.value = false
  resetMotion()
}

function chooseSource(index) {
  pauseSelection()
  selectedSource.value = index
}

function chooseDestination(index) {
  pauseSelection()
  if (hasFeatures.value) selectedSource.value = sourceCell.value
  else if (selectedSource.value < 0) {
    const column = Array.from({ length: 32 }, (_, i) => frame.value.plan[i * 32 + index])
    selectedSource.value = column.indexOf(Math.max(...column))
  }
  selectedDest.value = index
}

function chooseMatrix(event) {
  pauseSelection()
  const box = event.currentTarget.getBoundingClientRect()
  selectedDest.value = Math.min(31, Math.max(0, Math.floor((event.clientX - box.left) * 32 / box.width)))
  selectedSource.value = Math.min(31, Math.max(0, Math.floor((event.clientY - box.top) * 32 / box.height)))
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
  resetMotion()
  if (hasFeatures.value && playing.value) restart()
  else frameIndex.value = playing.value ? 0 : -1
})

onMounted(() => {
  const auto = hasPlayback.value && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (hasFeatures.value) goTo('conv3', auto)
  else if (auto) togglePlayback()
})
watch([phase, frameIndex, playing, candidate, replay, () => props.pair], ([id, current, running], _, onCleanup) => {
  if (!running || !hasPlayback.value) return
  const index = preparation.findIndex(step => step.id === id)
  // Compare the highlighted vectors first, then sweep the 32 columns of this cost row.
  const delay = scanning.value ? 185 : candidate.value === 32 ? 1100
    : preparation[index]?.ms ?? (finished.value ? 2200 : 1500)
  const duration = remainingMs ?? delay
  const deadline = performance.now() + duration
  remainingMs = undefined
  const timer = window.setTimeout(() => {
    if (id === 'cost' && candidate.value < 32) candidate.value++
    else if (index >= 0) goTo(stages[index + 1].id, true)
    else if (finished.value && hasFeatures.value) playing.value = false
    else frameIndex.value = (current + 1) % props.pair.frames.length
  }, duration)
  onCleanup(() => {
    window.clearTimeout(timer)
    if (holding.value) remainingMs = Math.max(0, deadline - performance.now())
  })
})
</script>

<template>
  <div class="transport-lab" :class="{ 'feature-lab': hasFeatures, 'hold-motion': holding }">
    <div class="control-line">
      <slot />
      <div v-if="!hasFeatures" class="segmented" :aria-label="t('image')">
        <button v-for="option in modes" :key="option" type="button" :aria-pressed="mode === option" @click="mode = option">{{ t(option) }}</button>
      </div>
      <div class="transport-controls">
        <button v-if="hasPlayback" type="button" class="button button-small button-outline" @click="togglePlayback">
          <component :is="playing ? Pause : Play" :size="15" aria-hidden="true" />{{ t(playing ? 'pause' : 'play') }}
        </button>
        <button v-if="hasFeatures" type="button" class="button button-small button-outline" @click="restart">
          <RotateCcw :size="15" />{{ t('restart') }}
        </button>
        <button class="button button-small button-outline" type="button" :aria-pressed="zoom" @click="zoom = !zoom">
          <Minimize2 v-if="zoom" :size="15" /><Maximize2 v-else :size="15" />{{ t(zoom ? 'zoomOut' : 'zoom') }}
        </button>
      </div>
    </div>
    <template v-if="hasFeatures">
      <div class="local-steps" role="group" aria-label="Local OT">
        <button v-for="(stage, i) in stages" :key="stage.id" type="button" :aria-current="phase === stage.id ? 'step' : undefined"
          @click="goTo(stage.id)">
          <span>{{ i + 1 }} · {{ t('lab.flow.' + stage.id) }}</span>
          <code>{{ stage.shape ?? t('lab.flow.iteration', { n: frame.step }) }}</code>
        </button>
      </div>
      <p class="flow-explanation">{{ t('lab.flow.explain.' + phase) }}</p>
    </template>
    <p v-else class="cell-prompt">{{ t('lab.pickInk') }}</p>
    <TracePair :key="replay" v-bind="{ left, right, zoom, ranges, linkMode }" :mode="tileMode" :plan="frame.plan" :source="selectedSource"
      :destination="selectedDest" :highlight-source="sourceCell" :highlight-dest="destCell" interactive
      :class="{ 'in-motion': (playing || holding) && linkMode === 'none', 'token-grid': tileMode === 'tokens' }"
      :continuous="hasPlayback && playing" :paused="hasPlayback && !playing"
      @select="chooseSource" @select-destination="chooseDestination" />
    <template v-if="hasFeatures">
      <div v-if="phase === 'cost'" class="cost-sweep">
        <div><strong>{{ t('lab.flow.rowCost', { n: sourceCell + 1 }) }}</strong><span>{{ t('lab.flow.higher') }}</span></div>
        <div class="cost-strip">
          <HeatGrid :values="costRow" :columns="32" :rows="1" palette="blue" :label="t('costMatrix')" />
          <i :style="{ left: destCell / 32 * 100 + '%' }" />
        </div>
      </div>
      <LocalMatch v-bind="{ left, right, spatialWeight }" :source="sourceCell" :destination="destCell"
        :range="ranges.tokens" :cost="pair.cost[activeIndex]" :comparing="(playing || holding) && phase === 'cost' && candidate === -1" />
      <div class="control-line feature-modes">
        <strong>{{ t('lab.flow.view') }}</strong>
        <div class="segmented" role="group" :aria-label="t('lab.flow.view')">
          <button v-for="option in modes" :key="option" type="button" :aria-pressed="transporting && mode === option"
            @click="viewMode(option)">{{ t(modeLabels[option] ?? option) }}</button>
        </div>
        <span>{{ t('lab.flow.select') }}</span>
      </div>
    </template>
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
        <div class="matrix-pointer" @pointerdown="chooseMatrix">
          <HeatGrid :values="matrix" :columns="32" :rows="32" :label="t(matrixMode === 'plan' ? 'planMatrix' : 'costMatrix')" />
          <i :style="{ top: sourceCell / 32 * 100 + '%', left: destCell / 32 * 100 + '%' }" />
        </div>
      </div>
      <div class="mini-card selected-pair">
        <div class="control-line">
          <strong>{{ t('cell', { n: sourceCell + 1 }) }} <span class="quiet">→</span> {{ t('cell', { n: destCell + 1 }) }}</strong>
          <button v-if="selectedSource >= 0" type="button" class="text-button" @click="selectedSource = selectedDest = -1">{{ t('showAll') }}</button>
        </div>
        <div v-if="zoom" class="patch-pair">
          <span :style="patchStyle(left, sourceCell)" />
          <span :style="patchStyle(right, destCell)" />
          <HeatGrid v-if="!hasFeatures && left.descriptors" :values="left.descriptors.slice(sourceCell * 8, sourceCell * 8 + 8)"
            :rows="1" signed :label="t('descriptorView')" />
          <HeatGrid v-if="!hasFeatures && right.descriptors" :values="right.descriptors.slice(destCell * 8, destCell * 8 + 8)"
            :rows="1" signed :label="t('descriptorView')" />
        </div>
        <div class="cell-inputs">
          <label>{{ t('sourceCell') }} <input type="number" min="1" max="32" :value="sourceCell + 1"
            @change="chooseSource(Math.max(0, Math.min(31, Math.round(Number($event.target.value)) - 1)))" /></label>
          <label>{{ t('destinationCell') }} <input type="number" min="1" max="32" :value="destCell + 1"
            @change="chooseDestination(Math.max(0, Math.min(31, Math.round(Number($event.target.value)) - 1)))" /></label>
        </div>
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
.hold-motion { --local-animation: paused; }
.transport-controls { display: flex; flex-wrap: wrap; gap: 6px; }
.local-steps { display: grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap: 5px; }
.local-steps button {
  position: relative; display: grid; align-content: center; gap: 2px; padding: 8px 3px; border-radius: 6px;
  background: #fffefa; color: #47565b; border: 1px solid #d6dfdc; font-weight: 680; font-size: .87rem;
}
.local-steps button:hover { background: #ecf3f3; }
.local-steps button[aria-current] { background: #225664; border-color: #225664; color: white; }
.local-steps code { font-size: .78rem; font-weight: 480; }
.flow-explanation { font-size: .9rem; min-height: 3.1em; align-content: center; color: #25444b; }
.feature-lab :deep(.trace-pair) { background: #ebf2f1; border-color: #cbdcdb; }
.feature-lab :deep(.pair-label) {
  top: 0; height: 23%; display: flex; align-items: center; justify-content: center; gap: 9px; color: #284650;
}
.feature-lab :deep(.pair-origin) { position: relative; height: 72%; aspect-ratio: 22/15; border-radius: 3px; border: 1px solid #d4deda; }
.feature-lab :deep(.pair-origin img) { width: 100%; height: 100%; }
.feature-lab :deep(.pair-label b) { color: #993519; min-width: 3ch; font: bold .84rem var(--mono); }
.feature-lab :deep(.side-1 .pair-label b) { color: #075675; }
.feature-lab :deep(.pair-origin i) { position: absolute; width: 12.5%; height: 25%; background: #d2693366; border: 1px solid #993519; }
.feature-lab :deep(.side-1 .pair-origin i) { border-color: #075675; background: #0a84a966; }
.cost-sweep { font-size: .8rem; color: #2b4e58; }
.cost-sweep > div:first-child { display: flex; flex-wrap: wrap; justify-content: space-between; margin-bottom: 4px; }
.cost-strip { position: relative; }
.cost-strip .heat-grid { height: 15px; }
.cost-strip i { position: absolute; top: 0; height: 100%; width: 3.125%; border: 2px solid #993519; box-shadow: inset 0 0 0 1px #fff; }
.feature-lab :deep(.pair-tile) { inset-block: 23% 10%; border-color: #afc1c4; }
.feature-lab :deep(.pair-select button) { border-color: #fff9ee54; }
.feature-lab :deep(.token-grid .pair-select button) { border-color: #fffef9; }
.feature-lab :deep(.pair-select button:is(:hover,.cell-active)) { border-color: #993519; box-shadow: inset 0 0 0 1px white; }
.feature-lab :deep(.pair-grid-1 button:is(:hover,.cell-active)) { border-color: #075675; }
.feature-modes > span { color: #526765; font-size: .85rem; }
@media (max-width: 760px) {
  .local-steps { grid-template-columns: repeat(6, minmax(0, 1fr)); }
  .feature-lab :deep(.pair-label) { gap: 4px; font-size: .73rem; white-space: normal; }
  .feature-lab :deep(.pair-origin) { height: 62%; }
  .feature-lab :deep(.pair-label b) { font-size: .75rem; }
  .local-steps button { grid-column: span 2; font-size: clamp(.69rem, 2.9vw, .79rem); padding: 5px 0; }
  .local-steps code { font-size: .69rem; }
  .local-steps button:nth-child(n+4) { grid-column: span 3; }
  .flow-explanation { font-size: .84rem; }
}
@media (max-width: 570px) {
  .feature-lab :deep(.pair-side) { width: min(100%, 202px); }
  .feature-lab :deep(.zoom-pair .pair-side) { width: min(100%, 320px); }
  .feature-lab :deep(.pair-label) { height: 32px; }
  .feature-lab :deep(.pair-origin) { height: 100%; }
  .feature-lab :deep(.trace-pair:not(.zoom-pair)) { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 14px; padding: 7px; }
  .feature-lab :deep(.trace-pair:not(.zoom-pair) .pair-side) { align-content: end; width: 100%; }
  .feature-lab :deep(.trace-pair:not(.zoom-pair) .pair-label) {
    order: 0; flex-wrap: wrap; gap: 2px 6px; margin: 0 0 5px; font-size: .74rem; height: auto;
  }
  .feature-lab :deep(.trace-pair:not(.zoom-pair) .pair-origin) { height: 30px; }
  .feature-lab :deep(.trace-pair:not(.zoom-pair) .pair-label b) { font-size: .74rem; }
  .feature-lab :deep(.trace-pair:not(.zoom-pair) .pair-select button:is(:hover,.cell-active)) { box-shadow: none; }
  .feature-lab :deep(.pair-tile) { inset: auto; }
  .feature-lab .segmented button { font-size: .8rem; padding-inline: 6px; white-space: normal; }
  .feature-lab .control-line:first-child :deep(.segmented) { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .feature-lab .control-line:first-child :deep(.segmented button) { height: 100%; font-size: .79rem; padding-inline: 4px; white-space: normal; }
  .feature-lab .transport-controls { width: 100%; flex-wrap: nowrap; }
  .feature-lab .transport-controls button { padding-inline: 6px; flex-grow: 1; }
  .feature-lab .feature-modes .segmented { display: grid; grid-template-columns: repeat(6,1fr); width: 100%; }
  .feature-modes .segmented button { grid-column: span 2; height: 100%; }
  .feature-modes .segmented button:nth-child(n+4) { grid-column: span 3; }
  .transport-controls .button { font-size: .81rem; padding-inline: 8px; gap: 5px; }
}
</style>
