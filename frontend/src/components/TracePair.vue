<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import HeatGrid from './HeatGrid.vue'
import LocalFeatureTile from './LocalFeatureTile.vue'
import SignatureTile from './SignatureTile.vue'

const props = defineProps({
  left: { type: Object, required: true }, right: { type: Object, required: true },
  plan: { type: Array, required: true }, mode: { type: String, default: 'image' },
  source: { type: Number, default: -1 }, destination: { type: Number, default: -1 },
  highlightSource: Number, highlightDest: Number,
  linkMode: { type: String, default: 'plan' }, ranges: Object,
  interactive: Boolean, hero: Boolean, zoom: Boolean, continuous: Boolean, paused: Boolean,
})
const emit = defineEmits(['select', 'select-destination'])
const { t } = useI18n()
const canvas = ref()
const sides = computed(() => [props.left, props.right])
const highlighted = computed(() => [props.highlightSource ?? props.source, props.highlightDest ?? props.destination])
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
let animation
let observer
let layout

const visibleLinks = computed(() => {
  if (props.linkMode === 'none') return []
  // A cost compares a single pair of vectors before any transport has taken place.
  if (props.linkMode === 'cost') return [{ i: props.highlightSource * 32 + props.highlightDest, mass: 1 }]
  if (props.source >= 0 && props.destination >= 0) {
    const j = props.source * 32 + props.destination
    return [{ i: j, mass: props.plan[j] }]
  }
  const ranked = props.plan.map((mass, i) => ({ mass, i }))
    .filter(({ i }) => props.source < 0 || Math.floor(i / 32) === props.source)
    .sort((a, b) => b.mass - a.mass)
  if (props.source >= 0) return ranked.slice(0, 4).filter(({ mass }) => mass > 0)
  const left = new Set()
  const right = new Set()
  return ranked.filter(({ i }) => {
    const a = Math.floor(i / 32), b = i % 32
    if (left.has(a) || right.has(b)) return false
    left.add(a)
    right.add(b)
    return true
  }).slice(0, props.hero ? 9 : 7)
})

function fitCanvas() {
  const surface = canvas.value
  const box = surface.getBoundingClientRect()
  if (!box.width || !box.height) return
  const tiles = Array.from(surface.parentElement.querySelectorAll('.pair-tile'), tile => {
    const rect = (tile.querySelector('.pair-select') ?? tile).getBoundingClientRect()
    return { x: rect.left - box.left, y: rect.top - box.top, width: rect.width, height: rect.height }
  })
  const firstLayout = !layout
  layout = { width: box.width, height: box.height, tiles, vertical: tiles[1].y >= tiles[0].y + tiles[0].height }
  const ratio = Math.min(window.devicePixelRatio, 2)
  surface.width = Math.round(box.width * ratio)
  surface.height = Math.round(box.height * ratio)
  surface.getContext('2d').setTransform(ratio, 0, 0, ratio, 0, 0)
  if (firstLayout) replayLinks()
  else draw()
}

function position(cell, tile) {
  return [tile.x + tile.width * (cell % 8 + .5) / 8, tile.y + tile.height * (Math.floor(cell / 8) + .5) / 4]
}

function draw(progress = null) {
  if (!layout || !canvas.value) return
  const context = canvas.value.getContext('2d')
  context.clearRect(0, 0, layout.width, layout.height)
  const links = visibleLinks.value
  const peak = Math.max(0.00001, ...links.map(link => link.mass))
  const comparing = props.linkMode === 'cost'
  context.setLineDash(comparing ? [1, 6] : [])
  context.lineCap = 'round'
  for (const { i, mass } of [...links].reverse()) {
    const sourceCell = Math.floor(i / 32)
    const [x1, y1] = position(sourceCell, layout.tiles[0])
    const [x2, y2] = position(i % 32, layout.tiles[1])
    const relative = Math.sqrt(mass / peak)
    const bend = (sourceCell % 2 ? 1 : -1) * (10 + 14 * relative)
    const dx = (x2 - x1) * .42, dy = (y2 - y1) * .42
    const [cx1, cy1, cx2, cy2] = layout.vertical
      ? [x1 + bend, y1 + dy, x2 + bend, y2 - dy]
      : [x1 + dx, y1 + bend, x2 - dx, y2 + bend]
    context.beginPath()
    context.moveTo(x1, y1)
    context.bezierCurveTo(cx1, cy1, cx2, cy2, x2, y2)
    context.strokeStyle = comparing ? '#23586d' : props.hero ? 'rgba(172, 224, 105, .72)' : 'rgba(55, 131, 86, .70)'
    context.lineWidth = comparing ? 2.5 : 1 + 3.2 * relative
    context.stroke()
    for (const [x, y] of [[x1, y1], [x2, y2]]) {
      context.beginPath()
      context.arc(x, y, 2 + relative * 1.8, 0, Math.PI * 2)
      context.fillStyle = props.hero ? '#d9f19c' : '#306345'
      context.fill()
    }
    if (progress !== null && relative > .55) {
      const p = progress, q = 1 - p
      const px = q ** 3 * x1 + 3 * q ** 2 * p * cx1 + 3 * q * p ** 2 * cx2 + p ** 3 * x2
      const py = q ** 3 * y1 + 3 * q ** 2 * p * cy1 + 3 * q * p ** 2 * cy2 + p ** 3 * y2
      context.beginPath()
      context.arc(px, py, 3 + relative * 2, 0, Math.PI * 2)
      context.fillStyle = props.hero ? '#f2ffd3' : '#eaffae'
      context.fill()
    }
  }
}

