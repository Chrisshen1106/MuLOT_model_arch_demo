<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { CircleCheck, CircleX, Scale } from '@lucide/vue'
import { fmt } from '../lesson'
import SignatureTile from './SignatureTile.vue'
import TransportLab from './TransportLab.vue'

const props = defineProps({
  stage: { type: String, required: true },
  trace: { type: Object, required: true },
  images: { type: Object, required: true },
  queryIndex: { type: Number, required: true },
  referenceIndex: { type: Number, required: true },
  threshold: { type: Number, required: true },
  progress: Number,
  playing: Boolean,
})
const emit = defineEmits(['update:queryIndex', 'update:referenceIndex', 'update:threshold'])
const { t } = useI18n()
const inference = computed(() => props.trace.inference)
const result = computed(() => inference.value.results[props.queryIndex])
const pair = computed(() => result.value.pairs[props.referenceIndex])
const reference = computed(() => {
  const ref = inference.value.references[props.referenceIndex]
  return { ...ref, src: props.images[ref.key], label: t('refN', { n: props.referenceIndex + 1 }) }
})
const query = computed(() => ({ ...result.value.query, src: props.images[result.value.query.key], label: t(result.value.kind) }))
const revealedCount = computed(() => props.playing ? Math.max(1, Math.ceil(props.progress * 12)) : 10)
const runningMean = computed(() => {
  const rows = result.value.pairs.slice(0, revealedCount.value)
  return rows.reduce((sum, row) => sum + row.score, 0) / rows.length
})
</script>

<template>
  <div class="visual stack">
    <div class="control-line query-control">
      <strong>{{ t('chooseQuery') }}</strong>
      <div class="segmented">
        <button v-for="(item, index) in inference.results" :key="item.kind" type="button" :aria-pressed="queryIndex === index"
          @click="emit('update:queryIndex', index)">{{ t(item.kind) }}</button>
      </div>
    </div>

    <template v-if="stage === 'enrollment'">
      <div class="three-columns numeric-cards">
        <div class="mini-card"><small>{{ t('enrollmentSize') }}</small><b>{{ inference.reserved }}</b></div>
        <div class="mini-card"><small>{{ t('selectedRefs') }}</small><b>{{ inference.references.length }}</b></div>
        <div class="mini-card"><small>{{ t('remainingQueries') }}</small><b>{{ inference.genuineQueries }}</b></div>
      </div>
      <div class="ref-grid">
        <button v-for="(item, index) in inference.references" :key="item.key" type="button"
          :aria-pressed="referenceIndex === index" :class="{ revealed: index < revealedCount }"
          @click="emit('update:referenceIndex', index)">
          <SignatureTile :src="images[item.key]" :ink="item.ink" />
          <span>{{ t('refN', { n: index + 1 }) }}</span>
        </button>
      </div>
      <div class="columns compare-signatures">
        <figure class="mini-card"><SignatureTile :src="reference.src" :ink="reference.ink" :label="reference.label" /><figcaption>{{ reference.label }}</figcaption></figure>
        <figure class="mini-card"><SignatureTile :src="query.src" :ink="query.ink" :label="query.label" /><figcaption>{{ t('query') }} · {{ query.label }}</figcaption></figure>
      </div>
    </template>

    <template v-else-if="stage === 'match'">
      <label class="ref-select-line"><span>{{ t('chooseRef') }}</span>
        <select :value="referenceIndex" @change="emit('update:referenceIndex', Number($event.target.value))">
          <option v-for="(_, index) in inference.references" :key="index" :value="index">{{ t('refN', { n: index + 1 }) }}</option>
        </select>
      </label>
      <div class="three-columns numeric-cards fusion-cards">
        <div class="mini-card"><small>{{ t('rawGlobal') }} · 75%</small><b>{{ fmt(pair.global) }}</b><code>z_g = {{ fmt(pair.zGlobal) }}</code></div>
        <div class="mini-card"><small>{{ t('localDistance') }} · 25%</small><b>{{ fmt(pair.local) }}</b><code>z_l = {{ fmt(pair.zLocal) }}</code></div>
        <div class="mini-card"><small>{{ t('pairScore') }}</small><b>{{ fmt(pair.score) }}</b><code>0.75 z_g + 0.25 z_l</code></div>
      </div>
      <div class="fusion-strip" aria-label="75% MFF, 25% Local OT"><span>75% MFF</span><span>25% Local OT</span></div>
      <TransportLab :left="reference" :right="query" :pair="pair" />
      <div class="flow-summary">
        <Scale :size="18" /><strong>{{ t('normalized') }}</strong>
        <code>μ⁺ {{ inference.positive.map(v => fmt(v, 3)).join(' / ') }} · μ⁻ {{ inference.negative.map(v => fmt(v, 3)).join(' / ') }}</code>
      </div>
    </template>

    <template v-else>
      <div class="columns result-options">
        <button v-for="(item, i) in inference.results" :key="item.kind" type="button" :aria-pressed="queryIndex === i"
          class="mini-card" @click="emit('update:queryIndex', i)">
          <span>{{ t(item.kind) }}</span><b>{{ fmt(item.mean, 5) }}</b>
          <span class="result-status" :class="{ rejected: item.mean >= threshold }">
            <CircleCheck v-if="item.mean < threshold" :size="16" /><CircleX v-else :size="16" />
            {{ t(item.mean < threshold ? 'accept' : 'reject') }}
          </span>
        </button>
      </div>
      <div class="mini-card threshold-control">
        <label for="threshold">{{ t('threshold') }}</label><output for="threshold">{{ fmt(threshold, 2) }}</output>
        <input id="threshold" type="range" min="-0.25" max="1" step="0.01" :value="threshold"
          @input="emit('update:threshold', Number($event.target.value))" />
        <p>{{ t('thresholdNote') }}</p>
      </div>
      <div class="mini-card responsive-table">
        <table>
          <thead><tr><th>{{ t('tableRef') }}</th><th>{{ t('rawGlobal') }}</th><th>{{ t('localDistance') }}</th><th>{{ t('pairScore') }}</th></tr></thead>
          <tbody>
            <tr v-for="(item, index) in result.pairs" :key="index" :class="{ 'unrevealed-row': index >= revealedCount }">
              <th>{{ t('refN', { n: index + 1 }) }}</th><td>{{ fmt(item.global) }}</td><td>{{ fmt(item.local) }}</td><td>{{ fmt(item.score) }}</td>
            </tr>
          </tbody>
          <tfoot><tr><th colspan="3">{{ t('trialScore') }} <span v-if="revealedCount < 10" class="mono">({{ revealedCount }}/10)</span></th>
            <td>{{ fmt(runningMean, 5) }}</td></tr></tfoot>
        </table>
      </div>
    </template>
  </div>
</template>
