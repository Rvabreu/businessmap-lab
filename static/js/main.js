/**
 * Main JavaScript file for Businessmap Lab
 * Handles API interactions and UI updates
 */

const API_BASE_URL = '/api';

/**
 * Modal Functions
 */
function openApiKeyModal(event) {
    event.preventDefault();
    const modal = document.getElementById('apiKeyModal');
    modal.classList.add('show');
    
    // Load saved API Key if exists
    loadSavedApiKey();
}

function closeApiKeyModal() {
    const modal = document.getElementById('apiKeyModal');
    modal.classList.remove('show');
    clearConnectionStatus();
}

function clearConnectionStatus() {
    const statusDiv = document.getElementById('connectionStatusModal');
    statusDiv.className = 'connection-status-modal';
    statusDiv.textContent = '';
}

async function loadSavedApiKey() {
    try {
        const response = await fetch(`${API_BASE_URL}/auth/session/get-api-key`);
        
        // Check if response is ok before parsing JSON
        if (!response.ok) {
            console.log('Nenhuma API Key salva anteriormente');
            return;
        }
        
        const data = await response.json();
        
        if (data.status === 'success') {
            document.getElementById('userDomain').value = data.data.domain || '';
            document.getElementById('apiKey').value = data.data.api_key || '';
            
            // Update JSON preview if data was loaded
            setTimeout(() => {
                updateJsonPreview();
            }, 100);
        }
    } catch (error) {
        console.log('Nenhuma API Key salva anteriormente');
    }
}

async function testApiConnection() {
    try {
        const domain = document.getElementById('userDomain').value;
        const apiKey = document.getElementById('apiKey').value;
        
        if (!domain || !apiKey) {
            showConnectionStatus('Por favor, preencha domínio e API Key', 'error');
            return;
        }
        
        showConnectionStatus('Testando conexão...', 'info');
        clearTerminal();
        updateTerminal('Enviando requisição para Businessmap...\n');
        
        // Create temporary client with provided credentials
        const response = await fetch(`${API_BASE_URL}/auth/test-connection?domain=${encodeURIComponent(domain)}&api_key=${encodeURIComponent(apiKey)}`);
        
        // Check if response is ok before parsing JSON
        if (!response.ok) {
            const data = await response.json();
            showConnectionStatus('✗ Falha na conexão: ' + (data.message || 'Erro desconhecido'), 'error');
            updateTerminal(`Erro ${response.status}: ${data.message || 'Erro desconhecido'}\n`);
            return;
        }
        
        const data = await response.json();
        
        // Display raw API response in terminal
        if (data.api_response) {
            updateTerminal(`Status: ${data.api_response.status_code}\n`);
            updateTerminal(`Endpoint: ${data.api_response.endpoint}\n`);
            updateTerminal(`\nResposta:\n${JSON.stringify(data.api_response.body, null, 2)}\n`);
        }
        
        if (data.connected) {
            showConnectionStatus('✓ Conexão estabelecida com sucesso!', 'success');
            updateTerminal('\n✓ Conexão bem-sucedida!\n');
        } else {
            showConnectionStatus('✗ Falha na conexão: ' + data.message, 'error');
            updateTerminal(`\n✗ ${data.message}\n`);
        }
    } catch (error) {
        showConnectionStatus('✗ Erro ao testar conexão: ' + error.message, 'error');
        updateTerminal(`✗ Erro: ${error.message}\n`);
    }
}

function showConnectionStatus(message, type) {
    const statusDiv = document.getElementById('connectionStatusModal');
    statusDiv.className = `connection-status-modal ${type}`;
    statusDiv.textContent = message;
}

async function saveApiKey() {
    try {
        const domain = document.getElementById('userDomain').value;
        const apiKey = document.getElementById('apiKey').value;
        
        if (!domain || !apiKey) {
            showConnectionStatus('Por favor, preencha domínio e API Key', 'error');
            return;
        }
        
        const response = await fetch(`${API_BASE_URL}/auth/session/save-api-key`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                domain: domain,
                api_key: apiKey
            })
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            showConnectionStatus('✓ API Key salva com sucesso!', 'success');
            setTimeout(() => {
                closeApiKeyModal();
                location.reload();
            }, 1500);
        } else {
            showConnectionStatus('✗ Erro ao salvar: ' + data.message, 'error');
        }
    } catch (error) {
        showConnectionStatus('✗ Erro ao salvar API Key: ' + error.message, 'error');
    }
}

