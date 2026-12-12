<script setup>
import { computed, defineAsyncComponent, nextTick, onMounted, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { BookOpen, ChevronDown, Globe2, X } from '@lucide/vue'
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
const images = shallowRef({})
const error = ref(false)
const imageError = ref(false)
const imageInput = ref()
const dialog = ref()
const detailTitle = ref()
const detailBody = ref()
const stage = ref('')
const affineIndex = ref(0)
const query = ref(0)
const reference = ref(0)
const threshold = ref(.25)
const mark = import.meta.env.BASE_URL + 'mark.svg'
const imagePackStorageKey = 'mulot-hansig-images'
const classifierStages = ['name', 'writer']
const preview = computed(() => trace.value?.preview ?? trace.value?.training)
const needsSignatureImport = computed(() => {
  if (stage.value === 'split') return !images.value.b0
  if (stage.value === 'affine' && trace.value?.training.batch.some(({ key }) => !images.value[key + 'a'] || !images.value[key + 'b'])) return true
  return ['affine', 'encoder', 'fusion', 'vicreg'].includes(stage.value) && !images.value[preview.value?.batch[0].key + 'a']
})
const diagramSamples = computed(() => {
  const batch = preview.value?.batch ?? []
  const [anchor] = batch
  return batch.filter(sample => sample.writer === anchor.writer && sample.name === anchor.name).slice(0, 3)
})
const isInference = computed(() => inferenceSteps.includes(stage.value))
const detailStage = computed(() => ({ name: 'identity', writer: 'identity', fusion: 'encoder' })[stage.value] || stage.value)
const identityHead = computed(() => classifierStages.includes(stage.value) ? stage.value : undefined)
const lead = computed(() => {
  const id = stage.value
  if (id === 'batch' && trace.value?.preview) return t('detail.batch.intro')
  if (['split', 'encoder', 'grca', 'cotuplet', 'gaussian'].includes(id)) return ''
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

function acceptImages(pack) {
  if (pack?.capture !== trace.value.capture || !pack.images || typeof pack.images !== 'object') {
    throw new Error('Mismatched images')
  }
  const content = {}
  for (const [key, image] of Object.entries(pack.images)) {
    if (!/^(scan|donor|b(?:[0-9]|[1-3][0-9]|4[0-7])[ab]?|p[0-2][ab]?|r[0-9]|q[01])$/.test(key)
        || typeof image !== 'string' || !/^data:image\/png;base64,[A-Za-z0-9+/]+=*$/.test(image)) {
      throw new Error('Invalid image')
    }
    content[key] = image
  }
  if (!content.b0 || !content.r0 || !content.q0) throw new Error('Missing images')
  images.value = content
  imageError.value = false
}

async function importImages(event) {
  const [file] = event.target.files
  if (!file) return
  try {
    if (file.size > 18_000_000) throw new Error('Image pack too large')
    const content = await file.text()
    acceptImages(JSON.parse(content))
    try {
      sessionStorage.setItem(imagePackStorageKey, content)
    } catch {
      // Images are still available in the current page when storage is full or blocked.
    }
  } catch {
    imageError.value = true
  } finally {
    event.target.value = ''
  }
}

onMounted(async () => {
  try {
    const response = await fetch(import.meta.env.BASE_URL + 'trace.json', { cache: 'no-cache' })
    if (!response.ok) throw new Error('Trace unavailable')
    const data = await response.json()
    if (data.schema !== 4) throw new Error('Unsupported trace')
    trace.value = data
    threshold.value = data.inference.threshold
    try {
      const saved = sessionStorage.getItem(imagePackStorageKey)
      if (saved) acceptImages(JSON.parse(saved))
    } catch {
      // A saved pack may belong to another trace or the browser may block storage.
    }
    if (response.headers.get('X-MuLOT-Local-Images') === '1') {
      const local = await fetch(import.meta.env.BASE_URL + '__hansig-local')
      if (local.ok) acceptImages(await local.json())
    }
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
    <ArchitectureMap v-if="trace" :samples="diagramSamples" :images="images" @open="openStage" />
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
        <nav v-if="isInference || identityHead" class="inference-tabs"
          :aria-label="t(isInference ? 'inference' : 'figure.classifiers')">
          <button v-for="id in isInference ? inferenceSteps : classifierStages" :key="id" type="button"
            :aria-current="id === stage ? 'step' : undefined" @click="changeStage(id)">{{ t('figure.names.' + id) }}</button>
        </nav>
        <div v-if="lead" class="lab-lead"><p>{{ lead }}</p></div>
        <div v-if="needsSignatureImport" class="signature-import">
          <input ref="imageInput" type="file" accept=".json,application/json" hidden @change="importImages" />
          <button type="button" class="button button-small button-outline" @click="imageInput.click()">{{ t('arch.importImages') }}</button>
          <span v-if="imageError" class="error" role="alert">{{ t('invalidPack') }}</span>
        </div>
        <DataPanel v-if="stage === 'split'" :trace="trace" :images="images" @batch="changeStage('batch')" />
        <VicregExample v-else-if="stage === 'vicreg'" :training="trace.preview?.vicreg ? preview : trace.training"
          :held-out="Boolean(trace.preview?.vicreg)" :images="images" />
        <FusionStage v-else-if="stage === 'fusion'" :training="preview" :source="images[preview.batch[0].key + 'a']" />
        <TrainingStage v-else-if="!isInference" :key="stage" :stage="detailStage" :head="identityHead" :trace="trace" :images="images"
          :affine-index="affineIndex" :progress="0" @show-affine="showAffine" />
        <InferenceStage v-else :key="stage" v-bind="{ stage, trace, images }" :progress="0"
          v-model:query-index="query" v-model:reference-index="reference" v-model:threshold="threshold" />
        <button v-if="(stage === 'batch' && !trace.preview) || stage === 'update'" class="text-button" type="button"
          @click="stage === 'batch' ? showAffine(0) : changeStage('match')">
          {{ t(stage === 'batch' ? 'figure.names.affine' : 'figure.names.match') }} →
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
