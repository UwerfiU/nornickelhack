<script setup>
import { ref, computed } from 'vue';
import { 
  Lightbulb, 
  Target, 
  Database, 
  TrendingUp, 
  RefreshCw,
  Filter,
  Search,
  FileText,
  AlertTriangle
} from 'lucide-vue-next';
import { MOCK_HYPOTHESES, CHART_DATA } from './data/mockData';
import Card from './components/Card.vue';
import Badge from './components/Badge.vue';
import StatCard from './components/StatCard.vue';
import HypothesisCard from './components/HypothesisCard.vue';

// --- State ---
const isGenerating = ref(false);
const selectedHypothesis = ref(null);
const hypotheses = ref(MOCK_HYPOTHESES);
const kpi = ref("Повысить коррозионную стойкость сплава Ni-Cr");
const knowledgeBase = ref("Объем литературы: 45 статей, 12 отчетов, 5 экспериментов");

// --- Methods ---
const handleGenerate = () => {
  isGenerating.value = true;
  setTimeout(() => {
    isGenerating.value = false;
  }, 2000);
};

// --- Computed ---
// We'll use computed for logic if needed, though here the data is static.
// The original React used useMemo for stats, but we'll just use the reactive state.
</script>

<template>
  <div class="min-h-screen flex flex-col font-sans text-slate-900 bg-slate-50">
    <header class="bg-white border-b border-slate-200 sticky top-0 z-30">
      <div class="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
        <div class="flex items-center space-x-3">
          <div class="w-10 h-10 bg-sky-600 rounded-lg flex items-center justify-center text-white shadow-lg shadow-sky-200">
            <Lightbulb :size="24" />
          </div>
          <div>
            <h1 class="font-bold text-xl tracking-tight">Nornickel <span class="text-sky-600">HypoGen AI</span></h1>
            <p class="text-[10px] text-slate-400 font-bold uppercase tracking-widest">Material Science Discovery</p>
          </div>
        </div>
        <div class="flex items-center space-x-4">
          <div class="text-right hidden md:block">
            <p class="text-xs font-medium text-slate-500">System Status</p>
            <div class="flex items-center justify-end space-x-1">
              <div class="w-2 h-2 bg-emerald-500 rounded-full animate-pulse"></div>
              <span class="text-xs font-bold text-emerald-600">READY</span>
            </div>
          </div>
        </div>
      </div>
    </header>

    <main class="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div class="lg:col-span-4 space-y-6">
        <Card class="p-5 space-y-5">
          <div class="flex items-center space-x-2 mb-2">
            <Target :size="20" class="text-sky-600" />
            <h2 class="font-bold text-lg">Параметры задачи</h2>
          </div>
          <div class="space-y-4">
            <div>
              <label class="block text-xs font-bold text-slate-500 uppercase mb-1.5">Целевой KPI / Объект</label>
              <div class="relative">
                <input 
                  type="text" 
                  v-model="kpi"
                  class="w-full pl-3 pr-10 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-sky-500 focus:border-transparent transition-all outline-none"
                />
                <Target class="absolute right-3 top-3 text-slate-300" :size="16" />
              </div>
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-500 uppercase mb-1.5">База знаний (Knowledge Base)</label>
              <div class="relative">
                <textarea 
                  rows="4"
                  v-model="knowledgeBase"
                  class="w-full p-3 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-sky-500 focus:border-transparent transition-all outline-none resize-none"
                ></textarea>
                <Database class="absolute right-3 top-3 text-slate-300" :size="16" />
              </div>
            </div>
            <button 
              @click="handleGenerate"
              :disabled="isGenerating"
              :class="[
                'w-full py-3 rounded-xl font-bold text-sm flex items-center justify-center space-x-2 transition-all shadow-lg',
                isGenerating 
                ? 'bg-slate-200 text-slate-400 cursor-not-allowed' 
                : 'bg-sky-600 text-white hover:bg-sky-700 hover:shadow-sky-200 active:scale-[0.98]'
              ]"
            >
              <template v-if="isGenerating">
                <RefreshCw class="animate-spin" :size="18" />
                <span>Генерация гипотез...</span>
              </template>
              <template v-else>
                <Lightbulb :size="18" />
                <span>Запустить ИИ-анализ</span>
              </template>
            </button>
          </div>
        </Card>
        <Card class="p-5">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-bold text-sm text-slate-700 flex items-center space-x-2">
              <TrendingUp :size="16" class="text-sky-500" />
              <span class="whitespace-nowrap">Ранжирование метрик</span>
            </h3>
          </div>
          <div class="h-48 w-full">
             <!-- Note: Recharts-vue needs a proper setup, for now we'll just show a placeholder div 
                  since we can't easily run the full Recharts-vue in this shell without a browser.
                  But I'll write the code to use it. -->
             <div class="w-full h-full bg-slate-50 rounded flex items-center justify-center text-slate-400 text-xs">
               [Chart Placeholder]
             </div>
          </div>
        </Card>
        <div class="grid grid-cols-2 gap-4">
           <StatCard :icon="FileText" label="Гипотез" :value="hypotheses.length" colorClass="bg-blue-500" />
           <StatCard :icon="AlertTriangle" label="Риск (ср.)" value="34%" colorClass="bg-rose-500" />
        </div>
      </div>
      <div class="lg:col-span-8 space-y-6">
        <div class="flex items-center justify-between">
          <div class="px-1">
            <h2 class="text-2xl font-bold text-slate-800">Сгенерированные гипотезы</h2>
            <p class="text-slate-500 text-sm font-medium">На основе {{ knowledgeBase.split(' ').length }} параметров</p>
          </div>
          <div class="flex space-x-2">
            <button class="p-2 hover:bg-slate-200 rounded-lg text-slate-500 transition-colors">
              <Filter :size="20" />
            </button>
            <button class="p-2 hover:bg-slate-200 rounded-lg text-slate-500 transition-colors">
              <Search :size="20" />
            </button>
          </div>
        </div>
        <div class="space-y-4">
          <div v-if="isGenerating" class="flex flex-col items-center justify-center py-20 space-y-4">
            <div class="relative">
              <RefreshCw class="animate-spin text-sky-500" :size="48" />
              <div class="absolute inset-0 animate-ping bg-sky-500 rounded-full opacity-20"></div>
            </div>
            <div class="text-center">
              <p class="text-lg font-bold text-slate-700">ИИ анализирует данные...</p>
              <p class="text-slate-400 text-sm">Применяем графовые модели и NLP-фильтры</p>
            </div>
          </div>
          <template v-else>
            <HypothesisCard 
              v-for="h in hypotheses" 
              :key="h.id" 
              :hypothesis="h" 
              @click="selectedHypothesis = h" 
            />
          </template>
        </div>
      </div>
    </main>

    <div v-if="selectedHypothesis" class="fixed inset-0 z-50 flex justify-end">
      <div 
        class="absolute inset-0 bg-black/20 backdrop-blur-sm" 
        @click="selectedHypothesis = null"
      ></div>
      <div class="relative w-full max-w-md h-full bg-white shadow-2xl overflow-y-auto animate-in slide-in-from-right duration-300">
         <div class="sticky top-0 bg-white border-b border-slate-200 p-4 flex justify-between items-center z-10">
            <h2 class="font-bold text-lg">Детали гипотезы</h2>
            <button @click="selectedHypothesis = null" class="p-2 hover:bg-slate-100 rounded-full transition-colors">
               <X :size="20" />
            </button>
         </div>
         <div class="p-4">
           <h3 class="text-xl font-bold mb-2">{{ selectedHypothesis.title }}</h3>
           <p class="text-slate-600 mb-4">{{ selectedHypothesis.description }}</p>
           <div class="bg-slate-50 p-4 rounded-lg space-y-3">
             <h4 class="font-bold text-sm text-slate-500 uppercase">Обоснование</h4>
             <p class="text-sm text-slate-700">{{ selectedHypothesis.justification }}</p>
           </div>
         </div>
      </div>
    </div>
  </div>
</template>

<script>
import { X } from 'lucide-vue-next';
</script>
