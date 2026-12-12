<script setup>
import { computed, onMounted, ref } from 'vue'
import { ChevronRight, Pause, Play } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { pct } from '../lesson'

const props = defineProps({
  head: { type: String, required: true },
  branches: { type: Number, required: true },
  dimensions: { type: Number, required: true },
  result: { type: Object, required: true },
})
const { t, n } = useI18n()
const playing = ref(false)
const inputSize = computed(() => props.dimensions * (props.head === 'name' ? props.branches : 1))
const candidates = computed(() => props.result.top.slice(0, 3))

onMounted(() => { playing.value = !window.matchMedia('(prefers-reduced-motion: reduce)').matches })
</script>

<template>
  <section class="classifier-projection mini-card" :class="{ 'is-playing': playing }">
    <header>
      <h3>{{ t('arch.classifierFlow') }}</h3>
      <button type="button" class="button button-outline button-small" @click="playing = !playing">
        <component :is="playing ? Pause : Play" :size="14" aria-hidden="true" />
        {{ t(playing ? 'pause' : 'play') }}
      </button>
    </header>
    <div class="projection-flow">
      <div class="projection-step projection-input">
        <span>{{ t(head === 'name' ? 'arch.classifierAll' : 'arch.classifierAverage') }}</span>
        <code class="projection-size">{{ n(inputSize) }} × 1</code>
        <div class="projection-vector" aria-hidden="true">
          <code v-for="i in 3" :key="i">x<sub>{{ i }}</sub></code>
          <span>⋮</span>
          <code>x<sub>{{ n(inputSize) }}</sub></code>
        </div>
      </div>
      <div class="projection-operation">
        <strong>{{ t('arch.classifierProject') }}</strong>
        <div class="projection-track" aria-hidden="true">
          <i /><ChevronRight :size="17" />
        </div>
      </div>
      <div class="projection-step projection-output">
        <span>{{ t('arch.classifierRanked') }}</span>
        <code class="projection-size">{{ n(result.classes) }} × 1</code>
        <ol class="projection-vector" :aria-label="t('arch.classifierRanked')">
          <li v-for="(candidate, index) in candidates" :key="candidate.label" :class="{ 'projection-winner': index === 0 }">
            <code>{{ candidate.label }}</code><code>{{ pct(candidate.p) }}</code>
          </li>
          <li aria-hidden="true">⋮</li>
          <li aria-hidden="true"><code>p<sub>{{ n(result.classes) }}</sub></code></li>
        </ol>
      </div>
    </div>
    <p class="projection-maximum" aria-live="polite">
      <strong>{{ t('arch.classifierHighest') }}</strong>
      <code>{{ candidates[0].label }} · {{ pct(candidates[0].p) }}</code>
    </p>
    <p class="figure-note">{{ t(head === 'name' ? 'arch.classifierNameNote' : 'arch.classifierWriterNote') }}</p>
  </section>
</template>

<style scoped>
.classifier-projection { --projection-state: paused; --projection-cycle: 3.8s; display: grid; gap: 9px; background: #f5f7ef; }
.classifier-projection.is-playing { --projection-state: running; }
.classifier-projection header { display: flex; flex-wrap: wrap; gap: 5px 10px; justify-content: space-between; align-items: center; }
.classifier-projection h3 { font-size: 1rem; color: #305840; }
.classifier-projection .button { display: inline-flex; gap: 5px; }
.projection-flow { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, .76fr) minmax(0, 1.18fr);
  align-items: center; gap: clamp(4px, 1vw, 14px); }
.projection-step, .projection-operation { min-width: 0; text-align: center; color: #37594a;
  font-size: clamp(.7rem, 2.55vw, .9rem); }
.projection-step { display: grid; gap: 4px; padding: clamp(6px, 1.2vw, 12px);
  border: 1px solid #d2e1d3; border-radius: 6px; background: #fffefa; }
.projection-size { font-size: clamp(.83rem, 3.25vw, 1.25rem); font-weight: 750; color: #245c45; }
.projection-vector { display: grid; gap: 2px; width: min(100%, 154px); justify-self: center; margin: 0;
  padding: 4px; border-inline: 2px solid #82a58b; border-radius: 3px; list-style: none; }
.projection-vector > * { min-width: 0; min-height: 1.3rem; }
.projection-vector code { font-size: clamp(.69rem, 2.5vw, .88rem); }
.projection-vector li { display: flex; justify-content: center; align-items: baseline; gap: clamp(3px, 1.2vw, 12px);
  padding: 1px 2px; }
.projection-vector .projection-winner { background: #e3eee1; color: #265b40; border-radius: 3px; font-weight: 750;
  animation: projection-rank var(--projection-cycle) ease-in-out infinite; }
.projection-operation { display: grid; gap: 4px; }
.projection-track { position: relative; height: 17px; color: #528165; }
.projection-track::before { content: ''; position: absolute; inset: 8px 2px auto 0; border-top: 1px solid currentColor; }
.projection-track svg { position: absolute; right: 0; }
.projection-track i { position: absolute; z-index: 1; top: 5px; left: 0; width: 7px; height: 7px;
  border-radius: 50%; background: #377a55; animation: projection-send var(--projection-cycle) linear infinite; }
.projection-input .projection-vector { animation: projection-read var(--projection-cycle) ease-in-out infinite; }
.projection-input .projection-vector, .projection-track i,
.projection-vector .projection-winner { animation-play-state: var(--projection-state); }
.projection-maximum { display: flex; justify-content: end; gap: 7px; padding-inline: 4px;
  color: #29583f; font-size: .82rem; }
@keyframes projection-read { 0%, 34%, 100% { background: transparent; } 14% { background: #e3eee1; } }
@keyframes projection-send {
  0%, 15% { left: 0; opacity: 0; }
  22% { opacity: 1; }
  63% { left: calc(100% - 8px); opacity: 1; }
  70%, 100% { left: calc(100% - 8px); opacity: 0; }
}
@keyframes projection-rank {
  0%, 55%, 100% { background: #e3eee1; }
  73% { background: #a9d1ad; }
}
</style>
