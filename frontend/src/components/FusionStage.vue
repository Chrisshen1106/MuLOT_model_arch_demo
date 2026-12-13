<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Crosshair } from '@lucide/vue'
import FeatureCube from './FeatureCube.vue'
import GridPlayback from './GridPlayback.vue'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'
import { deepBranch, inputField } from '../receptive-field'
import '../fusion.css'

const props = defineProps({ training: { type: Object, required: true }, source: String })
const { t } = useI18n()
const feature = props.training.worked.mff
const { maps } = feature
const [, channels, rows, columns] = props.training.layers.conv2f.shape
const branch = ref('g')
const index = ref(0)
const playing = ref(true)
const speed = ref(1)
const cellDuration = 1200
const cell = computed(() => ({ x: index.value % columns, y: Math.floor(index.value / columns) }))
const field = computed(() => inputField(cell.value, deepBranch, props.training.layers.conv1.shape))
const shared = [['f2', 'Conv2f'], ['f3', 'Conv3f'], ['s', 'S']]
const branches = {
  g: [['s', 'S'], ['g5', 'Conv5G'], ['g', 'Uᴳ']],
  r: [['s', 'S'], ['r5', 'Conv5R'], ['r', 'Uᴿ']],
}
const peak = computed(() => {
  const values = maps[branch.value]
  return values.reduce((best, v, i) => Math.abs(v) > Math.abs(values[best]) ? i : best, 0)
})

// The paths run from an input cell to its scalar, then back up to the same cell of S.
const wire = computed(() => {
  const point = [cell.value.x + .5, cell.value.y + .5]
  const end = [columns / 2, rows * 1.14]
  return 'M' + point + 'L' + end
})
const scanStyle = computed(() => ({
  '--cycle': cellDuration / speed.value + 'ms',
  '--col': 100 / columns + '%', '--row': 100 / rows + '%',
  '--x': cell.value.x * 100 / columns + '%', '--y': cell.value.y * 100 / rows + '%',
}))

function selectCell({ x, y }) {
  seek(y * columns + x)
}
function seek(value) {
  playing.value = false
  index.value = value
}
</script>

<template>
  <section v-if="maps" class="fusion-stage cube-lab" :class="{ 'is-running': playing }" :style="scanStyle">
    <div class="fusion-step fusion-main">
      <header class="fusion-heading">
        <h3><span>1</span>{{ t('detail.fusion.sharedHeading') }}</h3>
        <div class="fusion-meta">
          <strong>{{ t('lab.fusionChannel', { n: feature.channel }) }} / {{ channels }}</strong>
          <span>{{ rows }} × {{ columns }}</span>
          <span class="fusion-signs"><i>+</i>{{ t('detail.fusion.positive') }} <i>−</i>{{ t('detail.fusion.negative') }}</span>
        </div>
      </header>
      <div class="fusion-equation fusion-cubes">
        <template v-for="([id, label], i) in shared" :key="id">
          <div v-if="i" class="fusion-operator" aria-hidden="true">
            <span>{{ i === 1 ? '⊙' : '=' }}</span><span>{{ i === 1 ? '×' : '≈' }}</span>
          </div>
          <figure :class="{ 'fusion-product': i === 2 }">
            <figcaption>{{ label }}</figcaption>
            <FeatureCube :values="maps[id]" :columns="columns" :rows="rows" :cell="cell" :label="label"
              signed interactive @select="selectCell">
              <span v-if="i === 2" class="fusion-unfilled" aria-hidden="true" />
              <span class="fusion-reticle" aria-hidden="true" />
              <svg class="fusion-wire" :viewBox="'0 0 ' + columns + ' ' + rows" preserveAspectRatio="none" aria-hidden="true">
                <path :d="wire" />
              </svg>
              <span :key="index" class="fusion-pulse" aria-hidden="true" />
            </FeatureCube>
            <code :key="index" class="fusion-number">{{ fmt(maps[id][index], 5) }}</code>
          </figure>
        </template>
      </div>
      <GridPlayback v-model:index="index" v-model:playing="playing" v-model:speed="speed"
        :last="maps.s.length - 1" :columns="columns" :cell-duration="cellDuration" />
      <p>{{ t('lab.fusionPick') }}</p>
    </div>

    <div class="fusion-step fusion-branch" :data-branch="branch">
      <header class="fusion-heading">
        <h3><span>2</span>{{ t('detail.fusion.branchHeading') }}</h3>
        <div class="segmented" role="group" :aria-label="t('detail.fusion.chooseBranch')">
          <button type="button" :aria-pressed="branch === 'g'" @click="branch = 'g'">{{ t('global') }}</button>
          <button type="button" :aria-pressed="branch === 'r'" @click="branch = 'r'">{{ t('regional') }}</button>
        </div>
      </header>
      <div class="fusion-equation">
        <template v-for="([id, label], i) in branches[branch]" :key="id">
          <span v-if="i" class="fusion-operator" aria-hidden="true">{{ i === 1 ? '×' : '≈' }}</span>
          <figure class="fusion-term">
            <FeatureCube :values="maps[id]" :columns="columns" :rows="rows" :cell="cell" :label="label"
              signed interactive @select="selectCell" />
            <figcaption>
              <span>{{ label }}</span>
              <code :key="index">{{ fmt(maps[id][index], 5) }}</code>
            </figcaption>
          </figure>
        </template>
      </div>
      <div class="fusion-inspector">
        <figure class="mapped-signature">
          <SignatureTile :src="source" :ink="training.batch[0].aInk" :label="t('viewA')" />
          <i class="receptive-box" :style="field.style" />
        </figure>
        <div>
          <strong>{{ t('detail.fusion.' + (branch === 'g' ? 'globalOutput' : 'regionalOutput')) }} · {{ t('arch.mff.location', { row: cell.y + 1, column: cell.x + 1 }) }}</strong>
          <p>{{ t('detail.fusion.field', { height: field.height, width: field.width }) }}</p>
        </div>
        <button type="button" @click="seek(peak)"><Crosshair :size="15" />{{ t('detail.fusion.peak') }}</button>
      </div>
    </div>
    <p class="figure-note">{{ t('detail.fusion.rounding', { precision: training.precision }) }}</p>
  </section>
</template>
