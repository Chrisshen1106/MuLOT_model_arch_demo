<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { figure, hotspots } from '../architecture'
import ArchitectureGrca from './ArchitectureGrca.vue'
import ArchitectureInputs from './ArchitectureInputs.vue'

const props = defineProps({
  stage: { type: String, required: true }, samples: { type: Array, required: true }, images: { type: Object, required: true },
})
const { t } = useI18n()
const hotspot = computed(() => hotspots.find(({ id }) => id === (['affine', 'batch'].includes(props.stage) ? 'split' : props.stage)))
const outline = computed(() => hotspot.value?.path)
</script>

<template>
  <figure class="architecture-overview">
    <figcaption>
      <span>{{ t('figure.location') }}</span>
      <strong>{{ t('figure.names.' + (hotspot?.id ?? stage)) }}</strong>
    </figcaption>
    <svg :viewBox="figure.viewBox" aria-hidden="true">
      <defs v-if="outline">
        <mask id="overview-spotlight" maskUnits="userSpaceOnUse" x="0" y="0" :width="figure.width" :height="figure.height">
          <rect :width="figure.width" :height="figure.height" fill="white" />
          <path :d="outline" fill="black" />
        </mask>
      </defs>
      <image :href="figure.source" :width="figure.width" :height="figure.height" />
      <rect class="mff-encoder-frame" v-bind="figure.encoderFrame" />
      <ArchitectureInputs :samples="samples" :images="images" />
      <path :d="figure.inputWire" stroke="#787e74" stroke-width="1.75" />
      <ArchitectureGrca />
      <template v-if="outline">
        <rect :width="figure.width" :height="figure.height" class="overview-dimmer" mask="url(#overview-spotlight)" />
        <path class="overview-outline" :d="outline" />
      </template>
    </svg>
  </figure>
</template>
