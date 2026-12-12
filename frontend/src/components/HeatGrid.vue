<script setup>
import { computed } from 'vue'

const props = defineProps({
  values: { type: Array, required: true },
  columns: { type: Number, default: 8 },
  rows: { type: Number, default: 4 },
  palette: { type: String, default: 'green' },
  signed: Boolean,
  range: Number,
  label: { type: String, default: '' },
})
const maximum = computed(() => props.range ?? Math.max(1e-8, ...props.values.map(value => Math.abs(value))))

function color(value) {
  const intensity = Math.min(1, Math.abs(value) / maximum.value)
  if (props.palette === 'ink') {
    return 'rgb(' + [214, 205, 198].map((decrease, i) => Math.round([250, 250, 242][i] - decrease * intensity ** .7)).join(' ') + ')'
  }
  const hue = props.signed && value < 0 ? 32 : props.palette === 'blue' ? 199 : 137
  return 'hsl(' + hue + ' ' + (36 + 18 * intensity) + '% ' + (96 - 62 * intensity ** .66) + '%)'
}
</script>

<template>
  <div class="heat-grid" :style="{ '--columns': columns, '--rows': rows }" role="img" :aria-label="label">
    <span v-for="(value, index) in values" :key="index" :style="{ backgroundColor: color(value) }" :title="value.toFixed(5)" />
  </div>
</template>
