<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { fmt } from '../lesson'

const props = defineProps({
  values: { type: Array, required: true }, columns: { type: Number, required: true }, rows: { type: Number, required: true },
  cell: Object, label: { type: String, default: '' }, range: Number, signed: Boolean, interactive: Boolean,
  channels: { type: Number, default: 1 },
})
const emit = defineEmits(['select'])
const { t } = useI18n()
const canvas = ref()
// The projected depth is compressed so large channel stacks still fit the panel.
const depth = computed(() => props.channels > 1 ? 12 + 2.8 * Math.sqrt(props.channels) : 0)
const projection = computed(() => {
  const dx = depth.value
  const dy = dx * .57
  const front = 313 - dx
  const top = 8 + dy
  const bottom = 219
  const ridges = Array.from({ length: props.channels - 1 }, (_, index) => {
    const fraction = (index + 1) / props.channels
    const x = dx * fraction
    const y = dy * fraction
    return `M${8 + x} ${top - y}H${front + x}V${bottom - y}`
  }).join('')
  return {
    top: `M8 ${top} ${8 + dx} 8H313L${front} ${top}Z`,
    side: `M${front} ${top} 313 8V${bottom - dy}L${front} ${bottom}Z`,
    ridges,
    surface: { top: top * 100 / 226 + '%', right: (320 - front) * 100 / 320 + '%' },
  }
})
const marker = computed(() => props.cell ? {
  left: props.cell.x * 100 / props.columns + '%', top: props.cell.y * 100 / props.rows + '%',
  width: 100 / props.columns + '%', height: 100 / props.rows + '%',
} : null)
const tooltip = computed(() => props.cell ? props.label + ' · ' + t('arch.mff.location', { row: props.cell.y + 1, column: props.cell.x + 1 })
  + ' · ' + fmt(props.values[props.cell.y * props.columns + props.cell.x], 5) : props.label)

function draw() {
  if (!canvas.value) return
  const context = canvas.value.getContext('2d')
  const picture = context.createImageData(props.columns, props.rows)
  const max = Math.max(.00001, props.range ?? Math.max(...props.values.map(Math.abs)))
  for (const [i, v] of props.values.entries()) {
    // The signed product maps have a few large peaks. Keep weaker responses visible.
    const intensity = Math.min(1, (Math.abs(v) / max) ** (props.signed ? .46 : .72))
    const from = [244, 246, 243]
    const to = props.signed && v < 0 ? [164, 83, 60] : [34, 95, 126]
    picture.data.set(from.map((value, c) => value + (to[c] - value) * intensity).concat(255), i * 4)
  }
  context.putImageData(picture, 0, 0)
}
function choose(x, y) {
  emit('select', { x: Math.min(props.columns - 1, Math.max(0, x)), y: Math.min(props.rows - 1, Math.max(0, y)) })
}
function point(event) {
  const box = canvas.value.getBoundingClientRect()
  choose(Math.floor((event.clientX - box.left) / box.width * props.columns),
    Math.floor((event.clientY - box.top) / box.height * props.rows))
}
function key(event) {
  const offsets = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }
  if (!offsets[event.key]) return
  event.preventDefault()
  const [dx, dy] = offsets[event.key]
  choose((props.cell?.x ?? 0) + dx, (props.cell?.y ?? 0) + dy)
}

onMounted(draw)
watch(() => [props.values, props.columns, props.rows, props.range], draw, { flush: 'post' })
</script>

<template>
  <div class="feature-cube" :data-channels="channels">
    <svg viewBox="0 0 320 226" preserveAspectRatio="none" aria-hidden="true" class="cube-volume">
      <template v-if="channels > 1">
        <path class="cube-top" :d="projection.top" />
        <path class="cube-side" :d="projection.side" />
        <path class="cube-lines" :d="projection.ridges" />
      </template>
    </svg>
    <component :is="interactive ? 'button' : 'div'" class="cube-surface" :class="{ 'cube-clickable': interactive }" :style="projection.surface"
      :type="interactive ? 'button' : undefined" :role="interactive ? undefined : 'img'" :aria-label="tooltip"
      @pointerdown="interactive && point($event)" @keydown="interactive && key($event)">
      <canvas ref="canvas" :width="columns" :height="rows" aria-hidden="true" />
      <slot />
      <i v-if="marker" class="cube-marker" :style="marker" aria-hidden="true" />
    </component>
  </div>
</template>
