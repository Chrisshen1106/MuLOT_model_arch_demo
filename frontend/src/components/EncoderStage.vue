<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ChevronDown, Layers } from '@lucide/vue'
import SignatureTile from './SignatureTile.vue'
import FeatureCube from './FeatureCube.vue'
import FlowLink from './FlowLink.vue'
import ConvolutionScan from './ConvolutionScan.vue'
import recording from '../assets/convolutions.json'
import '../convolution.css'
import { fmt } from '../lesson'
import { deepBranch, inputField } from '../receptive-field'

const props = defineProps({
  training: { type: Object, required: true }, source: String, capture: String, inputShape: Array,
})
const { t } = useI18n()
// Receptive fields refer to the full block, including any pooling.
const layers = [
  { id: 'conv1', label: 'Conv1', start: 6.5, stride: 2, field: 13 },
  { id: 'conv2', label: 'Conv2', start: 8.5, stride: 4, field: 25 },
  { id: 'conv3', label: 'Conv3', start: 8.5, stride: 4, field: 33 },
  { id: 'conv4', label: 'Conv4', start: 8.5, stride: 4, field: 41 },
  { id: 'conv2f', label: 'Conv2f', start: 12.5, stride: 8, field: 33 },
  { id: 'conv3f', label: 'Conv3f', start: 12.5, stride: 8, field: 41 },
  { id: 'conv51', label: 'Conv5G', ...deepBranch },
  { id: 'conv52', label: 'Conv5R', ...deepBranch },
]
const layer = ref(layers[0])
const speed = ref(1)
const scan = computed(() => recording.layers[layer.value.id])
const parent = computed(() => layers.find(item => item.id === scan.value.parent))
const location = ref({ x: .44, y: .47 })
const data = computed(() => props.training.layers[layer.value.id])
const dimensions = computed(() => ({ w: data.value.shape[3], h: data.value.shape[2] }))
const cell = computed(() => {
  const { w, h } = dimensions.value
  return { x: Math.min(w - 1, Math.floor(location.value.x * w)), y: Math.min(h - 1, Math.floor(location.value.y * h)) }
})
const field = computed(() => inputField(cell.value, layer.value, props.training.layers.conv1.shape))
const strength = computed(() => data.value.spatial[cell.value.y * dimensions.value.w + cell.value.x])

function selectCell(point) {
  const { w, h } = dimensions.value
  location.value = { x: (point.x + .5) / w, y: (point.y + .5) / h }
}
</script>

<template>
  <section class="encoder-evidence">
    <div class="layer-buttons" role="group" :aria-label="t('arch.mff.pickLayer')">
      <button v-for="item in layers" :key="item.id" type="button" :aria-pressed="item.id === layer.id"
        @click="layer = item">{{ item.label }}</button>
    </div>
    <ConvolutionScan v-if="recording.capture === capture" :key="layer.id" v-model:speed="speed" :scan="scan" :label="layer.label"
      :parent="recording.layers[scan.parent]" :parent-label="parent?.label" :source="source"
      :input-shape="parent ? training.layers[scan.parent].shape.slice(1) : inputShape" :output-shape="data.shape.slice(1)" />
    <details class="math-details" :open="recording.capture !== capture">
      <summary><Layers :size="17" />{{ t('arch.mff.inspect', { layer: layer.label }) }}<ChevronDown :size="16" /></summary>
      <div class="stack encoder-inspector">
        <div class="encoder-compare">
          <h3 class="encoder-input-label">{{ t('arch.mff.scan') }}</h3>
          <div class="mapped-signature encoder-input">
            <SignatureTile :src="source" :ink="training.batch[0].aInk" :label="t('arch.mff.scan')" />
            <span class="receptive-box" :style="field.style" aria-hidden="true" />
          </div>
          <FlowLink class="encoder-arrow" />
          <div class="encoder-output-label">
            <h3>{{ t('arch.mff.map', { layer: layer.label }) }}</h3>
            <small>{{ t('arch.mff.grid', { height: dimensions.h, width: dimensions.w, count: data.shape[1] }) }}</small>
          </div>
          <FeatureCube class="encoder-output" :values="data.spatial" :columns="dimensions.w" :rows="dimensions.h" :channels="data.shape[1]"
            :cell="cell" interactive :label="t('arch.mff.map', { layer: layer.label })" @select="selectCell" />
        </div>
        <dl class="encoder-readout" aria-live="polite">
          <div><dt>{{ t('arch.mff.field') }}</dt><dd>{{ t('arch.mff.size', { height: field.height, width: field.width }) }}</dd></div>
          <div><dt>{{ t('arch.mff.cell') }}</dt><dd>{{ t('arch.mff.location', { row: cell.y + 1, column: cell.x + 1 }) }}</dd></div>
          <div><dt>{{ t('arch.mff.strength') }}</dt><dd>{{ fmt(strength, 3) }}</dd></div>
        </dl>
      </div>
      <p class="figure-note">{{ t('arch.mff.how') }}</p>
    </details>
  </section>
</template>
