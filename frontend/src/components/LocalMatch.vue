<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { gridCellAtPointer } from '../grid-pointer'
import { ArrowRight } from '@lucide/vue'
import LocalFeatureTile from './LocalFeatureTile.vue'
import recording from '../assets/local-features.json'
import { fmt } from '../lesson'

const props = defineProps({
  capture: String, left: Object, right: Object, source: Number, destination: Number,
  cost: Number, spatialWeight: Number,
})
const emit = defineEmits(['select', 'select-destination'])
const { t } = useI18n()
const maps = computed(() => {
  if (recording.capture !== props.capture) return null
  const pair = [recording.signatures[props.left.key], recording.signatures[props.right.key]]
  return pair.every(Boolean) ? pair : null
})
const peak = computed(() => Math.max(...maps.value[0].conv3, ...maps.value[1].conv3))
const vectors = computed(() => [maps.value[0].tokens[props.source], maps.value[1].tokens[props.destination]])
const cosine = computed(() => {
  // The local head has already L2-normalized each 64-dimensional descriptor.
  const [a, b] = vectors.value
  const dot = a.reduce((sum, v, k) => sum + v * b[k], 0)
  return Math.max(-1, Math.min(1, dot))
})
const position = computed(() => {
  // Cell centers are normalized to [-1, 1] separately along each axis.
  const dx = (props.source % 8 - props.destination % 8) * 2 / 8
  const dy = (Math.floor(props.source / 8) - Math.floor(props.destination / 8)) * 2 / 4
  return props.spatialWeight * (dx * dx + dy * dy) / 2
})

function moveCell(event, side) {
  const cell = gridCellAtPointer(event)
  if (cell >= 0) emit(side ? 'select-destination' : 'select', cell)
}
</script>

<template>
  <section v-if="maps" class="feature-match">
    <div class="feature-comparison">
      <span />
      <span>{{ t('lab.local.conv3') }}</span>
      <span />
      <span>{{ t('lab.local.pool') }}</span>
      <span />
      <span>{{ t('lab.local.vector') }}</span>
      <template v-for="(cell, side) in [source, destination]" :key="side">
        <b :class="'feature-' + side">{{ t(side ? 'lab.local.target' : 'lab.local.source') }} {{ cell + 1 }}</b>
        <LocalFeatureTile :class="'feature-' + side" :values="maps[side].conv3" :peak="peak" :cell="cell" />
        <ArrowRight :size="14" aria-hidden="true" />
        <div class="pooled-map" :class="'feature-' + side" aria-hidden="true"
          @pointerdown="moveCell($event, side)" @pointermove="moveCell($event, side)">
          <i v-for="n in 32" :key="n" :class="{ active: n === cell + 1 }" />
        </div>
        <ArrowRight :size="14" aria-hidden="true" />
        <svg class="local-vector" :class="'feature-' + side" viewBox="0 -50 256 100" preserveAspectRatio="none"
          role="img" :aria-label="t('cell', { n: cell + 1 }) + ' · ' + t('lab.local.dims')">
          <path d="M0 0H256" stroke="#a0aca7" stroke-width="2" />
          <rect v-for="(value, k) in vectors[side]" :key="k" :x="k * 4" width="3"
            :y="-Math.max(0, value) * 100" :height="Math.abs(value) * 100">
            <title>{{ t('lab.coordinate', { n: k + 1 }) }} · {{ fmt(value, 5) }}</title>
          </rect>
        </svg>
      </template>
      <span />
      <code :title="t('lab.local.size')">34 × 51 × 384</code>
      <span />
      <code :title="t('lab.local.size')">4 × 8 × 64</code>
      <span />
      <code>{{ t('lab.local.dims') }}</code>
    </div>
    <div class="cost-breakdown">
      <div><span>{{ t('lab.local.feature') }} (1 − {{ t('lab.local.cosine') }})</span>
        <strong>1 − {{ fmt(cosine, 5) }}</strong></div>
      <b>+</b>
      <div><span>{{ t('lab.local.position') }}</span><strong>{{ fmt(position, 5) }}</strong></div>
      <b>≈</b>
      <div><span>{{ t('lab.local.total') }} C</span><strong>{{ fmt(cost, 5) }}</strong></div>
    </div>
  </section>
</template>

<style scoped>
.feature-match { min-width: 0; display: grid; gap: 10px; border-top: 1px solid var(--line); padding-top: 9px; }
.feature-comparison { display: grid; grid-template-columns: auto minmax(0,1fr) 16px minmax(0,.95fr) 16px minmax(0,1.85fr);
  gap: 6px; justify-items: center; align-items: center; color: #52665d; font-size: .78rem; text-align: center; line-height: 1.3; }
.feature-0 { --cell-color: #a0472f; }
.feature-1 { --cell-color: #196781; }
.feature-comparison b { color: var(--cell-color); }
.pooled-map { cursor: crosshair; touch-action: none; user-select: none; width: 100%; aspect-ratio: 1.65; display: grid; grid-template-columns: repeat(8,1fr); grid-template-rows: repeat(4,1fr); gap: 1px;
  background: #c0cec5; border: 1px solid #c0cec5; }
.pooled-map i { background: #f6f8f3; }
.pooled-map .active { background: var(--cell-color); }
.local-vector { width: 100%; height: 52px; fill: var(--cell-color); }
.feature-comparison code { color: #273e34; font-size: .74rem; font-weight: 650; white-space: nowrap; }
.cost-breakdown { display: grid; grid-template-columns: 1.8fr auto 1fr auto 1fr; gap: 5px; align-items: center;
  text-align: center; padding: 7px 6px; background: #edf3eb; color: #28513b; border-radius: 5px; font-size: .78rem; }
.cost-breakdown > div { display: grid; align-content: space-between; height: 100%; }
.cost-breakdown strong { display: block; font: 650 .88rem var(--mono); white-space: nowrap; }
.cost-breakdown b { align-self: end; font-size: .91rem; line-height: 1.1; }
@media (max-width: 900px) {
  .feature-comparison { font-size: .72rem; grid-template-columns: 35px 1fr 12px 1fr 12px 1.5fr; gap: 4px; }
  .feature-comparison code { font-size: .68rem; word-spacing: -.12em; }
  .local-vector { height: 38px; }
  .cost-breakdown { font-size: .73rem; gap: 3px; }
  .cost-breakdown strong { font-size: .77rem; }
}
@media (max-width: 390px), (min-width: 571px) and (max-width: 750px) {
  .feature-comparison { grid-template-columns: 31px 1fr 10px 1fr 10px 1.3fr; gap: 3px; font-size: .69rem; }
  .feature-comparison code { font-size: .65rem; word-spacing: -.23em; }
  .cost-breakdown { font-size: .7rem; padding-inline: 2px; grid-template-columns: 1.5fr auto 1fr auto 1fr; }
  .cost-breakdown strong { font-size: .7rem; }
}
</style>
