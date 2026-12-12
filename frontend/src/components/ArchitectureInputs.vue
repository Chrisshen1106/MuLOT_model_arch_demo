<script setup>
import { useI18n } from 'vue-i18n'
import SignatureTile from './SignatureTile.vue'

defineProps({ samples: { type: Array, required: true }, images: { type: Object, required: true } })
const { t } = useI18n()
</script>

<template>
  <foreignObject x="17" y="296" width="127" height="154">
    <div xmlns="http://www.w3.org/1999/xhtml" class="paper-signatures">
      <SignatureTile v-for="sample in samples" :key="sample.key" :src="images[sample.key]"
        :ink="sample.ink" :label="t('genuine')" />
    </div>
  </foreignObject>
</template>
