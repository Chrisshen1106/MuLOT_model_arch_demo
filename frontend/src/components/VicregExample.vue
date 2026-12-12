<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'
const props = defineProps({
  training: { type: Object, required: true }, images: { type: Object, required: true },
  batchShape: { type: Array, required: true }, signatureNote: { type: String, required: true }, heldOut: Boolean,
})
const { t, n } = useI18n()
const term = ref('inv')
const sample = ref(0)
const coordinate = ref(0)
const paired = ref(1)
const terms = [['inv','invariance'], ['var','variance'], ['cov','covariance']]
const demo = computed(() => props.training.vicreg.demo)
const sampleCount = computed(() => demo.value.samples.length)
const a = computed(() => demo.value.a[sample.value])
const b = computed(() => demo.value.b[sample.value])
const diffs = computed(() => a.value.map((v,i)=>(v-b.value[i])**2))
const shots = computed(() => demo.value.samples.map(i=>props.training.batch[i]))
const mean = xs => xs.reduce((s,v)=>s+v,0)/xs.length
const means = computed(() => demo.value.dimensions.map((_,i)=>mean(demo.value.a.map(row=>row[i]))))
const variances = computed(() => means.value.map((m,i)=>mean(demo.value.a.map(row=>(row[i]-m)**2))))
const cov = computed(() => means.value.map((mi,i)=>means.value.map((mj,j)=>
  demo.value.a.reduce((s,row)=>s+(row[i]-mi)*(row[j]-mj),0)/(demo.value.a.length-1))))
const sd = computed(() => Math.sqrt(variances.value[coordinate.value]+.0001))
const sampleLabel = index => props.heldOut ? t('sample', { n: index + 1 }) : shots.value[index].writer
function selectTerm(key) { term.value=key; coordinate.value=0; paired.value=1 }
</script>

