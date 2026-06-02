export interface Resumo {
  total_banco: number
  total_interno: number
  conciliados: number
  banco_sem_par: number
  interno_sem_par: number
  taxa_pct: number
}

export interface ResultadoConciliacao {
  session_id: string
  resumo: Resumo
  conciliado_filename: string
  auditoria_filename: string
}

export type StatusProcessamento =
  | 'idle'
  | 'enviando'
  | 'processando'
  | 'concluido'
  | 'erro'

export function useConciliacao() {
  const config       = useRuntimeConfig()
  const apiBase      = config.public.apiBase as string

  const status       = ref<StatusProcessamento>('idle')
  const mensagem     = ref('')
  const resultado    = ref<ResultadoConciliacao | null>(null)
  const arquivoBanco = ref<File | null>(null)
  const arquivoInterno = ref<File | null>(null)

  function resetar() {
    status.value       = 'idle'
    mensagem.value     = ''
    resultado.value    = null
    arquivoBanco.value = null
    arquivoInterno.value = null
  }

  async function processar() {
    if (!arquivoBanco.value || !arquivoInterno.value) {
      mensagem.value = 'Selecione os dois arquivos antes de processar.'
      return
    }

    status.value   = 'enviando'
    mensagem.value = 'Enviando arquivos para a API...'
    resultado.value = null

    const form = new FormData()
    form.append('banco',    arquivoBanco.value)
    form.append('interno',  arquivoInterno.value)

    try {
      status.value   = 'processando'
      mensagem.value = 'Processando conciliação...'

      const res = await $fetch<ResultadoConciliacao>(`${apiBase}/conciliar`, {
        method: 'POST',
        body: form,
      })

      resultado.value = res
      status.value    = 'concluido'
      mensagem.value  = `Conciliação concluída! Taxa: ${res.resumo.taxa_pct}%`
    }
    catch (err: any) {
      status.value   = 'erro'
      mensagem.value = err?.data?.detail || err?.message || 'Erro desconhecido ao processar.'
    }
  }

  function urlDownload(tipo: 'conciliado' | 'auditoria') {
    if (!resultado.value) return ''
    return `${apiBase}/download/${resultado.value.session_id}/${tipo}`
  }

  async function baixar(tipo: 'conciliado' | 'auditoria') {
    const url = urlDownload(tipo)
    if (!url || !resultado.value) return

    const filename = tipo === 'conciliado'
      ? resultado.value.conciliado_filename
      : resultado.value.auditoria_filename

    const blob = await $fetch<Blob>(url, { responseType: 'blob' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = filename
    link.click()
    URL.revokeObjectURL(link.href)
  }

  return {
    status,
    mensagem,
    resultado,
    arquivoBanco,
    arquivoInterno,
    processar,
    baixar,
    resetar,
  }
}
