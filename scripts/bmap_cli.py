#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUSINESSMAP CLI - Criacao de Dashboards e Queries via Prompt de Comando
=======================================================================

Uso:
  python scripts/bmap_cli.py query   --metric subtask_cycle_time --board 1620
  python scripts/bmap_cli.py query   --metric lead_time          --board 1620
  python scripts/bmap_cli.py query   --metric cards_summary      --board 1620

  python scripts/bmap_cli.py dashboard create --name "Cycle Time Q2" --board 1620
  python scripts/bmap_cli.py dashboard create --name "Cycle Time Q2" --board 1620 --users 101,202
  python scripts/bmap_cli.py dashboard clone  --template 1234 --name "Squad Alpha" --board 1620

Autenticacao:
  Configure BUSINESSMAP_API_KEY e BUSINESSMAP_API_URL no arquivo .env
"""

import os
import sys
import csv
import json
import logging
import argparse
from datetime import datetime
from typing import Dict, Any, List, Optional
import requests
from dotenv import load_dotenv

# Encoding seguro para Windows (cp1252)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger('BmapCLI')


# =============================================================================
# CLIENTE BASE DA API
# =============================================================================

class BusinessmapClient:
    """Cliente HTTP base para a API v2 do Businessmap."""

    def __init__(self):
        load_dotenv()
        api_key = os.getenv('BUSINESSMAP_API_KEY', '')
        raw_url = os.getenv('BUSINESSMAP_API_URL', 'https://businessmap.io').rstrip('/')
        if not raw_url.endswith('/api/v2'):
            raw_url = f"{raw_url}/api/v2"
        self.base_url = raw_url

        if not api_key or api_key == 'your_api_key_here':
            logger.error("BUSINESSMAP_API_KEY nao configurada no .env")
            sys.exit(1)

        self.headers = {
            'apikey': api_key,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        logger.info(f"Conectado a: {self.base_url}")

    def get(self, endpoint: str, params: dict = None) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        r = requests.get(url, headers=self.headers, params=params)
        r.raise_for_status()
        return r.json().get('data', {})

    def post(self, endpoint: str, payload: dict = None) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        r = requests.post(url, headers=self.headers, json=payload or {})
        r.raise_for_status()
        return r.json().get('data', {})

    def put(self, endpoint: str, payload: dict = None) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        r = requests.put(url, headers=self.headers, json=payload or {})
        if r.status_code == 204:
            return {}
        r.raise_for_status()
        return r.json().get('data', {})

    def patch(self, endpoint: str, payload: dict = None) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        r = requests.patch(url, headers=self.headers, json=payload or {})
        r.raise_for_status()
        return r.json().get('data', {})


# =============================================================================
# QUERIES - METRICAS
# =============================================================================

class QueryEngine:
    """Motor de queries para extrair metricas do Businessmap."""

    def __init__(self, client: BusinessmapClient):
        self.client = client
        self._revision_cache = {}

    def _get_all_cards(self, board_id: int, expand: str = '') -> List[Dict]:
        """Busca todos os cards de um board com paginacao automatica."""
        all_cards = []
        page = 1
        fields = 'card_id,title,created_at,first_start_time,first_end_time,last_start_time,last_end_time,current_cycle_time'

        while True:
            params = {
                'board_ids': board_id,
                'fields': fields,
                'page': page,
                'per_page': 200
            }
            if expand:
                params['expand'] = expand

            data = self.client.get('/cards', params=params)
            cards = data.get('data', [])
            all_cards.extend(cards)

            pagination = data.get('pagination', {})
            if page >= pagination.get('all_pages', 1):
                break
            page += 1

        return all_cards

    def _get_revision_data(self, card_id: int, rev_id: int) -> Dict:
        key = (card_id, rev_id)
        if key not in self._revision_cache:
            self._revision_cache[key] = self.client.get(f'/cards/{card_id}/revisions/{rev_id}')
        return self._revision_cache[key]

    def _calc_hours(self, start: str, end: str) -> float:
        if not start or not end:
            return 0.0
        try:
            s = datetime.fromisoformat(start.replace('Z', '+00:00'))
            e = datetime.fromisoformat(end.replace('Z', '+00:00'))
            return round((e - s).total_seconds() / 3600.0, 2)
        except Exception:
            return 0.0

    # ------------------------------------------------------------------
    # QUERY 1: Subtask Cycle Time
    # ------------------------------------------------------------------
    def subtask_cycle_time(self, board_id: int) -> List[Dict]:
        """Cycle time de cada subtarefa concluida do board."""
        logger.info(f"[QUERY] subtask_cycle_time | Board {board_id}")
        cards = self._get_all_cards(board_id, expand='subtasks')
        cards_with_sub = [c for c in cards if c.get('subtasks')]
        logger.info(f"Cards com subtarefas: {len(cards_with_sub)}")

        results = []
        for card in cards_with_sub:
            card_id = card['card_id']
            card_created = card.get('created_at', '')

            for sub in card['subtasks']:
                finished_at = sub.get('finished_at')
                if not finished_at:
                    continue

                sub_id = sub['subtask_id']
                created_at = self._find_subtask_creation(card_id, card_created, sub_id)
                hours = self._calc_hours(created_at, finished_at)

                results.append({
                    'board_id': board_id,
                    'card_id': card_id,
                    'card_title': card.get('title', ''),
                    'subtask_id': sub_id,
                    'subtask_description': sub.get('description', ''),
                    'created_at': created_at,
                    'finished_at': finished_at,
                    'cycle_time_hours': hours,
                    'cycle_time_days': round(hours / 24.0, 2)
                })

        logger.info(f"Subtarefas concluidas analisadas: {len(results)}")
        return results

    def _find_subtask_creation(self, card_id: int, card_created: str, sub_id: int) -> str:
        """Busca binaria no historico de revisoes para encontrar a criacao da subtarefa."""
        try:
            revs = self.client.get(f'/cards/{card_id}/revisions')
            if not revs:
                return card_created
            revs = sorted(revs, key=lambda x: x['revision'])
            lo, hi, found = 0, len(revs) - 1, -1
            while lo <= hi:
                mid = (lo + hi) // 2
                rev_data = self._get_revision_data(card_id, revs[mid]['revision'])
                if any(s.get('subtask_id') == sub_id for s in rev_data.get('subtasks', [])):
                    found = mid
                    hi = mid - 1
                else:
                    lo = mid + 1
            if found == 0:
                return card_created
            if found > 0:
                return revs[found - 1]['replaced_at']
        except Exception as e:
            logger.warning(f"Revisao nao encontrada para subtask {sub_id}: {e}")
        return card_created

    # ------------------------------------------------------------------
    # QUERY 2: Lead Time por Card
    # ------------------------------------------------------------------
    def lead_time(self, board_id: int) -> List[Dict]:
        """Lead time (first_start_time -> first_end_time) de cada card do board."""
        logger.info(f"[QUERY] lead_time | Board {board_id}")
        cards = self._get_all_cards(board_id)
        results = []

        for card in cards:
            start = card.get('first_start_time')
            end = card.get('first_end_time')
            if not start or not end:
                continue

            hours = self._calc_hours(start, end)
            results.append({
                'board_id': board_id,
                'card_id': card['card_id'],
                'card_title': card.get('title', ''),
                'first_start_time': start,
                'first_end_time': end,
                'lead_time_hours': hours,
                'lead_time_days': round(hours / 24.0, 2)
            })

        logger.info(f"Cards com lead time calculado: {len(results)}")
        return results

    # ------------------------------------------------------------------
    # QUERY 3: Cards Summary
    # ------------------------------------------------------------------
    def cards_summary(self, board_id: int) -> List[Dict]:
        """Resumo estatistico dos cards do board."""
        logger.info(f"[QUERY] cards_summary | Board {board_id}")
        cards = self._get_all_cards(board_id)

        total = len(cards)
        with_start = sum(1 for c in cards if c.get('first_start_time'))
        with_end = sum(1 for c in cards if c.get('first_end_time'))
        cycle_times = [
            c['current_cycle_time'] for c in cards
            if c.get('current_cycle_time') and c['current_cycle_time'] > 0
        ]

        avg_ct = round(sum(cycle_times) / len(cycle_times), 2) if cycle_times else 0
        max_ct = max(cycle_times) if cycle_times else 0
        min_ct = min(cycle_times) if cycle_times else 0

        summary = [{
            'board_id': board_id,
            'total_cards': total,
            'cards_started': with_start,
            'cards_finished': with_end,
            'avg_cycle_time_hours': avg_ct,
            'max_cycle_time_hours': max_ct,
            'min_cycle_time_hours': min_ct,
            'completion_rate_pct': round((with_end / total * 100), 1) if total else 0
        }]

        logger.info(f"Resumo: {total} cards | {with_end} concluidos | Avg CT: {avg_ct}h")
        return summary


# =============================================================================
# DASHBOARD BUILDER
# =============================================================================

class DashboardBuilder:
    """Cria e configura Dashboard Pages no Businessmap via API."""

    def __init__(self, client: BusinessmapClient):
        self.client = client

    def _get_workspace_id_for_board(self, board_id: int) -> Optional[int]:
        """Descobre o workspace_id de um board automaticamente."""
        try:
            boards = self.client.get('/boards', params={
                'board_ids': board_id,
                'fields': 'board_id,workspace_id'
            })
            if isinstance(boards, list) and boards:
                return boards[0].get('workspace_id')
        except Exception as e:
            logger.warning(f"Nao foi possivel obter workspace do board {board_id}: {e}")
        return None

    def create(self, name: str, board_id: int = None, workspace_id: int = None,
               user_ids: List[int] = None) -> Dict:
        """
        Cria um novo Dashboard Page e vincula workspace e usuarios.
        
        Endpoint: POST /dashboardPages
        """
        logger.info(f"Criando Dashboard: '{name}'")
        result = self.client.post('/dashboardPages', {'name': name})
        dash_id = result.get('dashboard_page_id')
        logger.info(f"Dashboard criado | ID: {dash_id}")

        # Resolve workspace_id automaticamente pelo board_id se nao fornecido
        if not workspace_id and board_id:
            workspace_id = self._get_workspace_id_for_board(board_id)
            if workspace_id:
                logger.info(f"Workspace {workspace_id} descoberto automaticamente para o Board {board_id}")

        if workspace_id:
            self.client.put(f'/dashboardPages/{dash_id}/workspaces/{workspace_id}')
            logger.info(f"Workspace {workspace_id} vinculado ao Dashboard {dash_id}")

        for uid in (user_ids or []):
            self.client.put(f'/dashboardPages/{dash_id}/users/{uid}', {'can_edit': 1})
            logger.info(f"Usuario {uid} adicionado ao Dashboard {dash_id}")

        base_url = os.getenv('BUSINESSMAP_API_URL', '').rstrip('/').replace('/api/v2', '')
        dash_url = f"{base_url}/dashboard/{dash_id}"

        result['dashboard_url'] = dash_url
        result['workspace_id_linked'] = workspace_id
        return result

    def clone(self, template_id: int, name: str, board_id: int = None,
              workspace_id: int = None, user_ids: List[int] = None,
              include_widgets: bool = True, include_workspaces: bool = False) -> Dict:
        """
        Clona um Dashboard Template e configura o clone.
        
        Endpoint: POST /dashboardPages/{id}/clone
        """
        logger.info(f"Clonando Template ID {template_id} -> '{name}'")
        payload = {
            'include_users': 0,
            'include_teams': 0,
            'include_workspaces': 1 if include_workspaces else 0,
            'include_widgets': 1 if include_widgets else 0
        }
        clone_data = self.client.post(f'/dashboardPages/{template_id}/clone', payload)
        dash_id = clone_data.get('dashboard_page_id')
        logger.info(f"Clone criado | ID: {dash_id}")

        # Renomeia o clone
        self.client.patch(f'/dashboardPages/{dash_id}', {'name': name})
        logger.info(f"Dashboard renomeado para: '{name}'")

        # Vincula workspace
        if not workspace_id and board_id:
            workspace_id = self._get_workspace_id_for_board(board_id)

        if workspace_id:
            self.client.put(f'/dashboardPages/{dash_id}/workspaces/{workspace_id}')
            logger.info(f"Workspace {workspace_id} vinculado")

        for uid in (user_ids or []):
            self.client.put(f'/dashboardPages/{dash_id}/users/{uid}', {'can_edit': 1})
            logger.info(f"Usuario {uid} adicionado")

        base_url = os.getenv('BUSINESSMAP_API_URL', '').rstrip('/').replace('/api/v2', '')
        clone_data['name'] = name
        clone_data['dashboard_url'] = f"{base_url}/dashboard/{dash_id}"
        clone_data['workspace_id_linked'] = workspace_id
        return clone_data


# =============================================================================
# EXPORTACAO
# =============================================================================

def export_csv(data: List[Dict], filename: str):
    if not data:
        logger.warning("Nenhum dado para exportar.")
        return
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    logger.info(f"Exportado: {filename}")


def print_table(data: List[Dict], max_rows: int = 10):
    if not data:
        print("  (sem resultados)")
        return
    keys = list(data[0].keys())
    col_w = {k: max(len(k), max(len(str(r.get(k, ''))) for r in data[:max_rows])) for k in keys}
    header = ' | '.join(k.ljust(col_w[k]) for k in keys)
    print('\n' + header)
    print('-' * len(header))
    for row in data[:max_rows]:
        print(' | '.join(str(row.get(k, '')).ljust(col_w[k]) for k in keys))
    if len(data) > max_rows:
        print(f"  ... e mais {len(data) - max_rows} registros (veja o CSV)")


# =============================================================================
# CLI - ARGPARSE
# =============================================================================

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='bmap_cli',
        description='Businessmap CLI - Queries e Dashboards via prompt de comando',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python scripts/bmap_cli.py query --metric subtask_cycle_time --board 1620
  python scripts/bmap_cli.py query --metric lead_time --board 1620 --no-csv
  python scripts/bmap_cli.py query --metric cards_summary --board 1620

  python scripts/bmap_cli.py dashboard create --name "Cycle Time Q2" --board 1620
  python scripts/bmap_cli.py dashboard create --name "Squad Alpha" --board 1620 --users 101,202
  python scripts/bmap_cli.py dashboard clone --template 1234 --name "Squad Beta" --board 1620
        """
    )

    sub = parser.add_subparsers(dest='command', required=True)

    # ---- QUERY ----
    q = sub.add_parser('query', help='Executa uma query de metricas')
    q.add_argument('--metric', required=True,
                   choices=['subtask_cycle_time', 'lead_time', 'cards_summary'],
                   help='Metrica a calcular')
    q.add_argument('--board', required=True, type=int, help='ID do board')
    q.add_argument('--no-csv', action='store_true', help='Nao exporta CSV')
    q.add_argument('--output', default=None, help='Nome do arquivo CSV de saida')

    # ---- DASHBOARD ----
    d = sub.add_parser('dashboard', help='Cria ou clona dashboards no Businessmap')
    dsub = d.add_subparsers(dest='action', required=True)

    # dashboard create
    dc = dsub.add_parser('create', help='Cria um novo Dashboard Page')
    dc.add_argument('--name', required=True, help='Nome do dashboard')
    dc.add_argument('--board', type=int, default=None,
                    help='ID do board (para descoberta automatica do workspace)')
    dc.add_argument('--workspace', type=int, default=None, help='ID do workspace (opcional)')
    dc.add_argument('--users', default=None,
                    help='IDs de usuarios separados por virgula (ex: 101,202)')

    # dashboard clone
    dclone = dsub.add_parser('clone', help='Clona um Dashboard Template existente')
    dclone.add_argument('--template', required=True, type=int, help='ID do dashboard template')
    dclone.add_argument('--name', required=True, help='Nome do novo dashboard')
    dclone.add_argument('--board', type=int, default=None, help='ID do board')
    dclone.add_argument('--workspace', type=int, default=None, help='ID do workspace')
    dclone.add_argument('--users', default=None, help='IDs de usuarios separados por virgula')
    dclone.add_argument('--no-widgets', action='store_true',
                        help='Nao copia widgets do template')
    dclone.add_argument('--copy-workspaces', action='store_true',
                        help='Copia workspaces do template')

    return parser


