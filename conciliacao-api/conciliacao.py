"""
Motor de conciliação bancária Daxx.

Fluxo:
  1. Ler planilha do banco (openpyxl, detecção dinâmica de header)
  2. Ler planilha interna (openpyxl, detecção dinâmica de header)
  3. Normalizar lançamentos dos dois lados
  4. Matching em dois passes: exato por (data, valor, sinal), depois rapidfuzz na descrição
  5. Escrever saída preservando o workbook interno (mantém fórmulas e formatação)
  6. Acrescentar coluna "Observação" e colorir linhas sem par
  7. Gerar auditoria separada
"""

import re
import shutil
from copy import copy
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import openpyxl
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font
from openpyxl.utils import get_column_letter
from rapidfuzz import fuzz


# Paleta de cores
FILL_AMARELO = PatternFill("solid", fgColor="FFF2CC")   # interno sem par
FILL_VERMELHO = PatternFill("solid", fgColor="FFDDC1")  # banco sem par (adicionado)
FILL_VERDE    = PatternFill("solid", fgColor="E2EFDA")  # conciliado


# ──────────────────────────────────────────────
# Helpers de leitura
# ──────────────────────────────────────────────

HEADER_KEYWORDS_BANCO    = {"data", "lançamento", "lancamento", "valor"}
HEADER_KEYWORDS_INTERNO  = {"data", "descrição", "descricao", "entrada", "saida", "saída"}


def _find_header_row(ws, keywords: set[str]) -> int:
    """Retorna o índice (1-based) da primeira linha onde ≥2 palavras-chave aparecem nas células."""
    for row_idx, row in enumerate(ws.iter_rows(max_row=40, values_only=True), start=1):
        cells = [str(c).lower() if c else "" for c in row]
        if sum(1 for kw in keywords if any(kw in c for c in cells)) >= 2:
            return row_idx
    raise ValueError("Cabeçalho não encontrado na planilha.")


def _parse_date(value) -> Optional[date]:
    if isinstance(value, (datetime, date)):
        return value.date() if isinstance(value, datetime) else value
    if isinstance(value, str):
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                pass
    return None


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


# Descrições bancárias que representam totalizadores, não lançamentos
IGNORAR_BANCO = {"saldo anterior", "saldo total disponível dia", "saldo em conta corrente"}


def _ler_banco(path: Path) -> list[dict]:
    wb = load_workbook(path, data_only=True)
    ws = wb.worksheets[0]
    header_row = _find_header_row(ws, HEADER_KEYWORDS_BANCO)

    headers = [str(c).strip() if c else "" for c in
               next(ws.iter_rows(min_row=header_row, max_row=header_row, values_only=True))]

    def col(row_vals: tuple, name: str):
        for i, h in enumerate(headers):
            if name.lower() in h.lower():
                return row_vals[i] if i < len(row_vals) else None
        return None

    lancamentos = []
    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
        data_val = col(row, "data")
        desc     = str(col(row, "lançamento") or col(row, "lancamento") or "").strip()
        razao    = str(col(row, "razão") or col(row, "razao") or "").strip()
        valor    = _to_float(col(row, "valor"))
        data     = _parse_date(data_val)

        if data is None or valor is None:
            continue
        if desc.lower() in IGNORAR_BANCO:
            continue

        lancamentos.append({
            "data": data,
            "descricao": desc,
            "razao_social": razao,
            "valor": valor,                  # negativo = saída, positivo = entrada
            "abs_valor": abs(valor),
            "sinal": "S" if valor < 0 else "E",
        })

    return lancamentos


