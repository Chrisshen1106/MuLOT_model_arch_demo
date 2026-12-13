<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowRight, ChevronDown, RotateCcw } from '@lucide/vue'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'
import '../vicreg.css'

const props = defineProps({
  training: { type: Object, required: true }, images: { type: Object, required: true },
  preview: Object, capture: String, signatureNote: { type: String, required: true },
})
const { t, n } = useI18n()
const terms = { inv: 'invariance', var: 'variance', cov: 'covariance' }
const term = ref('inv')
const sample = ref(0)
const view = ref('a')
const coordinate = ref(0)
const paired = ref(1)
const replay = ref(0)

const batchShape = props.training.branches
const views = batchShape[0] * 2
// These transcriptions describe the text on the page, not the writers' identities.
const names = props.capture === '43f893ecb40ad7e5' ? { b0: '韓蓓欣', b12: '郭婷尹', b24: '李美雲' } : {}
// The recording stores five different writers. Select the same rows in both views and the image index.
const trainingDemo = props.training.vicreg.demo
const picked = [0, 2, 4]
const pickRows = rows => picked.map(i => rows[i])
const spreadDemo = {
  dimensions: trainingDemo.dimensions, samples: pickRows(trainingDemo.samples),
  a: pickRows(trainingDemo.a), b: pickRows(trainingDemo.b),
}
const heldOut = computed(() => term.value !== 'var' && !!props.preview?.vicreg)
const source = computed(() => heldOut.value ? props.preview : props.training)
const demo = computed(() => heldOut.value ? source.value.vicreg.demo : spreadDemo)
const dims = computed(() => demo.value.dimensions)
const shots = computed(() => demo.value.samples.map(i => source.value.batch[i]))
const count = computed(() => shots.value.length)
function sampleLabel(i) {
  const shot = shots.value[i]
  return heldOut.value ? t('sample', { n: i + 1 }) : names[shot.key] ?? shot.name
}
const sum = xs => xs.reduce((total, x) => total + x, 0)
const mean = xs => sum(xs) / xs.length
const a = computed(() => demo.value.a[sample.value])
const b = computed(() => demo.value.b[sample.value])
const diffs = computed(() => a.value.map((v, i) => (v - b.value[i]) ** 2))
const gap = computed(() => Math.abs(a.value[coordinate.value] - b.value[coordinate.value]))
const rows = computed(() => demo.value[view.value])
const means = computed(() => dims.value.map((_, i) => mean(rows.value.map(row => row[i]))))
const centered = computed(() => rows.value.map(row => row.map((v, i) => v - means.value[i])))

// The variance term uses B in the denominator. The covariance matrix uses B − 1.
const variance = computed(() => mean(centered.value.map(row => row[coordinate.value] ** 2)))
const sd = computed(() => Math.sqrt(variance.value + 1e-4))
const cov = computed(() => dims.value.map((_, i) => dims.value.map((_, j) =>
  sum(centered.value.map(row => row[i] * row[j])) / (count.value - 1))))
const products = computed(() => centered.value.map(row => row[coordinate.value] * row[paired.value]))
const pairValue = computed(() => cov.value[coordinate.value][paired.value])
const diagonal = computed(() => coordinate.value === paired.value)
const cellMax = computed(() => Math.max(1e-8, ...cov.value.flat().map(Math.abs)))
const penalty = computed(() => diagonal.value ? 0 : pairValue.value ** 2)