/**
 * Modal stays open - user must click Cancel button to close
 * No auto-close on background click
 */

/**
 * Test connection to Businessmap API
 */
async function testConnection() {
    try {
        addConsoleLog('Testando conexão com API Businessmap...', 'info');
        const response = await fetch(`${API_BASE_URL}/auth/test-connection`);
        const data = await response.json();

        const statusDiv = document.getElementById('connection-status');
        
        if (data.connected) {
            statusDiv.className = 'status-message success';
            statusDiv.textContent = '✓ Conexão estabelecida com sucesso!';
            addConsoleLog('✓ Conexão com API bem-sucedida!', 'success');
        } else {
            statusDiv.className = 'status-message error';
            statusDiv.textContent = '✗ Falha na conexão: ' + data.message;
            addConsoleLog('✗ Erro na conexão: ' + data.message, 'error');
        }
    } catch (error) {
        const statusDiv = document.getElementById('connection-status');
        statusDiv.className = 'status-message error';
        statusDiv.textContent = '✗ Erro: ' + error.message;
        addConsoleLog('✗ Erro ao testar conexão: ' + error.message, 'error');
    }
}

/**
 * Get user information
 */
async function getUserInfo() {
    try {
        addConsoleLog('Carregando informações do usuário...', 'info');
        const response = await fetch(`${API_BASE_URL}/auth/user-info`);
        const data = await response.json();

        const userInfoDiv = document.getElementById('user-info');
        
        if (data.status === 'success') {
            userInfoDiv.textContent = JSON.stringify(data.data, null, 2);
            addConsoleLog('✓ Informações do usuário carregadas com sucesso!', 'success');
        } else {
            userInfoDiv.textContent = 'Erro: ' + data.message;
            addConsoleLog('✗ Erro ao carregar informações: ' + data.message, 'error');
        }
    } catch (error) {
        const userInfoDiv = document.getElementById('user-info');
        userInfoDiv.textContent = 'Erro: ' + error.message;
        addConsoleLog('✗ Erro ao carregar informações do usuário: ' + error.message, 'error');
    }
}

/**
 * Get all boards
 */
async function getBoards() {
    try {
        addConsoleLog('Carregando quadros...', 'info');
        const response = await fetch(`${API_BASE_URL}/dashboard/boards`);
        const data = await response.json();

        const boardsList = document.getElementById('boards-list');
        
        if (data.status === 'success' && Array.isArray(data.data)) {
            if (data.data.length === 0) {
                boardsList.innerHTML = '<p>Nenhum quadro encontrado.</p>';
            } else {
                let html = '<ul>';
                data.data.forEach(board => {
                    html += `<li><strong>${board.name || board.id}</strong> - ${board.description || 'Sem descrição'}</li>`;
                });
                html += '</ul>';
                boardsList.innerHTML = html;
                addConsoleLog(`✓ ${data.data.length} quadro(s) carregado(s) com sucesso!`, 'success');
            }
        } else {
            boardsList.textContent = 'Erro: ' + data.message;
            addConsoleLog('✗ Erro ao carregar quadros: ' + data.message, 'error');
        }
    } catch (error) {
        const boardsList = document.getElementById('boards-list');
        boardsList.textContent = 'Erro: ' + error.message;
        addConsoleLog('✗ Erro ao carregar quadros: ' + error.message, 'error');
    }
}

/**
 * Show available tools
 */
function showTools() {
    const toolsList = document.getElementById('tools-list');
    const tools = [
        {
            name: 'Sincronizador de Dados',
            description: 'Sincronize dados entre Businessmap e outras plataformas'
        },
        {
            name: 'Gerador de Relatórios',
            description: 'Gere relatórios automatizados baseado em dados do Businessmap'
        },
        {
            name: 'Automação de Tarefas',
            description: 'Automatize tarefas repetitivas e complexas'
        },
        {
            name: 'Integração com APIs',
            description: 'Integre com outras APIs e serviços'
        }
    ];

    let html = '<ul>';
    tools.forEach(tool => {
        html += `<li><strong>${tool.name}</strong><br><small>${tool.description}</small></li>`;
    });
    html += '</ul>';
    toolsList.innerHTML = html;
    addConsoleLog('Ferramentas disponíveis carregadas.', 'info');
}

/**
 * Add message to console
 */
