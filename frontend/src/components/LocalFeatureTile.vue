<script setup>
import { computed, ref, watchEffect } from 'vue'

const props = defineProps({
  features: { type: Object, required: true },
  mode: { type: String, required: true },
  ranges: { type: Object, required: true },
  src: String, label: String,
})
const surface = ref()
const previous = ref()
const parent = computed(() => ({ head: 'conv3', tokens: 'head' })[props.mode])

// Each descriptor occupies one grid cell. Lay out its 64 coordinates in row order.
function paint(canvas, layer) {
  const tokens = layer === 'tokens'
  const width = tokens ? 64 : 51
  const height = tokens ? 32 : 34
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  const pixels = ctx.createImageData(width, height)
  const values = props.features[layer]
  const low = [252, 249, 236]
  const high = layer === 'conv3' ? [136, 54, 35] : [12, 83, 99]
  const range = props.ranges[layer]
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const index = y * width + x
      const value = tokens ? values[Math.floor(y / 8) * 8 + Math.floor(x / 8)][(y % 8) * 8 + x % 8] : values[index]
      const end = value < 0 ? [176, 71, 26] : high
      const strength = (Math.abs(value) / range) ** (tokens ? .7 : .9)
      for (let c = 0; c < 3; c++) pixels.data[index * 4 + c] = low[c] + (end[c] - low[c]) * strength
      pixels.data[index * 4 + 3] = 255
    }
  }
  ctx.putImageData(pixels, 0, 0)
}

watchEffect(() => {
  if (surface.value) paint(surface.value, props.mode)
  if (previous.value && parent.value) paint(previous.value, parent.value)
}, { flush: 'post' })
</script>

<template>
  <div class="local-tile" role="img" :aria-label="label">
    <canvas v-if="parent" ref="previous" />
    <img v-else :src="src" alt="" />
    <canvas ref="surface" class="revealed" />
  </div>
</template>

<style scoped>
.local-tile, .local-tile > * { position: absolute; inset: 0; width: 100%; height: 100%; }
.local-tile canvas { image-rendering: pixelated; }
.in-motion .revealed { animation: expose-map 1.65s cubic-bezier(.32, 0, .24, 1) both; }
.in-motion .local-tile::after {
  content: ''; position: absolute; inset: 0 auto 0 0; width: 2px; background: #fff9da;
  box-shadow: 0 0 7px #1c474e; animation: scan-edge 1.65s cubic-bezier(.32, 0, .24, 1) both;
}
.in-motion .revealed, .in-motion .local-tile::after { animation-play-state: var(--local-animation, running); }
@keyframes expose-map { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0); } }
@keyframes scan-edge { from { left: 0; } to { left: 100%; } }
</style>