// Keep one scale across all visible rows. Centered bars share a zero at the midpoint.
const limits = computed(() => {
  const values = [...a.value, ...b.value]
  const low = Math.floor(Math.min(0, ...values) * 2) / 2
  const high = Math.ceil(Math.max(0, ...values) * 2) / 2
  return { low, high }
})
const position = value => 100 * (value - limits.value.low) / (limits.value.high - limits.value.low || 1) + '%'
const extent = computed(() => Math.max(.01, ...centered.value.flat().map(Math.abs)))
const meterMax = computed(() => Math.max(1.5, ...dims.value.map((_, i) => Math.sqrt(mean(centered.value.map(row => row[i] ** 2)) + 1e-4))))
function deviation(value) {
  return { width: Math.abs(value) / extent.value * 50 + '%', [value < 0 ? 'right' : 'left']: '50%' }
}
function selectTerm(key) {
  if (key === term.value) return
  term.value = key
  // Open the same worked coordinates as the trace when available in the five-column subset.
  const { example } = source.value.vicreg
  const first = key === 'cov' ? example.cov.i : key === 'var' ? example.var.dimension : example.inv.dimension
  coordinate.value = Math.max(0, dims.value.indexOf(first))
  paired.value = dims.value.indexOf(example.cov.j) >= 0 ? dims.value.indexOf(example.cov.j) : 1
}
function choose(i, j) {
  coordinate.value = i
  if (j !== undefined) paired.value = j
}
const active = i => coordinate.value === i || (term.value === 'cov' && paired.value === i)
const animationKey = computed(() => [term.value, sample.value, view.value, coordinate.value, paired.value, replay.value].join('-'))
</script>

