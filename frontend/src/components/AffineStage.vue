<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowDown } from '@lucide/vue'
import SignatureTile from './SignatureTile.vue'
import { fmt } from '../lesson'

const props = defineProps({
  batch: { type: Array, required: true },
  trainingBatch: { type: Array, required: true },
  images: { type: Object, required: true },
  heldOut: Boolean,
})
const index = defineModel({ type: Number, default: 0 })
const { t } = useI18n()
const sample = computed(() => props.batch[index.value])
const batchPanel = ref(null)
const sampleShape = '1 × 150 × 220'
const batchSize = computed(() => props.trainingBatch.length)
const divider = ref(50)
const strength = ref(5)
const views = [
  { letter: 'a', name: 'viewA', ink: 'aInk' },
  { letter: 'b', name: 'viewB', ink: 'bInk' },
]
const inputCount = computed(() => batchSize.value * views.length)
const forks = [
  { layout: 'wide', paths: ['M0 50H16C37 50 22 25 54 25H59', 'M0 50H16C37 50 22 75 54 75H59'] },
  { layout: 'narrow', paths: ['M30 0V5C30 11 15 5 15 15V23', 'M30 0V5C30 11 45 5 45 15V23'] },
]

function magnify(view) {
  const p = sample.value.affine[view]
  const k = strength.value
  return {
    transform: `translate(${p.shift[0] * k / 2.2}%, ${p.shift[1] * k / 1.5}%) rotate(${p.angle * k}deg)
      scale(${1 + (p.scale - 1) * k}) skewX(${-p.shear[0] * k}deg)`,
  }
}
</script>

<template>
  <div class="affine-workbench">
    <div class="affine-toolbar">
      <label>{{ t('detail.affine.choose') }}
        <select v-model.number="index">
          <option v-for="(item, n) in batch" :key="item.key" :value="n">
            {{ t('lab.sampleNumber', { n: n + 1 }) }} · {{ heldOut ? t('detail.batch.signer') : `${item.writer} / ${item.name}` }}
          </option>
        </select>
      </label>
      <div class="affine-toolbar-actions">
        <code>{{ sample.rawShape.join(' × ') }} → {{ sampleShape }}</code>
        <button type="button" class="button button-small button-outline" aria-controls="encoder-batch"
          @click="batchPanel.scrollIntoView({ block: 'start' })">
          {{ t('detail.affine.encoderBatch.jump', { count: inputCount }) }}<ArrowDown :size="15" aria-hidden="true" />
        </button>
      </div>
    </div>

    <div class="affine-diagram">
      <figure class="affine-source">
        <figcaption>{{ t('detail.affine.prepared') }}</figcaption>
        <SignatureTile :src="images[sample.key]" :ink="sample.ink" :label="t('gray')" />
        <small>{{ t('detail.affine.preparedNote') }}</small>
      </figure>
      <div v-for="fork in forks" :key="fork.layout" class="affine-fork" :class="'fork-' + fork.layout" aria-hidden="true">
        <svg :viewBox="fork.layout === 'wide' ? '0 0 60 100' : '0 0 60 24'" preserveAspectRatio="none">
          <g v-for="(path, i) in fork.paths" :key="path">
            <path :d="path" />
            <path class="affine-dot" d="M0 0h.02">
              <animateMotion :path="path" dur="1.95s" :begin="-(i + 1) * .65 + 's'" repeatCount="indefinite" />
            </path>
          </g>
        </svg>
        <span v-for="i in 2" :key="i" class="affine-arrowhead" />
      </div>
      <div class="affine-views">
        <figure v-for="(view, n) in views" :key="view.letter" class="affine-result" :class="'view-' + view.letter">
          <figcaption>{{ t(view.name) }}</figcaption>
          <SignatureTile :src="images[sample.key + view.letter]" :ink="sample[view.ink]" :label="t(view.name)" />
          <dl class="affine-readings">
            <div><dt>{{ t('rotation') }}</dt><dd>{{ fmt(sample.affine[n].angle, 2) }}°</dd></div>
            <div><dt>{{ t('translation') }}</dt><dd>{{ sample.affine[n].shift.join(', ') }} px</dd></div>
            <div><dt>{{ t('scale') }}</dt><dd>{{ fmt(sample.affine[n].scale, 3) }}×</dd></div>
            <div><dt>{{ t('shear') }}</dt><dd>{{ fmt(sample.affine[n].shear[0], 2) }}°</dd></div>
          </dl>
        </figure>
      </div>
    </div>

    <dl class="affine-ranges">
      <div v-for="key in ['rotation', 'translation', 'scale', 'shear']" :key="key">
        <dt>{{ t(key) }}</dt><dd>{{ t('detail.affine.ranges.' + key) }}</dd>
      </div>
    </dl>
    <p class="affine-explanation">{{ t('detail.affine.resample') }}</p>

    <section id="encoder-batch" ref="batchPanel" class="encoder-batch" aria-labelledby="encoder-batch-title">
      <header class="encoder-batch-heading">
        <div>
          <h3 id="encoder-batch-title">{{ t('detail.affine.encoderBatch.heading') }}</h3>
          <p>{{ t('detail.affine.encoderBatch.intro', { count: batchSize }) }}</p>
        </div>
        <div class="encoder-batch-shape">
          <code>{{ inputCount }} × {{ sampleShape }}</code>
          <small>{{ t('detail.affine.encoderBatch.axes') }}</small>
        </div>
      </header>
      <div class="encoder-batch-views">
        <section v-for="(view, group) in views" :key="view.letter" class="encoder-batch-view" :class="'view-' + view.letter">
          <header>
            <h4>{{ t(view.name) }}</h4>
            <span>{{ t('detail.affine.encoderBatch.range', { first: group * batchSize + 1, last: (group + 1) * batchSize }) }}</span>
          </header>
          <ol class="encoder-batch-tiles" role="list">
            <li v-for="(item, i) in trainingBatch" :key="item.key">
              <SignatureTile :src="images[item.key + view.letter]" :ink="item[view.ink]"
                :label="t('detail.affine.encoderBatch.sample', { view: t(view.name), n: i + 1 })" />
              <span aria-hidden="true">{{ i + 1 }}</span>
            </li>
          </ol>
        </section>
      </div>
    </section>

    <details class="affine-magnifier">
      <summary>{{ t('detail.affine.magnify') }}</summary>
      <p>{{ t('detail.affine.simulation') }}</p>
      <div class="affine-interactive">
        <figure class="affine-overlay" :style="{ '--divider': divider + '%' }">
          <SignatureTile :src="images[sample.key]" :ink="sample.ink" :label="t('viewA')" :style="magnify(0)" />
          <div class="affine-overlay-b">
            <SignatureTile :src="images[sample.key]" :ink="sample.ink" :label="t('viewB')" :style="magnify(1)" />
          </div>
          <i aria-hidden="true" />
        </figure>
        <label class="lab-slider">{{ t('lab.affineStrength') }} <strong>{{ strength }}×</strong>
          <input v-model.number="strength" type="range" min="1" max="8" />
        </label>
        <label class="lab-slider">{{ t('lab.affineCompare') }}
          <input v-model.number="divider" type="range" min="0" max="100" />
        </label>
      </div>
    </details>
  </div>
</template>
