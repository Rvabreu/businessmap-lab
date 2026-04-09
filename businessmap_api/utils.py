"""Utility functions for Businessmap API integration"""
from flask import session


def get_api_credentials():
    """
    Retrieve API credentials from Flask session.
    
    Returns:
        tuple: (domain, api_key) from session
    
    Raises:
        ValueError: If credentials are not configured in session
    """
    domain = session.get('domain')
    api_key = session.get('api_key')
    
    if not domain or not api_key:
        raise ValueError('Credenciais da API não configuradas. Por favor, configure sua chave de API do Businessmap primeiro.')
    
    return domain, api_key