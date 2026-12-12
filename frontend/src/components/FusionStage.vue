<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import FeatureCube from './FeatureCube.vue'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'

const props = defineProps({ training: { type: Object, required: true }, source: String })
const { t } = useI18n()
const feature = computed(() => props.training.worked.mff)
const cell = ref({ x: feature.value.column - 1, y: feature.value.row - 1 })
const branch = ref('g')
const layers = [['f2', 'Conv2f'], ['f3', 'Conv3f'], ['s', 'S']]
const value = computed(() => Object.fromEntries(Object.entries(feature.value.maps).map(([id, values]) => [
  id, values[cell.value.y * 25 + cell.value.x],
])))
const branches = {
  g: { deepKey: 'g5', layer: 'Conv5G', output: 'Uᴳ', label: 'globalOutput' },
  r: { deepKey: 'r5', layer: 'Conv5R', output: 'Uᴿ', label: 'regionalOutput' },
}
const calculations = computed(() => {
  const active = branches[branch.value]
  const shared = [t('detail.fusion.shared'), 'S', value.value.s]
  return [
    { id: 'shared', terms: [['Conv2f', '', value.value.f2], ['Conv3f', '', value.value.f3], shared] },
    { id: 'branch', terms: [
      shared,
      [t('detail.fusion.deep'), active.layer, value.value[active.deepKey]],
      [t('detail.fusion.' + active.label), active.output, value.value[branch.value]],
    ] },
  ]
})
const field = computed(() => ({
  left: Math.max(0, 12.5 + 8 * cell.value.x - 28.5) / 220 * 100 + '%',
  top: Math.max(0, 12.5 + 8 * cell.value.y - 28.5) / 150 * 100 + '%',
  width: (Math.min(220, 41 + 8 * cell.value.x) - Math.max(0, -16 + 8 * cell.value.x)) / 220 * 100 + '%',
  height: (Math.min(150, 41 + 8 * cell.value.y) - Math.max(0, -16 + 8 * cell.value.y)) / 150 * 100 + '%',
}))
</script>

<template>
  <div v-if="feature.maps" class="visual stack cube-lab">
    <div class="workbench-banner">
      <figure class="mapped-signature">
        <SignatureTile :src="source" :ink="training.batch[0].aInk" :label="t('viewA')" />
        <i class="receptive-box" :style="field" />
      </figure>
      <div><strong>{{ t('lab.fusionPick') }}</strong>
        <p>{{ t('lab.fusionChannel', { n: feature.channel }) }} · 16 × 25</p>
        <code>{{ t('arch.mff.location', { row: cell.y + 1, column: cell.x + 1 }) }}</code>
      </div>
    </div>
    <div class="fusion-cubes">
      <template v-for="([id, label], i) in layers" :key="id">
        <span v-if="i > 0" class="fusion-operator" aria-hidden="true">{{ i === 1 ? '×' : '=' }}</span>
        <figure>
          <FeatureCube :values="feature.maps[id]" :columns="25" :rows="16" :cell="cell" :label="label" signed interactive
            @select="cell = $event" />
          <figcaption>{{ label }} <code>{{ fmt(value[id], 5) }}</code></figcaption>
        </figure>
      </template>
    </div>
    <ol class="fusion-calculations">
      <li v-for="({ id, terms }, step) in calculations" :key="id" class="fusion-calculation" :data-step="id"
        :data-branch="id === 'branch' ? branch : undefined">
        <div class="fusion-calculation-heading">
          <h3><span>{{ step + 1 }}</span>{{ t('detail.fusion.' + id + 'Heading') }}</h3>
          <div v-if="id === 'branch'" class="segmented" role="group" :aria-label="t('detail.fusion.chooseBranch')">
            <button type="button" :aria-pressed="branch === 'g'" @click="branch = 'g'">{{ t('global') }}</button>
            <button type="button" :aria-pressed="branch === 'r'" @click="branch = 'r'">{{ t('regional') }}</button>
          </div>
        </div>
        <p>{{ t('detail.fusion.' + id + 'Explanation') }}</p>
        <div class="fusion-equation" aria-live="polite" aria-atomic="true">
          <template v-for="([label, symbol, amount], i) in terms" :key="i">
            <span v-if="i > 0" class="fusion-equation-sign">{{ i === 1 ? '×' : '≈' }}</span>
            <div class="fusion-term" :class="{ 'fusion-term-shared': symbol === 'S', 'fusion-term-output': i === 2 }">
              <span>{{ label }} <b v-if="symbol">{{ symbol }}</b></span>
              <code>{{ fmt(amount, 5) }}</code>
            </div>
          </template>
        </div>
      </li>
    </ol>
    <p class="figure-note">{{ t('detail.fusion.rounding', { precision: training.precision }) }}</p>
  </div>
</template>
