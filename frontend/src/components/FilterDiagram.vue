<script setup>
import { computed, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { fmt } from '../lesson'

const props = defineProps({
  input: Object, output: Object, source: String, inputLabel: String,
  scan: Object, cell: Object, value: Number,
})
const emit = defineEmits(['seek'])
const { t } = useI18n()
const { input, output, scan } = props
const { kernel, padding, stride } = scan
const diagram = ref()
const sourceMap = ref()
const sample = ref()
const weights = ref()
const filter = ref()
const result = ref()
const layout = shallowRef()
let observer

const patch = computed(() => ({
  x: props.cell.x * stride - padding,
  y: props.cell.y * stride - padding,
}))
const percent = n => n * 100 + '%'
const windowStyle = computed(() => ({
  left: percent(patch.value.x / input.width), top: percent(patch.value.y / input.height),
  width: percent(kernel / input.width), height: percent(kernel / input.height),
}))
const marker = computed(() => ({
  left: percent((props.cell.x + .5) / output.width), top: percent((props.cell.y + .5) / output.height),
  width: percent(1 / output.width), height: percent(1 / output.height),
}))
const unscanned = computed(() => {
  const row = percent(props.cell.y / output.height)
  const bottom = percent((props.cell.y + 1) / output.height)
  const col = percent((props.cell.x + 1) / output.width)
  return { clipPath: 'polygon(' + col + ' ' + row + ', 100% ' + row + ', 100% 100%, 0 100%, 0 ' + bottom + ', ' + col + ' ' + bottom + ')' }
})

// Cache the canvas geometry only when the diagram changes size, never during a sweep.
function measure() {
  const root = diagram.value.getBoundingClientRect()
  function box(canvas) {
    const { x, y, width, height } = canvas.getBoundingClientRect()
    return { x: x - root.x, y: y - root.y, width, height }
  }
  layout.value = [sourceMap, sample, weights, result].map(el => box(el.value))
}
const guides = computed(() => {
  if (!layout.value) return []
  const [src, tile, mask, dst] = layout.value
  const below = tile.y >= src.y + src.height
  const x = src.x + src.width * patch.value.x / input.width
  const y = src.y + src.height * patch.value.y / input.height
  const right = x + src.width * kernel / input.width
  const bottom = y + src.height * kernel / input.height
  const u = dst.x + dst.width * (props.cell.x + .5) / output.width
  const v = dst.y + dst.height * (props.cell.y + .5) / output.height
  const first = below
    ? [x, bottom, tile.x, tile.y, tile.x + tile.width, tile.y, right, bottom]
    : [right, y, tile.x, tile.y, tile.x, tile.y + tile.height, right, bottom]
  const second = below
    ? [mask.x, mask.y, u, v, u, v, mask.x + mask.width, mask.y]
    : [mask.x + mask.width, mask.y, u, v, u, v, mask.x + mask.width, mask.y + mask.height]
  return [first, second].map(([a,b,c,d,e,f,g,h]) => ({
    area: [a,b,c,d,e,f,g,h].join(' '),
    lines: 'M' + [a,b,c,d] + 'M' + [g,h,e,f],
  }))
})

// Higher activations use darker ink. The weight grid uses opposite hues around zero.
function paint(canvas, values, signed = false) {
  const ctx = canvas.getContext('2d')
  const pixels = ctx.createImageData(canvas.width, canvas.height)
  const lo = Math.min(...values), hi = Math.max(...values)
  const peak = Math.max(Math.abs(lo), Math.abs(hi), 1e-8)
  const paper = [247, 251, 247]
  for (const [i, value] of values.entries()) {
    const ink = signed && value < 0 ? [199, 78, 30] : [8, 79, 89]
    const amount = signed ? Math.abs(value) / peak : (value - lo) / (hi - lo || 1)
    const intensity = amount ** (signed ? .7 : .85)
    for (let c = 0; c < 3; c++) pixels.data[4 * i + c] = paper[c] + intensity * (ink[c] - paper[c])
    pixels.data[4 * i + 3] = 255
  }
  ctx.putImageData(pixels, 0, 0)
}

function drawSample() {
  const ctx = sample.value.getContext('2d')
  // Areas outside the input represent zero padding.
  ctx.fillStyle = '#dacfbf'
  ctx.fillRect(0, 0, kernel, kernel)
  ctx.drawImage(sourceMap.value, -patch.value.x, -patch.value.y)
}

function choose(event, isInput) {
  const rect = event.currentTarget.getBoundingClientRect()
  function coordinate(position, size, count) {
    const i = isInput ? Math.round((position * size + padding - kernel / 2) / stride) : Math.floor(position * count)
    return Math.min(count - 1, Math.max(0, i))
  }
  const x = coordinate((event.clientX - rect.left) / rect.width, input.width, output.width)
  const y = coordinate((event.clientY - rect.top) / rect.height, input.height, output.height)
  emit('seek', y * output.width + x)
}

onMounted(() => {
  paint(result.value, output.values)
  paint(weights.value, scan.weights, true)
  filter.value.getContext('2d').drawImage(weights.value, 0, 0)
  if (input.values) {
    paint(sourceMap.value, input.values)
    drawSample()
  } else {
    const image = new Image()
    image.onload = () => {
      if (!sourceMap.value) return
      sourceMap.value.getContext('2d').drawImage(image, 0, 0)
      drawSample()
    }
    image.src = props.source
  }
  observer = new ResizeObserver(measure)
  observer.observe(diagram.value)
})
watch(patch, drawSample)
onUnmounted(() => observer.disconnect())
</script>

<template>
  <div ref="diagram" class="scan-diagram" :style="{ '--cell': 100 / kernel + '%' }">
    <figure class="scan-source">
      <div class="scan-map" :class="{ 'scan-stack': input.values }" @click="choose($event, true)">
        <canvas ref="sourceMap" :width="input.width" :height="input.height" :aria-label="inputLabel" role="img" />
        <div class="scan-window scan-grid" :style="windowStyle">
          <canvas ref="filter" :width="kernel" :height="kernel" aria-hidden="true" />
        </div>
      </div>
      <figcaption>{{ inputLabel }}</figcaption>
    </figure>
    <div class="scan-lens">
      <figure>
        <div class="scan-grid"><canvas ref="sample" :width="kernel" :height="kernel" /></div>
        <figcaption>{{ t('arch.mff.patch') }}</figcaption>
      </figure>
      <span aria-hidden="true">×</span>
      <figure>
        <div class="scan-grid"><canvas ref="weights" :width="kernel" :height="kernel" /></div>
        <figcaption><span class="scan-sign">−</span>{{ t('arch.mff.weights') }}<span class="scan-sign">+</span></figcaption>
      </figure>
    </div>
    <figure class="scan-target">
      <div class="scan-map scan-stack" @click="choose($event, false)">
        <canvas ref="result" :width="output.width" :height="output.height" role="img" :aria-label="'Filter ' + scan.channel" />
        <div class="scan-mask" :style="unscanned" />
        <div class="scan-marker" :style="marker" />
      </div>
      <figcaption>Filter {{ scan.channel }} <code>{{ fmt(value, 3) }}</code></figcaption>
    </figure>
    <svg aria-hidden="true" class="scan-guides">
      <g v-for="(guide, i) in guides" :key="i">
        <polygon :points="guide.area" />
        <path :d="guide.lines" />
      </g>
    </svg>
  </div>
</template>