def _ler_interno(path: Path) -> list[dict]:
    wb = load_workbook(path, data_only=True)
    ws = wb.worksheets[0]
    header_row = _find_header_row(ws, HEADER_KEYWORDS_INTERNO)

    headers = [str(c).strip() if c else "" for c in
               next(ws.iter_rows(min_row=header_row, max_row=header_row, values_only=True))]

    def col_idx(name: str) -> int:
        for i, h in enumerate(headers):
            if name.lower() in h.lower():
                return i
        return -1

    idx_data    = col_idx("data")
    idx_desc    = col_idx("descri")
    idx_entrada = col_idx("entrada")
    idx_saida   = col_idx("saida") if col_idx("saída") == -1 else col_idx("saída")

    lancamentos = []
    for row_num, row in enumerate(ws.iter_rows(min_row=header_row + 1, values_only=True),
                                  start=header_row + 1):
        data  = _parse_date(row[idx_data] if idx_data >= 0 else None)
        desc  = str(row[idx_desc] if idx_desc >= 0 else "").strip()
        ent   = _to_float(row[idx_entrada] if idx_entrada >= 0 else None)
        sai   = _to_float(row[idx_saida]   if idx_saida   >= 0 else None)

        if data is None:
            continue
        if ent is None and sai is None:
            continue

        valor     = ent if ent is not None else -(sai or 0)
        abs_valor = abs(valor)
        sinal     = "S" if sai is not None else "E"

        lancamentos.append({
            "row_num":   row_num,
            "data":      data,
            "descricao": desc,
            "valor":     valor,
            "abs_valor": abs_valor,
            "sinal":     sinal,
        })

    return lancamentos


# ──────────────────────────────────────────────
# Matching
# ──────────────────────────────────────────────

THRESHOLD_DESCRICAO = 70  # pontuação mínima de similaridade (conservador)


def _chave(l: dict) -> tuple:
    return (l["data"], round(l["abs_valor"], 2), l["sinal"])


def _descreve_banco(l: dict) -> str:
    return f"{l['descricao']} {l['razao_social']}".lower()


def _descreve_interno(l: dict) -> str:
    return l["descricao"].lower()


def match(banco: list[dict], interno: list[dict]):
    """
    Retorna:
      conciliados  : [(idx_banco, idx_interno)]
      banco_sem_par: [idx_banco]
      interno_sem_par: [idx_interno]
    """
    # Agrupa banco por chave
    banco_por_chave: dict[tuple, list[int]] = {}
    for i, l in enumerate(banco):
        k = _chave(l)
        banco_por_chave.setdefault(k, []).append(i)

    usados_banco   = set()
    usados_interno = set()
    conciliados    = []

    # Passe 1: chave exata; se única correspondência → conciliado
    for j, lint in enumerate(interno):
        k = _chave(lint)
        candidatos = [i for i in banco_por_chave.get(k, []) if i not in usados_banco]
        if len(candidatos) == 1:
            i = candidatos[0]
            conciliados.append((i, j))
            usados_banco.add(i)
            usados_interno.add(j)

    # Passe 2: múltiplos candidatos → desempate por similaridade de descrição
    for j, lint in enumerate(interno):
        if j in usados_interno:
            continue
        k = _chave(lint)
        candidatos = [i for i in banco_por_chave.get(k, []) if i not in usados_banco]
        if len(candidatos) <= 1:
            continue

        texto_int = _descreve_interno(lint)
        melhor_i, melhor_score = -1, -1
        for i in candidatos:
            score = fuzz.token_set_ratio(texto_int, _descreve_banco(banco[i]))
            if score > melhor_score:
                melhor_score, melhor_i = score, i

        if melhor_score >= THRESHOLD_DESCRICAO:
            conciliados.append((melhor_i, j))
            usados_banco.add(melhor_i)
            usados_interno.add(j)
        # Abaixo do threshold: ambos ficam sem par — melhor revisar

    # Passe 3: candidatos que ficaram com único par após o passe 2 consumir os concorrentes
    for j, lint in enumerate(interno):
        if j in usados_interno:
            continue
        k = _chave(lint)
        candidatos = [i for i in banco_por_chave.get(k, []) if i not in usados_banco]
        if len(candidatos) == 1:
            i = candidatos[0]
            conciliados.append((i, j))
            usados_banco.add(i)
            usados_interno.add(j)

    banco_sem_par   = [i for i in range(len(banco))   if i not in usados_banco]
    interno_sem_par = [j for j in range(len(interno)) if j not in usados_interno]

    return conciliados, banco_sem_par, interno_sem_par