def parse_user_ids(users_str: Optional[str]) -> List[int]:
    if not users_str:
        return []
    return [int(u.strip()) for u in users_str.split(',') if u.strip().isdigit()]


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 60)
    print("BUSINESSMAP CLI")
    print("=" * 60)

    parser = build_parser()
    args = parser.parse_args()
    client = BusinessmapClient()

    # ---- QUERY ----
    if args.command == 'query':
        engine = QueryEngine(client)
        metric_fn = {
            'subtask_cycle_time': engine.subtask_cycle_time,
            'lead_time': engine.lead_time,
            'cards_summary': engine.cards_summary
        }[args.metric]

        data = metric_fn(args.board)
        print_table(data)

        if not args.no_csv and data:
            filename = args.output or f"{args.metric}_board_{args.board}.csv"
            export_csv(data, filename)

        print(f"\nTotal de registros: {len(data)}")

    # ---- DASHBOARD ----
    elif args.command == 'dashboard':
        builder = DashboardBuilder(client)
        user_ids = parse_user_ids(getattr(args, 'users', None))

        if args.action == 'create':
            result = builder.create(
                name=args.name,
                board_id=args.board,
                workspace_id=args.workspace,
                user_ids=user_ids
            )
            print(f"\nDashboard criado com sucesso!")
            print(f"  ID         : {result.get('dashboard_page_id')}")
            print(f"  Nome       : {result.get('name')}")
            print(f"  Workspace  : {result.get('workspace_id_linked', 'nao vinculado')}")
            print(f"  URL        : {result.get('dashboard_url')}")

        elif args.action == 'clone':
            result = builder.clone(
                template_id=args.template,
                name=args.name,
                board_id=args.board,
                workspace_id=args.workspace,
                user_ids=user_ids,
                include_widgets=not args.no_widgets,
                include_workspaces=args.copy_workspaces
            )
            print(f"\nDashboard clonado com sucesso!")
            print(f"  ID         : {result.get('dashboard_page_id')}")
            print(f"  Nome       : {result.get('name')}")
            print(f"  Workspace  : {result.get('workspace_id_linked', 'nao vinculado')}")
            print(f"  URL        : {result.get('dashboard_url')}")


if __name__ == '__main__':
    main()