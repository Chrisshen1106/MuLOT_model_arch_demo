<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowRight } from '@lucide/vue'
import GridPlayback from './GridPlayback.vue'
import FilterDiagram from './FilterDiagram.vue'

const props = defineProps({
  scan: Object, label: String, parent: Object, parentLabel: String,
  source: String, inputShape: Array, outputShape: Array,
})
const { t } = useI18n()
// A new scan mounts for each layer. Step through the convolution, before ReLU, BN or pooling.
const { kernel, stride, padding, pool, response } = props.scan
const [channels, height, width] = props.inputShape
const [filters, finalHeight, finalWidth] = props.outputShape
const convolved = size => Math.floor((size + 2 * padding - kernel) / stride) + 1
const input = { width, height, values: props.parent?.feature }
const output = { width: convolved(width), height: convolved(height), values: response }
const last = response.length - 1
const index = ref(0)
const cell = computed(() => ({ x: index.value % output.width, y: Math.floor(index.value / output.width) }))
const speed = defineModel('speed', { type: Number, required: true })
const playing = ref(true)

function seek(value) {
  playing.value = false
  index.value = value
}
</script>

<template>
  <div class="convolution-scan" :class="{ 'is-paused': !playing }">
    <div class="scan-headings">
      <div>
        <span>Input size</span>
        <strong>{{ height }} × {{ width }}</strong>
        <small>{{ t('arch.mff.channels', { count: channels }, channels) }}</small>
      </div>
      <div class="scan-kernel">
        <span>Kernel size</span>
        <strong>{{ kernel }} × {{ kernel }}</strong>
        <small>Stride {{ stride }} <i>·</i> Padding {{ padding }}</small>
      </div>
      <div>
        <span>Output size</span>
        <strong>{{ output.height }} × {{ output.width }}</strong>
        <small>{{ t('arch.mff.filters', { count: filters }) }}</small>
      </div>
    </div>

    <FilterDiagram :input="input" :output="output" :source="source" :scan="scan" :cell="cell"
      :input-label="parent ? parentLabel + ' · ' + t('lab.fusionChannel', { n: parent.channel }) : t('arch.mff.scan')"
      :value="response[index]" @seek="seek" />

    <GridPlayback v-model:index="index" v-model:playing="playing" v-model:speed="speed"
      :last="last" :columns="output.width" />

    <div class="scan-pipeline">
      <span>{{ label }}<b>{{ output.height }} × {{ output.width }}</b></span>
      <ArrowRight />
      <span>ReLU <i>+</i> BN</span>
      <template v-if="pool">
        <ArrowRight />
        <span>MaxPool<b>{{ pool.kernel }} × {{ pool.kernel }} · S{{ pool.stride }}</b></span>
      </template>
      <ArrowRight />
      <span>{{ t('arch.mff.blockOutput') }} <small>{{ t('arch.mff.order') }}</small><b>{{ finalHeight }} × {{ finalWidth }} × {{ filters }}</b></span>
    </div>
    <p class="scan-note">{{ t('arch.mff.guide', { stride }, stride) }} {{ t('arch.mff.' + (parent ? 'multi' : 'single'), { count: channels }) }}</p>
  </div>
</template>
