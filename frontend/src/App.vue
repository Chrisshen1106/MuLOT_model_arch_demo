<script setup>
import { computed, defineAsyncComponent, nextTick, onMounted, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowRight, BookOpen, ChevronDown, Globe2, X } from '@lucide/vue'
import { formulas, inferenceSteps } from './lesson'
import ArchitectureMap from './components/ArchitectureMap.vue'
import ArchitectureOverview from './components/ArchitectureOverview.vue'
const TrainingStage = defineAsyncComponent(() => import('./components/TrainingStage.vue'))
const InferenceStage = defineAsyncComponent(() => import('./components/InferenceStage.vue'))
const FormulaBlock = defineAsyncComponent(() => import('./components/FormulaBlock.vue'))
const DataPanel = defineAsyncComponent(() => import('./components/DataPanel.vue'))
const VicregExample = defineAsyncComponent(() => import('./components/VicregExample.vue'))
const FusionStage = defineAsyncComponent(() => import('./components/FusionStage.vue'))

const { t, locale } = useI18n()
const trace = shallowRef()
const publicImages = Object.fromEntries(Object.entries(
  import.meta.glob('../../data/signatures/*.webp', { eager: true, import: 'default', query: '?url' }),
).map(([path, url]) => [path.slice(path.lastIndexOf('/') + 1, -5), url]))
const localImages = shallowRef(null)
const images = computed(() => localImages.value ?? publicImages)
const signatureNote = computed(() => t(localImages.value ? 'figure.localSignatures' : 'figure.synthetic'))
const error = ref(false)
const dialog = ref()
const detailTitle = ref()
const detailBody = ref()
const stage = ref('')
const affineIndex = ref(0)
const query = ref(0)
const reference = ref(0)
const threshold = ref(.25)
const mark = import.meta.env.BASE_URL + 'mark.svg'
const classifierStages = ['name', 'writer']
const inputStages = ['split', 'affine']
const preview = computed(() => trace.value?.preview ?? trace.value?.training)
const diagramSamples = computed(() => {
  const batch = preview.value?.batch ?? []
  const [anchor] = batch
  return batch.filter(sample => sample.writer === anchor.writer && sample.name === anchor.name).slice(0, 3)
})
const isInference = computed(() => inferenceSteps.includes(stage.value))
const isInput = computed(() => inputStages.includes(stage.value) || stage.value === 'batch')
const tabs = computed(() => isInference.value ? inferenceSteps : isInput.value ? inputStages : classifierStages)
const showsSignature = computed(() => !['grca', 'cotuplet', 'vicreg'].includes(stage.value))
const detailStage = computed(() => ({ name: 'identity', writer: 'identity', fusion: 'encoder' })[stage.value] || stage.value)
const identityHead = computed(() => classifierStages.includes(stage.value) ? stage.value : undefined)
const lead = computed(() => {
  const id = stage.value
  if (id === 'batch' && trace.value?.preview) return t('detail.batch.intro')
  if (['split', 'encoder', 'grca', 'cotuplet', 'gaussian', 'vicreg'].includes(id)) return ''
  if ((id === 'name' || id === 'writer') && trace.value?.preview?.identity) return t('detail.identityIntro')
  return t('lab.intro.' + id)
})

watch(locale, language => {
  document.documentElement.lang = language === 'en' ? 'en' : 'zh-Hant'
  localStorage.setItem('mulot-locale', language)
}, { immediate: true })

watch(stage, () => { if (detailBody.value) detailBody.value.scrollTop = 0 }, { flush: 'post' })

function changeStage(id) {
  stage.value = id
}

async function openStage(id) {
  if (id === 'affine') affineIndex.value = 0
  changeStage(id)
  await nextTick()
  if (!dialog.value.open) dialog.value.showModal()
}

async function showAffine(index) {
  affineIndex.value = index
  changeStage('affine')
  await nextTick()
  detailTitle.value?.focus()
}

function closeStage() {
  dialog.value.close()
}

function clearClosedStage() {
  if (!dialog.value.open) stage.value = ''
}

async function loadLocalImages(capture) {
  if (!import.meta.env.DEV) return null
  const base = import.meta.env.BASE_URL + '__mulot-signatures/'
  const response = await fetch(base + 'index.json')
  if (!response.ok) return null
  const manifest = await response.json()
  if (manifest.capture !== capture || !Array.isArray(manifest.keys)) return null
  const keys = new Set(manifest.keys.filter(key => typeof key === 'string' && /^[a-z][0-9]+[ab]?$/.test(key)))
  if (!keys.size || !Object.keys(publicImages).every(key => keys.has(key))) return null
  return Object.fromEntries(Array.from(keys, key => [key, base + key + '.png']))
}

