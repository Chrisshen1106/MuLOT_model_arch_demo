<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { fmt } from '../lesson'

const props = defineProps({
  left: { type: Object, required: true }, right: { type: Object, required: true },
  source: Number, destination: Number, cost: Number, spatialWeight: Number, range: Number,
  comparing: Boolean,
})
const { t } = useI18n()
const vectors = computed(() => [
  { cell: props.source, values: props.left.features.tokens[props.source] },
  { cell: props.destination, values: props.right.features.tokens[props.destination] },
])
const cosine = computed(() => {
  const [a, b] = vectors.value
  const dot = a.values.reduce((sum, v, i) => sum + v * b.values[i], 0)
  return Math.max(-1, Math.min(1, dot))
})
// Grid centers span [-1,1] on each axis, as in components.grid_coordinates.
const spatial = computed(() => {
  const dx = (props.source % 8 - props.destination % 8) * 2 / 8
  const dy = (Math.floor(props.source / 8) - Math.floor(props.destination / 8)) * 2 / 4
  return props.spatialWeight * (dx ** 2 + dy ** 2) / 2
})
</script>

<template>
  <div class="local-match">
    <div class="vector-block">
      <div class="vector-heading">
        <strong>{{ t('lab.flow.vector') }}</strong>
        <span><i />{{ t('lab.flow.positive') }} <i />{{ t('lab.flow.negative') }}</span>
      </div>
      <div class="vector-pair">
        <div v-for="({ cell, values }, index) in vectors" :key="index" class="vector-row">
          <b>{{ index ? 'B' : 'A' }}{{ cell + 1 }}</b>
          <svg viewBox="0 -20 384 40" preserveAspectRatio="none" role="img"
            :aria-label="(index ? right : left).label + ' · ' + t('cell', { n: cell + 1 })">
            <path d="M0 0H384" stroke="#c5cfc9" />
            <rect v-for="(value, k) in values" :key="k" :x="k * 6" width="4.8"
              :y="-Math.max(0, value) * 20 / range" :height="Math.abs(value) * 20 / range"
              :fill="value < 0 ? '#b0471a' : '#0c5363'">
              <title>{{ k + 1 }} · {{ fmt(value, 5) }}</title>
            </rect>
          </svg>
        </div>
        <span v-if="comparing" class="dimension-scan" />
      </div>
    </div>
    <dl class="match-breakdown">
      <div><dt>{{ t('lab.flow.cosine') }}</dt><dd>{{ fmt(cosine, 5) }}</dd></div>
      <div><dt>{{ t('lab.flow.spatial') }}</dt><dd>{{ fmt(spatial, 5) }}</dd></div>
      <div><dt>{{ t('matchCost') }} C<sub>{{ source + 1 }},{{ destination + 1 }}</sub></dt><dd>{{ fmt(cost, 5) }}</dd></div>
      <div class="cost-sum">1 − {{ fmt(cosine, 5) }} + {{ fmt(spatial, 5) }} ≈ {{ fmt(cost, 5) }}</div>
    </dl>
  </div>
</template>

<style scoped>
.local-match { display: grid; grid-template-columns: minmax(0, 1fr) minmax(292px, .63fr); gap: 13px; padding: 10px 13px;
  border: 1px solid #d8e0dc; border-radius: 8px; background: #fffef9; font-size: .85rem; }
.vector-block { display: grid; align-content: space-between; gap: 6px; }
.vector-heading, .match-breakdown div { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px; }
.vector-heading span { font-size: .76rem; color: var(--muted); }
.vector-heading i { display: inline-block; width: 9px; height: 9px; margin: 0 4px 0 8px; background: #0c5363; }
.vector-heading i + i { background: #b0471a; }
.vector-pair { --label: 36px; position: relative; display: grid; gap: 5px; }
.vector-row { display: grid; grid-template-columns: var(--label) minmax(0,1fr); align-items: center; }
.vector-row b { font: 650 .78rem var(--mono); color: #944325; }
.vector-row + .vector-row b { color: #176582; }
.vector-row svg { width: 100%; height: 34px; }
.dimension-scan { position: absolute; inset: 0 0 0 var(--label); pointer-events: none; overflow: hidden; }
.dimension-scan::after { content: ''; display: block; height: 100%; width: calc(100% / 64); background: #e1ab443b;
  border-inline: 1px solid #ad731d; animation: compare 3.2s steps(63) forwards; animation-play-state: var(--local-animation, running); }
@keyframes compare { to { transform: translateX(6300%); } }
.match-breakdown { border-left: 1px solid var(--line); padding-left: 13px; color: #41504d; }
.match-breakdown dd { margin: 0; font: 600 .85rem var(--mono); }
.match-breakdown div:nth-child(3) { color: #153d48; font-weight: bold; }
.match-breakdown .cost-sum { margin-top: 3px; padding-top: 6px; border-top: 1px solid var(--line);
  justify-content: center; font: .77rem var(--mono); color: #295362; }
@media (max-width: 760px) {
  .local-match { grid-template-columns: minmax(0, 1fr); gap: 7px; padding: 8px; }
  .match-breakdown { border: none; padding: 0; }
  .match-breakdown .cost-sum { font-size: clamp(.66rem, 3vw, .77rem); }
}
</style>