function addConsoleLog(message, type = 'info') {
    const consoleDiv = document.getElementById('response-console');
    if (!consoleDiv) return;

    const timestamp = new Date().toLocaleTimeString('pt-BR');
    const logEntry = document.createElement('p');
    logEntry.className = `console-text console-${type}`;
    logEntry.textContent = `[${timestamp}] ${message}`;
    consoleDiv.appendChild(logEntry);
    consoleDiv.scrollTop = consoleDiv.scrollHeight;
}

/**
 * Initialize on page load
 */
document.addEventListener('DOMContentLoaded', function() {
    addConsoleLog('Businessmap Lab inicializado com sucesso!', 'success');
    addConsoleLog('Pronto para interagir com a API do Businessmap.', 'info');
    
    // Setup event listeners for modal inputs
    setupModalEventListeners();
});

function setupModalEventListeners() {
    const domainInput = document.getElementById('userDomain');
    const apiKeyInput = document.getElementById('apiKey');
    
    console.log('[DEBUG] setupModalEventListeners called');
    console.log('[DEBUG] domainInput:', domainInput);
    console.log('[DEBUG] apiKeyInput:', apiKeyInput);
    
    if (domainInput) {
        domainInput.addEventListener('change', updateJsonPreview);
        domainInput.addEventListener('keyup', updateJsonPreview);
        console.log('[DEBUG] Event listeners added to domainInput');
    }
    if (apiKeyInput) {
        apiKeyInput.addEventListener('change', updateJsonPreview);
        apiKeyInput.addEventListener('keyup', updateJsonPreview);
        console.log('[DEBUG] Event listeners added to apiKeyInput');
    }
}

/**
 * API Helper Functions
 */

/**
 * Make a generic API request
 */
async function apiRequest(endpoint, method = 'GET', data = null) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            }
        };

        if (data && (method === 'POST' || method === 'PUT')) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        return await response.json();
    } catch (error) {
        addConsoleLog(`Erro na requisição: ${error.message}`, 'error');
        throw error;
    }
}

/**
 * Get cards from a board
 */
async function getCards(boardId) {
    try {
        addConsoleLog(`Carregando cartões do quadro ${boardId}...`, 'info');
        const data = await apiRequest(`/dashboard/boards/${boardId}/cards`);
        
        if (data.status === 'success') {
            addConsoleLog(`✓ ${data.data.length} cartão(s) carregado(s)!`, 'success');
            return data.data;
        } else {
            addConsoleLog(`✗ Erro: ${data.message}`, 'error');
            return [];
        }
    } catch (error) {
        addConsoleLog(`✗ Erro ao carregar cartões: ${error.message}`, 'error');
        return [];
    }
}

/**
 * Create a new card
 */
async function createCard(boardId, cardData) {
    try {
        addConsoleLog(`Criando novo cartão no quadro ${boardId}...`, 'info');
        const data = await apiRequest(`/dashboard/boards/${boardId}/cards`, 'POST', cardData);
        
        if (data.status === 'success') {
            addConsoleLog('✓ Cartão criado com sucesso!', 'success');
            return data.data;
        } else {
            addConsoleLog(`✗ Erro: ${data.message}`, 'error');
            return null;
        }
    } catch (error) {
        addConsoleLog(`✗ Erro ao criar cartão: ${error.message}`, 'error');
        return null;
    }
}

/**
 * Update a card
 */
async function updateCard(boardId, cardId, cardData) {
    try {
        addConsoleLog(`Atualizando cartão ${cardId}...`, 'info');
        const data = await apiRequest(`/dashboard/boards/${boardId}/cards/${cardId}`, 'PUT', cardData);
        
        if (data.status === 'success') {
            addConsoleLog('✓ Cartão atualizado com sucesso!', 'success');
            return data.data;
        } else {
            addConsoleLog(`✗ Erro: ${data.message}`, 'error');
            return null;
        }
    } catch (error) {
        addConsoleLog(`✗ Erro ao atualizar cartão: ${error.message}`, 'error');
        return null;
    }
}

/**
 * Delete a card
 */
async function deleteCard(boardId, cardId) {
    try {
        addConsoleLog(`Deletando cartão ${cardId}...`, 'info');
        const data = await apiRequest(`/dashboard/boards/${boardId}/cards/${cardId}`, 'DELETE');
        
        if (data.status === 'success') {
            addConsoleLog('✓ Cartão deletado com sucesso!', 'success');
            return true;
        } else {
            addConsoleLog(`✗ Erro: ${data.message}`, 'error');
            return false;
        }
    } catch (error) {
        addConsoleLog(`✗ Erro ao deletar cartão: ${error.message}`, 'error');
        return false;
    }
}

