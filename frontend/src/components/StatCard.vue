<template>
  <div :class="['bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex items-center space-x-4', props.class]">
    <div :class="['p-3 rounded-lg', props.colorClass]">
      <component :is="props.icon" :size="24" class="text-white" />
    </div>
    <div>
      <p class="text-sm text-slate-500 font-medium">{{ label }}</p>
      <p class="text-xl font-bold text-slate-800">{{ value }}</p>
    </div>
  </div>
</template>

<script setup>
import { defineProps } from 'vue';

const props = defineProps({
  icon: Object,
  label: String,
  value: [String, Number],
  colorClass: String,
  class: String
});
</script>