# ──────────────────────────────────────────────
# Escrita da planilha conciliada
# ──────────────────────────────────────────────

def _nome_saida(interno_filename: str) -> str:
    stem = Path(interno_filename).stem
    # Tenta prefixar CONCILIADO_ removendo INTERNO_ se presente
    novo = re.sub(r"^INTERNO_", "CONCILIADO_INTERNO_", stem, flags=re.IGNORECASE)
    if novo == stem:
        novo = f"CONCILIADO_{stem}"
    return novo + ".xlsx"


def _escrever_conciliado(
    interno_path: Path,
    banco: list[dict],
    resultado: dict,  # {row_num: observacao}
    banco_sem_par: list[dict],
    saida_path: Path,
    header_row: int,
    n_cols: int,
):
    shutil.copy2(interno_path, saida_path)
    wb = load_workbook(saida_path)
    ws = wb.worksheets[0]

    obs_col = n_cols + 1  # coluna logo após a última existente

    # Cabeçalho da coluna Observação
    header_cell = ws.cell(row=header_row, column=obs_col)
    header_cell.value = "Observação"
    header_cell.font  = Font(bold=True)

    # Preenche observações nas linhas de lançamento
    for row_num, obs in resultado.items():
        cell = ws.cell(row=row_num, column=obs_col)
        cell.value = obs
        if "Não foi encontrado" in obs:
            _aplicar_fill(ws, row_num, n_cols + 1, FILL_AMARELO)
        elif "Conciliado" in obs:
            _aplicar_fill(ws, row_num, n_cols + 1, FILL_VERDE)

    # Adiciona lançamentos do banco sem par ao final
    ultima_linha = ws.max_row
    for lb in banco_sem_par:
        ultima_linha += 1
        # Preenche colunas vazias e coloca descrição na coluna de descrição banco (col B = 2)
        ws.cell(row=ultima_linha, column=1).value = lb["data"]
        ws.cell(row=ultima_linha, column=2).value = lb["descricao"]
        ws.cell(row=ultima_linha, column=3).value = lb.get("razao_social", "")
        if lb["sinal"] == "E":
            ws.cell(row=ultima_linha, column=6).value = lb["abs_valor"]
        else:
            ws.cell(row=ultima_linha, column=7).value = lb["abs_valor"]
        obs_cell = ws.cell(row=ultima_linha, column=obs_col)
        obs_cell.value = "Lançamento encontrado no banco, mas não localizado na planilha interna. Revisar."
        _aplicar_fill(ws, ultima_linha, obs_col, FILL_VERMELHO)

    wb.save(saida_path)


def _aplicar_fill(ws, row: int, ate_col: int, fill: PatternFill):
    for col in range(1, ate_col + 1):
        ws.cell(row=row, column=col).fill = fill


# ──────────────────────────────────────────────
# Auditoria
# ──────────────────────────────────────────────