onMounted(async () => {
  try {
    const response = await fetch(import.meta.env.BASE_URL + 'trace.json', { cache: 'no-cache' })
    if (!response.ok) throw new Error('Trace unavailable')
    const data = await response.json()
    if (data.schema !== 4) throw new Error('Unsupported trace')
    localImages.value = await loadLocalImages(data.capture).catch(() => null)
    trace.value = data
    threshold.value = data.inference.threshold
  } catch {
    if (!trace.value) error.value = true
  }
})
</script>

<template>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="#" aria-label="MuLOT">
        <img :src="mark" alt="" width="30" height="30" /><span>MuLOT</span>
      </a>
      <button type="button" class="language-button" :aria-label="t('language')" @click="locale = locale === 'en' ? 'zh-TW' : 'en'">
        <Globe2 :size="16" /><span>{{ locale === 'en' ? 'English' : '繁體中文' }}</span>
      </button>
    </div>
  </header>

  <main class="site-main architecture-page">
    <div class="architecture-heading">
      <h1>{{ t('figure.title') }}</h1>
      <p>{{ t('figure.intro') }}</p>
    </div>
    <template v-if="trace">
      <ArchitectureMap :samples="diagramSamples" :images="images" @open="openStage" />
      <div class="architecture-footer">
        <p class="figure-note">{{ signatureNote }}</p>
        <button type="button" class="button button-outline" @click="openStage(inferenceSteps[0])">
          How to inference <ArrowRight :size="17" aria-hidden="true" />
        </button>
      </div>
    </template>
    <p v-else class="load-message" role="status">{{ t(error ? 'loadError' : 'loading') }}</p>
  </main>

  <dialog ref="dialog" class="detail-dialog film-dialog" aria-labelledby="detail-title" @close="clearClosedStage"
    @click.self="closeStage">
    <div v-if="stage && trace" class="detail-shell">
      <div class="detail-top">
        <h2 id="detail-title" ref="detailTitle" tabindex="-1">{{ t('lab.heading.' + stage) }}</h2>
        <div class="detail-controls">
          <button type="button" class="icon-button" :aria-label="t('arch.close')" autofocus @click="closeStage"><X :size="20" /></button>
        </div>
      </div>
      <div ref="detailBody" class="detail-body film-body">
        <nav v-if="isInference || identityHead || isInput" class="inference-tabs"
          :aria-label="t(isInference ? 'inference' : isInput ? 'figure.names.split' : 'figure.classifiers')">
          <button v-for="id in tabs" :key="id" type="button"
            :aria-current="id === stage || (stage === 'batch' && id === 'split') ? 'step' : undefined"
            @click="changeStage(id)">{{ t('figure.names.' + id) }}</button>
        </nav>
        <div v-if="lead" class="lab-lead"><p>{{ lead }}</p></div>
        <p v-if="showsSignature" class="figure-note signature-source-note">{{ signatureNote }}</p>
        <DataPanel v-if="stage === 'split'" :trace="trace" :images="images" @batch="changeStage('batch')" />
        <VicregExample v-else-if="stage === 'vicreg'" :training="trace.preview?.vicreg ? preview : trace.training" :batch-shape="trace.training.branches"
          :held-out="Boolean(trace.preview?.vicreg)" :images="images" :signature-note="signatureNote" />
        <FusionStage v-else-if="stage === 'fusion'" :training="preview" :source="images[preview.batch[0].key + 'a']" />
        <TrainingStage v-else-if="!isInference" :key="stage" :stage="detailStage" :head="identityHead" :trace="trace" :images="images"
          :affine-index="affineIndex" :progress="0" @show-affine="showAffine" />
        <InferenceStage v-else :key="stage" v-bind="{ stage, trace, images }" :progress="0"
          v-model:query-index="query" v-model:reference-index="reference" v-model:threshold="threshold" />
        <button v-if="stage === 'batch' && !trace.preview" class="text-button" type="button" @click="showAffine(0)">
          {{ t('figure.names.affine') }} →
        </button>
        <details :key="'detail-' + stage" class="math-details">
          <summary><BookOpen :size="17" />{{ t('math') }}<ChevronDown :size="16" /></summary>
          <p>{{ t('stages.' + detailStage + '.3') }}</p>
          <FormulaBlock :expressions="formulas[detailStage]" />
        </details>
      </div>
    </div>
    <ArchitectureOverview v-if="stage && trace" :stage="stage" :samples="diagramSamples" :images="images" />
  </dialog>
</template>
