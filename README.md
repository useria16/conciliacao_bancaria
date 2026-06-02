# Conciliação Bancária — Daxx Omnimedia

POC de conciliação bancária assistida. O usuário faz upload de duas planilhas Excel (extrato bancário + planilha interna) e o sistema gera automaticamente uma planilha conciliada, preservando o layout original e adicionando uma coluna de observação por linha.

---

## Arquitetura

```
conciliacao_bancaria/
├── frontend/           # Nuxt 4 · Vue 3 · TypeScript · Tailwind CSS
├── conciliacao-api/    # FastAPI · Python 3.12 · pandas · openpyxl · rapidfuzz
├── docker-compose.yml       # Ambiente de desenvolvimento (hot reload)
└── docker-compose.prod.yml  # Ambiente de produção
```

O frontend cuida exclusivamente de interface, upload e download. Toda a lógica de conciliação, leitura e geração de Excel fica na API Python.

---

## Fluxo

1. Usuário faz upload do **extrato bancário** (`.xlsx`)
2. Usuário faz upload da **planilha interna** (`.xlsx`)
3. Clica em **Processar Conciliação**
4. A API processa os dois arquivos e retorna um resumo
5. Usuário baixa a **Planilha Conciliada** e/ou o **Relatório de Auditoria**

---

## Lógica de conciliação

O motor compara os lançamentos do banco com os da planilha interna em **3 passes**:

| Passe | Critério |
|-------|----------|
| 1 | Correspondência exata por `(data, valor absoluto, sinal entrada/saída)` — único par |
| 2 | Múltiplos candidatos → desempate por similaridade de descrição (`rapidfuzz`, threshold 70) |
| 3 | Candidatos únicos residuais após o passe 2 |

### Resultado por linha

| Status | Cor na planilha | Observação |
|--------|-----------------|------------|
| Conciliado | Verde | "Conciliado automaticamente por valor, data e descrição." |
| Interno sem par | Amarelo | "Não foi encontrado lançamento correspondente no extrato bancário. Revisar." |
| Banco sem par (adicionado ao final) | Laranja | "Lançamento encontrado no banco, mas não localizado na planilha interna. Revisar." |

As **fórmulas originais** da planilha interna (ex: coluna Saldo `=H14+F15-G15`) são preservadas integralmente.

---

## Arquivos de entrada esperados

### Extrato bancário
- Extensão: `.xlsx`
- Colunas obrigatórias: `Data`, `Lançamento`, `Valor (R$)`
- Cabeçalho detectado automaticamente nas primeiras 40 linhas

### Planilha interna
- Extensão: `.xlsx`
- Colunas obrigatórias: `Data`, `Descrição Lançamento Banco`, `Entrada Extrato`, `Saída Extrato`
- Cabeçalho detectado automaticamente nas primeiras 40 linhas
- Funciona com qualquer nome de aba

### Arquivos gerados
| Arquivo | Descrição |
|---------|-----------|
| `CONCILIADO_INTERNO_*.xlsx` | Planilha interna com coluna Observação e cores |
| `RESULTADO_AUDITORIA_*.xlsx` | Relatório técnico com abas: Resumo, Conciliados, Banco_Sem_Par, Interno_Sem_Par |

---

## Rodar localmente (sem Docker)

**Terminal 1 — API:**
```bash
cd conciliacao-api
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Acesse: [http://localhost:3000](http://localhost:3000)

---

## Rodar com Docker (desenvolvimento)

```bash
docker compose up --build
```

- Frontend: [http://localhost:3000](http://localhost:3000)
- API: [http://localhost:8000](http://localhost:8000)
- API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Deploy em VPS

### 1. Clonar o repositório na VPS

```bash
git clone https://github.com/useria16/conciliacao_bancaria.git
cd conciliacao_bancaria
```

### 2. Configurar o IP

```bash
cp .env.example .env
nano .env
# Editar: VPS_IP=SEU_IP_AQUI
```

### 3. Build e start

```bash
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

### 4. Acessar

| Serviço | URL |
|---------|-----|
| App | `http://SEU_IP:3000` |
| API | `http://SEU_IP:8000` |

### Atualizar após mudanças

```bash
git pull
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

---

## Stack

| Camada | Tecnologia |
|--------|------------|
| Frontend | Nuxt 4, Vue 3, TypeScript, Tailwind CSS |
| API | FastAPI, Python 3.12, uvicorn |
| Conciliação | pandas, openpyxl, rapidfuzz |
| Infra | Docker, Docker Compose |

---

## Próximos passos sugeridos

- [ ] Validar resultado com a operação financeira
- [ ] Histórico de processamentos por conta (Supabase)
- [ ] Integração com Google Drive para buscar os arquivos automaticamente
- [ ] Suporte a múltiplas contas bancárias
- [ ] Autenticação de usuários
