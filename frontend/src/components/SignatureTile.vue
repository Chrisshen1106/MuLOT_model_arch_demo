<script setup>
import HeatGrid from './HeatGrid.vue'

defineProps({
  src: String,
  ink: { type: Array, required: true },
  label: { type: String, default: '' },
  grid: Boolean,
})
</script>

<template>
  <div class="signature-tile" :class="{ 'signature-grid': grid }">
    <img v-if="src" :src="src" :alt="label" draggable="false" />
    <HeatGrid v-else :values="ink" palette="ink" :label="label" />
  </div>
</template>
