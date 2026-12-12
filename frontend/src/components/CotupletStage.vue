<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { Pause, Play, RotateCcw } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { fmt } from '../lesson'

const { t } = useI18n()
const step = ref(0)
const playing = ref(false)
const stepDurations = [4200, 3200, 4600]
const lastStep = stepDurations.length
const playbackLabel = computed(() => t(playing.value ? 'pause' : step.value === lastStep ? 'restart' : 'play'))

// One-branch example from the paper's co-tuplet figure.
const margin = .3
const positives = [.20, 1.30]
const negatives = [
  { distance: 1.04, kind: 'otherWriter' }, { distance: 1.44, kind: 'gaussian' },
  { distance: 2.05, kind: 'otherWriter' }, { distance: 2.42, kind: 'otherWriter' },
]
const farthest = Math.max(...positives)
const nearest = Math.min(...negatives.map(point => point.distance))
const positiveCutoff = nearest - margin
const negativeCutoff = farthest + margin
const axisTicks = [0, .5, 1, 1.5, 2, 2.5]
const position = distance => `${100 * distance / axisTicks.at(-1)}%`
const lanes = [
  { id: 'positive', activeLabel: 'Active positive', cutoff: positiveCutoff, reference: farthest,
    referenceLabel: 'farthest', comparison: '≥', equation: `${fmt(nearest, 2)} − ${fmt(margin, 2)}`,
    band: { left: position(positiveCutoff), right: 0 },
    points: positives.map(distance => ({ distance, kind: 'positive', active: distance >= positiveCutoff })) },
  { id: 'negative', activeLabel: 'Active negative', cutoff: negativeCutoff, reference: nearest,
    referenceLabel: 'closest', comparison: '≤', equation: `${fmt(farthest, 2)} + ${fmt(margin, 2)}`,
    band: { left: 0, right: position(axisTicks.at(-1) - negativeCutoff) },
    points: negatives.map(point => ({ ...point, active: point.distance <= negativeCutoff })) },
]
const narration = computed(() => t('detail.metric.narration.' + step.value, {
  farthest: fmt(farthest, 2), nearest: fmt(nearest, 2),
}))

onMounted(() => { playing.value = !window.matchMedia('(prefers-reduced-motion: reduce)').matches })
watch([step, playing], ([current, running], _, onCleanup) => {
  if (!running) return
  if (current === lastStep) {
    playing.value = false
    return
  }
  const timer = window.setTimeout(() => { step.value += 1 }, stepDurations[current])
  onCleanup(() => window.clearTimeout(timer))
})

function chooseStep(index) {
  step.value = index
  playing.value = false
}

function togglePlayback() {
  if (step.value === lastStep) step.value = 0
  playing.value = !playing.value
}

function pointLabel(point, lane) {
  const label = t('detail.metric.' + point.kind) + ' · ' + fmt(point.distance, 2)
  if (step.value >= 2) return label + ' · ' + t(point.active ? 'active' : 'inactive')
  if (step.value === 1 && point.distance === lane.reference) return label + ' · ' + t('detail.metric.' + lane.referenceLabel)
  return label
}
</script>

