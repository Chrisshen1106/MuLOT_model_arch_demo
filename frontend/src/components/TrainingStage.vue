<script setup>
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowDown, ArrowUpRight, PenLine, ShieldCheck } from '@lucide/vue'
import SignatureTile from './SignatureTile.vue'
import HeatGrid from './HeatGrid.vue'
import ClassifierProjection from './ClassifierProjection.vue'
import FeatureUpdate from './FeatureUpdate.vue'
import TransportLab from './TransportLab.vue'
import localFeatures from '../assets/local-features.json'
import FlowLink from './FlowLink.vue'
import AffineStage from './AffineStage.vue'
import CotupletStage from './CotupletStage.vue'
import GaussianNeighbors from './GaussianNeighbors.vue'
import WorkedPlot from './WorkedPlot.vue'
import { fmt, pct } from '../lesson'

const EncoderStage = defineAsyncComponent(() => import('./EncoderStage.vue'))

const props = defineProps({
  stage: { type: String, required: true },
  trace: { type: Object, required: true },
  images: { type: Object, required: true },
  head: String,
  affineIndex: { type: Number, default: 0 },
  progress: Number,
  playing: Boolean,
})
const emit = defineEmits(['interrupt', 'show-affine'])
const { t } = useI18n()
const selectedAffine = ref(props.affineIndex)
const localPair = ref(0)
const identityIndex = ref(0)
const forward = computed(() => props.trace.preview ?? props.trace.training)
const forwardSample = computed(() => forward.value.batch[0])
const lossIndex = ref(0)
const controls = { localPair, identityIndex }
const training = computed(() => props.trace.training)
const batch = computed(() => training.value.batch)
const lossKeys = ['cotuplet', 'name_ce', 'writer_ce', 'ssl', 'local']
const gradientNames = { conv1: 'MFF Conv1', local: 'Local OT', name: 'objective.name_ce', writer: 'objective.writer_ce', projector: 'VICReg' }
const phase = computed(() => props.playing || props.progress > 0 ? Math.min(3, Math.floor(props.progress * 4)) : 3)
const identityTrace = computed(() => props.trace.preview?.identity ? forward.value : training.value)
const identity = computed(() => identityTrace.value.identity[identityIndex.value])
const heldOutIdentity = computed(() => props.trace.preview?.identity != null)
const heldOutUpdate = computed(() => training.value.loss.heldOut)
const updateVector = computed(() => heldOutUpdate.value ?? training.value.loss.anchor)
const gaussian = computed(() => {
  const g = training.value.gaussian
  const noise = g.noise?.[0] ?? 0
  return { mean: g.mean[0], std: g.std[0], noise, clipped: Math.min(2, Math.max(-2, noise)), sample: g.sample[0] }
})

function select(target, index) {
  controls[target].value = index
  emit('interrupt')
}

const heldOutPairs = computed(() => props.trace.preview?.local)
const pair = computed(() => (heldOutPairs.value ?? training.value.local)[localPair.value])
const transportSides = computed(() => {
  if (heldOutPairs.value) {
    return pair.value.signatures.map((signature, index) => ({
      ...signature,
      features: localFeatures.capture === props.trace.capture ? localFeatures.signatures[signature.key] : undefined,
      src: props.images[signature.key],
      label: t(index === 0 ? 'detail.anchor' : localPair.value === 0 ? 'detail.sameName' : 'imitation'),
    }))
  }
  return [0, pair.value.sample].map((id, j) => ({
    label: j === 0 ? t('anchor') + ' · ' + batch.value[id].writer : t(localPair.value === 0 ? 'positive' : 'negative'),
    src: props.images[batch.value[id].key + 'a'],
    ink: pair.value.ink[j], mass: pair.value.mass[j], descriptors: pair.value.descriptors[j],
  }))
})

watch(() => props.progress, progress => {
  if (!props.playing) return
  if (props.stage === 'identity') identityIndex.value = Math.min(identityTrace.value.identity.length - 1, Math.floor(progress * identityTrace.value.identity.length))
})
</script>