/**
 * Simplified Modal Flow Functions
 * All sections visible at once
 */

function updateAndPrepareConnection() {
    console.log('[DEBUG] updateAndPrepareConnection called');
    const domain = document.getElementById('userDomain').value;
    const apiKey = document.getElementById('apiKey').value;
    const jsonPreviewElement = document.getElementById('jsonPreview');
    
    console.log('[DEBUG] domain:', domain);
    console.log('[DEBUG] apiKey:', apiKey ? 'set' : 'empty');
    console.log('[DEBUG] jsonPreviewElement:', jsonPreviewElement);
    
    if (!jsonPreviewElement) {
        console.error('[ERROR] jsonPreviewElement not found');
        return;
    }
    
    if (!domain || !apiKey) {
        showConnectionStatus('Por favor, preencha domínio e API Key', 'error');
        return;
    }
    
    // Save API Key to session
    saveApiKeyToSession(domain, apiKey);
    
    // Build the request payload that will be sent to /apiLimits
    // For display purposes, mask the API Key for security
    const payloadForDisplay = {
        method: 'GET',
        url: `https://${domain}/api/v2/apiLimits`,
        headers: {
            'apikey': '**sensitive data**',
            'Accept': 'application/json'
        },
        timestamp: new Date().toISOString()
    };
    
    // Display JSON preview with masked API Key
    jsonPreviewElement.textContent = JSON.stringify(payloadForDisplay, null, 2);
    console.log('[DEBUG] JSON preview updated with masked API Key');
    
    // Clear terminal for new test
    clearTerminal();
    updateTerminal('Requisição preparada. Clique em "Testar Conexão" para enviar.\n');
    
    showConnectionStatus('✓ Requisição preparada com sucesso!', 'success');
}

function prepareConnection() {
    // Deprecated - use updateAndPrepareConnection instead
    updateAndPrepareConnection();
}

async function saveApiKeyToSession(domain, apiKey) {
    try {
        const response = await fetch(`${API_BASE_URL}/auth/session/save-api-key`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                domain: domain,
                api_key: apiKey
            })
        });
        
        const data = await response.json();
        console.log('[DEBUG] API Key saved to session:', data.status);
    } catch (error) {
        console.log('[DEBUG] Error saving API Key to session:', error.message);
    }
}


function updateJsonPreview() {
    console.log('[DEBUG] updateJsonPreview called');
    const domain = document.getElementById('userDomain').value;
    const apiKey = document.getElementById('apiKey').value;
    const jsonPreviewElement = document.getElementById('jsonPreview');
    
    console.log('[DEBUG] domain:', domain);
    console.log('[DEBUG] apiKey:', apiKey ? 'set' : 'empty');
    console.log('[DEBUG] jsonPreviewElement:', jsonPreviewElement);
    
    if (!jsonPreviewElement) {
        console.error('[ERROR] jsonPreviewElement not found');
        return;
    }
    
    if (!domain || !apiKey) {
        jsonPreviewElement.textContent = 'Preencha domínio e API Key e clique em "Atualizar Conexão"';
        return;
    }
    
    // Build the request payload that will be sent to /apiLimits
    // For display purposes, mask the API Key for security
    const payloadForDisplay = {
        method: 'GET',
        url: `https://${domain}/api/v2/apiLimits`,
        headers: {
            'apikey': '**sensitive data**',
            'Accept': 'application/json'
        },
        timestamp: new Date().toISOString()
    };
    
    // Display JSON preview with masked API Key
    jsonPreviewElement.textContent = JSON.stringify(payloadForDisplay, null, 2);
    console.log('[DEBUG] JSON preview updated with masked API Key');
}

function clearTerminal() {
    const terminal = document.getElementById('apiTerminal');
    if (terminal) {
        terminal.textContent = '';
    }
}

function updateTerminal(message) {
    const terminal = document.getElementById('apiTerminal');
    if (terminal) {
        terminal.textContent += message;
        terminal.scrollTop = terminal.scrollHeight;
    }
}

function togglePasswordVisibility() {
    const apiKeyInput = document.getElementById('apiKey');
    const toggleButton = document.querySelector('.toggle-password');
    
    if (apiKeyInput.type === 'password') {
        apiKeyInput.type = 'text';
        toggleButton.textContent = '🙈';
        toggleButton.title = 'Ocultar';
    } else {
        apiKeyInput.type = 'password';
        toggleButton.textContent = '👁️';
        toggleButton.title = 'Mostrar';
    }
}
