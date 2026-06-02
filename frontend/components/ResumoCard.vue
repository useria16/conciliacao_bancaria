<script setup lang="ts">
import type { Resumo } from '~/composables/useConciliacao'

const props = defineProps<{ resumo: Resumo }>()

const corBarra = computed(() => {
  if (props.resumo.taxa_pct >= 90) return 'bg-daxx-cyan'
  if (props.resumo.taxa_pct >= 70) return 'bg-amber-400'
  return 'bg-red-400'
})

const metricas = computed(() => [
  {
    label: 'Conciliados',
    valor: props.resumo.conciliados,
    total: props.resumo.total_interno,
    cor: 'text-emerald-600',
    bg: 'bg-emerald-50',
    border: 'border-emerald-100',
    icon: `<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />`,
    iconCor: 'text-emerald-500',
  },
  {
    label: 'Banco sem par',
    valor: props.resumo.banco_sem_par,
    total: props.resumo.total_banco,
    cor: 'text-amber-600',
    bg: 'bg-amber-50',
    border: 'border-amber-100',
    icon: `<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />`,
    iconCor: 'text-amber-500',
  },
  {
    label: 'Interno sem par',
    valor: props.resumo.interno_sem_par,
    total: props.resumo.total_interno,
    cor: 'text-rose-600',
    bg: 'bg-rose-50',
    border: 'border-rose-100',
    icon: `<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />`,
    iconCor: 'text-rose-400',
  },
])
</script>

<template>
  <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">

    <!-- Cabeçalho com taxa -->
    <div class="px-6 pt-6 pb-5 border-b border-slate-100">
      <div class="flex items-end justify-between mb-4">
        <div>
          <p class="text-xs font-semibold text-slate-400 uppercase tracking-widest mb-1">Taxa de conciliação</p>
          <div class="flex items-baseline gap-2">
            <span
              class="text-5xl font-bold tabular-nums"
              :class="resumo.taxa_pct >= 90 ? 'text-daxx-cyan' : resumo.taxa_pct >= 70 ? 'text-amber-500' : 'text-rose-500'"
            >
              {{ resumo.taxa_pct }}%
            </span>
            <span class="text-sm text-slate-400">automático</span>
          </div>
        </div>
        <div class="text-right">
          <p class="text-xs text-slate-400">Banco</p>
          <p class="text-xl font-semibold text-slate-700">{{ resumo.total_banco }}</p>
          <p class="text-xs text-slate-400 mt-1">Interno</p>
          <p class="text-xl font-semibold text-slate-700">{{ resumo.total_interno }}</p>
        </div>
      </div>

      <!-- Barra de progresso -->
      <div class="w-full bg-slate-100 rounded-full h-2">
        <div
          class="h-2 rounded-full transition-all duration-700"
          :class="corBarra"
          :style="{ width: `${resumo.taxa_pct}%` }"
        />
      </div>
    </div>

    <!-- Métricas -->
    <div class="grid grid-cols-3 divide-x divide-slate-100">
      <div
        v-for="m in metricas"
        :key="m.label"
        class="flex flex-col items-center gap-1 px-4 py-4"
      >
        <svg class="w-5 h-5 mb-1" :class="m.iconCor" fill="none" viewBox="0 0 24 24" stroke="currentColor" v-html="m.icon" />
        <span class="text-2xl font-bold" :class="m.cor">{{ m.valor }}</span>
        <span class="text-xs text-slate-400 text-center leading-tight">{{ m.label }}</span>
      </div>
    </div>

  </div>
</template>
