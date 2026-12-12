<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'
import FeatureCube from './FeatureCube.vue'
import FlowLink from './FlowLink.vue'
import { fmt } from '../lesson'

const props = defineProps({
  training: { type: Object, required: true }, source: String, progress: Number, playing: Boolean,
})
const emit = defineEmits(['interrupt'])
const { t } = useI18n()
// Input-space center, stride and theoretical receptive field of each convolutional path.
const layers = [
  { id: 'conv1', label: 'Conv1', start: 6.5, stride: 2, field: 13 },
  { id: 'conv2', label: 'Conv2', start: 8.5, stride: 4, field: 25 },
  { id: 'conv3', label: 'Conv3', start: 8.5, stride: 4, field: 33 },
  { id: 'conv4', label: 'Conv4', start: 8.5, stride: 4, field: 41 },
  { id: 'conv2f', label: 'Conv2f', start: 12.5, stride: 8, field: 33 },
  { id: 'conv3f', label: 'Conv3f', start: 12.5, stride: 8, field: 41 },
  { id: 'conv51', label: 'Conv5G', start: 12.5, stride: 8, field: 57 },
  { id: 'conv52', label: 'Conv5R', start: 12.5, stride: 8, field: 57 },
]
const layerIndex = ref(0)
const location = ref({ x: .44, y: .47 })
const layer = computed(() => layers[layerIndex.value])
const data = computed(() => props.training.layers[layer.value.id])
const dimensions = computed(() => ({ w: data.value.shape[3], h: data.value.shape[2] }))
const cell = computed(() => {
  const { w, h } = dimensions.value
  return { x: Math.min(w - 1, Math.floor(location.value.x * w)), y: Math.min(h - 1, Math.floor(location.value.y * h)) }
})
const fieldStyle = computed(() => {
  const { start, stride, field } = layer.value
  const x = start + cell.value.x * stride
  const y = start + cell.value.y * stride
  const left = Math.max(0, x - field / 2)
  const top = Math.max(0, y - field / 2)
  return {
    left: left / 220 * 100 + '%', top: top / 150 * 100 + '%',
    width: (Math.min(220, x + field / 2) - left) / 220 * 100 + '%',
    height: (Math.min(150, y + field / 2) - top) / 150 * 100 + '%',
  }
})
const strength = computed(() => data.value.spatial[cell.value.y * dimensions.value.w + cell.value.x])

function chooseLayer(index) {
  layerIndex.value = index
  emit('interrupt')
}

function selectCell(point) {
  const { w, h } = dimensions.value
  location.value = { x: (point.x + .5) / w, y: (point.y + .5) / h }
  emit('interrupt')
}

watch(() => props.progress, (progress) => {
  if (props.playing) layerIndex.value = Math.min(layers.length - 1, Math.floor(progress * layers.length))
})
</script>

<template>
  <div class="visual stack encoder-evidence">
    <div class="control-line"><strong>{{ t('arch.mff.pickLayer') }}</strong></div>
    <div class="layer-buttons">
      <button v-for="(item, index) in layers" :key="item.id" type="button" :aria-pressed="index === layerIndex"
        @click="chooseLayer(index)">{{ item.label }}</button>
    </div>
    <div class="encoder-compare">
      <h3 class="encoder-input-label">{{ t('arch.mff.scan') }}</h3>
      <div class="mapped-signature encoder-input">
        <SignatureTile :src="source" :ink="training.batch[0].aInk" :label="t('arch.mff.scan')" />
        <span class="receptive-box" :style="fieldStyle" aria-hidden="true" />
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
      <div><dt>{{ t('arch.mff.field') }}</dt><dd>{{ t('arch.mff.size', { pixels: layer.field }) }}</dd></div>
      <div><dt>{{ t('arch.mff.cell') }}</dt><dd>{{ t('arch.mff.location', { row: cell.y + 1, column: cell.x + 1 }) }}</dd></div>
      <div><dt>{{ t('arch.mff.strength') }}</dt><dd>{{ fmt(strength, 3) }}</dd></div>
    </dl>
    <p class="figure-note">{{ t('arch.mff.how') }}</p>
  </div>
</template>