<template>
  <section class="visual stack vic-five">
    <section class="vic-input mini-card">
      <h3>{{ t('figure.vicregGlobal') }}</h3>
      <p>{{ t('figure.vicregBatch', { count: batchShape[0], views: batchShape[0] * 2 }) }}</p>
      <code>{{ batchShape[0] * 2 }} × {{ n(batchShape[2]) }} → {{ batchShape[0] * 2 }} × 256 → {{ batchShape[0] * 2 }} × 128</code>
      <p>{{ t('lab.intro.vicreg') }}</p>
    </section>
    <p class="figure-note">{{ signatureNote }}</p>
    <p>{{ t(heldOut ? 'detail.vicSmall' : 'lab.vicSmall', { count: sampleCount }) }}</p>
    <div class="segmented" :aria-label="t('figure.names.vicreg')">
      <button v-for="[key,label] in terms" :key="key" type="button" :aria-pressed="term === key" @click="selectTerm(key)">{{ t(label) }}</button>
    </div>
    <template v-if="term === 'inv'">
      <p>{{ t('lab.vicInv') }}</p>
      <div class="vic-sample-buttons">
        <button v-for="(shot,i) in shots" :key="shot.key" type="button" :aria-pressed="sample===i" @click="sample=i">
          {{ sampleLabel(i) }}
        </button>
      </div>
      <div class="columns evidence-samples">
        <figure v-for="(letter,i) in ['a','b']" :key="letter">
          <SignatureTile :src="images[shots[sample].key + letter]" :ink="i ? shots[sample].bInk : shots[sample].aInk" :label="t(i ? 'viewB' : 'viewA')" />
          <figcaption>{{ t(i ? 'viewB' : 'viewA') }}</figcaption>
        </figure>
      </div>
      <div class="responsive-table"><table class="vic-table">
        <thead><tr><th>{{ t('dimension') }}</th><th v-for="(dim,j) in demo.dimensions" :key="dim"><button :aria-pressed="coordinate===j" @click="coordinate=j">d{{ dim }}</button></th></tr></thead>
        <tbody><tr v-for="(values,i) in [a,b,diffs]" :key="i"><th>{{ ['A','B','(A − B)²'][i] }}</th>
          <td v-for="(v,j) in values" :key="j" :class="{ 'vic-active': coordinate===j }">{{ fmt(v,5) }}</td></tr></tbody>
      </table></div>
      <div class="cube-math"><div><strong>(A − B)²</strong><code>({{ fmt(a[coordinate],5) }} − {{ fmt(b[coordinate],5) }})² ≈ {{ fmt(diffs[coordinate],7) }}</code></div>
        <div><strong>{{ t('lab.vicFiveMean') }}</strong><code>{{ fmt(diffs.reduce((s,v)=>s+v,0),7) }} ÷ 5 ≈ {{ fmt(mean(diffs),7) }}</code></div></div>
    </template>
    <template v-else>
      <p>{{ t(term === 'var' ? 'detail.vicVariance' : 'detail.vicCovariance', { count: sampleCount }) }}</p>
      <div class="responsive-table"><table class="vic-table">
        <thead><tr><th>{{ t('viewA') }}</th><th v-for="(dim,j) in demo.dimensions" :key="dim"><button :aria-pressed="coordinate===j || term==='cov' && paired===j" @click="coordinate=j">d{{ dim }}</button></th></tr></thead>
        <tbody><tr v-for="(row,i) in demo.a" :key="i">
          <th scope="row">
            <div class="vic-sample">
              <SignatureTile :src="images[shots[i].key + 'a']" :ink="shots[i].aInk" :label="`${sampleLabel(i)} · ${t('viewA')}`" />
              <span>{{ sampleLabel(i) }}</span>
            </div>
          </th>
          <td v-for="(v,j) in row" :key="j" :class="{ 'vic-active': coordinate===j || term==='cov' && paired===j }">{{ fmt(v,4) }}</td>
        </tr></tbody>
      </table></div>
      <div v-if="term==='var'" class="cube-math">
        <div><strong>μ</strong><code>{{ fmt(means[coordinate] * sampleCount, 5) }} ÷ {{ sampleCount }} ≈ {{ fmt(means[coordinate], 5) }}</code></div>
        <div><strong>σ</strong><code>√({{ fmt(variances[coordinate],6) }} + 0.0001) ≈ {{ fmt(sd,5) }}</code></div>
        <div><strong>max(0, 1 − σ)</strong><code>{{ fmt(Math.max(0,1-sd),5) }}</code></div>
      </div>
      <template v-else>
        <div class="responsive-table"><table class="vic-table covariance-five">
          <thead><tr><th>C</th><th v-for="dim in demo.dimensions" :key="dim">d{{ dim }}</th></tr></thead>
          <tbody><tr v-for="(row,i) in cov" :key="i"><th>d{{ demo.dimensions[i] }}</th>
            <td v-for="(v,j) in row" :key="j"><button :aria-label="'C('+(i+1)+','+(j+1)+')'"
              :aria-pressed="coordinate===i && paired===j" @click="coordinate=i; paired=j">{{ fmt(v,4) }}</button></td></tr></tbody>
        </table></div>
        <div class="cube-math"><div><strong>C[{{ demo.dimensions[coordinate] }}, {{ demo.dimensions[paired] }}]</strong>
          <code>{{ fmt(cov[coordinate][paired] * (sampleCount - 1), 6) }} ÷ ({{ sampleCount }} − 1) ≈ {{ fmt(cov[coordinate][paired], 6) }}</code></div>
          <div><strong>{{ t('lab.cellPenalty') }}</strong><code>{{ coordinate===paired ? '0' : fmt(cov[coordinate][paired] ** 2,7) }}</code></div></div>
      </template>
    </template>
    <p class="figure-note">{{ t(heldOut ? 'detail.vicFullExample' : 'lab.usedInBatch', { count: sampleCount }) }} ·
      {{ t(terms.find(item=>item[0]===term)[1]) }} <code>{{ fmt(training.vicreg[term],6) }}</code></p>
  </section>
</template>

<style scoped>
.vic-input { display: grid; gap: 6px; background: #f3f6ed; }
.vic-input h3 { font-size: 1.06rem; color: #305840; }
.vic-input code { width: fit-content; padding: 4px 7px; background: #e6eee2; font-size: clamp(.76rem, 2.7vw, 1rem); }
.vic-sample { display: grid; justify-items: start; gap: 3px; text-align: left; }
.vic-sample :deep(.signature-tile) { width: 80px; height: 55px; border: 1px solid #e4e9e0; }
</style>
