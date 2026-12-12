<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({ plot: { type: Object, required: true }, progress: { type: Number, required: true } })
const { t } = useI18n()
const horizontal = x => 25 + (x + 3) * 550 / 6
const bellY = x => 77 - 59 * Math.exp(-x * x / 2)
const bell = Array.from({ length: 61 }, (_, i) => {
  const x = i / 10 - 3
  return horizontal(x) + ',' + bellY(x)
}).join(' ')
const gaussianPoint = computed(() => props.plot.sample * Math.min(1, props.progress * 2.2))
const measured = computed(() => {
  const samples = props.plot.samples || []
  if (!samples.length) return []
  if (props.plot.type === 'variance') {
    const low = Math.min(...samples), high = Math.max(...samples), range = Math.max(.01, high - low)
    return samples.map((v, i) => ({ x: 25 + 550 * (v - low) / range, y: 46 + (i % 4) * 6 }))
  }
  const xs = samples.map(v => v[0]), ys = samples.map(v => v[1])
  const left = Math.min(...xs), bottom = Math.min(...ys)
  const dx = Math.max(.01, Math.max(...xs) - left), dy = Math.max(.01, Math.max(...ys) - bottom)
  return samples.map(([x, y]) => ({ x: 30 + 540 * (x - left) / dx, y: 78 - 62 * (y - bottom) / dy }))
})
const revealed = computed(() => Math.min(measured.value.length, Math.ceil(props.progress * 2.1 * measured.value.length)))
</script>

<template>
  <figure class="worked-plot">
    <svg viewBox="0 0 600 100" role="img" :aria-label="t('figure.gaussianPlot')">
      <path d="M25 78H575" class="plot-axis" />
      <template v-if="plot.type === 'gaussian'">
        <path d="M116.7 78V22M483.3 78V22" class="plot-ticks" />
        <polyline :points="bell" class="plot-bell" />
        <path :d="'M' + horizontal(gaussianPoint) + ' 78V' + bellY(gaussianPoint)" class="plot-draw" />
        <circle :cx="horizontal(gaussianPoint)" :cy="bellY(gaussianPoint)" r="5" class="plot-sample" />
        <text x="116.7" y="94">−2</text><text x="300" y="94">0</text><text x="483.3" y="94">2</text>
      </template>
      <template v-else>
        <path v-if="plot.type === 'covariance'" d="M25 78V16" class="plot-axis" />
        <circle v-for="(mark, index) in measured" :key="index" :cx="mark.x" :cy="mark.y" r="3.4"
          class="plot-measured" :class="{ 'plot-lit': index < revealed }" />
      </template>
    </svg>
    <figcaption>{{ t('figure.gaussianPlot') }}</figcaption>
  </figure>
</template>
