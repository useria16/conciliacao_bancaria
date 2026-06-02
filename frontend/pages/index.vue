<script setup lang="ts">
const {
  status,
  mensagem,
  resultado,
  arquivoBanco,
  arquivoInterno,
  processar,
  baixar,
  resetar,
} = useConciliacao()

const podeProcessar = computed(() =>
  !!arquivoBanco.value && !!arquivoInterno.value
  && status.value !== 'processando'
  && status.value !== 'enviando'
)

const etapas = [
  { key: 'upload',    label: 'Upload' },
  { key: 'processar', label: 'Processamento' },
  { key: 'resultado', label: 'Resultado' },
]

const etapaAtual = computed(() => {
  if (status.value === 'concluido') return 'resultado'
  if (status.value === 'enviando' || status.value === 'processando') return 'processar'
  return 'upload'
})

function etapaStatus(key: string) {
  const ordem = ['upload', 'processar', 'resultado']
  const atual  = ordem.indexOf(etapaAtual.value)
  const idx    = ordem.indexOf(key)
  if (idx < atual)  return 'done'
  if (idx === atual) return 'active'
  return 'pending'
}
</script>

<template>
  <div class="min-h-screen bg-slate-50">

    <!-- Header -->
    <header class="bg-daxx-navy border-b border-white/10 sticky top-0 z-10">
      <div class="max-w-5xl mx-auto px-6 h-16 flex items-center justify-between">
        <img
          src="~/assets/images/logo-daxx.png"
          alt="Daxx Omnimedia"
          class="h-10 w-auto brightness-0 invert"
        />
        <span class="text-xs font-semibold text-daxx-cyan/80 bg-daxx-cyan/10 border border-daxx-cyan/20 px-3 py-1.5 rounded-full tracking-wide">
          Conciliação Bancária · Automação
        </span>
      </div>
    </header>

    <main class="max-w-5xl mx-auto px-6 py-10 space-y-8">

      <!-- Stepper -->
      <div class="flex items-center gap-2">
        <template v-for="(etapa, idx) in etapas" :key="etapa.key">
          <div class="flex items-center gap-2">
            <div
              class="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all duration-300"
              :class="{
                'bg-daxx-cyan text-daxx-navy': etapaStatus(etapa.key) === 'active',
                'bg-emerald-500 text-white':    etapaStatus(etapa.key) === 'done',
                'bg-slate-200 text-slate-400':  etapaStatus(etapa.key) === 'pending',
              }"
            >
              <svg v-if="etapaStatus(etapa.key) === 'done'" class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="3">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
              <span v-else>{{ idx + 1 }}</span>
            </div>
            <span
              class="text-xs font-semibold transition-colors duration-300"
              :class="{
                'text-daxx-navy':  etapaStatus(etapa.key) === 'active',
                'text-emerald-600': etapaStatus(etapa.key) === 'done',
                'text-slate-400':   etapaStatus(etapa.key) === 'pending',
              }"
            >
              {{ etapa.label }}
            </span>
          </div>
          <div v-if="idx < etapas.length - 1" class="flex-1 h-px bg-slate-200 max-w-16" />
        </template>
      </div>

      <!-- Seção de Upload -->
      <section class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div class="px-6 py-5 border-b border-slate-100 flex items-center gap-3">
          <div class="w-1 h-5 bg-daxx-cyan rounded-full" />
          <div>
            <h2 class="text-base font-semibold text-slate-900">Arquivos para conciliação</h2>
            <p class="text-sm text-slate-400 mt-0.5">Selecione o extrato bancário e a planilha operacional no formato .xlsx</p>
          </div>
        </div>

        <div class="p-6 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="space-y-2">
            <div class="flex items-center gap-2">
              <div class="w-5 h-5 rounded bg-daxx-light flex items-center justify-center">
                <svg class="w-3 h-3 text-daxx-cyan" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
                </svg>
              </div>
              <span class="text-xs font-semibold text-slate-600 uppercase tracking-wide">Extrato Bancário</span>
            </div>
            <UploadZone
              label="Selecionar extrato do banco"
              sublabel="Arquivo exportado do sistema bancário"
              v-model="arquivoBanco"
            />
          </div>

          <div class="space-y-2">
            <div class="flex items-center gap-2">
              <div class="w-5 h-5 rounded bg-daxx-light flex items-center justify-center">
                <svg class="w-3 h-3 text-daxx-cyan" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
                </svg>
              </div>
              <span class="text-xs font-semibold text-slate-600 uppercase tracking-wide">Planilha Interna</span>
            </div>
            <UploadZone
              label="Selecionar planilha interna"
              sublabel="Planilha operacional interna"
              v-model="arquivoInterno"
            />
          </div>
        </div>

        <!-- Rodapé com ação -->
        <div class="px-6 pb-6 flex items-center gap-4">
          <button
            :disabled="!podeProcessar"
            class="flex items-center gap-2.5 px-5 py-2.5 rounded-xl text-sm font-semibold transition-all duration-200"
            :class="podeProcessar
              ? 'bg-daxx-cyan hover:bg-cyan-300 text-daxx-navy shadow-sm cursor-pointer'
              : 'bg-slate-100 text-slate-400 cursor-not-allowed'"
            @click="processar"
          >
            <svg
              v-if="status === 'enviando' || status === 'processando'"
              class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24"
            >
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            <svg v-else class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            {{ status === 'enviando' || status === 'processando' ? 'Processando...' : 'Processar Conciliação' }}
          </button>

          <button
            v-if="status !== 'idle'"
            class="text-sm text-slate-400 hover:text-slate-700 transition"
            @click="resetar"
          >
            Recomeçar
          </button>

          <div class="ml-auto flex items-center gap-4 text-xs text-slate-400">
            <span class="flex items-center gap-1.5" :class="arquivoBanco ? 'text-daxx-cyan font-medium' : ''">
              <span class="w-1.5 h-1.5 rounded-full transition-colors" :class="arquivoBanco ? 'bg-daxx-cyan' : 'bg-slate-300'" />
              Banco
            </span>
            <span class="flex items-center gap-1.5" :class="arquivoInterno ? 'text-daxx-cyan font-medium' : ''">
              <span class="w-1.5 h-1.5 rounded-full transition-colors" :class="arquivoInterno ? 'bg-daxx-cyan' : 'bg-slate-300'" />
              Interno
            </span>
          </div>
        </div>
      </section>

      <!-- Status de processamento -->
      <Transition name="fade">
        <div
          v-if="status === 'enviando' || status === 'processando' || status === 'erro'"
          class="rounded-2xl border px-5 py-4 flex items-center gap-4"
          :class="status === 'erro'
            ? 'bg-red-50 border-red-200'
            : 'bg-daxx-navy border-daxx-cyan/20'"
        >
          <div v-if="status !== 'erro'" class="flex-shrink-0">
            <svg class="w-5 h-5 text-daxx-cyan animate-spin" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>
          <div v-else>
            <svg class="w-5 h-5 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div>
            <p class="text-sm font-semibold" :class="status === 'erro' ? 'text-red-700' : 'text-white'">
              {{ status === 'enviando' ? 'Enviando arquivos...' : status === 'processando' ? 'Executando conciliação...' : 'Erro no processamento' }}
            </p>
            <p class="text-xs mt-0.5" :class="status === 'erro' ? 'text-red-500' : 'text-daxx-cyan/60'">
              {{ mensagem }}
            </p>
          </div>
        </div>
      </Transition>

      <!-- Resultado -->
      <Transition name="slide-up">
        <section v-if="resultado" class="space-y-4">

          <ResumoCard :resumo="resultado.resumo" />

          <!-- Downloads -->
          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <div class="px-6 py-5 border-b border-slate-100 flex items-center gap-3">
              <div class="w-1 h-5 bg-daxx-cyan rounded-full" />
              <div>
                <h3 class="text-base font-semibold text-slate-900">Arquivos gerados</h3>
                <p class="text-sm text-slate-400 mt-0.5">Clique para baixar.</p>
              </div>
            </div>

            <div class="p-6 grid grid-cols-1 sm:grid-cols-2 gap-3">
              <!-- Planilha Conciliada -->
              <button
                class="group flex items-center gap-4 p-4 rounded-xl border-2 border-slate-200 hover:border-daxx-cyan hover:bg-daxx-light transition-all text-left"
                @click="baixar('conciliado')"
              >
                <div class="flex-shrink-0 w-10 h-10 bg-slate-100 group-hover:bg-daxx-cyan rounded-xl flex items-center justify-center transition-colors">
                  <svg class="w-5 h-5 text-slate-500 group-hover:text-daxx-navy transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                </div>
                <div class="flex-1 min-w-0">
                  <p class="text-sm font-semibold text-slate-900">Planilha Conciliada</p>
                  <p class="text-xs text-slate-400 truncate mt-0.5">{{ resultado.conciliado_filename }}</p>
                </div>
                <svg class="w-4 h-4 text-slate-300 group-hover:text-daxx-cyan flex-shrink-0 transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
                </svg>
              </button>

              <!-- Auditoria -->
              <button
                class="group flex items-center gap-4 p-4 rounded-xl border-2 border-slate-200 hover:border-daxx-cyan hover:bg-daxx-light transition-all text-left"
                @click="baixar('auditoria')"
              >
                <div class="flex-shrink-0 w-10 h-10 bg-slate-100 group-hover:bg-daxx-cyan rounded-xl flex items-center justify-center transition-colors">
                  <svg class="w-5 h-5 text-slate-500 group-hover:text-daxx-navy transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <div class="flex-1 min-w-0">
                  <p class="text-sm font-semibold text-slate-900">Relatório de Auditoria</p>
                  <p class="text-xs text-slate-400 truncate mt-0.5">{{ resultado.auditoria_filename }}</p>
                </div>
                <svg class="w-4 h-4 text-slate-300 group-hover:text-daxx-cyan flex-shrink-0 transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>

        </section>
      </Transition>

    </main>

    <!-- Footer -->
    <footer class="mt-12 bg-daxx-navy py-6 flex flex-col items-center gap-2">
      <img src="~/assets/images/logo-daxx.png" alt="Daxx Omnimedia" class="h-10 w-auto brightness-0 invert opacity-60" />
      <p class="text-xs text-white/30">Conciliação Bancária · Automação {{ new Date().getFullYear() }}</p>
    </footer>

  </div>
</template>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

.slide-up-enter-active { transition: all 0.35s ease; }
.slide-up-enter-from { opacity: 0; transform: translateY(12px); }
</style>