function replayLinks() {
  cancelAnimationFrame(animation)
  animation = undefined
  if (props.linkMode === 'none' || props.paused || (reducedMotion.matches && !props.continuous)) {
    draw()
    return
  }
  const duration = props.continuous ? 1550 : 520
  let start
  function tick(time) {
    start ??= time
    const progress = (time - start) / duration
    if (props.continuous || progress < 1) {
      draw(progress % 1)
      animation = requestAnimationFrame(tick)
    } else {
      animation = undefined
      draw()
    }
  }
  animation = requestAnimationFrame(tick)
}

function select(side, cell) {
  emit(side === 0 ? 'select' : 'select-destination', cell)
}

function keyboard(event, cell, side) {
  const offsets = { ArrowUp: -8, ArrowDown: 8, ArrowLeft: -1, ArrowRight: 1 }
  if (offsets[event.key] === undefined) return
  event.preventDefault()
  const next = Math.min(31, Math.max(0, cell + offsets[event.key]))
  select(side, next)
  event.currentTarget.parentElement.children[next].focus()
}

onMounted(() => {
  const container = canvas.value.parentElement
  observer = new ResizeObserver(fitCanvas)
  observer.observe(container)
  container.querySelectorAll('.pair-tile').forEach(tile => observer.observe(tile))
  fitCanvas()
})
watch(() => [props.plan, props.source, props.destination, props.highlightSource, props.highlightDest, props.zoom], () => {
  if (!props.continuous || animation === undefined) replayLinks()
})
watch(() => [props.continuous, props.paused, props.linkMode], replayLinks)
onUnmounted(() => {
  observer.disconnect()
  cancelAnimationFrame(animation)
})
</script>

<template>
  <div class="trace-pair" :class="{ 'hero-pair': hero, 'zoom-pair': zoom }">
    <div v-for="(side, index) in sides" :key="index" class="pair-side" :class="'side-' + index">
      <span class="pair-label">
        <template v-if="ranges">
          <span class="pair-origin">
            <img :src="side.src" alt="" />
            <i :style="{ left: (highlighted[index] % 8) * 12.5 + '%', top: Math.floor(highlighted[index] / 8) * 25 + '%' }" />
          </span>
          <b>{{ index ? 'B' : 'A' }}{{ highlighted[index] + 1 }}</b>
        </template>
        {{ side.label }}
      </span>
      <div class="pair-tile">
        <LocalFeatureTile v-if="ranges && ['conv3', 'head', 'tokens'].includes(mode)"
          :key="side.key + mode" :features="side.features" :mode="mode" :ranges="ranges" :src="side.src" :label="side.label + ' · ' + t('lab.flow.' + mode)" />
        <SignatureTile v-else-if="mode === 'image'" :src="side.src" :ink="side.ink" :label="side.label" />
        <HeatGrid v-else :values="mode === 'mass' ? side.mass : side.ink" :label="side.label + ' ' + t(mode)" />
        <div v-if="interactive" class="pair-select" :class="'pair-grid-' + index">
          <button v-for="cell in 32" :key="cell" type="button" :tabindex="cell - 1 === Math.max(highlighted[index], 0) ? 0 : -1"
            :class="{ 'cell-active': highlighted[index] === cell - 1 }"
            :aria-label="side.label + ' · ' + t('cell', { n: cell })" :aria-pressed="highlighted[index] === cell - 1"
            :title="t('cell', { n: cell }) + ' · ' + t('mass') + ' ' + (side.mass[cell - 1] * 100).toFixed(2) + '%'"
            @click="select(index, cell - 1)" @keydown="keyboard($event, cell - 1, index)" />
        </div>
      </div>
    </div>
    <canvas ref="canvas" class="pair-links" aria-hidden="true" />
    <span v-if="linkMode !== 'none'" class="pair-symbol" aria-hidden="true">↔</span>
  </div>
</template>
