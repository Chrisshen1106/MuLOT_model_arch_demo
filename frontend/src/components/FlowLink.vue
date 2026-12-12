<script setup>
defineProps({ moving: { type: Boolean, default: true } })
const shaft = 'M0 12H55'
</script>

<template>
  <svg class="flow-link" viewBox="0 0 56 24" preserveAspectRatio="none" aria-hidden="true">
    <path :d="shaft" />
    <path d="M49 7l6 5-6 5" />
    <path v-if="moving" class="flow-dot" d="M0 0h.02">
      <animateMotion :path="shaft" dur="1.5s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.12;.82;1" dur="1.5s" repeatCount="indefinite" />
    </path>
  </svg>
</template>
