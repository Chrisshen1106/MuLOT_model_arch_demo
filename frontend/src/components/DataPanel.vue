<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'
const props = defineProps({ trace: { type: Object, required: true }, images: { type: Object, required: true } })
const emit = defineEmits(['batch'])
const { t, n } = useI18n()
const data = computed(() => props.trace.data)
const pairs = computed(() => props.trace.inference.results)
const trainShare = computed(() => 100 * data.value.trainWriters / data.value.writers)
const examples = computed(() => [pairs.value[0].query, pairs.value[1].query])
</script>

<template>
  <div class="dataset-panel">
    <div class="dataset-summary">
      <div><strong>{{ n(data.genuine + data.imitations) }}</strong><span>{{ t('signatures') }}</span></div>
      <div><strong>{{ data.writers }}</strong><span>{{ t('physicalWriters') }}</span></div>
      <div><strong>{{ data.names }}</strong><span>{{ t('namesTotal') }}</span></div>
    </div>
    <div class="dataset-layout">
      <section class="mini-card dataset-examples">
        <h3>{{ t('lab.dataLooks') }}</h3>
        <p>{{ t('lab.dataPerClass') }}</p>
        <div class="columns evidence-samples">
          <figure v-for="(sample, i) in examples" :key="sample.key">
            <SignatureTile :src="images[sample.key]" :ink="sample.ink" :label="t(i ? 'imitation' : 'genuine')" />
            <figcaption>{{ t(i ? 'imitation' : 'genuine') }} · {{ n(i ? data.imitations : data.genuine) }}</figcaption>
          </figure>
        </div>
      </section>
      <section class="mini-card dataset-split">
        <h3>{{ t('lab.splitByWriter') }}</h3>
        <div class="split-chart">
          <div class="writer-donut" :style="{ '--train-share': trainShare + '%' }" role="img"
            :aria-label="t('trainCohort') + ' ' + data.trainWriters + ', ' + t('testCohort') + ' ' + data.testWriters">
            <div><b>{{ data.writers }}</b><small>{{ t('physicalWriters') }}</small></div>
          </div>
          <dl class="split-legend">
            <div><dt><i />{{ t('trainCohort') }}</dt><dd>{{ data.trainWriters }} · {{ trainShare.toFixed(1) }}%</dd></div>
            <div><dt><i />{{ t('testCohort') }}</dt><dd>{{ data.testWriters }} · {{ (100 - trainShare).toFixed(1) }}%</dd></div>
          </dl>
        </div>
        <p>{{ t('lab.splitGenuine') }}</p>
      </section>
    </div>
    <button type="button" class="button button-outline" @click="emit('batch')">{{ t('lab.inspectBatch') }}</button>
  </div>
</template>
