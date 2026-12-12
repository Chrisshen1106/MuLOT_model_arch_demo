<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { fmt } from '../lesson'

const props = defineProps({ vector: { type: Object, required: true }, heldOut: Boolean })
const { t } = useI18n()
const selection = ref(0)
const changes = computed(() => props.vector.before.map((before, index) => {
  const after = props.vector.after[index]
  return { index: index + 1, before, after, delta: after - before }
}).sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta)).slice(0, 8))
const maxDelta = computed(() => Math.max(1e-8, Math.abs(changes.value[0].delta)))
const selected = computed(() => changes.value[selection.value])
const signed = value => (value > 0 ? '+' : '') + fmt(value, 6)

function position(delta) {
  const length = Math.abs(delta) / maxDelta.value * 50
  return { width: length + '%', left: (delta < 0 ? 50 - length : 50) + '%' }
}
</script>

<template>
  <section class="feature-update">
    <strong>{{ t('arch.afterUpdate') }}</strong>
    <p v-if="heldOut" class="figure-note">{{ t('detail.updateOnHeldOut') }}</p>
    <p class="figure-note">{{ t('arch.deltaNote', { shown: changes.length, count: vector.before.length }) }}</p>
    <div class="delta-axis" aria-hidden="true">
      <span>{{ t('arch.decrease') }}</span><code>0</code><span>{{ t('arch.increase') }}</span>
    </div>
    <div class="delta-rows" role="group" :aria-label="t('arch.delta')">
      <button v-for="(row, i) in changes" :key="row.index" class="delta-row" type="button"
        :aria-label="`d${row.index} · ${signed(row.delta)}`" :aria-pressed="selection === i" @click="selection = i">
        <code>d{{ row.index }}</code>
        <span class="delta-track" aria-hidden="true">
          <i :class="{ negative: row.delta < 0 }" :style="position(row.delta)" />
        </span>
        <code>{{ signed(row.delta) }}</code>
      </button>
    </div>
    <div class="delta-readout" aria-live="polite">
      <strong>{{ t('lab.coordinate', { n: selected.index }) }}</strong>
      <dl>
        <div><dt>{{ t('arch.before') }}</dt><dd>{{ fmt(selected.before, 6) }}</dd></div>
        <div><dt>{{ t('arch.after') }}</dt><dd>{{ fmt(selected.after, 6) }}</dd></div>
        <div><dt>{{ t('arch.delta') }}</dt><dd>{{ signed(selected.delta) }}</dd></div>
      </dl>
    </div>
    <small>{{ t('arch.vectorShift') }} <code>‖Δ‖₂ = {{ fmt(vector.delta) }}</code></small>
  </section>
</template>

<style scoped>
.feature-update { --dimension-width: 2.5rem; --delta-width: 5.3rem; display: grid; gap: 6px; min-width: 0; }
.delta-axis { display: grid; grid-template-columns: 1fr auto 1fr; gap: 2px; margin-inline: var(--dimension-width) var(--delta-width);
  color: #53685a; font-size: .72rem; line-height: 1.12; }
.delta-axis span:last-child { text-align: right; }
.delta-rows { display: grid; gap: 2px; }
.delta-row { display: grid; grid-template-columns: var(--dimension-width) minmax(0, 1fr) var(--delta-width); align-items: center; width: 100%;
  padding: 2px 0; min-height: 26px; background: transparent; border: 1px solid transparent; border-radius: 4px;
  color: #355b4a; font-size: clamp(.66rem, 2.45vw, .83rem); text-align: center; }
.delta-row:hover, .delta-row[aria-pressed="true"] { background: #edf3e9; border-color: #c3d5c5; }
.delta-track { position: relative; height: 12px; background: linear-gradient(to right, #f6ece6 50%, #e9f2e9 50%); }
.delta-track::after { content: ''; position: absolute; inset: 0 auto 0 50%; border-left: 1px solid #738a79; }
.delta-track i { position: absolute; top: 2px; height: 8px; background: #43815f; border-radius: 2px; }
.delta-track i.negative { background: #a66342; }
.delta-readout { padding: 7px 9px; display: grid; gap: 4px; background: #f0f4eb; border-radius: 6px; }
.delta-readout dl { margin: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 5px; }
.delta-readout dt { font-size: .73rem; color: #52675b; }
.delta-readout dd { margin: 0; font: 690 clamp(.65rem, 2.4vw, .83rem) var(--mono); }
.delta-readout dl > div:last-child { color: #245f46; }
@media (max-width: 460px) {
  .feature-update { --dimension-width: 1.85rem; --delta-width: 4.25rem; }
}
</style>