<template>
  <section class="metric-lesson">
    <p>{{ t('detail.metric.intro') }}</p>
    <div class="metric-demo" :data-step="step">
      <div class="metric-controls">
        <div class="segmented metric-steps" role="group" :aria-label="t('detail.metric.controls')">
          <button v-for="index in lastStep + 1" :key="index" type="button" :aria-pressed="step === index - 1"
            @click="chooseStep(index - 1)">{{ t('detail.metric.steps.' + (index - 1)) }}</button>
        </div>
        <button type="button" class="button button-outline button-small metric-play" @click="togglePlayback">
          <component :is="playing ? Pause : step === lastStep ? RotateCcw : Play" :size="16" aria-hidden="true" />
          {{ playbackLabel }}
        </button>
      </div>
      <p class="metric-narration" aria-live="polite">{{ narration }}</p>
      <figure class="metric-figure">
        <figcaption><strong>{{ t('detail.metric.example') }}</strong><span>{{ t('detail.metric.axis') }}</span></figcaption>
        <div class="metric-chart">
          <div v-for="lane in lanes" :key="lane.id" class="metric-lane" :class="lane.id">
            <div class="metric-lane-label">
              <strong>{{ t('detail.metric.' + lane.id) }}</strong>
              <code v-if="step >= 2" class="metric-cutoff-label">{{ lane.comparison }} {{ fmt(lane.cutoff, 2) }}</code>
              <span v-else-if="step === 1">{{ t('detail.metric.' + lane.referenceLabel) }} {{ fmt(lane.reference, 2) }}</span>
            </div>
            <div class="metric-scale">
              <span class="metric-track" aria-hidden="true" />
              <span class="metric-band" :class="{ visible: step >= 2 }" :style="lane.band" aria-hidden="true" />
              <span class="metric-cutoff" :class="{ visible: step >= 2 }" :style="{ left: position(lane.cutoff) }" aria-hidden="true" />
              <div v-for="point in lane.points" :key="point.distance" role="img" :aria-label="pointLabel(point, lane)"
                class="metric-point" :class="{ reference: step === 1 && point.distance === lane.reference, active: step >= 2 && point.active }"
                :style="{ left: position(point.distance) }">
                <span v-if="step === lastStep && point.active" class="metric-arrow" aria-hidden="true" />
                <span class="metric-symbol" :class="point.kind" aria-hidden="true" />
                <span class="metric-value" aria-hidden="true">{{ fmt(point.distance, 2) }}</span>
              </div>
            </div>
          </div>
          <div class="metric-axis" aria-hidden="true">
            <span v-for="tick in axisTicks" :key="tick" :style="{ left: position(tick) }">{{ tick }}</span>
          </div>
        </div>
        <ul class="metric-legend">
          <li v-for="kind in ['positive', 'otherWriter', 'gaussian']" :key="kind">
            <span class="metric-symbol" :class="kind" aria-hidden="true" />{{ t('detail.metric.' + kind) }}
          </li>
        </ul>
      </figure>
    </div>
    <div class="metric-rules">
      <section v-for="lane in lanes" :key="lane.id" class="metric-rule" :class="lane.id">
        <h3>{{ lane.activeLabel }}</h3>
        <p>{{ t('detail.metric.' + lane.id + 'Rule') }}</p>
        <code>{{ lane.comparison }} {{ lane.equation }} = {{ fmt(lane.cutoff, 2) }}</code>
        <p class="metric-kept">{{ t('detail.metric.retained', { values: lane.points.filter(point => point.active).map(point => fmt(point.distance, 2)).join(', ') }) }}</p>
      </section>
    </div>
    <p class="gaussian-epoch-note">{{ t('detail.gaussianSchedule') }}</p>
  </section>
</template>

