from flask import Flask, render_template, jsonify, session, request, send_file
from config import get_config
from config.logging_config import setup_logging
from routes import register_routes
import os
import json

# Setup logging
setup_logging()

def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    
    # Load configuration
    config = get_config()
    app.config.from_object(config)
    app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Register routes
    print("[DEBUG] Registering blueprints...", flush=True)
    register_routes(app)
    print("[DEBUG] Blueprints registered successfully", flush=True)
    
    # Home route
    @app.route('/')
    def index():
        """Home page"""
        return render_template('dashboard.html')
    
    # Automation route
    @app.route('/automation')
    def automation():
        """Automation page"""
        return render_template('automation.html')
    
    # Card Types route
    @app.route('/card-types')
    def card_types():
        """Card Types page"""
        return render_template('card_types.html')
    
    # Serve card type mapping configuration
    @app.route('/static/config/card_type_mapping.json')
    def serve_card_type_mapping():
        """Serve card type mapping from config directory"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), 'config', 'card_type_mapping.json')
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return jsonify(data)
        except FileNotFoundError:
            return jsonify({'error': 'Configuration file not found'}), 404
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # Health check endpoint
    @app.route('/health', methods=['GET'])
    def health():
        """Health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'service': 'Businessmap Lab'
        }), 200
    
    return app

def setup_error_handlers(app):
    """Setup error handlers after all routes are registered"""
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors"""
        return render_template('error.html', error_code=404, error_message='Page not found'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors"""
        return render_template('error.html', error_code=500, error_message='Internal server error'), 500

if __name__ == '__main__':
    app = create_app()
    setup_error_handlers(app)
    app.run(debug=True, host='0.0.0.0', port=5000)