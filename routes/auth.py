from flask import Blueprint, jsonify, request
from businessmap_api import BusinessmapClient

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/test-connection', methods=['GET'])
def test_connection():
    """Test connection to Businessmap API using /apiLimits endpoint"""
    try:
        domain = request.args.get('domain')
        api_key = request.args.get('api_key')
        print(f"[DEBUG] test_connection endpoint called")
        print(f"[DEBUG] Domain provided: {domain}")
        print(f"[DEBUG] API Key provided: {api_key[:10] if api_key else 'None'}...")
        
        if not domain or not api_key:
            return jsonify({
                'status': 'error',
                'message': 'Domain and API Key are required',
                'connected': False,
                'api_response': None
            }), 400
        
        # Construct API URL from domain - using /api/v2 as base
        api_url = f"https://{domain}/api/v2"
        print(f"[DEBUG] Constructed API URL: {api_url}")
        
        client = BusinessmapClient(api_key=api_key, api_url=api_url)
        
        # Get complete response from API using /apiLimits endpoint
        api_response = client.test_connection_detailed()
        print(f"[DEBUG] Connection response: {api_response}")
        
        if api_response.get('connected'):
            return jsonify({
                'status': 'success',
                'message': 'Successfully connected to Businessmap API',
                'connected': True,
                'api_response': api_response
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': api_response.get('message', 'Failed to connect to Businessmap API'),
                'connected': False,
                'api_response': api_response
            }), 401
    
    except Exception as e:
        print(f"[DEBUG] Exception in test_connection: {str(e)}")
        import traceback
        print(f"[DEBUG] Traceback: {traceback.format_exc()}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'connected': False,
            'api_response': {
                'error': str(e),
                'traceback': traceback.format_exc()
            }
        }), 500

@auth_bp.route('/user-info', methods=['GET'])
def get_user_info():
    """Get current user information"""
    try:
        client = BusinessmapClient()
        user_info = client.get_user_info()
        
        return jsonify({
            'status': 'success',
            'data': user_info
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500
from flask import session

@auth_bp.route('/session/save-api-key', methods=['POST'])
def save_api_key():
    """Save API Key and domain to session"""
    try:
        data = request.get_json()
        domain = data.get('domain')
        api_key = data.get('api_key')
        
        if not domain or not api_key:
            return jsonify({
                'status': 'error',
                'message': 'Domain and API Key are required'
            }), 400
        
        # Save to session
        session['domain'] = domain
        session['api_key'] = api_key
        session.modified = True
        
        print(f"[DEBUG] API Key saved to session for domain: {domain}")
        
        return jsonify({
            'status': 'success',
            'message': 'API Key and domain saved to session'
        }), 200
    
    except Exception as e:
        print(f"[DEBUG] Exception in save_api_key: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@auth_bp.route('/session/get-api-key', methods=['GET'])
def get_api_key():
    """Get API Key and domain from session"""
    try:
        domain = session.get('domain')
        api_key = session.get('api_key')
        
        if not domain or not api_key:
            return jsonify({
                'status': 'success',
                'data': {
                    'domain': None,
                    'api_key': None
                }
            }), 200
        
        print(f"[DEBUG] API Key retrieved from session for domain: {domain}")
        
        return jsonify({
            'status': 'success',
            'data': {
                'domain': domain,
                'api_key': api_key
            }
        }), 200
    
    except Exception as e:
        print(f"[DEBUG] Exception in get_api_key: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500
