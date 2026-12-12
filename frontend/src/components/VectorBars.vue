<script setup>
import { computed } from 'vue'
import { fmt } from '../lesson'

const props = defineProps({
  first: { type: Array, required: true }, second: Array, target: Number,
  label: { type: String, default: '' }, color: { type: String, default: 'forest' },
})
const signed = computed(() => [...props.first, ...(props.second || [])].some(value => value < 0))
const limit = computed(() => Math.max(1e-6, props.target || 0, ...[...props.first, ...(props.second || [])].map(Math.abs)) * 1.08)

function barStyle(value) {
  const height = 100 * Math.abs(value) / limit.value / (signed.value ? 2 : 1)
  return { bottom: (signed.value ? 50 - (value < 0 ? height : 0) : 0) + '%', height: Math.max(1, height) + '%' }
}
</script>

<template>
  <div class="vector-bars" :class="[{ signed }, color]" role="img" :aria-label="label">
    <div v-if="target" class="vector-target" :style="{ bottom: 100 * target / limit + '%' }" />
    <div v-for="(value, index) in first" :key="index" class="vector-column"
      :title="(index + 1) + ' · ' + fmt(value) + (second ? ' / ' + fmt(second[index]) : '')">
      <span :style="barStyle(value)" />
      <span v-if="second" :style="barStyle(second[index])" />
    </div>
  </div>
</template>