<template>
  <div v-if="stage === 'batch'" class="visual stack">
    <section v-if="trace.preview" class="batch-demo">
      <h3>{{ t('detail.batch.demo') }}</h3>
      <div class="batch-demo-samples">
        <button v-for="(sample, index) in forward.batch" :key="sample.key" type="button"
          :aria-label="t('detail.batch.open', { n: index + 1 })" @click="emit('show-affine', index)">
          <SignatureTile :src="images[sample.key]" :ink="sample.ink" />
          <span>{{ t('sample', { n: index + 1 }) }}<ArrowUpRight :size="14" aria-hidden="true" /></span>
        </button>
      </div>
    </section>
    <section class="batch-record">
      <h3>{{ t('detail.batch.training') }}</h3>
      <div class="batch-equation">
        <div><b>8</b><span>{{ t('writer') }}</span></div><i>×</i>
        <div><b>2</b><span>{{ t('names') }}</span></div><i>×</i>
        <div><b>3</b><span>{{ t('samples') }}</span></div><i>=</i>
        <div class="equation-result"><b>48</b><span>{{ t('batchSize') }}</span></div>
      </div>
    </section>
  </div>

  <AffineStage v-else-if="stage === 'affine'" v-model="selectedAffine" :batch="forward.batch" :training-batch="batch"
    :images="images" :held-out="Boolean(trace.preview)" />

  <EncoderStage v-else-if="stage === 'encoder'" :training="forward" :source="images[forwardSample.key + 'a']"
    :capture="trace.capture" :input-shape="trace.data.dimensions" />

  <section v-else-if="stage === 'grca'" class="grca-summary">
    <i18n-t keypath="detail.grca.purpose" tag="p" scope="global">
      <template #global><var>V<sub>G</sub></var></template>
      <template #regional><var>V<sub>R</sub></var></template>
      <template #shape><strong>256 × 16 × 25</strong></template>
    </i18n-t>
    <p>{{ t('detail.grca.projection') }}</p>
    <dl class="grca-output">
      <div><dt>{{ t('detail.grca.global') }}</dt><dd>1 × 1,024</dd></div>
      <div><dt>{{ t('detail.grca.regional') }}</dt><dd>6 × 1,024</dd></div>
    </dl>
  </section>

  <div v-else-if="stage === 'identity'" class="visual stack">
    <ClassifierProjection v-if="head" :head="head" :branches="training.branches[1]"
      :dimensions="training.branches[2]" :result="identity[head]" />
    <strong>{{ t('arch.prediction') }}</strong>
    <div class="identity-relations" :class="{ 'held-out-identity': heldOutIdentity }">
      <button v-for="(item, index) in identityTrace.identity" :key="item.sample" type="button" class="mini-card"
        :aria-pressed="identityIndex === index" @click="select('identityIndex', index)">
        <SignatureTile :src="images[identityTrace.batch[item.sample].key]" :ink="identityTrace.batch[item.sample].ink" />
        <span v-if="heldOutIdentity">{{ t('sample', { n: index + 1 }) }}</span>
        <span v-else><b>{{ batch[item.sample].writer }}</b> / {{ batch[item.sample].name }}</span>
      </button>
    </div>
    <div :class="head ? 'stack' : 'columns'">
      <article v-for="key in head ? [head] : ['name', 'writer']" :key="key" class="mini-card identity-head">
        <div class="control-line"><strong>{{ t(key === 'name' ? 'writerName' : 'writerOnly') }}</strong><code>{{ identity[key].classes }}</code></div>
        <small v-if="heldOutIdentity">{{ t('detail.heldOutIdentity') }}</small>
        <small v-else>{{ t('target') }} <b>{{ identity[key].target }}</b> · {{ t('probability') }} <b>{{ pct(identity[key].probability) }}</b></small>
        <div v-for="candidate in identity[key].top" :key="candidate.label" class="probability-row">
          <code>{{ candidate.label }}</code><span><i :style="{ width: pct(candidate.p) }" /></span><code>{{ pct(candidate.p) }}</code>
        </div>
        <div v-if="!heldOutIdentity" class="cube-math">
          <div><strong>{{ t('lab.classScore') }}</strong><code>16 × {{ fmt(identity[key].cosine, 5) }} ≈ {{ fmt(identity[key].logit, 5) }}</code></div>
          <div><strong>{{ t('lab.formulaLoss') }}</strong><code>−0.9 ln({{ fmt(identity[key].probability, 6) }}) − 0.1 ×
            ({{ fmt(identity[key].meanLog, 5) }}) ≈ {{ fmt(identity[key].loss, 5) }}</code></div>
        </div>
      </article>
    </div>
  </div>

  <CotupletStage v-else-if="stage === 'cotuplet'" />

  <GaussianNeighbors v-else-if="stage === 'gaussian' && forward.neighbors" :neighbors="forward.neighbors"
    :source="images[forwardSample.key]" :ink="forwardSample.ink" />

  <div v-else-if="stage === 'gaussian'" class="visual stack">
    <p class="figure-note">{{ t('detail.gaussianTraining') }}</p>
    <p class="gaussian-epoch-note">{{ t('detail.gaussianSchedule') }}</p>
    <div class="flow-summary"><PenLine :size="20" /><strong>{{ t('donor') }} {{ training.gaussian.donor }}</strong>
      <code>{{ training.mining.fake.length }} / 8 {{ t('gaussian') }}</code></div>
    <div class="cube-math gaussian-live">
      <strong>{{ t('lab.coordinate', { n: 1 }) }}</strong>
      <WorkedPlot :plot="{ type: 'gaussian', sample: gaussian.clipped }" :progress="1" />
      <div aria-live="polite"><strong>ξ</strong><code>{{ fmt(gaussian.noise, 6) }} → {{ fmt(gaussian.clipped, 6) }}</code></div>
      <div aria-live="polite"><strong>μ + 0.15σξ</strong>
        <code>{{ fmt(gaussian.mean, 6) }} + 0.15 × {{ fmt(gaussian.std, 6) }} × ({{ fmt(gaussian.clipped, 6) }})
          ≈ {{ fmt(gaussian.sample, 6) }}</code></div>
    </div>
  </div>

  <div v-else-if="stage === 'local'" class="visual stack">
    <TransportLab :left="transportSides[0]" :right="transportSides[1]" :pair="pair" :spatial-weight="trace.solver?.spatialWeight" animate>
      <div class="segmented" role="group" :aria-label="t(heldOutPairs ? 'detail.localHeading' : 'realLocal')">
        <button type="button" :aria-pressed="localPair === 0" @click="select('localPair', 0)">{{ t(heldOutPairs ? 'detail.sameName' : 'positive') }}</button>
        <button type="button" :aria-pressed="localPair === 1" @click="select('localPair', 1)">{{ t(heldOutPairs ? 'imitation' : 'negative') }}</button>
      </div>
    </TransportLab>
    <p v-if="!heldOutPairs" class="quiet">{{ t('viewAverage') }}</p>
    <div v-if="!heldOutPairs" class="flow-summary"><ShieldCheck :size="20" /><strong>Local OT</strong>
      <code>{{ training.pairs.local_positive_pairs }} + {{ training.pairs.local_negative_pairs }} {{ t('realLocal') }}</code></div>
  </div>

  <div v-else-if="stage === 'update'" class="visual stack">
    <div class="loss-flow">
      <button v-for="(key, i) in lossKeys" :key="key" type="button" class="mini-card"
        :aria-pressed="lossIndex === i" @click="lossIndex = i">
        <small>{{ t('objective.' + key) }}</small>
        <strong>{{ fmt(training.loss.raw[key] * training.loss.weights[key], 5) }}</strong>
        <code>{{ fmt(training.loss.raw[key], 4) }} × {{ fmt(training.loss.weights[key], 2) }}</code>
      </button>
    </div>
    <div class="cube-math"><div><strong>{{ t('lab.lossToTotal') }}</strong><code>
      {{ fmt(training.loss.raw[lossKeys[lossIndex]], 6) }} × {{ fmt(training.loss.weights[lossKeys[lossIndex]], 2) }} ≈
      {{ fmt(training.loss.raw[lossKeys[lossIndex]] * training.loss.weights[lossKeys[lossIndex]], 6) }}</code></div></div>
    <div class="joint-loss" :class="{ 'stage-lit': phase >= 2 }">
      <ArrowDown :size="22" /><span>{{ t('totalLoss') }}</span><strong>{{ fmt(training.loss.total, 6) }}</strong>
    </div>
    <div class="gradient-chain">
      <template v-for="(label, index) in ['MFF / Local OT', t('adam'), t('backward'), 'L']" :key="index">
        <FlowLink v-if="index > 0" class="gradient-connector" :moving="playing && phase === 3" />
        <span>{{ label }}</span>
      </template>
    </div>
    <div class="mini-card responsive-table">
      <table>
        <thead><tr><th>{{ t('layer') }}</th><th>{{ t('gradient') }}</th><th>{{ t('update') }}</th></tr></thead>
        <tbody><tr v-for="(name, key) in gradientNames" :key="key"><th>{{ key === 'name' || key === 'writer' ? t(name) : name }}</th>
          <td>{{ training.loss.gradient[key].toExponential(3) }}</td><td>{{ training.loss.delta[key].toExponential(3) }}</td></tr></tbody>
      </table>
    </div>
    <div class="update-evidence" :class="{ 'grca-signature': heldOutUpdate }">
      <figure v-if="heldOutUpdate">
        <SignatureTile :src="images[forwardSample.key]" :ink="forwardSample.ink" :label="t('genuine')" />
        <figcaption>{{ t('detail.anchor') }}</figcaption>
      </figure>
      <FeatureUpdate :vector="updateVector" :held-out="Boolean(heldOutUpdate)" />
    </div>
  </div>
</template>
