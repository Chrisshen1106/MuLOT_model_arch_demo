<script setup>
import { computed, ref, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  values: { type: Array, required: true },
  peak: { type: Number, required: true },
  cell: { type: Number, required: true },
})
const { t } = useI18n()
const surface = ref()
const height = 34, width = 51

// Each pixel shows the RMS across Conv3 channels, with a shared scale for both views.
watchEffect(() => {
  if (!surface.value) return
  const ctx = surface.value.getContext('2d')
  const pixels = ctx.createImageData(width, height)
  props.values.forEach((value, i) => {
    const v = value / props.peak
    pixels.data.set([252 - 116 * v, 249 - 195 * v, 236 - 201 * v, 255], i * 4)
  })
  ctx.putImageData(pixels, 0, 0)
})

// Show the corresponding adaptive pooling window in 34 × 51 spatial coordinates.
function bounds(index, count, size) {
  const start = Math.floor(index * size / count)
  const end = Math.ceil((index + 1) * size / count)
  return [start / size * 100 + '%', (end - start) / size * 100 + '%']
}
const region = computed(() => {
  const [left, widthPct] = bounds(props.cell % 8, 8, width)
  const [top, heightPct] = bounds(Math.floor(props.cell / 8), 4, height)
  return { left, top, width: widthPct, height: heightPct }
})
</script>

<template>
  <div class="conv3-tile">
    <canvas ref="surface" :width="width" :height="height" role="img" :aria-label="t('featureEnergy')" />
    <i :style="region" />
  </div>
</template>

<style scoped>
.conv3-tile { position: relative; width: 100%; aspect-ratio: 51/34; }
canvas { width: 100%; height: 100%; display: block; image-rendering: pixelated; border-radius: 2px; }
i { position: absolute; border: 2px solid var(--cell-color); box-shadow: 0 0 0 1px #fff, inset 0 0 0 1px #fff; }
</style>
