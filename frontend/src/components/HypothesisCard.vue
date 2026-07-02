<script setup>
import Badge from './Badge.vue';

const props = defineProps({
  hypothesis: Object,
  onClick: Function
});

defineEmits(['click']);
</script>

<template>
  <div 
    :class="['bg-white rounded-xl border border-slate-200 shadow-sm hover:border-sky-500 transition-all cursor-pointer group mb-4 overflow-hidden', props.onClick ? 'cursor-pointer' : '']" 
    @click="$emit('click')"
  >
    <div class="p-5">
      <div class="flex justify-between items-start mb-3">
        <Badge :variant="'info'">{{ hypothesis.type }}</Badge>
        <div class="flex items-center space-x-2">
           <span class="text-xs text-slate-400 font-medium uppercase tracking-wider">Impact Score</span>
           <span class="text-lg font-bold text-sky-600">{{ Math.round(hypothesis.kpi_impact * 100) }}%</span>
        </div>
      </div>
      <h3 class="text-lg font-semibold text-slate-800 mb-2 group-hover:text-sky-700 transition-colors">
        {{ hypothesis.title }}
      </h3>
      <p class="text-slate-600 text-sm line-clamp-2 mb-4">
        {{ hypothesis.description }}
      </p>
      <div class="grid grid-cols-3 gap-4 pt-4 border-t border-slate-100">
        <div class="text-center">
          <p class="text-[10px] uppercase text-slate-400 font-bold mb-1">Новизна</p>
          <p class="text-sm font-semibold text-slate-700">{{ Math.round(hypothesis.novelty * 100) }}%</p>
        </div>
        <div class="text-center border-x border-slate-100">
          <p class="text-[10px] uppercase text-slate-400 font-bold mb-1">Риск</p>
          <p class="text-sm font-semibold text-rose-600">{{ Math.round(hypothesis.risk * 100) }}%</p>
        </div>
        <div class="text-center">
          <p class="text-[10px] uppercase text-slate-400 font-bold mb-1">Ценность</p>
          <p class="text-sm font-semibold text-emerald-600">{{ Math.round(hypothesis.value * 100) }}%</p>
        </div>
      </div>
    </div>
  </div>
</template>
