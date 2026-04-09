import os
import sys
import requests
import logging
import json
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

class BusinessmapClient:
    """Client for Businessmap API integration"""
    
    def __init__(self, api_key: Optional[str] = None, api_url: Optional[str] = None):
        """
        Initialize Businessmap API client
        
        Args:
            api_key: Businessmap API key (defaults to BUSINESSMAP_API_KEY env var)
            api_url: Businessmap API URL (defaults to BUSINESSMAP_API_URL env var or constructed from domain)
        """
        self.api_key = api_key or os.getenv('BUSINESSMAP_API_KEY')
        
        # If api_url is provided, use it; otherwise try to get from env var
        if api_url:
            self.api_url = api_url
        else:
            self.api_url = os.getenv('BUSINESSMAP_API_URL', 'https://api.businessmap.io/api/v2')
        
        if not self.api_key:
            raise ValueError("BUSINESSMAP_API_KEY environment variable is not set")
        
        self.headers = {
            'apikey': self.api_key,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make a request to Businessmap API
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            endpoint: API endpoint path
            data: Request body data (for POST, PUT, etc.)
        
        Returns:
            Response JSON as dictionary
        
        Raises:
            requests.exceptions.RequestException: If request fails
        """
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=self.headers, verify=False)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=self.headers, json=data, verify=False)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=self.headers, json=data, verify=False)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=self.headers, verify=False)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            logger.info(f"API do Businessmap executada: {method.upper()} {endpoint}")
            return response.json() if response.text else {}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: {method.upper()} {endpoint} - {str(e)}")
            raise Exception(f"API request failed: {str(e)}")
    
    def test_connection(self) -> bool:
        """
        Test connection to Businessmap API
        
        Returns:
            True if connection is successful, False otherwise
        """
        print(f"[DEBUG] ========== test_connection() STARTED ==========", flush=True)
        print(f"[DEBUG] API URL: {self.api_url}", flush=True)
        print(f"[DEBUG] API Key: {self.api_key[:10] if self.api_key else 'None'}...", flush=True)
        sys.stdout.flush()
        
        try:
            # Try multiple endpoints relative to the base API URL
            # The base URL should already be in format: https://[domain]/api/v2
            endpoints_to_try = [
                f"{self.api_url}/user",
                f"{self.api_url}/me",
                f"{self.api_url}/profile",
                f"{self.api_url}/account",
                f"{self.api_url}/users",
            ]
            
            for url in endpoints_to_try:
                print(f"[DEBUG] Trying endpoint: {url}", flush=True)
                sys.stdout.flush()
                
                try:
                    response = requests.get(
                        url,
                        headers=self.headers,
                        timeout=5,
                        verify=False
                    )
                    
                    print(f"[DEBUG] Response status code: {response.status_code}", flush=True)
                    sys.stdout.flush()
                    
                    if response.status_code == 200:
                        print(f"[DEBUG] SUCCESS - Connection successful with endpoint: {url}", flush=True)
                        print(f"[DEBUG] Response body: {response.text[:500]}", flush=True)
                        sys.stdout.flush()
                        return True
                    elif response.status_code == 404:
                        print(f"[DEBUG] Endpoint not found (404): {url}", flush=True)
                        sys.stdout.flush()
                        continue
                    elif response.status_code in [401, 403]:
                        print(f"[DEBUG] Authentication error ({response.status_code}): {url}", flush=True)
                        print(f"[DEBUG] Response body: {response.text[:200]}", flush=True)
                        sys.stdout.flush()
                        # Authentication error - API Key might be invalid
                        return False
                    else:
                        print(f"[DEBUG] Endpoint returned status {response.status_code}: {url}", flush=True)
                        print(f"[DEBUG] Response body: {response.text[:200]}", flush=True)
                        sys.stdout.flush()
                        continue
                
                except requests.exceptions.Timeout:
                    print(f"[DEBUG] Timeout trying endpoint: {url}", flush=True)
                    sys.stdout.flush()
                    continue
                except requests.exceptions.ConnectionError as ce:
                    print(f"[DEBUG] Connection error trying endpoint: {url} - {str(ce)}", flush=True)
                    sys.stdout.flush()
                    continue
            
            print(f"[DEBUG] All endpoints returned 404 - endpoint structure may be different", flush=True)
            sys.stdout.flush()
            return False
            
        except Exception as e:
            print(f"[DEBUG] Connection test failed with exception: {str(e)}", flush=True)
            import traceback
            print(f"[DEBUG] Traceback: {traceback.format_exc()}", flush=True)
            sys.stdout.flush()
            return False
    
    def test_connection_detailed(self) -> Dict[str, Any]:
        """
        Test connection to Businessmap API using /apiLimits endpoint
        
        Returns:
            Dictionary with connection status and complete API response
        """
        print(f"[DEBUG] ========== test_connection_detailed() STARTED ==========", flush=True)
        print(f"[DEBUG] API URL: {self.api_url}", flush=True)
        print(f"[DEBUG] API Key: {self.api_key[:10] if self.api_key else 'None'}...", flush=True)
        sys.stdout.flush()
        
        try:
            # Use the /apiLimits endpoint for testing connection
            url = f"{self.api_url}/apiLimits"
            
            print(f"[DEBUG] Trying endpoint: {url}", flush=True)
            sys.stdout.flush()
            
            try:
                response = requests.get(
                    url,
                    headers=self.headers,
                    timeout=5,
                    verify=False
                )
                
                print(f"[DEBUG] Response status code: {response.status_code}", flush=True)
                sys.stdout.flush()
                
                response_data = None
                try:
                    response_data = response.json()
                except:
                    response_data = response.text
                
                if response.status_code == 200:
                    print(f"[DEBUG] SUCCESS - Connection successful with endpoint: {url}", flush=True)
                    sys.stdout.flush()
                    return {
                        'connected': True,
                        'status_code': response.status_code,
                        'endpoint': url,
                        'headers': dict(response.headers),
                        'body': response_data,
                        'message': 'Successfully connected to Businessmap API'
                    }
                elif response.status_code in [401, 403]:
                    print(f"[DEBUG] Authentication error ({response.status_code}): {url}", flush=True)
                    sys.stdout.flush()
                    return {
                        'connected': False,
                        'status_code': response.status_code,
                        'endpoint': url,
                        'headers': dict(response.headers),
                        'body': response_data,
                        'message': f'Authentication error: Invalid API Key or insufficient permissions'
                    }
                else:
                    print(f"[DEBUG] Endpoint returned status {response.status_code}: {url}", flush=True)
                    sys.stdout.flush()
                    return {
                        'connected': False,
                        'status_code': response.status_code,
                        'endpoint': url,
                        'headers': dict(response.headers),
                        'body': response_data,
                        'message': f'Unexpected status code: {response.status_code}'
                    }
            
            except requests.exceptions.Timeout:
                print(f"[DEBUG] Timeout trying endpoint: {url}", flush=True)
                sys.stdout.flush()
                return {
                    'connected': False,
                    'status_code': None,
                    'endpoint': url,
                    'headers': None,
                    'body': None,
                    'message': 'Request timeout - server not responding'
                }
            except requests.exceptions.ConnectionError as ce:
                print(f"[DEBUG] Connection error trying endpoint: {url} - {str(ce)}", flush=True)
                sys.stdout.flush()
                return {
                    'connected': False,
                    'status_code': None,
                    'endpoint': url,
                    'headers': None,
                    'body': None,
                    'message': f'Connection error: {str(ce)}'
                }
            
        except Exception as e:
            print(f"[DEBUG] Connection test failed with exception: {str(e)}", flush=True)
            import traceback
            print(f"[DEBUG] Traceback: {traceback.format_exc()}", flush=True)
            sys.stdout.flush()
            return {
                'connected': False,
                'status_code': None,
                'endpoint': None,
                'headers': None,
                'body': None,
                'message': f'Exception: {str(e)}',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    def get_user_info(self) -> Dict[str, Any]:
        """Get current user information"""
        return self._make_request('GET', '/v2/me')
    
    def get_workspaces(self, is_archived: int = 0) -> List[Dict[str, Any]]:
        """
        Get all workspaces from Businessmap API
        
        Args:
            is_archived: Filter by archived status (0 = not archived, 1 = archived)
        
        Returns:
            List of workspaces with workspace_id, type, is_archived, name
        """
        url = f"{self.api_url}/workspaces"
        params = {
            'is_archived': is_archived
        }
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                verify=False
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"API do Businessmap executada: GET /workspaces")
            # API returns data in 'data' key
            if isinstance(data, dict) and 'data' in data:
                return data['data']
            elif isinstance(data, list):
                return data
            else:
                return []
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: GET /workspaces - {str(e)}")
            raise Exception(f"Failed to fetch workspaces: {str(e)}")
    
    def get_boards(self, workspace_ids: List[int], is_archived: int = 0) -> List[Dict[str, Any]]:
        """
        Get boards from specified workspaces
        
        Args:
            workspace_ids: List of workspace IDs to fetch boards from
            is_archived: Filter by archived status (0 = not archived, 1 = archived)
        
        Returns:
            List of boards with board_id, workspace_id, name, is_archived, type
        """
        url = f"{self.api_url}/boards"
        params = {
            'workspace_ids': ','.join(str(wid) for wid in workspace_ids),
            'is_archived': is_archived
        }
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                verify=False
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"API do Businessmap executada: GET /boards")
            # API returns data in 'data' key
            if isinstance(data, dict) and 'data' in data:
                return data['data']
            elif isinstance(data, list):
                return data
            else:
                return []
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: GET /boards - {str(e)}")
            raise Exception(f"Failed to fetch boards: {str(e)}")
    
    def get_board(self, board_id: str) -> Dict[str, Any]:
        """Get specific board by ID"""
        return self._make_request('GET', f'/v2/boards/{board_id}')
    
    def get_cards(self, board_ids: List[int], page: int = 1, per_page: int = 200) -> Dict[str, Any]:
        """
        Get cards from specified boards with pagination support
        
        Args:
            board_ids: List of board IDs to fetch cards from
            page: Page number (1-based)
            per_page: Number of results per page (max 1000)
        
        Returns:
            Dictionary with pagination info and cards data
        """
        url = f"{self.api_url}/cards"
        params = {
            'board_ids': ','.join(str(bid) for bid in board_ids),
            'page': page,
            'per_page': min(per_page, 1000)  # API max is 1000
        }
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                verify=False
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"API do Businessmap executada: GET /cards (página {page})")
            # API returns data with pagination info
            if isinstance(data, dict):
                return data
            else:
                return {'data': data, 'pagination': {}}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: GET /cards (página {page}) - {str(e)}")
            raise Exception(f"Failed to fetch cards: {str(e)}")
    
    def get_all_cards(self, board_ids: List[int], per_page: int = 200, progress_callback=None) -> List[Dict[str, Any]]:
        """
        Get all cards from specified boards, handling pagination automatically
        
        Args:
            board_ids: List of board IDs to fetch cards from
            per_page: Number of results per page (max 1000)
            progress_callback: Optional callback function to report progress (page, total_pages)
        
        Returns:
            List of all cards across all pages
        """
        all_cards = []
        page = 1
        total_pages = 1
        
        try:
            while True:
                response = self.get_cards(board_ids, page=page, per_page=per_page)
                
                # Extract cards and pagination from nested response structure
                # API response format: { "data": { "pagination": {...}, "data": [...] } }
                if isinstance(response, dict) and 'data' in response:
                    response_data = response['data']
                    
                    # Extract cards from nested 'data' key
                    if isinstance(response_data, dict) and 'data' in response_data:
                        cards = response_data['data']
                        pagination = response_data.get('pagination', {})
                    else:
                        # Fallback if structure is different
                        cards = response_data if isinstance(response_data, list) else []
                        pagination = {}
                else:
                    cards = []
                    pagination = {}
                
                if not cards:
                    break
                
                all_cards.extend(cards)
                
                # Check if there are more pages
                if isinstance(pagination, dict):
                    total_pages = pagination.get('all_pages', 1)
                    current_page = pagination.get('current_page', page)
                    
                    # Call progress callback if provided
                    if progress_callback:
                        progress_callback(current_page, total_pages)
                    
                    if current_page >= total_pages:
                        break
                else:
                    # If no pagination info, assume we got all results
                    if progress_callback:
                        progress_callback(page, 1)
                    break
                
                page += 1
        
        except Exception as e:
            raise Exception(f"Failed to fetch all cards: {str(e)}")
        
        return all_cards
    def get_card_types(self, type_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Get card type names from Businessmap API
        
        Args:
            type_ids: List of card type IDs to retrieve
        
        Returns:
            List of card types with details: type_id, name, icon_id, icon_type, description, color
        """
        if not type_ids:
            return []
        
        url = f"{self.api_url}/cardTypes"
        params = {
            'type_ids': ','.join(str(tid) for tid in type_ids),
            'fields': 'type_id,name,icon_id,icon_type,description,color'
        }
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                verify=False
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"API do Businessmap executada: GET /cardTypes")
            # API returns data in 'data' key
            if isinstance(data, dict) and 'data' in data:
                return data['data']
            elif isinstance(data, list):
                return data
            else:
                return []
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: GET /cardTypes - {str(e)}")
            raise Exception(f"Failed to fetch card types: {str(e)}")
    
    def get_all_card_types(self) -> List[Dict[str, Any]]:
        """
        Get all card types from Businessmap API without filtering
        
        Returns:
            List of all card types with all available fields
        """
        url = f"{self.api_url}/cardTypes"
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                verify=False
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"API do Businessmap executada: GET /cardTypes (all)")
            # API returns data in 'data' key
            if isinstance(data, dict) and 'data' in data:
                return data['data']
            elif isinstance(data, list):
                return data
            else:
                return []
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: GET /cardTypes (all) - {str(e)}")
            raise Exception(f"Failed to fetch all card types: {str(e)}")
    
    
    def get_card(self, board_id: str, card_id: str) -> Dict[str, Any]:
        """Get specific card by ID"""
        return self._make_request('GET', f'/v2/boards/{board_id}/cards/{card_id}')
    
    def create_card(self, board_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new card"""
        return self._make_request('POST', f'/v2/boards/{board_id}/cards', data)
    
    def update_card(self, board_id: str, card_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing card"""
        return self._make_request('PUT', f'/v2/boards/{board_id}/cards/{card_id}', data)
    
    def delete_card(self, board_id: str, card_id: str) -> Dict[str, Any]:
        """Delete a card"""
        return self._make_request('DELETE', f'/v2/boards/{board_id}/cards/{card_id}')
    
    def make_card_type_available(self, board_id: int, type_id: int) -> Dict[str, Any]:
        """
        Make a card type available on a board
        
        Args:
            board_id: The ID of the board
            type_id: The ID of the card type to make available
        
        Returns:
            API response
        """
        url = f"{self.api_url}/boards/{board_id}/cardTypes/{type_id}"
        
        try:
            response = requests.put(
                url,
                headers=self.headers,
                json={},
                verify=False
            )
            response.raise_for_status()
            
            logger.info(f"API do Businessmap executada: PUT /boards/{board_id}/cardTypes/{type_id}")
            return response.json() if response.text else {}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: PUT /boards/{board_id}/cardTypes/{type_id} - {str(e)}")
            raise Exception(f"Failed to make card type available: {str(e)}")
    
    def update_many_cards(self, cards: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Update many cards in a single request
        
        Args:
            cards: List of cards to update, each with at least 'card_id' and fields to update
                  Example: [{'card_id': 1001, 'type_id': 112}, {'card_id': 1002, 'type_id': 112}]
        
        Returns:
            API response
        """
        url = f"{self.api_url}/cards/updateMany"
        
        try:
            payload = {'cards': cards}
            logger.info(f"[DEBUG] Enviando POST /cards/updateMany com {len(cards)} cards")
            logger.info(f"[DEBUG] URL: {url}")
            logger.info(f"[DEBUG] Payload: {json.dumps(payload, indent=2)}")
            
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                verify=False
            )
            
            logger.info(f"[DEBUG] Response status: {response.status_code}")
            logger.info(f"[DEBUG] Response body: {response.text[:500]}")
            
            response.raise_for_status()
            
            logger.info(f"API do Businessmap executada: POST /cards/updateMany ({len(cards)} cards)")
            return response.json() if response.text else {}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: POST /cards/updateMany - {str(e)}")
            raise Exception(f"Failed to update many cards: {str(e)}")
    
    def rename_board(self, board_id: int, new_name: str) -> Dict[str, Any]:
        """
        Rename a board
        
        Args:
            board_id: The ID of the board to rename
            new_name: The new name for the board
        
        Returns:
            API response
        """
        url = f"{self.api_url}/boards/{board_id}"
        data = {'name': new_name}
        
        try:
            response = requests.put(
                url,
                headers=self.headers,
                json=data,
                verify=False
            )
            response.raise_for_status()
            
            logger.info(f"API do Businessmap executada: PUT /boards/{board_id} (rename)")
            return response.json() if response.text else {}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: PUT /boards/{board_id} - {str(e)}")
            raise Exception(f"Failed to rename board: {str(e)}")
    
    def move_board(self, board_id: int, workspace_id_to: int) -> Dict[str, Any]:
        """
        Move a board to another workspace
        
        Args:
            board_id: The ID of the board to move
            workspace_id_to: The ID of the destination workspace
        
        Returns:
            API response
        """
        url = f"{self.api_url}/boards/{board_id}/move"
        data = {'workspace_id': workspace_id_to}
        
        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=data,
                verify=False
            )
            response.raise_for_status()
            
            logger.info(f"API do Businessmap executada: POST /boards/{board_id}/move")
            return response.json() if response.text else {}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: POST /boards/{board_id}/move - {str(e)}")
            raise Exception(f"Failed to move board: {str(e)}")
    
    def add_workspace_manager(self, workspace_id: int, manager_email: str) -> Dict[str, Any]:
        """
        Add a manager to a workspace
        
        Args:
            workspace_id: The ID of the workspace
            manager_email: The email of the manager to add
        
        Returns:
            API response
        """
        url = f"{self.api_url}/workspaces/{workspace_id}/managers"
        data = {'email': manager_email}
        
        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=data,
                verify=False
            )
            response.raise_for_status()
            
            logger.info(f"API do Businessmap executada: POST /workspaces/{workspace_id}/managers")
            return response.json() if response.text else {}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API do Businessmap falhou: POST /workspaces/{workspace_id}/managers - {str(e)}")
            raise Exception(f"Failed to add workspace manager: {str(e)}")
    
    def execute_api_calls(self, api_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Execute a list of API calls in the exact order specified.
        
        This is a generic method that guarantees transparency: what is displayed = what is executed.
        
        Args:
            api_calls: List of API calls to execute, each with:
                - method: HTTP method (GET, POST, PUT, DELETE)
                - url: API endpoint URL (relative to api_url)
                - body: Request body (optional, for POST/PUT)
        
        Returns:
            List of results from each API call
        
        Example:
            api_calls = [
                {
                    'method': 'PUT',
                    'url': '/boards/1871/cardTypes/1',
                    'body': {}
                },
                {
                    'method': 'POST',
                    'url': '/cards/updateMany',
                    'body': {'cards': [{'card_id': 1001, 'type_id': 112}]}
                }
            ]
            results = client.execute_api_calls(api_calls)
        """
        results = []
        
        logger.info(f"[DEBUG] Iniciando execução de {len(api_calls)} chamadas de API")
        
        for idx, call in enumerate(api_calls, 1):
            method = call.get('method', 'GET').upper()
            url = call.get('url', '')
            body = call.get('body')
            
            logger.info(f"[DEBUG] Chamada {idx}/{len(api_calls)}: {method} {url}")
            
            if not url:
                error_msg = f"URL não fornecida para chamada {idx}"
                logger.error(f"[DEBUG] {error_msg}")
                results.append({
                    'success': False,
                    'method': method,
                    'url': url,
                    'error': error_msg
                })
                continue
            
            try:
                # Construct full URL
                full_url = f"{self.api_url}/{url.lstrip('/')}"
                
                logger.info(f"[DEBUG] URL completa: {full_url}")
                logger.info(f"[DEBUG] Body: {json.dumps(body) if body else 'None'}")
                
                # Execute the API call
                if method == 'GET':
                    response = requests.get(full_url, headers=self.headers, verify=False)
                elif method == 'POST':
                    response = requests.post(full_url, headers=self.headers, json=body, verify=False)
                elif method == 'PUT':
                    response = requests.put(full_url, headers=self.headers, json=body, verify=False)
                elif method == 'DELETE':
                    response = requests.delete(full_url, headers=self.headers, verify=False)
                else:
                    raise ValueError(f"Método HTTP não suportado: {method}")
                
                response.raise_for_status()
                
                response_data = response.json() if response.text else {}
                
                logger.info(f"[DEBUG] ✓ Chamada {idx} executada com sucesso (status: {response.status_code})")
                
                results.append({
                    'success': True,
                    'method': method,
                    'url': url,
                    'status_code': response.status_code,
                    'response': response_data,
                    'request_body': body  # Include request body for counting cards
                })
            
            except requests.exceptions.HTTPError as e:
                # Special fallback: if POST /cards/updateMany returns 403,
                # try updating each card individually via PATCH /cards/{card_id}
                is_update_many_403 = (
                    method == 'POST'
                    and 'updateMany' in url
                    and e.response is not None
                    and e.response.status_code == 403
                )
                
                if is_update_many_403:
                    cards_to_update = body.get('cards', []) if body else []
                    logger.info(f"[DEBUG] updateMany retornou 403. Tentando fallback individual para {len(cards_to_update)} cards via PATCH /cards/{{card_id}}")
                    
                    success_count = 0
                    fail_count = 0
                    
                    for card in cards_to_update:
                        card_id = card.get('card_id')
                        type_id = card.get('type_id')
                        if not card_id or not type_id:
                            continue
                        try:
                            patch_url = f"{self.api_url}/cards/{card_id}"
                            patch_response = requests.patch(
                                patch_url,
                                headers=self.headers,
                                json={'type_id': type_id},
                                verify=False
                            )
                            patch_response.raise_for_status()
                            success_count += 1
                            logger.info(f"[DEBUG] ✓ Card {card_id} atualizado individualmente")
                        except Exception as patch_e:
                            fail_count += 1
                            logger.warning(f"[DEBUG] ✗ Falha ao atualizar card {card_id}: {str(patch_e)}")
                    
                    if fail_count == 0:
                        logger.info(f"[DEBUG] ✓ Fallback concluído: {success_count} cards atualizados individualmente")
                        results.append({
                            'success': True,
                            'method': method,
                            'url': url,
                            'status_code': 200,
                            'response': {'fallback': 'individual_patch', 'cards_updated': success_count},
                            'request_body': body
                        })
                    else:
                        error_msg = (
                            f"updateMany bloqueado (403) e {fail_count}/{len(cards_to_update)} "
                            f"atualizações individuais também falharam. "
                            f"Verifique se a API Key tem permissão de escrita nos cards."
                        )
                        logger.error(f"[DEBUG] ✗ {error_msg}")
                        results.append({
                            'success': False,
                            'method': method,
                            'url': url,
                            'error': error_msg
                        })
                else:
                    error_msg = f"Erro ao executar {method} {url}: {str(e)}"
                    logger.error(f"[DEBUG] ✗ {error_msg}")
                    results.append({
                        'success': False,
                        'method': method,
                        'url': url,
                        'error': error_msg
                    })
            
            except requests.exceptions.RequestException as e:
                error_msg = f"Erro ao executar {method} {url}: {str(e)}"
                logger.error(f"[DEBUG] ✗ {error_msg}")
                results.append({
                    'success': False,
                    'method': method,
                    'url': url,
                    'error': error_msg
                })
            
            except Exception as e:
                error_msg = f"Erro inesperado ao executar {method} {url}: {str(e)}"
                logger.error(f"[DEBUG] ✗ {error_msg}")
                results.append({
                    'success': False,
                    'method': method,
                    'url': url,
                    'error': error_msg
                })
        
        logger.info(f"[DEBUG] Execução de API calls finalizada: {sum(1 for r in results if r['success'])}/{len(api_calls)} sucesso")
        
        return results