<template>
  <section class="vic-five">
    <div class="vic-flow" :title="t('figure.vicregBatch', { count: batchShape[0], views })">
      <span>{{ t('detail.vic.batch') }}<b>{{ batchShape[0] }} × 2</b></span>
      <ArrowRight />
      <span>{{ t('detail.vic.global') }}<b>{{ views }} × {{ n(batchShape[2]) }}</b></span>
      <ArrowRight />
      <span>{{ t('detail.vic.projector') }}<b>{{ views }} × 256</b></span>
      <ArrowRight />
      <span>{{ t('detail.vic.output') }}<b>{{ views }} × 128</b></span>
    </div>
    <div class="segmented vic-tabs" role="group" aria-label="VICReg">
      <button v-for="(name, key) in terms" :key="key" type="button" :aria-pressed="term === key" @click="selectTerm(key)">
        <strong>{{ t(name) }}</strong><span>{{ t('detail.vic.' + key + 'Compare') }}</span>
      </button>
    </div>
    <article class="vic-demo">
      <header class="vic-question">
        <div>
          <h3>{{ t('detail.vic.' + term + 'Goal') }}</h3>
          <p>{{ t('detail.vic.' + term + 'Hint') }}</p>
        </div>
        <button type="button" class="vic-replay" :title="t('detail.vic.replay')" :aria-label="t('detail.vic.replay')" @click="replay++">
          <RotateCcw :size="15" />{{ t('restart') }}
        </button>
      </header>

      <div v-if="term === 'inv'" class="vic-compare">
        <div class="vic-views">
          <div class="vic-sample-buttons" role="group" :aria-label="t('selectSample')">
            <button v-for="(shot, i) in shots" :key="shot.key" type="button" :aria-pressed="sample === i"
              @click="sample = i">{{ sampleLabel(i) }}</button>
          </div>
          <figure v-for="(letter, i) in ['a', 'b']" :key="letter" :class="'vic-view-' + letter">
            <SignatureTile :src="images[shots[sample].key + letter]" :ink="i ? shots[sample].bInk : shots[sample].aInk"
              :label="t(i ? 'viewB' : 'viewA')" />
            <figcaption><i class="vic-dot" />{{ t(i ? 'viewB' : 'viewA') }}</figcaption>
            <code>{{ fmt(demo[letter][sample][coordinate], 5) }}</code>
          </figure>
        </div>
        <div class="vic-pairs" role="group" :aria-label="t('lab.chooseCoordinate')">
          <div class="vic-axis">
            <span>{{ t('detail.vic.dim') }}</span>
            <div><code>{{ limits.low }}</code><span>{{ t('detail.vic.value') }}</span><code>{{ limits.high }}</code></div>
            <span>(A − B)²</span>
          </div>
          <button v-for="(dim, i) in dims" :key="dim" type="button" :aria-pressed="coordinate === i"
            :aria-label="'d' + dim + ', A ' + fmt(a[i],5) + ', B ' + fmt(b[i],5)" @click="choose(i)">
            <b>d{{ dim }}</b>
            <span class="vic-axis-track">
              <span :key="animationKey" class="vic-link" :class="{ reverse: a[i] > b[i] }"
                :style="{ '--a': position(a[i]), '--b': position(b[i]), '--delay': i * .16 + 's' }">
                <i class="vic-dot" /><i class="vic-dot vic-view-b" />
              </span>
            </span>
            <code>{{ fmt(diffs[i],5) }}</code>
          </button>
        </div>
      </div>

      <template v-else>
        <div class="vic-selection">
          <div class="vic-views-toggle" role="group" :aria-label="t('detail.vic.view')">
            <button v-for="v in ['a','b']" :key="v" type="button" :aria-pressed="view === v"
              @click="view = v">{{ t('detail.vic.view') }} {{ v.toUpperCase() }}</button>
          </div>
          <div v-if="term === 'var'" class="vic-dims" role="group" :aria-label="t('lab.chooseCoordinate')">
            <button v-for="(dim,i) in dims" :key="dim" type="button" :aria-pressed="coordinate === i"
              @click="choose(i)">d{{ dim }}</button>
          </div>
          <span v-else>{{ t('detail.vic.choosePair') }}</span>
        </div>

        <div v-if="term === 'cov'" class="vic-matrix">
          <table class="covariance-five" :aria-label="t('covariance')">
            <thead><tr><th>C</th><th v-for="(dim,j) in dims" :key="dim" scope="col" :class="{ 'vic-active': paired === j }">d{{ dim }}</th></tr></thead>
            <tbody><tr v-for="(row,i) in cov" :key="i"><th scope="row" :class="{ 'vic-active': coordinate === i }">d{{ dims[i] }}</th>
              <td v-for="(v,j) in row" :key="j">
                <button type="button" :aria-label="'C(d' + dims[i] + ', d' + dims[j] + ') = ' + fmt(v,5)"
                  :aria-pressed="coordinate === i && paired === j" :class="{ diagonal: i === j, negative: v < 0 }"
                  :style="{ '--intensity': .07 + .34 * Math.abs(v) / cellMax }" @click="choose(i,j)">
                  <span :key="animationKey">{{ fmt(v,2) }}</span>
                </button>
              </td>
            </tr></tbody>
          </table>
          <small>{{ t('detail.vic.diagonal') }}</small>
        </div>
        <div v-else class="vic-batch">
          <div class="vic-spread">
            <div class="vic-legend">
              <span>d{{ dims[coordinate] }} · {{ t('mean') }} {{ fmt(means[coordinate],5) }}</span>
            </div>
            <div class="vic-deviation-axis">
              <span>{{ t('detail.vic.below') }}</span><span>{{ t('mean') }}</span><span>{{ t('detail.vic.above') }}</span>
            </div>
            <div v-for="(shot,i) in shots" :key="shot.key" class="vic-observation">
              <figure>
                <SignatureTile :src="images[shot.key + view]" :ink="view === 'a' ? shot.aInk : shot.bInk" :label="sampleLabel(i)" />
                <figcaption>{{ sampleLabel(i) }}</figcaption>
              </figure>
              <div class="vic-deviations">
                <i :key="animationKey" :class="{ negative: centered[i][coordinate] < 0 }"
                  :style="{ ...deviation(centered[i][coordinate]), '--delay': i * .15 + 's' }" />
              </div>
              <code>{{ fmt(rows[i][coordinate],4) }}</code>
            </div>
          </div>

          <div class="vic-meter">
            <strong>{{ t('detail.vic.std') }}</strong>
            <b>{{ fmt(sd,5) }}</b>
            <div class="vic-gauge" :style="{ '--target': 100 / meterMax + '%' }">
              <i :key="animationKey" :style="{ width: sd * 100 / meterMax + '%' }" />
              <span>{{ t('detail.vic.target') }} 1</span>
            </div>
            <p>{{ sd >= 1 ? t('detail.vic.enough') : t('detail.vic.shortfall', { value: fmt(1 - sd, 5) }) }}</p>
          </div>
        </div>
      </template>

      <div class="vic-result" aria-live="polite">
        <template v-if="term === 'inv'">
          <div><span>d{{ dims[coordinate] }} · {{ t('detail.vic.gap') }}</span><b>{{ fmt(gap,5) }}</b></div>
          <div><span>{{ t('detail.vic.square') }}</span><b>{{ fmt(diffs[coordinate],7) }}</b></div>
          <div><span>{{ t('lab.vicFiveMean') }}</span><b>{{ fmt(mean(diffs),7) }}</b></div>
        </template>
        <template v-else-if="term === 'var'">
          <div><span>d{{ dims[coordinate] }} · {{ t('mean') }}</span><b>{{ fmt(means[coordinate],5) }}</b></div>
          <div><span>{{ t('detail.vic.std') }}</span><b>{{ fmt(sd,5) }}</b></div>
          <div><span>{{ t('detail.vic.penalty') }}</span><b>{{ fmt(Math.max(0,1-sd),5) }}</b></div>
        </template>
        <template v-else>
          <div><span>{{ t('detail.vic.sum') }}</span><b>{{ fmt(sum(products),5) }}</b></div>
          <div><span>C[d{{ dims[coordinate] }}, d{{ dims[paired] }}]</span><b>{{ fmt(pairValue,5) }}</b></div>
          <div><span>{{ t('lab.cellPenalty') }}</span><b>{{ fmt(penalty,7) }}</b></div>
        </template>
      </div>
      <p class="vic-context">{{ t(heldOut ? 'detail.vicSmall' : 'lab.vicSmall', { count }) }}
        {{ t('detail.vic.explainDim', { d: dims[coordinate] }) }}</p>
    </article>

    <div class="vic-full">
      <span>{{ t(heldOut ? 'detail.vicFullExample' : 'detail.vic.fullBatch', { count: source.batch.length }) }}</span>
      <strong>{{ t(terms[term]) }} <code>{{ fmt(source.vicreg[term],6) }}</code></strong>
    </div>
    <details class="math-details vic-numbers">
      <summary>{{ t('detail.vic.details') }}<ChevronDown :size="16" /></summary>
      <p class="figure-note">{{ signatureNote }}</p>
      <p>{{ t('figure.vicregBatch', { count: batchShape[0], views }) }}</p>
      <div class="responsive-table">
        <table class="vic-table">
          <thead><tr><th>{{ term === 'inv' ? t('dimension') : t('detail.vic.view') + ' ' + view.toUpperCase() }}</th>
            <th v-for="(dim,j) in dims" :key="dim" :class="{ 'vic-active': active(j) }">
              <button type="button" :aria-pressed="active(j)" @click="choose(j)">d{{ dim }}</button>
            </th>
          </tr></thead>
          <tbody>
            <tr v-for="(values, i) in term === 'inv' ? [a,b,diffs] : rows" :key="i">
              <th scope="row">{{ term === 'inv' ? ['A','B','(A − B)²'][i] : sampleLabel(i) }}</th>
              <td v-for="(v,j) in values" :key="j" :class="{ 'vic-active': active(j) }">{{ fmt(v,5) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="cube-math">
        <template v-if="term === 'inv'">
          <code>({{ fmt(a[coordinate],5) }} − ({{ fmt(b[coordinate],5) }}))² ≈ {{ fmt(diffs[coordinate],7) }}</code>
          <code>{{ fmt(sum(diffs),7) }} ÷ {{ dims.length }} ≈ {{ fmt(mean(diffs),7) }}</code>
        </template>
        <template v-else-if="term === 'var'">
          <code>μ ≈ {{ fmt(means[coordinate] * count, 5) }} ÷ {{ count }} ≈ {{ fmt(means[coordinate], 5) }}</code>
          <code>σ ≈ √({{ fmt(variance,6) }} + 0.0001) ≈ {{ fmt(sd,5) }}</code>
          <code>max(0, 1 − σ) ≈ {{ fmt(Math.max(0,1-sd),5) }}</code>
        </template>
        <template v-else>
          <p>{{ t('detail.vicCovariance') }}</p>
          <code>C[{{ dims[coordinate] }}, {{ dims[paired] }}] ≈ {{ fmt(sum(products),6) }} ÷ ({{ count }} − 1) ≈ {{ fmt(pairValue,6) }}</code>
          <code>{{ diagonal ? t('detail.vic.diagonal') : '(' + fmt(pairValue,6) + ')² ≈ ' + fmt(penalty,7) }}</code>
        </template>
      </div>
    </details>
  </section>
</template>
