import os
import sys
import json
import logging
import requests
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

# Configuração de logging para monitoramento da automação
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('BusinessmapDashboardAutomation')

class DashboardAutomation:
    """
    Classe especializada para automação e orquestração de Dashboards no Businessmap.
    
    Arquitetura de Dashboards no Businessmap:
    Na API v2, Dashboards são chamados de "Dashboard Pages".
    Eles atuam como contêineres que agregam:
    1. Workspaces (áreas de trabalho)
    2. Widgets (gráficos, painéis, relatórios)
    3. Permissões de Acesso (Usuários e Times)
    
    Estratégia de Automação:
    Como a criação programática de widgets complexos do zero não é exposta diretamente 
    na API pública de forma granular, a arquitetura ideal para escalar dashboards é o 
    padrão "Template-Clone":
    1. Cria-se um Dashboard "Template" manualmente com todos os widgets configurados.
    2. Via API, clonamos este template para novos times/projetos.
    3. Atualizamos o nome, vinculamos os workspaces corretos e ajustamos permissões.
    """
    
    def __init__(self, api_key: Optional[str] = None, api_url: Optional[str] = None):
        """
        Inicializa o cliente de automação.
        Requisitos de Autenticação: Header 'apikey' com um token válido.
        """
        load_dotenv()
        self.api_key = api_key or os.getenv('BUSINESSMAP_API_KEY')
        self.api_url = api_url or os.getenv('BUSINESSMAP_API_URL', 'https://api.businessmap.io/api/v2')
        
        if not self.api_key:
            raise ValueError("BUSINESSMAP_API_KEY não configurada no ambiente.")
            
        self.headers = {
            'apikey': self.api_key,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Método base para chamadas HTTP com tratamento de erros."""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.request(method, url, headers=self.headers, verify=False, **kwargs)
            response.raise_for_status()
            
            # Retorna 204 No Content como dict vazio
            if response.status_code == 204:
                return {}
                
            return response.json() if response.text else {}
        except requests.exceptions.HTTPError as e:
            logger.error(f"Erro na API ({response.status_code}): {response.text}")
            raise Exception(f"Falha na operação {method} {endpoint}: {str(e)}")
        except Exception as e:
            logger.error(f"Erro de conexão: {str(e)}")
            raise

    # ==========================================
    # ABORDAGEM 1: CRIAÇÃO DO ZERO (From Scratch)
    # ==========================================

    def create_dashboard_page(self, name: str) -> int:
        """
        Cria um novo Dashboard vazio.
        Endpoint: POST /dashboardPages
        Payload: {"name": "string"}
        """
        logger.info(f"Criando novo Dashboard: '{name}'")
        payload = {"name": name}
        response = self._request('POST', '/dashboardPages', json=payload)
        
        dashboard_id = response.get('data', {}).get('dashboard_page_id')
        logger.info(f"✅ Dashboard criado com sucesso. ID: {dashboard_id}")
        return dashboard_id

    def add_workspace_to_dashboard(self, dashboard_id: int, workspace_id: int) -> None:
        """
        Vincula um Workspace ao Dashboard para que os widgets possam extrair dados dele.
        Endpoint: PUT /dashboardPages/{dashboard_page_id}/workspaces/{workspace_id}
        """
        logger.info(f"Vinculando Workspace {workspace_id} ao Dashboard {dashboard_id}")
        self._request('PUT', f'/dashboardPages/{dashboard_id}/workspaces/{workspace_id}')
        logger.info(f"✅ Workspace {workspace_id} vinculado com sucesso.")

    def assign_user_to_dashboard(self, dashboard_id: int, user_id: int, can_edit: bool = False) -> None:
        """
        Concede acesso a um usuário no Dashboard.
        Endpoint: PUT /dashboardPages/{dashboard_page_id}/users/{user_id}
        Payload: {"can_edit": 0|1}
        """
        permission = "Edição" if can_edit else "Visualização"
        logger.info(f"Concedendo permissão de {permission} para o Usuário {user_id} no Dashboard {dashboard_id}")
        
        payload = {"can_edit": 1 if can_edit else 0}
        self._request('PUT', f'/dashboardPages/{dashboard_id}/users/{user_id}', json=payload)
        logger.info(f"✅ Permissões do usuário {user_id} atualizadas.")

    # ==========================================
    # ABORDAGEM 2: PADRÃO TEMPLATE-CLONE (Recomendado para Escala)
    # ==========================================

    def clone_dashboard_template(self, template_id: int, new_name: str, 
                               include_users: bool = False, 
                               include_teams: bool = False, 
                               include_workspaces: bool = True, 
                               include_widgets: bool = True) -> Dict[str, Any]:
        """
        Clona um Dashboard existente (Template) com todos os seus widgets configurados.
        Esta é a estratégia arquitetural correta para escalar dashboards complexos.
        
        Endpoint: POST /dashboardPages/{dashboard_page_id}/clone
        """
        logger.info(f"Iniciando clonagem do Dashboard Template ID: {template_id}")
        
        payload = {
            "include_users": 1 if include_users else 0,
            "include_teams": 1 if include_teams else 0,
            "include_workspaces": 1 if include_workspaces else 0,
            "include_widgets": 1 if include_widgets else 0
        }
        
        # 1. Clonar o template
        clone_response = self._request('POST', f'/dashboardPages/{template_id}/clone', json=payload)
        cloned_data = clone_response.get('data', {})
        new_dashboard_id = cloned_data.get('dashboard_page_id')
        
        logger.info(f"✅ Template clonado com sucesso. Novo ID: {new_dashboard_id}")
        
        # 2. Renomear o clone para o nome desejado
        # Endpoint: PATCH /dashboardPages/{dashboard_page_id}
        logger.info(f"Renomeando o novo Dashboard para: '{new_name}'")
        rename_payload = {"name": new_name}
        self._request('PATCH', f'/dashboardPages/{new_dashboard_id}', json=rename_payload)
        
        logger.info(f"✅ Dashboard renomeado com sucesso.")
        
        cloned_data['name'] = new_name
        return cloned_data

# ==========================================
# EXEMPLO DE USO / ORQUESTRAÇÃO
# ==========================================
if __name__ == "__main__":
    # Desabilitar warnings de SSL para ambiente de lab
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    print("="*60)
    print("🚀 AUTOMAÇÃO DE DASHBOARDS BUSINESSMAP")
    print("="*60)
    
    try:
        # Inicializa a automação (pega credenciais do .env)
        automation = DashboardAutomation()
        
        # --- CENÁRIO 1: Criar um Dashboard do zero para um novo projeto ---
        print("\n[CENÁRIO 1] Criando Dashboard do Zero")
        new_dash_id = automation.create_dashboard_page("Dashboard Executivo - Q3")
        
        # Vincular a um workspace hipotético (ex: ID 1)
        # automation.add_workspace_to_dashboard(new_dash_id, 1)
        
        # Dar acesso a um usuário hipotético (ex: ID 100)
        # automation.assign_user_to_dashboard(new_dash_id, 100, can_edit=True)
        
        
        # --- CENÁRIO 2: Escalar via Template (Melhor Prática) ---
        print("\n[CENÁRIO 2] Escalando via Template-Clone")
        # Suponha que o ID 1000 seja nosso "Template Padrão de Engenharia"
        # template_id = 1000
        # cloned_dash = automation.clone_dashboard_template(
        #     template_id=template_id,
        #     new_name="Squad Alpha - Métricas de Fluxo",
        #     include_widgets=True,     # Traz todos os gráficos configurados
        #     include_workspaces=False, # Não traz os workspaces do template
        #     include_users=False       # Não traz os usuários do template
        # )
        # 
        # Vincular o novo dashboard ao workspace específico da Squad Alpha
        # automation.add_workspace_to_dashboard(cloned_dash['dashboard_page_id'], 5)
        
        print("\n✨ Orquestração concluída com sucesso!")
        
    except Exception as e:
        print(f"\n❌ Falha na automação: {str(e)}")
