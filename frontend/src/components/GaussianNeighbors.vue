<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'

const props = defineProps({
  neighbors: { type: Object, required: true }, source: String, ink: { type: Array, required: true },
})
const { t, n } = useI18n()
const rank = ref(0)
const branch = ref(0)
const width = 440
const height = 320
const center = [width / 2, height / 2]
const radius = height / 2 - 31
const donor = computed(() => props.neighbors.donors[rank.value])
const points = computed(() => {
  const donors = props.neighbors.donors
  const maxDistance = Math.max(1e-6, ...donors.map(item => item.distance))
  return donors.map((item, index) => {
    const angle = index * 2 * Math.PI / donors.length - Math.PI / 2
    const length = radius * item.distance / maxDistance
    return [center[0] + length * Math.cos(angle), center[1] + length * Math.sin(angle)]
  })
})
const selectedLabel = computed(() => {
  const [endX, endY] = points.value[rank.value]
  const dx = endX - center[0], dy = endY - center[1]
  const x = center[0] + dx * .64, y = center[1] + dy * .64
  if (Math.abs(dx) < 1) return { x: x + 10, y, 'text-anchor': 'start' }
  const alignment = Math.abs(dy) < 1 ? 'middle' : dx * dy > 0 ? 'start' : 'end'
  return { x, y: y - 14, 'text-anchor': alignment }
})
const coordinateStats = computed(() => Object.fromEntries(['mean', 'std', 'noise', 'sample']
  .map(key => [key, donor.value[key][branch.value][0]])))

function place([x, y]) {
  return { left: 100 * x / width + '%', top: 100 * y / height + '%' }
}
</script>

<template>
  <section class="neighbor-lab">
    <header class="neighbor-heading">
      <div><h3>{{ t('detail.neighbors.heading') }}</h3><p>{{ t('detail.neighbors.intro') }}</p></div>
      <div class="neighbor-anchor-card">
        <SignatureTile :src="source" :ink="ink" :label="t('detail.neighbors.anchor')" />
        <span>{{ t('detail.neighbors.anchor') }}</span>
      </div>
    </header>

    <p class="gaussian-epoch-note">{{ t('detail.gaussianSchedule') }}</p>

    <div class="neighbor-layout">
      <figure class="neighbor-figure">
        <div class="neighbor-space" :style="{ aspectRatio: width + ' / ' + height }" role="group" :aria-label="t('detail.neighbors.space')">
          <svg :viewBox="`0 0 ${width} ${height}`" aria-hidden="true">
            <line v-for="([x, y], i) in points" :key="i" class="neighbor-ray" :class="{ current: i === rank }"
              :x1="center[0]" :y1="center[1]" :x2="x" :y2="y" />
            <text class="neighbor-ray-distance" v-bind="selectedLabel" dominant-baseline="central">{{ fmt(donor.distance) }}</text>
          </svg>
          <span class="neighbor-origin">{{ t('anchor') }}</span>
          <button v-for="(item, i) in neighbors.donors" :key="item.id" type="button" class="neighbor-point"
            :style="place(points[i])" :aria-label="`#${i + 1} ${item.id} · ${t('detail.neighbors.squared')} ${fmt(item.distance)}`"
            :aria-pressed="rank === i" @click="rank = i">{{ i + 1 }}</button>
        </div>
        <figcaption>{{ t('detail.neighbors.rays') }}</figcaption>
      </figure>
      <div class="neighbor-ranking" role="group" :aria-label="t('detail.neighbors.ranking')">
        <div class="neighbor-list-heading"><strong>{{ t('detail.neighbors.ranking') }}</strong><span>{{ t('detail.neighbors.squared') }}</span></div>
        <button v-for="(item, i) in neighbors.donors" :key="item.id" type="button" :aria-pressed="rank === i" @click="rank = i">
          <span class="neighbor-rank">{{ i + 1 }}</span><code>{{ item.id }}</code><b>{{ fmt(item.distance) }}</b>
        </button>
        <small>{{ t('detail.neighbors.candidates', { count: n(neighbors.candidates) }) }}</small>
      </div>
    </div>

    <div class="neighbor-detail">
      <div class="neighbor-detail-heading">
        <div><h4>{{ t('detail.neighbors.donor', { rank: rank + 1, id: donor.id }) }}</h4><p>{{ t('detail.neighbors.stats') }}</p></div>
        <div class="neighbor-distance"><span>{{ t('detail.neighbors.generatedDistance') }}</span><b>{{ fmt(donor.sampleDistance) }}</b></div>
      </div>
      <div class="neighbor-controls">
        <label>{{ t('detail.neighbors.branch') }}
          <select v-model.number="branch">
            <option v-for="(_, i) in donor.mean" :key="i" :value="i">{{ i ? `R${i} · ${t('detail.regions.names.' + i)}` : `G · ${t('global')}` }}</option>
          </select>
        </label>
      </div>
      <dl class="neighbor-statistics" aria-live="polite">
        <div v-for="(value, key) in coordinateStats" :key="key" :class="{ generated: key === 'sample' }">
          <dt>{{ t('detail.neighbors.' + key) }}</dt><dd>{{ fmt(value, 5) }}</dd>
        </div>
      </dl>
      <p class="neighbor-formula">{{ t('detail.neighbors.rule') }} <code>z = μ + 0.15 × σ × ξ</code></p>
    </div>
  </section>
</template>
