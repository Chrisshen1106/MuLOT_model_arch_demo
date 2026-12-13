<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'

const props = defineProps({
  neighbors: { type: Object, required: true }, source: String, ink: { type: Array, required: true },
})
const { t, n, te } = useI18n()
const rank = ref(0)
const branch = ref(0)
const width = 440
const height = 320
const center = [width / 2, height / 2]
const guideRadii = [64, 96, 128]
const turn = 2 * Math.PI
// Display-only aliases stay with the class ID even when distances are reordered.
const donors = computed(() => props.neighbors.donors.map(item => {
  const key = 'detail.neighbors.names.' + item.id
  return { ...item, example: te(key) ? t(key) : '' }
}))
const donor = computed(() => donors.value[rank.value])
const points = computed(() => {
  const donors = props.neighbors.donors
  const distances = donors.map(item => item.distance)
  const near = Math.min(...distances)
  const far = Math.max(...distances)
  const inner = guideRadii[0]
  const outer = guideRadii.at(-1)
  const directions = donors.map(({ point: [x, y] }, i) => ({
    i, angle: (Math.atan2(-y, x) + turn) % turn,
  })).sort((a, b) => a.angle - b.angle)
  const minimumGap = Math.min(.43, turn / directions.length)
  const gapAfter = i => (directions[(i + 1) % directions.length].angle - directions[i].angle + turn) % turn
  // Open the circle at its largest gap so crowded projected angles can spread out.
  const seam = directions.reduce((best, _, i) => gapAfter(i) > gapAfter(best) ? i : best, 0) + 1
  const ordered = [...directions.slice(seam), ...directions.slice(0, seam)]
  const start = ordered[0].angle
  let previous = -minimumGap
  const result = []
  ordered.forEach(({ i, angle }, index) => {
    const relative = (angle - start + turn) % turn
    const limit = turn - (ordered.length - index) * minimumGap
    previous = Math.min(Math.max(relative, previous + minimumGap), limit)
    const displayAngle = start + previous
    const radius = inner + (outer - inner) * (distances[i] - near) / (far - near || 1)
    result[i] = [center[0] + radius * Math.cos(displayAngle), center[1] + radius * Math.sin(displayAngle)]
  })
  return result
})
const coordinateKeys = ['mean', 'std', 'noise', 'sample']
const coordinates = computed(() => Array.from({ length: 3 }, (_, index) =>
  Object.fromEntries(coordinateKeys.map(key => [key, donor.value[key][branch.value][index]]))))

function place([x, y]) {
  return { left: 100 * x / width + '%', top: 100 * y / height + '%' }
}
</script>

<template>
  <section class="neighbor-lab">
    <header class="neighbor-heading">
      <div>
        <h3>{{ t('detail.neighbors.heading') }}</h3>
        <p>{{ t('detail.neighbors.intro') }}</p>
        <p>{{ t('detail.neighbors.classNote') }}</p>
      </div>
      <div class="neighbor-anchor-card">
        <SignatureTile :src="source" :ink="ink" :label="t('detail.neighbors.anchor')" />
        <span>{{ t('detail.neighbors.anchor') }}</span>
      </div>
    </header>

    <p class="gaussian-epoch-note">{{ t('detail.gaussianSchedule') }}</p>

    <div class="neighbor-layout">
      <figure class="neighbor-figure">
        <figcaption class="neighbor-selected-distance" aria-live="polite">
          <span>#{{ rank + 1 }} · {{ donor.id }} <strong>{{ donor.example }}</strong></span>
          <span>{{ t('detail.neighbors.squared') }} <strong>{{ fmt(donor.distance) }}</strong></span>
        </figcaption>
        <div class="neighbor-space" :style="{ aspectRatio: width + ' / ' + height }" role="group" :aria-label="t('detail.neighbors.space')">
          <svg :viewBox="`0 0 ${width} ${height}`" aria-hidden="true">
            <circle v-for="radius in guideRadii" :key="radius" class="neighbor-guide"
              :cx="center[0]" :cy="center[1]" :r="radius" />
            <line v-for="([x, y], i) in points" :key="i" class="neighbor-ray" :class="{ current: i === rank }"
              :x1="center[0]" :y1="center[1]" :x2="x" :y2="y" />
            <path class="neighbor-anchor-mark" :transform="`translate(${center.join(' ')})`"
              d="M0 -8 8 0 0 8 -8 0Z" />
          </svg>
          <span class="neighbor-origin" :style="place([center[0], center[1] - 23])">{{ t('anchor') }}</span>
          <button v-for="(item, i) in donors" :key="item.id" type="button" class="neighbor-point"
            :style="place(points[i])"
            :aria-label="`#${i + 1} ${item.id} ${item.example} · ${t('detail.neighbors.squared')} ${fmt(item.distance)}`"
            :aria-pressed="rank === i" @click="rank = i">{{ i + 1 }}</button>
        </div>
        <figcaption>{{ t('detail.neighbors.rays') }}</figcaption>
      </figure>
      <div class="neighbor-ranking" role="group" :aria-label="t('detail.neighbors.ranking')">
        <div class="neighbor-list-heading"><strong>{{ t('detail.neighbors.classLabel') }}</strong><span>{{ t('detail.neighbors.squared') }}</span></div>
        <button v-for="(item, i) in donors" :key="item.id" type="button" :aria-pressed="rank === i" @click="rank = i">
          <span class="neighbor-rank">{{ i + 1 }}</span><code>{{ item.id }}</code>
          <span class="neighbor-name">{{ item.example }}</span><b>{{ fmt(item.distance) }}</b>
        </button>
        <small>{{ t('detail.neighbors.candidates', { count: n(neighbors.candidates) }) }}</small>
      </div>
    </div>

    <div class="neighbor-detail">
      <div class="neighbor-detail-heading">
        <div><h4>{{ t('detail.neighbors.donor', { rank: rank + 1, id: donor.id }) }} {{ donor.example }}</h4><p>{{ t('detail.neighbors.stats') }}</p></div>
        <div class="neighbor-distance"><span>{{ t('detail.neighbors.generatedDistance') }}</span><b>{{ fmt(donor.sampleDistance) }}</b></div>
      </div>
      <div class="neighbor-controls">
        <label>{{ t('detail.neighbors.branch') }}
          <select v-model.number="branch">
            <option v-for="(_, i) in donor.mean" :key="i" :value="i">{{ i ? `R${i} · ${t('detail.regions.names.' + i)}` : `G · ${t('global')}` }}</option>
          </select>
        </label>
      </div>
      <div class="neighbor-coordinates" aria-live="polite">
        <section v-for="(coordinate, index) in coordinates" :key="index" class="neighbor-coordinate">
          <h5>{{ t('lab.coordinate', { n: index + 1 }) }}</h5>
          <div class="neighbor-draw-axis" aria-hidden="true">
            <span :style="{ left: (coordinate.noise + 2) * 25 + '%' }" />
          </div>
          <dl>
            <div v-for="key in coordinateKeys" :key="key" :class="{ generated: key === 'sample' }">
              <dt>{{ t('detail.neighbors.' + key) }}</dt><dd>{{ fmt(coordinate[key], 5) }}</dd>
            </div>
          </dl>
        </section>
      </div>
      <p class="neighbor-formula">{{ t('detail.neighbors.rule') }} <code>z = μ + 0.15 × σ × ξ</code></p>
    </div>
  </section>
</template>
