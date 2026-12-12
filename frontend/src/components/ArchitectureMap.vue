<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ChevronLeft, ChevronRight, Pause, Play } from '@lucide/vue'
import ArchitectureGrca from './ArchitectureGrca.vue'
import ArchitectureInputs from './ArchitectureInputs.vue'
import { figure, hotspots } from '../architecture'

defineProps({ samples: { type: Array, required: true }, images: { type: Object, required: true } })
const emit = defineEmits(['open'])
const { t } = useI18n()
const diagram = ref()
const paperWindow = ref()
const paused = ref(false)
const canPanLeft = ref(false)
const canPanRight = ref(false)
const canPan = computed(() => canPanLeft.value || canPanRight.value)
let observer
// Each path supplies the visible wire and the corresponding dot motion. Junctions
// share the same coordinates, and paths terminate at the artwork's arrowheads.
const routes = [
  ['backbone', 'M144 372.5H214', 1.5],
  ['backbone', 'M278 372.5H309', 1.15],
  ['backbone', 'M371 372.5H402', 1.15],
  ['backbone', 'M464 372.5H495', 1.15],
  ['backbone', 'M557 372.5H574', 1.05],
  ['backbone', 'M355.5 232V166', 1.65],
  ['backbone', 'M448.5 252V166', 1.8],
  ['backbone', 'M355.5 122V115Q355.5 103 367.5 103H560.5Q572.5 103 572.5 115V133', 3.8],
  ['backbone', 'M524 144.5H560', 1.15],
  ['backbone', 'M585 144.5H616', 1.15],
  ['global', 'M574 372.5Q584.5 372.5 584.5 360V239Q584.5 227 596.5 227H608', 2.8],
  ['global', 'M754 227H770', 1.1],
  ['global', 'M783 171V216', 1.55],
  ['global', 'M795 227H820', 1.15],
  ['global', 'M883 227H916Q928.5 227 928.5 239.5V289', 2.15],
  ['global', 'M1006 290V271', 1.1],
  ['global', 'M1053 227H1089', 1.35],
  ['global', 'M1124 227H1155', 1.25],
  ['global', 'M1182 227H1214', 1.25],
  ['global', 'M1271 206.5H1301.5Q1313.5 206.5 1313.5 194.5V170Q1313.5 158 1325.5 158H1411', 3.1],
  ['regional', 'M574 372.5Q584.5 372.5 584.5 385V464Q584.5 476 596.5 476H608', 2.45],
  ['regional', 'M754 476H770', 1.1],
  ['regional', 'M783 419V464', 1.55],
  ['regional', 'M795 476H820', 1.15],
  ['regional', 'M883 476H916Q928.5 476 928.5 463.5V352', 3.1],
  ['regional', 'M1006 352V400', 1.5],
  ['regional', 'M1053 467H1066', 1.1],
  ['regional', 'M1271 466.5H1301.5Q1313.5 466.5 1313.5 454.5V369.5Q1313.5 357.5 1325.5 357.5', 2.8],
  ['global', 'M1271 248H1301.5Q1313.5 248 1313.5 260V345.5Q1313.5 357.5 1325.5 357.5', 2.8],
  ['regional', 'M1325.5 357.5H1364', 1.1],
  ['regional', 'M1364 357.5Q1377 357.5 1377 344.5V338.5Q1377 326.5 1389 326.5H1411', 1.55],
  ['regional', 'M1364 357.5Q1377 357.5 1377 370.5V482', 2.5],
  ['regional', 'M1377 482Q1377 495 1390 495H1411', 1.3],
  ['regional', 'M1377 482V651Q1377 663.5 1389.5 663.5H1411', 3.2],
  ['local', 'M430 435V587Q430 600 417 600H251Q238 600 238 613V678', 5.8],
  ['local', 'M285 744H404', 2.35],
  ['local', 'M456 744H623', 3.2],
  ['local', 'M701 744H792', 2.2],
  ['local', 'M873 744H940', 1.8],
  ['local', 'M1001 744H1015Q1027.5 744 1027.5 756.5V819.5Q1027.5 832 1040 832', 2.4],
  ['local', 'M1040 832H1048', .9],
  ['local', 'M1130 832H1146', 1.2],
  ['local', 'M1282 832H1411', 2.65],
  ['local', 'M77 526V907Q77 920 90 920H217', 7.6],
  ['local', 'M307 920H623', 4.6],
  ['local', 'M692 920H792', 2.25],
  ['local', 'M864 920H1015Q1027.5 920 1027.5 907.5V844.5Q1027.5 832 1040 832', 4.4],
]

