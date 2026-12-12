<script setup>
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'

defineProps({ samples: { type: Array, required: true }, images: { type: Object, required: true } })
const { t } = useI18n()
</script>

<template>
  <foreignObject x="10" y="296" width="135" height="154">
    <div xmlns="http://www.w3.org/1999/xhtml" class="paper-signatures">
      <SignatureTile v-for="sample in samples" :key="sample.key" :src="images[sample.key]"
        :ink="sample.ink" :label="t('genuine')" />
    </div>
  </foreignObject>
  <g aria-hidden="true">
    <rect x="188" y="365" width="15" height="16" fill="white" />
    <path d="M207 368L215 372.5L207 377Z" fill="#787e74" />
  </g>
</template>
