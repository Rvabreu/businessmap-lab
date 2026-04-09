"""Routes module for Flask application"""
from flask import Blueprint

def register_routes(app):
    """Register all routes with the Flask app"""
    from .auth import auth_bp
    from .dashboard import dashboard_bp
    from .automation import automation_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(automation_bp)