def _escrever_auditoria(
    banco: list[dict],
    interno: list[dict],
    conciliados: list[tuple],
    banco_sem_par_idx: list[int],
    interno_sem_par_idx: list[int],
    saida_path: Path,
):
    wb = openpyxl.Workbook()

    # Aba Resumo
    ws_res = wb.active
    ws_res.title = "Resumo"
    ws_res.append(["Indicador", "Quantidade"])
    ws_res.append(["Total banco (transações)",    len(banco)])
    ws_res.append(["Total interno (transações)",  len(interno)])
    ws_res.append(["Conciliados automaticamente", len(conciliados)])
    ws_res.append(["Banco sem par",               len(banco_sem_par_idx)])
    ws_res.append(["Interno sem par",             len(interno_sem_par_idx)])
    pct = round(len(conciliados) / len(interno) * 100, 1) if interno else 0
    ws_res.append(["Taxa de conciliação (%)",     pct])

    # Aba Conciliados
    ws_con = wb.create_sheet("Conciliados")
    ws_con.append(["Data", "Desc Banco", "Razão Social", "Valor Banco",
                   "Data Interno", "Desc Interno", "Valor Interno"])
    for ib, ii in conciliados:
        b, i = banco[ib], interno[ii]
        ws_con.append([
            str(b["data"]), b["descricao"], b["razao_social"], b["valor"],
            str(i["data"]), i["descricao"], i["valor"],
        ])

    # Aba Banco_Sem_Par
    ws_bp = wb.create_sheet("Banco_Sem_Par")
    ws_bp.append(["Data", "Lançamento", "Razão Social", "Valor"])
    for ib in banco_sem_par_idx:
        b = banco[ib]
        ws_bp.append([str(b["data"]), b["descricao"], b["razao_social"], b["valor"]])

    # Aba Interno_Sem_Par
    ws_ip = wb.create_sheet("Interno_Sem_Par")
    ws_ip.append(["Data", "Descrição", "Valor"])
    for ii in interno_sem_par_idx:
        i = interno[ii]
        ws_ip.append([str(i["data"]), i["descricao"], i["valor"]])

    wb.save(saida_path)


# ──────────────────────────────────────────────
# Entry point principal
# ──────────────────────────────────────────────

def processar_conciliacao(banco_path: Path, interno_path: Path, session_dir: Path) -> dict:
    banco   = _ler_banco(banco_path)
    interno = _ler_interno(interno_path)

    conciliados, banco_sem_par_idx, interno_sem_par_idx = match(banco, interno)

    # Monta mapa row_num → observação para escrita
    conciliados_set = {j for _, j in conciliados}

    resultado_obs: dict[int, str] = {}
    for _, j in conciliados:
        lint = interno[j]
        resultado_obs[lint["row_num"]] = (
            "Conciliado automaticamente por valor, data e descrição."
        )
    for j in interno_sem_par_idx:
        lint = interno[j]
        resultado_obs[lint["row_num"]] = (
            "Não foi encontrado lançamento correspondente no extrato bancário. Revisar."
        )

    # Detecta número de colunas do interno para saber onde colocar Observação
    wb_tmp = load_workbook(interno_path, data_only=True)
    ws_tmp = wb_tmp.worksheets[0]
    header_row = _find_header_row(ws_tmp, HEADER_KEYWORDS_INTERNO)
    header_vals = list(ws_tmp.iter_rows(min_row=header_row, max_row=header_row, values_only=True))[0]
    n_cols = sum(1 for v in header_vals if v is not None)

    banco_sem_par_objs = [banco[i] for i in banco_sem_par_idx]

    conciliado_filename = _nome_saida(interno_path.name)
    auditoria_filename  = re.sub(
        r"^CONCILIADO_INTERNO_", "RESULTADO_AUDITORIA_",
        conciliado_filename, flags=re.IGNORECASE
    )

    conciliado_path = session_dir / conciliado_filename
    auditoria_path  = session_dir / auditoria_filename

    _escrever_conciliado(
        interno_path, banco, resultado_obs, banco_sem_par_objs,
        conciliado_path, header_row, n_cols,
    )
    _escrever_auditoria(
        banco, interno, conciliados, banco_sem_par_idx, interno_sem_par_idx, auditoria_path
    )

    return {
        "conciliado_path":    str(conciliado_path),
        "conciliado_filename": conciliado_filename,
        "auditoria_path":     str(auditoria_path),
        "auditoria_filename":  auditoria_filename,
        "resumo": {
            "total_banco":    len(banco),
            "total_interno":  len(interno),
            "conciliados":    len(conciliados),
            "banco_sem_par":  len(banco_sem_par_idx),
            "interno_sem_par": len(interno_sem_par_idx),
            "taxa_pct": round(len(conciliados) / len(interno) * 100, 1) if interno else 0,
        },
    }
