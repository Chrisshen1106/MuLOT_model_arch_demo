<script setup>
import { ref, watch } from 'vue'
import HeatGrid from './HeatGrid.vue'

const props = defineProps({
  src: String,
  ink: { type: Array, required: true },
  label: { type: String, default: '' },
  grid: Boolean,
})
const imageFailed = ref(false)
watch(() => props.src, () => { imageFailed.value = false })
</script>

<template>
  <div class="signature-tile" :class="{ 'signature-grid': grid }">
    <img v-if="src && !imageFailed" :key="src" :src="src" :alt="label" width="220" height="150"
      draggable="false" @error="imageFailed = true" />
    <HeatGrid v-else :values="ink" palette="ink" :label="label" />
  </div>
</template>
