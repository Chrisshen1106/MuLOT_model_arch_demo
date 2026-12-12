<script setup>
import { computed } from 'vue'
import katex from 'katex'

const props = defineProps({ expressions: { type: Array, required: true } })
const rendered = computed(() => props.expressions.map(expression => katex.renderToString(expression, {
  displayMode: true,
  throwOnError: false,
  trust: false,
})))
</script>

<template>
  <div class="formula-stack">
    <div v-for="(html, index) in rendered" :key="index" class="formula" v-html="html" />
  </div>
</template>