// Cover the old corners only where the new wire diverges from the paper diagram.
const oldCorners = [
  ['#fff', 'M355.5 121V103H372M555 103H572.5V121'],
  ['#fff', 'M568 372.5H584.5V353M584.5 372.5V391M584.5 249V227H601M584.5 454V476H601'],
  ['#f3f3e8', 'M904 227H928.5V250'],
  ['#fbf2dc', 'M904 476H928.5V452'],
  ['#fff', 'M1296 206.5H1313.5V187M1313.5 179V158H1333'],
  ['#fff', 'M1296 248H1313.5V267M1296 466.5H1313.5V448M1313.5 341V376M1313.5 357.5H1377'],
  ['#fff', 'M1395 326.5H1377V377M1377 495H1395M1377 643V663.5H1395'],
  ['#fff', 'M430 581V600H410M258 600H238V611M77 900V920H97'],
  ['#ecf3f3', 'M1009 744H1027.5V763M1009 920H1027.5V901M1027.5 813V850M1027.5 832H1040'],
]

function toggleMotion() {
  paused.value = !paused.value
  if (paused.value) diagram.value.pauseAnimations()
  else diagram.value.unpauseAnimations()
}

function updatePanControls() {
  const { scrollLeft, scrollWidth, clientWidth } = paperWindow.value
  canPanLeft.value = scrollLeft > 1
  canPanRight.value = scrollLeft < scrollWidth - clientWidth - 1
}

function panDiagram(direction) {
  const box = paperWindow.value
  box.scrollBy({ left: direction * box.clientWidth * .8,
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}

onMounted(() => {
  observer = new ResizeObserver(updatePanControls)
  observer.observe(paperWindow.value)
  observer.observe(diagram.value)
  updatePanControls()
})
onUnmounted(() => observer.disconnect())
</script>

<template>
  <section class="paper-figure" :aria-label="t('figure.paper')">
    <div v-if="canPan" class="paper-pan">
      <p id="paper-pan-hint">{{ t('figure.panHint') }}</p>
      <div class="paper-pan-buttons">
        <button class="icon-button" type="button" :disabled="!canPanLeft" :aria-label="t('figure.panLeft')" aria-controls="paper-window" @click="panDiagram(-1)">
          <ChevronLeft :size="18" aria-hidden="true" />
        </button>
        <button class="icon-button" type="button" :disabled="!canPanRight" :aria-label="t('figure.panRight')" aria-controls="paper-window" @click="panDiagram(1)">
          <ChevronRight :size="18" aria-hidden="true" />
        </button>
      </div>
    </div>
    <div class="paper-surface">
      <div id="paper-window" ref="paperWindow" class="paper-window" :tabindex="canPan ? 0 : undefined"
        :aria-describedby="canPan ? 'paper-pan-hint' : undefined" @scroll.passive="updatePanControls">
        <svg ref="diagram" :viewBox="figure.viewBox" class="paper-diagram" aria-labelledby="figure-label">
          <title id="figure-label">{{ t('figure.paper') }}</title>
          <image :href="figure.source" :width="figure.width" :height="figure.height" />
          <ArchitectureInputs :samples="samples" :images="images" />
          <ArchitectureGrca />
          <rect x="188" y="365" width="15" height="16" fill="white" aria-hidden="true" />
          <g class="paper-wires" aria-hidden="true">
            <path v-for="[paper, path] in oldCorners" :key="path" class="paper-wire-erase" :d="path" :stroke="paper" />
            <path v-for="([branch, path], index) in routes" :id="'paper-route-' + index" :key="path" :class="branch" :d="path" />
            <path class="paper-input-tip" d="M207.5 368.2L215 372.5L207.5 376.8Z" />
          </g>
          <g class="paper-motion" aria-hidden="true">
            <g v-for="([branch, path, seconds], index) in routes" :key="path" :class="branch">
              <circle v-for="dot in seconds >= 3.1 ? 2 : 1" :key="dot" r="4.25" opacity="0">
                <animateMotion :dur="seconds + 's'" :begin="-(index * .23 % seconds + (dot - 1) * seconds / 2) + 's'"
                  repeatCount="indefinite"><mpath :href="'#paper-route-' + index" /></animateMotion>
                <animate attributeName="opacity" values="0;0.92;0.92;0" keyTimes="0;0.13;0.8;1"
                  :dur="seconds + 's'" :begin="-(index * .23 % seconds + (dot - 1) * seconds / 2) + 's'" repeatCount="indefinite" />
              </circle>
            </g>
          </g>
          <g v-for="{ id, x, y, width, height, path } in hotspots" :key="id" class="paper-hit" :class="{ 'local-outline': path }"
            role="button" tabindex="0" :data-stage="id" :aria-label="t('figure.names.' + id)"
            @click="emit('open', id)" @keydown.enter.prevent="emit('open', id)" @keydown.space.prevent="emit('open', id)">
            <title>{{ t('figure.names.' + id) }}</title>
            <path v-if="path" :d="path" />
            <rect v-else :x="x" :y="y" :width="width" :height="height" rx="7" />
          </g>
        </svg>
      </div>
      <button type="button" class="paper-motion-toggle" :aria-label="t(paused ? 'figure.resumeMotion' : 'figure.pauseMotion')"
        :title="t(paused ? 'figure.resumeMotion' : 'figure.pauseMotion')" @click="toggleMotion">
        <component :is="paused ? Play : Pause" :size="15" aria-hidden="true" />
      </button>
    </div>
  </section>
</template>
