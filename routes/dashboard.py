from flask import Blueprint, render_template, jsonify, request, send_file
from businessmap_api import BusinessmapClient
from businessmap_api.utils import get_api_credentials
from io import BytesIO, StringIO
import csv
import logging

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')

@dashboard_bp.route('/boards', methods=['GET'])
def get_boards():
    """Get all boards from Businessmap"""
    try:
        client = BusinessmapClient()
        boards = client.get_boards()
        
        return jsonify({
            'status': 'success',
            'data': boards
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@dashboard_bp.route('/boards/<board_id>', methods=['GET'])
def get_board(board_id):
    """Get specific board details"""
    try:
        client = BusinessmapClient()
        board = client.get_board(board_id)
        
        return jsonify({
            'status': 'success',
            'data': board
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@dashboard_bp.route('/boards/<board_id>/cards', methods=['GET'])
def get_cards(board_id):
    """Get all cards from a board"""
    try:
        client = BusinessmapClient()
        cards = client.get_cards(board_id)
        
        return jsonify({
            'status': 'success',
            'data': cards
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@dashboard_bp.route('/boards/<board_id>/cards/<card_id>', methods=['GET'])
def get_card(board_id, card_id):
    """Get specific card details"""
    try:
        client = BusinessmapClient()
        card = client.get_card(board_id, card_id)
        
        return jsonify({
            'status': 'success',
            'data': card
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@dashboard_bp.route('/boards/<board_id>/cards', methods=['POST'])
def create_card(board_id):
    """Create a new card"""
    try:
        data = request.get_json()
        client = BusinessmapClient()
        card = client.create_card(board_id, data)
        
        return jsonify({
            'status': 'success',
            'data': card
        }), 201
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@dashboard_bp.route('/boards/<board_id>/cards/<card_id>', methods=['PUT'])
def update_card(board_id, card_id):
    """Update an existing card"""
    try:
        data = request.get_json()
        client = BusinessmapClient()
        card = client.update_card(board_id, card_id, data)
        
        return jsonify({
            'status': 'success',
            'data': card
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@dashboard_bp.route('/card-types', methods=['GET'])
def get_card_types():
   """Get all card types from Businessmap, sorted alphabetically"""
   try:
       # Get credentials from centralized utility
       domain, api_key = get_api_credentials()
       
       # Construct API URL
       api_url = f"https://{domain}/api/v2"
       
       # Create client with session credentials
       client = BusinessmapClient(api_key=api_key, api_url=api_url)
       card_types = client.get_all_card_types()
       
       # Sort alphabetically by name
       sorted_card_types = sorted(card_types, key=lambda x: x.get('name', '').lower())
       
       return jsonify({
           'status': 'success',
           'data': sorted_card_types,
           'count': len(sorted_card_types)
       }), 200
   
   except ValueError as e:
       return jsonify({
           'status': 'error',
           'message': str(e)
       }), 401
   except Exception as e:
       return jsonify({
           'status': 'error',
           'message': str(e)
       }), 500

@dashboard_bp.route('/card-types/export', methods=['GET'])
def export_card_types():
   """Export all card types to CSV (Excel compatible)"""
   try:
       # Get credentials from centralized utility
       domain, api_key = get_api_credentials()
       
       # Construct API URL
       api_url = f"https://{domain}/api/v2"
       
       # Create client with session credentials
       client = BusinessmapClient(api_key=api_key, api_url=api_url)
       card_types = client.get_all_card_types()
       
       # Sort alphabetically by name
       sorted_card_types = sorted(card_types, key=lambda x: x.get('name', '').lower())
       
       # Create CSV content
       output = StringIO()
       writer = csv.writer(output, delimiter=';', quoting=csv.QUOTE_ALL)
       
       # Write headers
       headers = ['Nome', 'ID do Tipo', 'Descrição', 'Cor', 'Habilitado', 'Icon ID', 'Icon Type']
       writer.writerow(headers)
       
       # Write data rows
       for card_type in sorted_card_types:
           row = [
               card_type.get('name', '-'),
               card_type.get('type_id', '-'),
               card_type.get('description', '-'),
               f"#{card_type.get('color', '-')}" if card_type.get('color') else '-',
               'Sim' if card_type.get('is_enabled') else 'Não',
               card_type.get('icon_id', '-'),
               card_type.get('icon_type', '-')
           ]
           writer.writerow(row)
       
       # Get CSV content and convert to bytes
       csv_content = output.getvalue()
       csv_bytes = BytesIO(csv_content.encode('utf-8-sig'))
       csv_bytes.seek(0)
       
       logger.info(f"Exportação de tipos de card realizada com sucesso: {len(sorted_card_types)} tipos")
       
       return send_file(
           csv_bytes,
           mimetype='text/csv',
           as_attachment=True,
           download_name='card_types.csv'
       )
   
   except ValueError as e:
       logger.error(f"Erro de autenticação na exportação: {str(e)}")
       return jsonify({
           'status': 'error',
           'message': str(e)
       }), 401
   except Exception as e:
       logger.error(f"Erro ao exportar tipos de card: {str(e)}")
       return jsonify({
           'status': 'error',
           'message': str(e)
       }), 500

@dashboard_bp.route('/boards/<board_id>/cards/<card_id>', methods=['DELETE'])
def delete_card(board_id, card_id):
    """Delete a card"""
    try:
        client = BusinessmapClient()
        result = client.delete_card(board_id, card_id)
        
        return jsonify({
            'status': 'success',
            'message': 'Card deleted successfully',
            'data': result
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500