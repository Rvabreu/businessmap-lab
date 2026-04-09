import os
import sys
import csv
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
import requests
from dotenv import load_dotenv

# Configuração de logging para observabilidade
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger('SubtaskMetrics')

class SubtaskMetricsAnalyzer:
    """
    Arquiteto de Solução: Mapeamento de Cycle Time de Subtarefas
    
    Desafio: A API do Businessmap não expõe a data de 'created_at' diretamente no objeto de Subtarefa.
    Solução Arquitetural: 
    1. Buscar todos os cards do board que possuem subtarefas.
    2. Para cada subtarefa concluída, inspecionar a árvore de histórico (Revisions) do Card.
    3. Utilizar Busca Binária (Binary Search) nas revisões para encontrar a exata mutação de estado 
       onde a subtarefa foi inserida, reduzindo as chamadas de API de O(N) para O(log N).
    4. Calcular o Lead/Cycle Time exato (finished_at - created_at_from_revision).
    """
    
    def __init__(self, api_key: Optional[str] = None, api_url: Optional[str] = None):
        load_dotenv()
        self.api_key = api_key or os.getenv('BUSINESSMAP_API_KEY')
        raw_url = api_url or os.getenv('BUSINESSMAP_API_URL', 'https://businessmap.io')
        
        # Normaliza a URL base: remove barras finais e garante o path /api/v2
        raw_url = raw_url.rstrip('/')
        if not raw_url.endswith('/api/v2'):
            raw_url = f"{raw_url}/api/v2"
        self.api_url = raw_url
        
        logger.info(f"API URL configurada: {self.api_url}")
        
        if not self.api_key or self.api_key == 'your_api_key_here':
            logger.warning("BUSINESSMAP_API_KEY não configurada no .env. As chamadas à API falharão.")
            
        self.headers = {
            'apikey': self.api_key,
            'Accept': 'application/json'
        }
        
        # Cache em memória para evitar chamadas redundantes ao mesmo histórico de revisão
        self._revision_cache = {}

    def _request(self, endpoint: str) -> Any:
        """Wrapper para chamadas HTTP com tratamento de erro."""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        logger.debug(f"GET {url}")
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json().get('data', {})

    def _get_revision_data(self, card_id: int, rev_id: int) -> Dict:
        """Busca os dados de uma revisão específica, utilizando cache em memória."""
        cache_key = (card_id, rev_id)
        if cache_key not in self._revision_cache:
            self._revision_cache[cache_key] = self._request(f"/cards/{card_id}/revisions/{rev_id}")
        return self._revision_cache[cache_key]

    def get_cards_with_subtasks(self, board_id: int) -> List[Dict]:
        """Busca todos os cards de um board que possuem subtarefas, lidando com paginação."""
        logger.info(f"Iniciando discovery de cards no Board {board_id}...")
        
        all_cards = []
        page = 1
        per_page = 200
        
        while True:
            endpoint = f"cards?board_ids={board_id}&fields=card_id,title,created_at&expand=subtasks&page={page}&per_page={per_page}"
            try:
                response = requests.get(f"{self.api_url}/{endpoint}", headers=self.headers)
                response.raise_for_status()
                data = response.json().get('data', {})
                
                cards = data.get('data', [])
                all_cards.extend(cards)
                
                pagination = data.get('pagination', {})
                if page >= pagination.get('all_pages', 1):
                    break
                page += 1
            except Exception as e:
                logger.error(f"Erro ao buscar cards na página {page}: {e}")
                break
            
        # Filtra apenas os cards que realmente possuem subtarefas para otimizar o processamento
        cards_with_subtasks = [c for c in all_cards if c.get('subtasks')]
        logger.info(f"Discovery concluído: {len(cards_with_subtasks)} cards com subtarefas encontrados.")
        return cards_with_subtasks

    def get_subtask_creation_time(self, card_id: int, card_created_at: str, target_subtask_id: int) -> str:
        """
        Encontra a data de criação de uma subtarefa usando Busca Binária no histórico de revisões.
        """
        try:
            revisions_list = self._request(f"/cards/{card_id}/revisions")
            if not revisions_list:
                return card_created_at
                
            # Garante ordenação cronológica
            revisions_list = sorted(revisions_list, key=lambda x: x['revision'])
            
            # Otimização de Performance: Busca Binária (O(log N))
            left = 0
            right = len(revisions_list) - 1
            first_appearance_idx = -1
            
            while left <= right:
                mid = (left + right) // 2
                rev_id = revisions_list[mid]['revision']
                rev_data = self._get_revision_data(card_id, rev_id)
                
                subtasks_in_rev = rev_data.get('subtasks', [])
                has_subtask = any(st.get('subtask_id') == target_subtask_id for st in subtasks_in_rev)
                
                if has_subtask:
                    first_appearance_idx = mid
                    right = mid - 1 # Continua buscando no passado para achar a PRIMEIRA aparição
                else:
                    left = mid + 1 # Busca no futuro
                    
            if first_appearance_idx != -1:
                if first_appearance_idx == 0:
                    # Se apareceu na primeira revisão, nasceu junto com o card
                    return card_created_at
                else:
                    # A data de criação é o momento em que a revisão anterior foi substituída
                    return revisions_list[first_appearance_idx - 1]['replaced_at']
                    
        except Exception as e:
            logger.warning(f"Erro ao buscar histórico da subtarefa {target_subtask_id} no card {card_id}: {e}")
            
        return card_created_at # Fallback seguro

    def calculate_cycle_time(self, created_at: str, finished_at: str) -> float:
        """Calcula o tempo de ciclo em horas úteis/corridas."""
        try:
            # Normaliza o formato ISO 8601 do Businessmap
            created_str = created_at.replace('Z', '+00:00')
            finished_str = finished_at.replace('Z', '+00:00')
            
            created = datetime.fromisoformat(created_str)
            finished = datetime.fromisoformat(finished_str)
            
            delta = finished - created
            return round(delta.total_seconds() / 3600.0, 2) # Retorna em horas
        except Exception as e:
            logger.warning(f"Erro no parser de data ({created_at} -> {finished_at}): {e}")
            return 0.0

    def extract_metrics(self, board_id: int, export_csv: bool = True) -> List[Dict]:
        """Orquestra a extração e cálculo de métricas de todas as subtarefas do board."""
        cards = self.get_cards_with_subtasks(board_id)
        results = []
        
        for card in cards:
            card_id = card['card_id']
            card_created_at = card['created_at']
            
            for subtask in card['subtasks']:
                subtask_id = subtask['subtask_id']
                finished_at = subtask.get('finished_at')
                
                if not finished_at:
                    # Ignora subtarefas em andamento (WIP)
                    continue
                    
                created_at = self.get_subtask_creation_time(card_id, card_created_at, subtask_id)
                cycle_time_hours = self.calculate_cycle_time(created_at, finished_at)
                
                metric = {
                    'board_id': board_id,
                    'card_id': card_id,
                    'card_title': card.get('title', ''),
                    'subtask_id': subtask_id,
                    'subtask_description': subtask.get('description', ''),
                    'created_at': created_at,
                    'finished_at': finished_at,
                    'cycle_time_hours': cycle_time_hours,
                    'cycle_time_days': round(cycle_time_hours / 24.0, 2)
                }
                results.append(metric)
                logger.info(f"Card {card_id} | Subtask {subtask_id} | Cycle Time: {cycle_time_hours}h")

        if export_csv and results:
            self._export_to_csv(results, board_id)
            
        return results

    def _export_to_csv(self, data: List[Dict], board_id: int):
        """Exporta os resultados para um arquivo CSV para análise no Excel/PowerBI."""
        filename = f"subtasks_metrics_board_{board_id}.csv"
        keys = data[0].keys()
        
        with open(filename, 'w', newline='', encoding='utf-8') as output_file:
            dict_writer = csv.DictWriter(output_file, fieldnames=keys)
            dict_writer.writeheader()
            dict_writer.writerows(data)
            
        logger.info(f"Metricas exportadas com sucesso para: {filename}")

if __name__ == "__main__":
    print("="*60)
    print("EXTRATOR DE CYCLE TIME DE SUBTAREFAS - BUSINESSMAP")
    print("="*60)
    
    # ID do Board solicitado pelo usuário
    BOARD_ID = 1620
    
    analyzer = SubtaskMetricsAnalyzer()
    
    # Verifica se a API Key está configurada antes de rodar
    if analyzer.api_key and analyzer.api_key != 'your_api_key_here':
        metrics = analyzer.extract_metrics(BOARD_ID)
        print(f"\nTotal de subtarefas concluídas analisadas: {len(metrics)}")
    else:
        print("\n❌ ERRO: Por favor, configure sua BUSINESSMAP_API_KEY no arquivo .env")
        print("Após configurar, execute: python scripts/subtask_cycle_time.py")
