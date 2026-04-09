#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Analisa o tempo de vida das 25 subtarefas internas dos cards do tipo
Pessoa Chegando (type_id=430) no Board 1620.

Gera:
  - subtask_tempo_vida_pessoa_chegando.csv   (dados brutos)
  - subtask_tempo_vida_pessoa_chegando.png   (gráfico de barras)

Uso:
  python scripts/subtask_tempo_vida_pessoa_chegando.py
"""
import os
import re
import sys
import csv
import json
import logging
import requests
import matplotlib
matplotlib.use('Agg')  # backend sem janela (headless)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from collections import defaultdict
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger('SubtaskTempoVida')

# -----------------------------------------------------------------------
# Configurações
# -----------------------------------------------------------------------
API_KEY  = os.getenv('BUSINESSMAP_API_KEY')
BASE_URL = 'https://aircompany.businessmap.io/api/v2'
BOARD_ID = 1620
TYPE_ID  = 430   # Pessoa Chegando
HEADERS  = {
    'apikey': API_KEY,
    'Accept': 'application/json',
    'Content-Type': 'application/json'
}

# -----------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------

def strip_html(text: str) -> str:
    """Remove tags HTML e normaliza espaços."""
    if not text:
        return ''
    clean = re.sub(r'<[^>]+>', '', text)
    return ' '.join(clean.split()).strip()


def calc_days(start: str, end: str) -> Optional[float]:
    """Calcula diferença em dias entre duas datas ISO 8601."""
    if not start or not end:
        return None
    try:
        s = datetime.fromisoformat(start.replace('Z', '+00:00'))
        e = datetime.fromisoformat(end.replace('Z', '+00:00'))
        delta = (e - s).total_seconds() / 86400.0
        return round(delta, 2) if delta >= 0 else None
    except Exception:
        return None


# -----------------------------------------------------------------------
# Coleta de dados
# -----------------------------------------------------------------------

def get_pessoa_chegando_cards() -> List[Dict]:
    """Busca todos os cards do tipo Pessoa Chegando (type_id=430) no board."""
    logger.info(f"Buscando cards type_id={TYPE_ID} no board {BOARD_ID}...")
    all_cards = []
    page = 1
    while True:
        params = {
            'board_ids': BOARD_ID,
            'fields': 'card_id,title,created_at,type_id',
            'page': page,
            'per_page': 200
        }
        r = requests.get(f'{BASE_URL}/cards', headers=HEADERS, params=params)
        r.raise_for_status()
        body = r.json().get('data', {})
        cards = body.get('data', [])
        filtered = [c for c in cards if c.get('type_id') == TYPE_ID]
        all_cards.extend(filtered)
        pagination = body.get('pagination', {})
        logger.info(f"  Página {page}/{pagination.get('all_pages', 1)} | "
                    f"cards tipo 430 nesta página: {len(filtered)}")
        if page >= pagination.get('all_pages', 1):
            break
        page += 1
    logger.info(f"Total de cards Pessoa Chegando: {len(all_cards)}")
    return all_cards


def get_subtasks(card_id: int) -> List[Dict]:
    """Busca as subtarefas de um card específico."""
    r = requests.get(
        f'{BASE_URL}/cards/{card_id}',
        headers=HEADERS,
        params={'expand': 'subtasks', 'fields': 'card_id,title,created_at,subtasks'}
    )
    r.raise_for_status()
    return r.json().get('data', {}).get('subtasks', [])


# -----------------------------------------------------------------------
# Análise
# -----------------------------------------------------------------------

def analyze(cards: List[Dict]) -> List[Dict]:
    """
    Para cada card, calcula o tempo de vida de cada subtarefa concluída.
    Tempo de vida = card.created_at → subtask.finished_at
    """
    rows = []
    for card in cards:
        card_id    = card['card_id']
        card_title = card.get('title', '')
        created_at = card.get('created_at', '')

        logger.info(f"  Analisando card {card_id} - {card_title[:40]}")
        subtasks = get_subtasks(card_id)

        for sub in subtasks:
            finished_at = sub.get('finished_at')
            desc = strip_html(sub.get('description', 'Sem descrição'))
            days = calc_days(created_at, finished_at) if finished_at else None

            rows.append({
                'card_id':       card_id,
                'card_title':    card_title,
                'card_created':  created_at,
                'subtask_id':    sub.get('subtask_id'),
                'subtask_desc':  desc,
                'finished_at':   finished_at or '',
                'status':        'Concluída' if finished_at else 'Pendente',
                'days_to_done':  days if days is not None else ''
            })

    return rows


# -----------------------------------------------------------------------
# Exportação CSV
# -----------------------------------------------------------------------

def export_csv(rows: List[Dict], filename: str):
    if not rows:
        logger.warning("Nenhum dado para exportar.")
        return
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    logger.info(f"CSV exportado: {filename}")


# -----------------------------------------------------------------------
# Gráfico de barras horizontais
# -----------------------------------------------------------------------

def build_chart(rows: List[Dict], filename: str):
    """
    Gráfico de barras horizontais mostrando:
    - Tempo médio (dias) por subtarefa (barras verdes)
    - Número de ocorrências concluídas (anotação)
    """
    # Agrupa por descrição
    times_by_desc  = defaultdict(list)
    count_by_desc  = defaultdict(int)   # total de ocorrências (concluídas + pendentes)
    done_by_desc   = defaultdict(int)   # apenas concluídas

    for row in rows:
        desc = row['subtask_desc']
        count_by_desc[desc] += 1
        if row['status'] == 'Concluída' and row['days_to_done'] != '':
            times_by_desc[desc].append(float(row['days_to_done']))
            done_by_desc[desc] += 1

    if not times_by_desc:
        logger.warning("Nenhuma subtarefa concluída encontrada. Gráfico não gerado.")
        return

    # Ordena por tempo médio decrescente
    avg_by_desc = {
        desc: sum(vals) / len(vals)
        for desc, vals in times_by_desc.items()
    }
    sorted_descs = sorted(avg_by_desc, key=lambda d: avg_by_desc[d], reverse=True)
    avgs   = [avg_by_desc[d] for d in sorted_descs]
    labels = [d[:55] + '…' if len(d) > 55 else d for d in sorted_descs]
    counts = [done_by_desc[d] for d in sorted_descs]

    # Cores por faixa de tempo (semáforo)
    def bar_color(days):
        if days <= 3:   return '#34A97B'   # verde
        if days <= 7:   return '#F5A623'   # amarelo
        return '#E74C3C'                   # vermelho

    colors = [bar_color(v) for v in avgs]

    # Figura
    fig_h = max(6, len(sorted_descs) * 0.55)
    fig, ax = plt.subplots(figsize=(14, fig_h))
    fig.patch.set_facecolor('#1E1E2E')
    ax.set_facecolor('#1E1E2E')

    bars = ax.barh(labels, avgs, color=colors, height=0.65, alpha=0.92)

    # Anotações: valor + contagem
    for bar, avg, cnt in zip(bars, avgs, counts):
        ax.text(
            bar.get_width() + 0.1, bar.get_y() + bar.get_height() / 2,
            f'{avg:.1f}d  (n={cnt})',
            va='center', ha='left', fontsize=8.5, color='#CCCCCC'
        )

    # Linha de referência P50 (mediana)
    all_vals = [v for vals in times_by_desc.values() for v in vals]
    if all_vals:
        median = sorted(all_vals)[len(all_vals) // 2]
        ax.axvline(median, color='#5E9FD8', linestyle='--', linewidth=1.2,
                   label=f'Mediana geral: {median:.1f}d')

    # Estilo
    ax.set_xlabel('Tempo médio (dias) — card.created_at → subtask.finished_at',
                  color='#CCCCCC', fontsize=10)
    ax.set_title(
        'Tempo de Vida das Subtarefas — Pessoa Chegando\n'
        f'Board {BOARD_ID} | Workflow Onboarding | type_id={TYPE_ID}',
        color='#FFFFFF', fontsize=13, fontweight='bold', pad=14
    )
    ax.tick_params(colors='#CCCCCC', labelsize=9)
    ax.spines['bottom'].set_color('#444')
    ax.spines['left'].set_color('#444')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.xaxis.label.set_color('#CCCCCC')
    ax.grid(axis='x', color='#333', linewidth=0.6, alpha=0.7)

    # Legenda semáforo
    legend_patches = [
        mpatches.Patch(color='#34A97B', label='≤ 3 dias (OK)'),
        mpatches.Patch(color='#F5A623', label='4–7 dias (Atenção)'),
        mpatches.Patch(color='#E74C3C', label='> 7 dias (Crítico)'),
    ]
    ax.legend(handles=legend_patches, loc='lower right',
              facecolor='#2A2A3E', edgecolor='#444', labelcolor='#CCCCCC',
              fontsize=9)

    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
    logger.info(f"Gráfico exportado: {filename}")
    plt.close()


# -----------------------------------------------------------------------
# Sumário no terminal
# -----------------------------------------------------------------------

def print_summary(rows: List[Dict]):
    from collections import Counter
    total_cards = len({r['card_id'] for r in rows})
    total_subs  = len(rows)
    done_subs   = sum(1 for r in rows if r['status'] == 'Concluída')

    print(f"\n{'='*60}")
    print(f"SUMÁRIO — Subtarefas Pessoa Chegando")
    print(f"{'='*60}")
    print(f"  Cards analisados   : {total_cards}")
    print(f"  Total subtarefas   : {total_subs}")
    print(f"  Subtarefas concluídas: {done_subs} ({round(done_subs/total_subs*100,1) if total_subs else 0}%)")

    # Top 5 mais demoradas
    times = defaultdict(list)
    for r in rows:
        if r['status'] == 'Concluída' and r['days_to_done'] != '':
            times[r['subtask_desc']].append(float(r['days_to_done']))

    if times:
        print(f"\n  Top 5 subtarefas mais demoradas (média em dias):")
        ranked = sorted(times.items(), key=lambda x: sum(x[1])/len(x[1]), reverse=True)
        for desc, vals in ranked[:5]:
            avg = sum(vals) / len(vals)
            print(f"    {avg:5.1f}d  [{len(vals)}x]  {desc[:50]}")


# -----------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------

def main():
    print("=" * 60)
    print("ANÁLISE: Tempo de Vida das Subtarefas — Pessoa Chegando")
    print(f"Board {BOARD_ID} | type_id={TYPE_ID}")
    print("=" * 60)

    cards = get_pessoa_chegando_cards()
    if not cards:
        logger.error("Nenhum card do tipo Pessoa Chegando encontrado.")
        sys.exit(1)

    logger.info(f"Coletando subtarefas de {len(cards)} cards...")
    rows = analyze(cards)

    csv_file = 'subtask_tempo_vida_pessoa_chegando.csv'
    png_file = 'subtask_tempo_vida_pessoa_chegando.png'

    export_csv(rows, csv_file)
    build_chart(rows, png_file)
    print_summary(rows)

    print(f"\n[OK] Arquivos gerados:")
    print(f"     {csv_file}")
    print(f"     {png_file}")


if __name__ == '__main__':
    main()