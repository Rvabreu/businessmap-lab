from flask import Blueprint, request, jsonify, session, Response
import json
import os
import logging
from datetime import datetime
from businessmap_api import BusinessmapClient
from businessmap_api.utils import get_api_credentials

automation_bp = Blueprint('automation', __name__, url_prefix='/api/automation')
logger = logging.getLogger(__name__)

def send_status_update(status_message: str, progress: int = None):
    """
    Generate a status update for Server-Sent Events
    
    Args:
        status_message: Message to send to client
        progress: Optional progress percentage (0-100)
    """
    data = {
        'message': status_message,
        'timestamp': datetime.now().isoformat()
    }
    if progress is not None:
        data['progress'] = progress
    
    return f"data: {json.dumps(data)}\n\n"

# Load card type mappings
def load_card_type_mappings():
    mapping_file = os.path.join(os.path.dirname(__file__), '..', 'config', 'card_type_mapping.json')
    try:
        with open(mapping_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('mappings', {})
    except Exception as e:
        print(f"Error loading mappings: {e}")
        return {}

# Mock data for workspace analysis
def get_mock_workspace_data():
    """Returns mock workspace data for testing"""
    return {
        "workspace_id": "ws_001",
        "workspace_name": "Workspace 1",
        "total_boards": 8,
        "total_cards": 247,
        "empty_boards": 2,
        "boards_with_items": 6,
        "card_types": {
            "Story": 85,
            "História": 62,
            "Bug": 45,
            "Task": 35,
            "Epic": 20
        },
        "boards": [
            {
                "id": "board_001",
                "name": "Backend Development",
                "card_count": 45,
                "types": ["Story", "Bug", "Task"],
                "has_items": True
            },
            {
                "id": "board_002",
                "name": "Frontend Development",
                "card_count": 52,
                "types": ["Story", "História", "Bug"],
                "has_items": True
            },
            {
                "id": "board_003",
                "name": "QA Testing",
                "card_count": 38,
                "types": ["Bug", "Task"],
                "has_items": True
            },
            {
                "id": "board_004",
                "name": "Documentation",
                "card_count": 42,
                "types": ["Task", "Epic"],
                "has_items": True
            },
            {
                "id": "board_005",
                "name": "Design System",
                "card_count": 35,
                "types": ["Story", "História"],
                "has_items": True
            },
            {
                "id": "board_006",
                "name": "Infrastructure",
                "card_count": 35,
                "types": ["Task", "Bug"],
                "has_items": True
            },
            {
                "id": "board_007",
                "name": "Archived Items",
                "card_count": 0,
                "types": [],
                "has_items": False
            },
            {
                "id": "board_008",
                "name": "Old Project",
                "card_count": 0,
                "types": [],
                "has_items": False
            }
        ]
    }

@automation_bp.route('/analyze-workspace', methods=['POST'])
def analyze_workspace():
    """Analyze workspace and return volumetry data from Businessmap API with real-time status updates"""
    
    # Extract request data BEFORE creating the generator (while in request context)
    try:
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        domain, api_key = get_api_credentials()
    except ValueError as e:
        logger.error(f"Erro ao recuperar credenciais: {str(e)}")
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        logger.error(f"Erro ao extrair dados da requisição: {str(e)}")
        return jsonify({'error': f'Erro ao processar requisição: {str(e)}'}), 400
    
    def generate_analysis():
        """Generator function for Server-Sent Events streaming"""
        try:
            logger.info(f"========== INICIANDO ANÁLISE DE WORKSPACE ==========")
            
            if not workspace_id:
                yield send_status_update('Erro: workspace_id é obrigatório', progress=0)
                return
            
            if not domain or not api_key:
                yield send_status_update('Erro: Credenciais da API não configuradas', progress=0)
                return
            
            # Send initial status
            yield send_status_update('Analisando workspace...', progress=10)
            
            # Construct API URL
            api_url = f"https://{domain}/api/v2"
            
            # Create client
            client = BusinessmapClient(api_key=api_key, api_url=api_url)
            
            # Step 1: Fetch boards from the workspace
            print(f"[DEBUG] Fetching boards for workspace {workspace_id}")
            boards_data = client.get_boards([workspace_id], is_archived=0)
            
            if not boards_data:
                yield send_status_update('Nenhum board encontrado', progress=100)
                logger.info(f"========== ANÁLISE DE WORKSPACE FINALIZADA ==========\n")
                return
            
            # Extract board IDs
            board_ids = [board.get('board_id') for board in boards_data]
            print(f"[DEBUG] Found {len(board_ids)} boards: {board_ids}")
            
            # Send boards recovered status
            yield send_status_update(f'Boards recuperados. ({len(board_ids)} boards)', progress=30)
            
            # Step 2: Fetch all cards from these boards (with pagination)
            # Define progress callback to send updates for each page
            def on_cards_page_progress(current_page, total_pages):
                """Callback for card fetching progress"""
                progress = 30 + int((current_page / total_pages) * 60)
                yield send_status_update(
                    f'Cards recuperados (página {current_page} de {total_pages})',
                    progress=progress
                )
            
            print(f"[DEBUG] Fetching cards for boards {board_ids}")
            
            # Collect all status updates from the callback
            status_updates = []
            def collect_status(current_page, total_pages):
                progress = 30 + int((current_page / total_pages) * 60)
                status_updates.append(send_status_update(
                    f'Cards recuperados (página {current_page} de {total_pages})',
                    progress=progress
                ))
            
            all_cards = client.get_all_cards(board_ids, per_page=200, progress_callback=collect_status)
            
            # Yield all collected status updates
            for status_update in status_updates:
                yield status_update
            
            print(f"[DEBUG] Found {len(all_cards)} total cards")
            
            # Step 3: Analyze the data
            yield send_status_update('Processando dados...', progress=95)
            
            # Count cards by board and track card types per board
            cards_by_board = {}
            card_types_count = {}
            card_types_by_board = {}
            
            print(f"[DEBUG] Processing {len(all_cards)} cards for analysis")
            
            for card in all_cards:
                # Ensure card is a dictionary
                if not isinstance(card, dict):
                    print(f"[DEBUG] Skipping non-dict card: {type(card)}")
                    continue
                
                board_id = card.get('board_id')
                card_type = card.get('type_id')
                
                # Count cards per board
                if board_id not in cards_by_board:
                    cards_by_board[board_id] = 0
                cards_by_board[board_id] += 1
                
                # Track card types per board
                if board_id not in card_types_by_board:
                    card_types_by_board[board_id] = set()
                if card_type:
                    card_types_by_board[board_id].add(card_type)
                
                # Count cards per type
                if card_type:
                    if card_type not in card_types_count:
                        card_types_count[card_type] = 0
                    card_types_count[card_type] += 1
            
            # Step 4: Fetch card type names from API
            yield send_status_update('Recuperando nomes dos tipos de cards...', progress=97)
            
            card_types_info = {}
            if card_types_count:
                try:
                    type_ids = list(card_types_count.keys())
                    print(f"[DEBUG] Fetching names for card types: {type_ids}")
                    
                    card_types_data = client.get_card_types(type_ids)
                    
                    # Build a map of type_id -> type_name
                    for card_type in card_types_data:
                       type_id = card_type.get('type_id')
                       type_name = card_type.get('name', f'Type {type_id}')
                       card_types_info[type_id] = {
                           'name': type_name,
                           'count': card_types_count.get(type_id, 0),
                           'icon_id': card_type.get('icon_id'),
                           'color': card_type.get('color')
                       }
                    
                    print(f"[DEBUG] Retrieved {len(card_types_info)} card type names")
                except Exception as e:
                    print(f"[DEBUG] Error fetching card type names: {str(e)}")
                    logger.warning(f"Erro ao recuperar nomes dos tipos: {str(e)}")
                    # Fallback: use type IDs as names
                    for type_id, count in card_types_count.items():
                        card_types_info[type_id] = {
                           'name': f'Type {type_id}',
                           'count': count,
                           'icon_id': None,
                           'color': None
                       }
            
            # Identify empty and non-empty boards
            empty_boards = []
            boards_with_items = []
            
            for board in boards_data:
                board_id = board.get('board_id')
                card_count = cards_by_board.get(board_id, 0)
                
                # Get card types for this board
                board_card_types = list(card_types_by_board.get(board_id, set()))
                
                board_info = {
                    'id': board_id,
                    'name': board.get('name', 'Unnamed Board'),
                    'card_count': card_count,
                    'card_types': board_card_types,
                    'has_items': card_count > 0
                }
                
                if card_count == 0:
                    empty_boards.append(board_info)
                else:
                    boards_with_items.append(board_info)
            
            # Build response
            analysis_data = {
                'workspace_id': workspace_id,
                'total_boards': len(boards_data),
                'total_cards': len(all_cards),
                'empty_boards': len(empty_boards),
                'boards_with_items': len(boards_with_items),
                'card_types': card_types_count,
                'card_types_info': card_types_info,
                'boards': boards_with_items + empty_boards,
                'all_cards': all_cards
            }
            
            print(f"[DEBUG] Analysis complete: {len(boards_data)} boards, {len(all_cards)} cards, {len(card_types_count)} types")
            logger.info(f"Análise concluída: {len(boards_data)} boards, {len(all_cards)} cards, {len(card_types_count)} tipos")
            
            # Send completion status with data
            completion_data = {
                'message': 'Análise concluída!',
                'timestamp': datetime.now().isoformat(),
                'progress': 100,
                'data': analysis_data,
                'completed': True
            }
            yield f"data: {json.dumps(completion_data)}\n\n"
            
            logger.info(f"========== ANÁLISE DE WORKSPACE FINALIZADA ==========\n")
        
        except Exception as e:
            print(f"[ERROR] Error analyzing workspace: {str(e)}")
            logger.error(f"Erro ao analisar workspace: {str(e)}")
            logger.info(f"========== ANÁLISE DE WORKSPACE FALHOU ==========\n")
            import traceback
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            
            error_data = {
                'message': f'Erro: {str(e)}',
                'timestamp': datetime.now().isoformat(),
                'error': True
            }
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return Response(generate_analysis(), mimetype='text/event-stream')

@automation_bp.route('/get-card-types', methods=['POST'])
def get_card_types():
    """Get card types with mappings"""
    try:
        logger.info(f"========== OBTENDO TIPOS DE CARDS ==========")
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        
        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400
        
        # Load mappings
        mappings = load_card_type_mappings()
        
        # Mock data
        mock_data = get_mock_workspace_data()
        card_types = mock_data['card_types']
        
        # Build type mappings with counts
        type_mappings = []
        for idx, (current_type, count) in enumerate(card_types.items()):
            mapped_type = mappings.get(current_type, current_type)
            # Generate ID based on mapped type
            mapped_id = f"{mapped_type.lower().replace(' ', '_')}_{idx:03d}"
            type_mappings.append({
                'current_type': current_type,
                'mapped_type': mapped_type,
                'mapped_id': mapped_id,
                'count': count,
                'is_mapped': current_type != mapped_type
            })
        
        return jsonify({
            'success': True,
            'data': {
                'type_mappings': type_mappings,
                'total_types': len(type_mappings),
                'types_to_normalize': sum(1 for t in type_mappings if t['is_mapped'])
            },
            'timestamp': datetime.now().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Erro ao obter tipos de cards: {str(e)}")
        logger.info(f"========== OBTENÇÃO DE TIPOS DE CARDS FALHOU ==========\n")
        return jsonify({'error': str(e)}), 500

@automation_bp.route('/preview-execution', methods=['POST'])
def preview_execution():
    """Generate preview of execution operations"""
    try:
        logger.info(f"========== GERANDO PREVIEW DE EXECUÇÃO ==========")
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        workspace_id_2 = data.get('workspace_id_2')
        board_prefix = data.get('board_prefix', '[NORMALIZED]')
        managers = data.get('managers', [])
        
        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400
        
        if not workspace_id_2:
            return jsonify({'error': 'workspace_id_2 is required'}), 400
        
        # Mock data
        mock_data = get_mock_workspace_data()
        mappings = load_card_type_mappings()
        
        # Get workspace names (mock)
        workspace_1_name = 'Workspace 1 - Production'
        workspace_2_name = 'Workspace 2 - Staging'
        
        # Build preview
        boards_to_archive = [b for b in mock_data['boards'] if not b['has_items']]
        boards_to_move = [b for b in mock_data['boards'] if b['has_items']]
        
        # Build type normalization summary
        type_normalizations = []
        for current_type, count in mock_data['card_types'].items():
            mapped_type = mappings.get(current_type, current_type)
            if current_type != mapped_type:
                type_normalizations.append({
                    'from': current_type,
                    'to': mapped_type,
                    'count': count
                })
        
        # Build board moves
        board_moves = []
        for board in boards_to_move:
            board_moves.append({
                'board_id': board['id'],
                'current_name': board['name'],
                'new_name': f"{board_prefix} {board['name']}",
                'card_count': board['card_count']
            })
        
        preview = {
            'workspace_migration': {
                'from': workspace_1_name,
                'from_id': workspace_id,
                'to': workspace_2_name,
                'to_id': workspace_id_2
            },
            'boards_to_archive': {
                'count': len(boards_to_archive),
                'boards': [{'id': b['id'], 'name': b['name']} for b in boards_to_archive]
            },
            'boards_to_move': {
                'count': len(boards_to_move),
                'boards': board_moves
            },
            'type_normalizations': {
                'count': len(type_normalizations),
                'normalizations': type_normalizations,
                'total_cards_affected': sum(t['count'] for t in type_normalizations)
            },
            'managers_to_add': {
                'count': len(managers),
                'managers': managers
            },
            'workspace_1_archive': {
                'will_archive': True,
                'reason': 'Workspace 1 ficará vazio após a migração de todos os boards'
            },
            'summary': {
                'total_operations': len(boards_to_archive) + len(boards_to_move) + len(type_normalizations) + 1,
                'total_cards_affected': mock_data['total_cards'],
                'total_boards_affected': len(boards_to_move) + len(boards_to_archive)
            }
        }
        
        return jsonify({
            'success': True,
            'data': preview,
            'timestamp': datetime.now().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Erro ao gerar preview: {str(e)}")
        logger.info(f"========== GERAÇÃO DE PREVIEW FALHOU ==========\n")
        return jsonify({'error': str(e)}), 500

@automation_bp.route('/execute', methods=['POST'])
def execute_automation():
    """Execute the automation with real API calls"""
    import time
    start_time = time.time()
    
    try:
        logger.info(f"========== EXECUTANDO AUTOMAÇÃO ==========")
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        workspace_id_2 = data.get('workspace_id_2')
        board_prefix = data.get('board_prefix', '[NORMALIZED]')
        managers = data.get('managers', [])
        
        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400
        
        if not workspace_id_2:
            return jsonify({'error': 'workspace_id_2 is required'}), 400
        
        # Get API credentials
        domain, api_key = get_api_credentials()
        api_url = f"https://{domain}/api/v2"
        client = BusinessmapClient(api_key=api_key, api_url=api_url)
        
        # Initialize execution results
        execution_result = {
            'status': 'completed',
            'operations': {
                'normalized_types': 0,
                'boards_renamed': 0,
                'boards_moved': 0,
                'managers_added': 0
            },
            'details': {
                'normalizations': [],
                'renamed': [],
                'moved': [],
                'managers_added': []
            },
            'errors': [],
            'steps': []
        }
        
        # STEP 1: Get workspace data
        logger.info(f"Etapa 1: Recuperando dados do workspace")
        execution_result['steps'].append({'step': 1, 'name': 'Recuperar dados', 'status': 'iniciado'})
        
        try:
            boards_data = client.get_boards([workspace_id], is_archived=0)
            board_ids = [board.get('board_id') for board in boards_data]
            all_cards = client.get_all_cards(board_ids, per_page=200)
            
            logger.info(f"Encontrados {len(board_ids)} boards e {len(all_cards)} cards")
            execution_result['steps'][-1]['status'] = 'concluído'
        except Exception as e:
            error_msg = f"Erro ao recuperar dados: {str(e)}"
            logger.error(error_msg)
            execution_result['errors'].append(error_msg)
            execution_result['steps'][-1]['status'] = 'erro'
            execution_result['status'] = 'failed'
        
        # STEP 2: Normalize card types (if any)
        logger.info(f"Etapa 2: Normalizando tipos de cards")
        execution_result['steps'].append({'step': 2, 'name': 'Normalizar tipos', 'status': 'iniciado'})
        
        try:
            mappings = load_card_type_mappings()
            
            # Get card type information
            all_type_ids = set()
            for card in all_cards:
                if card.get('type_id'):
                    all_type_ids.add(card.get('type_id'))
            
            if all_type_ids:
                card_types_data = client.get_card_types(list(all_type_ids))
                
                # Build type name to ID mapping
                type_name_to_id = {}
                type_id_to_name = {}
                for card_type in card_types_data:
                    type_id = card_type.get('type_id')
                    type_name = card_type.get('name')
                    type_name_to_id[type_name] = type_id
                    type_id_to_name[type_id] = type_name
                
                # Find normalizations needed
                normalizations_to_do = []
                for type_id, type_name in type_id_to_name.items():
                    mapped_type = mappings.get(type_name)
                    if mapped_type and type_name != mapped_type:
                        normalizations_to_do.append({
                            'from': type_name,
                            'from_id': type_id,
                            'to': mapped_type,
                            'to_id': type_name_to_id.get(mapped_type)
                        })
                
                # Execute normalizations
                for norm in normalizations_to_do:
                    if not norm['to_id']:
                        error_msg = f"Tipo normalizado '{norm['to']}' não encontrado no workspace"
                        logger.warning(error_msg)
                        execution_result['errors'].append(error_msg)
                        continue
                    
                    try:
                        # Find cards with old type
                        cards_to_update = [c for c in all_cards if c.get('type_id') == norm['from_id']]
                        
                        if cards_to_update:
                            # Make new type available on all boards
                            for board_id in board_ids:
                                try:
                                    client.make_card_type_available(board_id, norm['to_id'])
                                except Exception as e:
                                    logger.warning(f"Erro ao disponibilizar tipo no board {board_id}: {str(e)}")
                            
                            # Update cards
                            cards_for_update = [
                                {'card_id': c.get('card_id'), 'type_id': norm['to_id']}
                                for c in cards_to_update
                            ]
                            client.update_many_cards(cards_for_update)
                            
                            execution_result['operations']['normalized_types'] += 1
                            execution_result['details']['normalizations'].append({
                                'from': norm['from'],
                                'to': norm['to'],
                                'cards_updated': len(cards_to_update)
                            })
                            logger.info(f"✓ Normalização concluída: {norm['from']} → {norm['to']} ({len(cards_to_update)} cards)")
                    except Exception as e:
                        error_msg = f"Erro ao normalizar {norm['from']}: {str(e)}"
                        logger.error(error_msg)
                        execution_result['errors'].append(error_msg)
            
            execution_result['steps'][-1]['status'] = 'concluído'
        except Exception as e:
            error_msg = f"Erro na normalização: {str(e)}"
            logger.error(error_msg)
            execution_result['errors'].append(error_msg)
            execution_result['steps'][-1]['status'] = 'erro'
        
        # STEP 3: Rename boards
        logger.info(f"Etapa 3: Renomeando boards")
        execution_result['steps'].append({'step': 3, 'name': 'Renomear boards', 'status': 'iniciado'})
        
        try:
            for board in boards_data:
                board_id = board.get('board_id')
                current_name = board.get('name')
                new_name = f"{board_prefix} {current_name}"
                
                try:
                    client.rename_board(board_id, new_name)
                    execution_result['operations']['boards_renamed'] += 1
                    execution_result['details']['renamed'].append({
                        'from': current_name,
                        'to': new_name
                    })
                    logger.info(f"✓ Board renomeado: {current_name} → {new_name}")
                except Exception as e:
                    error_msg = f"Erro ao renomear board {current_name}: {str(e)}"
                    logger.warning(error_msg)
                    execution_result['errors'].append(error_msg)
            
            execution_result['steps'][-1]['status'] = 'concluído'
        except Exception as e:
            error_msg = f"Erro na renomeação: {str(e)}"
            logger.error(error_msg)
            execution_result['errors'].append(error_msg)
            execution_result['steps'][-1]['status'] = 'erro'
        
        # STEP 4: Move boards
        logger.info(f"Etapa 4: Movendo boards")
        execution_result['steps'].append({'step': 4, 'name': 'Mover boards', 'status': 'iniciado'})
        
        try:
            for board in boards_data:
                board_id = board.get('board_id')
                board_name = board.get('name')
                
                try:
                    client.move_board(board_id, workspace_id_2)
                    execution_result['operations']['boards_moved'] += 1
                    execution_result['details']['moved'].append(board_name)
                    logger.info(f"✓ Board movido: {board_name}")
                except Exception as e:
                    error_msg = f"Erro ao mover board {board_name}: {str(e)}"
                    logger.warning(error_msg)
                    execution_result['errors'].append(error_msg)
            
            execution_result['steps'][-1]['status'] = 'concluído'
        except Exception as e:
            error_msg = f"Erro na movimentação: {str(e)}"
            logger.error(error_msg)
            execution_result['errors'].append(error_msg)
            execution_result['steps'][-1]['status'] = 'erro'
        
        # STEP 5: Add managers
        logger.info(f"Etapa 5: Adicionando managers")
        execution_result['steps'].append({'step': 5, 'name': 'Adicionar managers', 'status': 'iniciado'})
        
        try:
            for manager_email in managers:
                if not manager_email or '@' not in manager_email:
                    logger.warning(f"E-mail inválido: {manager_email}")
                    execution_result['errors'].append(f"E-mail inválido: {manager_email}")
                    continue
                
                try:
                    client.add_workspace_manager(workspace_id_2, manager_email)
                    execution_result['operations']['managers_added'] += 1
                    execution_result['details']['managers_added'].append(manager_email)
                    logger.info(f"✓ Manager adicionado: {manager_email}")
                except Exception as e:
                    error_msg = f"Erro ao adicionar manager {manager_email}: {str(e)}"
                    logger.warning(error_msg)
                    execution_result['errors'].append(error_msg)
            
            execution_result['steps'][-1]['status'] = 'concluído'
        except Exception as e:
            error_msg = f"Erro na adição de managers: {str(e)}"
            logger.error(error_msg)
            execution_result['errors'].append(error_msg)
            execution_result['steps'][-1]['status'] = 'erro'
        
        # Calculate execution time
        execution_time = time.time() - start_time
        execution_result['execution_time'] = f"{execution_time:.2f}s"
        execution_result['timestamp'] = datetime.now().isoformat()
        
        # Determine overall success
        if execution_result['errors']:
            execution_result['status'] = 'completed_with_errors'
            logger.warning(f"Automação concluída com erros: {len(execution_result['errors'])} erro(s)")
        else:
            execution_result['status'] = 'completed'
            logger.info(f"Automação executada com sucesso!")
        
        logger.info(f"========== EXECUÇÃO DE AUTOMAÇÃO FINALIZADA ==========\n")
        
        return jsonify({
            'success': len(execution_result['errors']) == 0,
            'data': execution_result,
            'message': f"Automação {'executada com sucesso' if len(execution_result['errors']) == 0 else 'concluída com erros'}"
        }), 200
    
    except Exception as e:
        logger.error(f"Erro ao executar automação: {str(e)}")
        logger.info(f"========== EXECUÇÃO DE AUTOMAÇÃO FALHOU ==========\n")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500

@automation_bp.route('/workspaces', methods=['GET'])
def get_workspaces():
    """Get list of available workspaces from Businessmap API"""
    try:
        logger.info(f"========== RECUPERANDO WORKSPACES ==========")
        # Get API credentials from centralized utility
        domain, api_key = get_api_credentials()
        
        print(f"[DEBUG] Retrieving workspaces - domain: {domain}, api_key: {api_key[:10] if api_key else 'None'}...")
        
        # Construct API URL
        api_url = f"https://{domain}/api/v2"
        print(f"[DEBUG] API URL: {api_url}")
        
        # Create client and fetch workspaces
        client = BusinessmapClient(api_key=api_key, api_url=api_url)
        workspaces_data = client.get_workspaces(is_archived=0)
        
        print(f"[DEBUG] Fetched {len(workspaces_data)} workspaces from API")
        
        # Transform API response to match frontend expectations
        workspaces = []
        for ws in workspaces_data:
            workspaces.append({
                'id': ws.get('workspace_id'),
                'name': ws.get('name'),
                'type': ws.get('type'),
                'is_archived': ws.get('is_archived', 0)
            })
        
        logger.info(f"Recuperados {len(workspaces)} workspaces")
        logger.info(f"========== RECUPERAÇÃO DE WORKSPACES FINALIZADA ==========\n")
        
        return jsonify({
            'success': True,
            'data': workspaces
        }), 200
    
    except ValueError as e:
        print(f"[ERROR] Credential error: {str(e)}")
        logger.error(f"Erro ao recuperar credenciais: {str(e)}")
        logger.info(f"========== RECUPERAÇÃO DE WORKSPACES FALHOU ==========\n")
        return jsonify({
            'error': str(e)
        }), 401
    except Exception as e:
        print(f"[ERROR] Error fetching workspaces: {str(e)}")
        logger.error(f"Erro ao recuperar workspaces: {str(e)}")
        logger.info(f"========== RECUPERAÇÃO DE WORKSPACES FALHOU ==========\n")
        import traceback
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        return jsonify({
            'error': f'Failed to fetch workspaces: {str(e)}'
        }), 500

@automation_bp.route('/get-card-type-mappings', methods=['GET'])
def get_card_type_mappings():
    """Get card type mappings from config file"""
    try:
        mappings = load_card_type_mappings()
        return jsonify({
            'mappings': mappings
        }), 200
    except Exception as e:
        logger.error(f"Erro ao recuperar mapeamento de tipos: {str(e)}")
        return jsonify({'error': str(e)}), 500

@automation_bp.route('/normalize-types', methods=['POST'])
def normalize_types():
     """Normalize card types in a workspace using pre-prepared data with generic API call execution"""
     # Initialize execution logs list
     execution_logs = []
     
     def log_and_capture(message, level='info'):
         """Log message and capture it for frontend display"""
         execution_logs.append({
             'message': message,
             'level': level,
             'timestamp': datetime.now().isoformat()
         })
         if level == 'info':
             logger.info(message)
         elif level == 'error':
             logger.error(message)
         elif level == 'warning':
             logger.warning(message)
         elif level == 'success':
             logger.info(message)
     
     try:
         log_and_capture(f"========== NORMALIZANDO TIPOS DE CARDS ==========")
         data = request.get_json()
         workspace_id = data.get('workspace_id')
         normalizations = data.get('normalizations', [])
         board_ids = data.get('board_ids', [])  # Optional: pre-computed board IDs
         api_calls = data.get('api_calls', [])  # Optional: pre-prepared API calls
         
         if not workspace_id:
             log_and_capture("workspace_id is required", 'error')
             return jsonify({'error': 'workspace_id is required', 'execution_logs': execution_logs}), 400
         
         if not normalizations:
             log_and_capture("normalizations list is required", 'error')
             return jsonify({'error': 'normalizations list is required', 'execution_logs': execution_logs}), 400
         
         # Get API credentials
         domain, api_key = get_api_credentials()
         api_url = f"https://{domain}/api/v2"
         client = BusinessmapClient(api_key=api_key, api_url=api_url)
         
         log_and_capture(f"Iniciando normalização de {len(normalizations)} tipos de cards")
         
         # Step 1: Get boards if not provided
         if not board_ids:
             log_and_capture(f"Recuperando boards do workspace {workspace_id}")
             boards_data = client.get_boards([workspace_id], is_archived=0)
             board_ids = [board.get('board_id') for board in boards_data]
             log_and_capture(f"Encontrados {len(board_ids)} boards")
         else:
             log_and_capture(f"Usando {len(board_ids)} board IDs pré-computados")
         
         # Step 2: If api_calls are provided, use the generic execution method (TRANSPARENCY GUARANTEED)
         if api_calls and len(api_calls) > 0:
             log_and_capture(f"Usando método genérico de execução com {len(api_calls)} chamadas de API pré-preparadas")
             log_and_capture(f"✅ GARANTIA DE TRANSPARÊNCIA: Os endpoints exibidos serão executados EXATAMENTE como mostrados", 'success')
             
             # Execute the pre-prepared API calls in exact order
             api_results = client.execute_api_calls(api_calls)
             
             # Process results
             results = {
                 'normalizations_processed': 0,
                 'cards_updated': 0,
                 'errors': [],
                 'api_calls_executed': len(api_results),
                 'api_calls_successful': sum(1 for r in api_results if r.get('success', False))
             }
             
             for idx, result in enumerate(api_results, 1):
                 if result.get('success'):
                     log_and_capture(f"✓ Chamada {idx}: {result.get('method')} {result.get('url')} (status: {result.get('status_code')})", 'success')
                     # Count actual cards updated from the request body
                     if 'updateMany' in result.get('url', ''):
                         # Extract card count from the request body
                         request_body = result.get('request_body', {})
                         if isinstance(request_body, dict):
                             cards_in_batch = len(request_body.get('cards', []))
                             results['cards_updated'] += cards_in_batch
                             if cards_in_batch > 0:
                                 log_and_capture(f"  → {cards_in_batch} cards atualizados nesta chamada", 'info')
                 else:
                     error_msg = f"Chamada {idx} falhou: {result.get('method')} {result.get('url')} - {result.get('error')}"
                     log_and_capture(f"✗ {error_msg}", 'error')
                     results['errors'].append(error_msg)
             
             results['normalizations_processed'] = len(normalizations)
             
         else:
             # Fallback: Use the old method (for backward compatibility)
             log_and_capture(f"Usando método legado de execução (sem api_calls pré-preparadas)")
             
             results = {
                 'normalizations_processed': 0,
                 'cards_updated': 0,
                 'errors': []
             }
             
             for normalization in normalizations:
                 old_type_name = normalization.get('from')
                 new_type_name = normalization.get('to')
                 old_type_id = normalization.get('from_id')
                 new_type_id = normalization.get('to_id')
                 card_ids = normalization.get('card_ids', [])  # Optional: pre-computed card IDs
                 
                 log_and_capture(f"Processando normalização: {old_type_name} (ID: {old_type_id}) → {new_type_name} (ID: {new_type_id})")
                 
                 # Validate IDs
                 if not old_type_id or not new_type_id:
                     error_msg = f"Tipo não encontrado: {old_type_name} (ID: {old_type_id}) ou {new_type_name} (ID: {new_type_id})"
                     log_and_capture(error_msg, 'error')
                     results['errors'].append(error_msg)
                     continue
                 
                 # Step 2a: Make the new type available on all boards
                 log_and_capture(f"Disponibilizando tipo {new_type_name} (ID: {new_type_id}) em {len(board_ids)} boards")
                 for board_id in board_ids:
                     try:
                         client.make_card_type_available(board_id, new_type_id)
                         log_and_capture(f"✓ Tipo {new_type_name} disponibilizado no board {board_id}", 'success')
                     except Exception as e:
                         log_and_capture(f"Erro ao disponibilizar tipo no board {board_id}: {str(e)}", 'warning')
                 
                 # Step 2b: Update cards
                 if card_ids:
                     # Use pre-computed card IDs
                     log_and_capture(f"Atualizando {len(card_ids)} cards pré-computados para tipo {new_type_name}")
                     cards_for_update = [
                         {'card_id': card_id, 'type_id': new_type_id}
                         for card_id in card_ids
                     ]
                 else:
                     # Fallback: fetch all cards and filter by type
                     log_and_capture(f"Recuperando todos os cards para filtrar por tipo {old_type_name}")
                     all_cards = client.get_all_cards(board_ids, per_page=200)
                     cards_to_update = [
                         card for card in all_cards
                         if card.get('type_id') == old_type_id
                     ]
                     log_and_capture(f"Encontrados {len(cards_to_update)} cards do tipo {old_type_name}")
                     
                     if not cards_to_update:
                         log_and_capture(f"Nenhum card encontrado para {old_type_name}")
                         continue
                     
                     cards_for_update = [
                         {'card_id': card.get('card_id'), 'type_id': new_type_id}
                         for card in cards_to_update
                     ]
                 
                 # Execute update
                 if cards_for_update:
                     try:
                         log_and_capture(f"Enviando atualização de {len(cards_for_update)} cards para API")
                         client.update_many_cards(cards_for_update)
                         results['cards_updated'] += len(cards_for_update)
                         results['normalizations_processed'] += 1
                         log_and_capture(f"✓ Normalização concluída: {len(cards_for_update)} cards atualizados", 'success')
                     except Exception as e:
                         error_msg = f"Erro ao atualizar cards de {old_type_name}: {str(e)}"
                         log_and_capture(error_msg, 'error')
                         results['errors'].append(error_msg)
                 else:
                     log_and_capture(f"Nenhum card para atualizar em {old_type_name}")
         
         log_and_capture(f"Normalização finalizada: {results['normalizations_processed']} tipos processados, {results['cards_updated']} cards atualizados", 'success')
         
         if results['errors']:
             log_and_capture(f"Erros durante normalização: {len(results['errors'])} erro(s)", 'warning')
         
         log_and_capture(f"========== NORMALIZAÇÃO DE TIPOS FINALIZADA ==========\n")
         
         return jsonify({
             'success': len(results['errors']) == 0,
             'data': {
                 **results,
                 'execution_logs': execution_logs
             },
             'message': f"Normalização concluída: {results['normalizations_processed']} tipos processados, {results['cards_updated']} cards atualizados"
         }), 200
     
     except Exception as e:
         error_msg = f"Erro ao normalizar tipos: {str(e)}"
         log_and_capture(error_msg, 'error')
         log_and_capture(f"========== NORMALIZAÇÃO DE TIPOS FALHOU ==========\n", 'error')
         import traceback
         log_and_capture(f"Traceback: {traceback.format_exc()}", 'error')
         return jsonify({
             'error': error_msg,
             'execution_logs': execution_logs
         }), 500

@automation_bp.route('/rename-boards', methods=['POST'])
def rename_boards():
    """Rename boards in a workspace"""
    try:
        logger.info(f"========== RENOMEANDO BOARDS ==========")
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        boards = data.get('boards', [])
        
        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400
        
        if not boards:
            return jsonify({'error': 'boards list is required'}), 400
        
        # Get API credentials
        domain, api_key = get_api_credentials()
        api_url = f"https://{domain}/api/v2"
        client = BusinessmapClient(api_key=api_key, api_url=api_url)
        
        logger.info(f"Iniciando renomeação de {len(boards)} boards")
        
        results = {
            'boards_renamed': 0,
            'errors': []
        }
        
        for board in boards:
            board_id = board.get('board_id')
            new_name = board.get('new_name')
            current_name = board.get('current_name')
            
            if not board_id or not new_name:
                logger.warning(f"Board inválido: {board}")
                continue
            
            try:
                logger.info(f"Renomeando board {board_id}: '{current_name}' → '{new_name}'")
                client.rename_board(board_id, new_name)
                results['boards_renamed'] += 1
                logger.info(f"✓ Board renomeado com sucesso")
            except Exception as e:
                error_msg = f"Erro ao renomear board {board_id}: {str(e)}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        logger.info(f"Renomeação finalizada: {results['boards_renamed']} boards renomeados")
        
        if results['errors']:
            logger.warning(f"Erros durante renomeação: {results['errors']}")
        
        logger.info(f"========== RENOMEAÇÃO DE BOARDS FINALIZADA ==========\n")
        
        return jsonify({
            'success': len(results['errors']) == 0,
            'data': results,
            'message': f"Renomeação concluída: {results['boards_renamed']} boards renomeados"
        }), 200
    
    except Exception as e:
        logger.error(f"Erro ao renomear boards: {str(e)}")
        logger.info(f"========== RENOMEAÇÃO DE BOARDS FALHOU ==========\n")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500

@automation_bp.route('/move-boards', methods=['POST'])
def move_boards():
    """Move boards from one workspace to another"""
    try:
        logger.info(f"========== MOVENDO BOARDS ==========")
        data = request.get_json()
        workspace_id_from = data.get('workspace_id_from')
        workspace_id_to = data.get('workspace_id_to')
        boards = data.get('boards', [])
        
        if not workspace_id_from:
            return jsonify({'error': 'workspace_id_from is required'}), 400
        
        if not workspace_id_to:
            return jsonify({'error': 'workspace_id_to is required'}), 400
        
        if not boards:
            return jsonify({'error': 'boards list is required'}), 400
        
        # Get API credentials
        domain, api_key = get_api_credentials()
        api_url = f"https://{domain}/api/v2"
        client = BusinessmapClient(api_key=api_key, api_url=api_url)
        
        logger.info(f"Iniciando movimentação de {len(boards)} boards de {workspace_id_from} para {workspace_id_to}")
        
        results = {
            'boards_moved': 0,
            'errors': []
        }
        
        for board in boards:
            board_id = board.get('board_id')
            board_name = board.get('new_name') or board.get('current_name')
            
            if not board_id:
                logger.warning(f"Board inválido: {board}")
                continue
            
            try:
                logger.info(f"Movendo board {board_id} ({board_name})")
                client.move_board(board_id, workspace_id_to)
                results['boards_moved'] += 1
                logger.info(f"✓ Board movido com sucesso")
            except Exception as e:
                error_msg = f"Erro ao mover board {board_id}: {str(e)}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        logger.info(f"Movimentação finalizada: {results['boards_moved']} boards movidos")
        
        if results['errors']:
            logger.warning(f"Erros durante movimentação: {results['errors']}")
        
        logger.info(f"========== MOVIMENTAÇÃO DE BOARDS FINALIZADA ==========\n")
        
        return jsonify({
            'success': len(results['errors']) == 0,
            'data': results,
            'message': f"Movimentação concluída: {results['boards_moved']} boards movidos"
        }), 200
    
    except Exception as e:
        logger.error(f"Erro ao mover boards: {str(e)}")
        logger.info(f"========== MOVIMENTAÇÃO DE BOARDS FALHOU ==========\n")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500

@automation_bp.route('/add-managers', methods=['POST'])
def add_managers():
    """Add managers to a workspace"""
    try:
        logger.info(f"========== ADICIONANDO MANAGERS ==========")
        data = request.get_json()
        workspace_id = data.get('workspace_id')
        managers = data.get('managers', [])
        
        if not workspace_id:
            return jsonify({'error': 'workspace_id is required'}), 400
        
        if not managers:
            return jsonify({'error': 'managers list is required'}), 400
        
        # Get API credentials
        domain, api_key = get_api_credentials()
        api_url = f"https://{domain}/api/v2"
        client = BusinessmapClient(api_key=api_key, api_url=api_url)
        
        logger.info(f"Iniciando adição de {len(managers)} managers ao workspace {workspace_id}")
        
        results = {
            'managers_added': 0,
            'errors': []
        }
        
        for manager_email in managers:
            if not manager_email or '@' not in manager_email:
                logger.warning(f"E-mail inválido: {manager_email}")
                results['errors'].append(f"E-mail inválido: {manager_email}")
                continue
            
            try:
                logger.info(f"Adicionando manager {manager_email}")
                client.add_workspace_manager(workspace_id, manager_email)
                results['managers_added'] += 1
                logger.info(f"✓ Manager adicionado com sucesso")
            except Exception as e:
                error_msg = f"Erro ao adicionar manager {manager_email}: {str(e)}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        logger.info(f"Adição de managers finalizada: {results['managers_added']} managers adicionados")
        
        if results['errors']:
            logger.warning(f"Erros durante adição de managers: {results['errors']}")
        
        logger.info(f"========== ADIÇÃO DE MANAGERS FINALIZADA ==========\n")
        
        return jsonify({
            'success': len(results['errors']) == 0,
            'data': results,
            'message': f"Adição de managers concluída: {results['managers_added']} managers adicionados"
        }), 200
    
    except Exception as e:
        logger.error(f"Erro ao adicionar managers: {str(e)}")
        logger.info(f"========== ADIÇÃO DE MANAGERS FALHOU ==========\n")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500