<style scoped>
.metric-lesson { display: grid; min-width: 0; gap: 10px; }
.metric-lesson > p { font-size: .94rem; }
.metric-demo { display: grid; min-width: 0; gap: 8px; padding: clamp(8px, 1.6vw, 13px);
  border: 1px solid #dce5d9; border-radius: 9px; background: #f3f6ef; }
.metric-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 7px; }
.metric-controls .metric-play { gap: 5px; white-space: nowrap; }
.metric-steps { gap: 3px; }
.metric-narration { min-height: 3em; color: #445a4f; font-size: .88rem; }
.metric-figure { display: grid; gap: 8px; min-width: 0; padding: 10px;
  border: 1px solid #dce6d8; border-radius: 7px; background: #fffefa; }
.metric-figure figcaption { display: flex; align-items: baseline; flex-wrap: wrap; justify-content: space-between;
  gap: 2px 12px; color: #51645b; font-size: .78rem; }
.metric-chart { --axis-inset: 16px; display: grid; gap: 4px; min-width: 0; }
.metric-lane, .metric-rule { --tone: #286956; --band: #e0efe7; }
.metric-lane.negative, .metric-rule.negative { --tone: #934a28; --band: #f7e8df; }
.metric-lane-label { min-height: 22px; display: flex; flex-wrap: wrap; gap: 2px 12px; align-items: baseline;
  color: var(--tone); font-size: .84rem; }
.metric-cutoff-label { font-weight: 700; }
.metric-scale, .metric-axis { position: relative; margin-inline: var(--axis-inset); }
.metric-scale { height: 44px; }
.metric-track { position: absolute; left: 0; right: 0; top: 17px; height: 1px; background: #bfcbbf; }
.metric-band { position: absolute; top: 12px; height: 11px; border-radius: 2px; background: var(--band); }
.metric-cutoff { position: absolute; top: 6px; height: 24px; border-left: 1px dashed var(--tone); }
.metric-band, .metric-cutoff { opacity: 0; transition: opacity .32s ease; }
.metric-band.visible, .metric-cutoff.visible { opacity: 1; }
.metric-point { position: absolute; top: 17px; color: var(--tone); }
.metric-symbol { display: block; width: 11px; height: 11px; flex: none; border: 2px solid currentColor;
  border-radius: 2px; background: #fffefa; transition: background-color .28s ease, box-shadow .28s ease; }
.metric-symbol.positive { border-radius: 50%; color: #286956; }
.metric-symbol.otherWriter, .metric-symbol.gaussian { color: #934a28; }
.metric-symbol.gaussian { rotate: 45deg; border-radius: 1px; }
.metric-point .metric-symbol { transform: translate(-50%, -50%); }
.metric-point.reference .metric-symbol { box-shadow: 0 0 0 3px var(--band), 0 0 0 4px var(--tone); }
.metric-point.active .metric-symbol { background: currentColor; }
.metric-value { position: absolute; top: 7px; left: 0; transform: translateX(-50%);
  font: .75rem var(--mono); white-space: nowrap; }
.metric-point.active .metric-value, .metric-point.reference .metric-value { font-weight: 750; }
.metric-axis { height: 20px; border-top: 1px solid #bfcbbf; color: #5d6b60; font: .72rem var(--mono); }
.metric-axis span { position: absolute; top: 5px; transform: translateX(-50%); }
.metric-axis span::before { content: ''; position: absolute; bottom: calc(100% + 2px); left: 50%; height: 3px; border-left: 1px solid #bfcbbf; }
.metric-axis span:last-child::after { content: ''; position: absolute; right: -6px; top: -8px; width: 5px; height: 5px;
  border-top: 1px solid #909e94; border-right: 1px solid #909e94; rotate: 45deg; }
.metric-legend { display: flex; flex-wrap: wrap; gap: 4px 14px; padding: 0; margin: 0; list-style: none;
  color: #51645b; font-size: .77rem; }
.metric-legend li { display: flex; align-items: center; gap: 6px; }
.metric-arrow { position: absolute; top: -11px; left: 0; width: clamp(19px, 5vw, 48px); height: 2px;
  background: currentColor; transform-origin: left; animation: show-metric-direction .7s ease-out both; }
.metric-arrow::before { content: ''; position: absolute; top: -2px; left: 0; width: 6px; height: 6px;
  transform: translateX(-50%); border-radius: 50%; background: currentColor; opacity: 0;
  animation: move-metric-point .9s .28s ease-in-out both; }
.metric-arrow::after { content: ''; position: absolute; top: -3px; right: 0; width: 7px; height: 7px;
  border-top: 2px solid currentColor; border-right: 2px solid currentColor; transform: rotate(45deg); }
.metric-lane.positive .metric-arrow { right: 0; left: auto; transform-origin: right; }
.metric-lane.positive .metric-arrow::before { animation-direction: reverse; }
.metric-lane.positive .metric-arrow::after { right: auto; left: 0; transform: rotate(-135deg); }
@keyframes show-metric-direction { from { transform: scaleX(.05); opacity: 0; } to { transform: scaleX(1); opacity: 1; } }
@keyframes move-metric-point {
  from { left: 0; opacity: 0; }
  18%, 82% { opacity: 1; }
  to { left: 100%; opacity: 0; }
}
.metric-rules { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.metric-rule { display: grid; gap: 3px; min-width: 0; padding: 9px 11px; border-radius: 7px; color: var(--tone); background: var(--band); }
.metric-rule h3 { font-size: .93rem; }
.metric-rule p { font-size: .84rem; }
.metric-rule code { font-weight: 700; }
.metric-rule .metric-kept { font-size: .8rem; color: var(--tone); }
@media (max-width: 490px) {
  .metric-controls { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: start; }
  .metric-steps { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .metric-steps button { justify-content: center; text-align: center; font-size: .79rem; white-space: normal; }
  .metric-rules { grid-template-columns: minmax(0, 1fr); }
}
@media (prefers-reduced-motion: reduce) {
  .metric-band, .metric-cutoff, .metric-symbol { transition: none; }
  .metric-arrow, .metric-arrow::before { animation: none; }
}
</style>
