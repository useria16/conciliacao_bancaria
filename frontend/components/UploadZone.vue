<script setup lang="ts">
const props = defineProps<{
  label: string
  sublabel: string
  modelValue: File | null
}>()

const emit = defineEmits<{
  'update:modelValue': [file: File | null]
}>()

const isDragging = ref(false)
const inputRef   = ref<HTMLInputElement | null>(null)

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  emit('update:modelValue', input.files?.[0] ?? null)
}

function onDrop(e: DragEvent) {
  isDragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file?.name.endsWith('.xlsx')) emit('update:modelValue', file)
}

function remover(e: MouseEvent) {
  e.stopPropagation()
  emit('update:modelValue', null)
  if (inputRef.value) inputRef.value.value = ''
}

const sizeKb = computed(() =>
  props.modelValue ? (props.modelValue.size / 1024).toFixed(1) : null
)
</script>

<template>
  <div
    class="relative group rounded-2xl border-2 transition-all duration-200 cursor-pointer select-none"
    :class="[
      modelValue
        ? 'border-daxx-cyan/40 bg-white'
        : isDragging
          ? 'border-daxx-cyan bg-daxx-light'
          : 'border-dashed border-slate-300 bg-slate-50 hover:border-daxx-cyan/50 hover:bg-daxx-light/50',
    ]"
    @dragover.prevent="isDragging = true"
    @dragleave="isDragging = false"
    @drop.prevent="onDrop"
    @click="inputRef?.click()"
  >
    <input
      ref="inputRef"
      type="file"
      accept=".xlsx"
      class="sr-only"
      @change="onFileChange"
    />

    <!-- Estado: arquivo selecionado -->
    <div v-if="modelValue" class="flex items-center gap-4 px-5 py-4">
      <div class="flex-shrink-0 w-10 h-10 rounded-xl bg-emerald-50 flex items-center justify-center">
        <svg class="w-5 h-5 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
      </div>
      <div class="flex-1 min-w-0">
        <p class="text-sm font-semibold text-slate-800 truncate">{{ modelValue.name }}</p>
        <p class="text-xs text-slate-400 mt-0.5">{{ sizeKb }} KB · xlsx</p>
      </div>
      <div class="flex items-center gap-2">
        <span class="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-full px-2.5 py-1">
          <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
          </svg>
          Pronto
        </span>
        <button
          type="button"
          class="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-red-500 hover:bg-red-50 transition"
          @click="remover"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Estado: vazio -->
    <div v-else class="flex flex-col items-center justify-center gap-3 px-6 py-8">
      <div
        class="w-12 h-12 rounded-2xl flex items-center justify-center transition-colors"
        :class="isDragging ? 'bg-blue-100' : 'bg-slate-100 group-hover:bg-slate-200'"
      >
        <svg
          class="w-6 h-6 transition-colors"
          :class="isDragging ? 'text-blue-500' : 'text-slate-400'"
          fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"
        >
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
        </svg>
      </div>
      <div class="text-center">
        <p class="text-sm font-semibold text-slate-700">{{ label }}</p>
        <p class="text-xs text-slate-400 mt-1">{{ sublabel }}</p>
      </div>
      <span class="text-xs text-slate-400 bg-slate-100 rounded-full px-3 py-1">
        Arraste ou clique · .xlsx
      </span>
    </div>
  </div>
</template>
