# 🚀 Businessmap Lab

Uma aplicação web em Python com Flask para integração com a API do Businessmap. Este é um laboratório para implementar novas funcionalidades, automações e integrações conforme necessário.

## 📋 Descrição

Businessmap Lab é uma plataforma de desenvolvimento que permite:

- ✅ Conectar-se à sua conta do Businessmap via API
- ✅ Ler e alterar informações de quadros e cartões
- ✅ Criar automações para tarefas complexas
- ✅ Testar novas funcionalidades em um ambiente seguro
- ✅ Integrar com outras plataformas e serviços

## 🛠️ Tecnologias

- **Backend**: Python 3.8+
- **Framework Web**: Flask 3.0.0
- **HTTP Client**: Requests 2.31.0
- **Gerenciamento de Ambiente**: python-dotenv 1.0.0
- **Frontend**: HTML5, CSS3, JavaScript vanilla

## 📦 Instalação

### Pré-requisitos

- Python 3.8 ou superior
- pip (gerenciador de pacotes Python)
- Uma chave de API válida do Businessmap

### Passo 1: Clonar ou baixar o projeto

```bash
cd "caminho/para/Businessmap Lab"
```

### Passo 2: Criar um ambiente virtual

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Passo 3: Instalar dependências

```bash
pip install -r requirements.txt
```

### Passo 4: Configurar variáveis de ambiente

1. Copie o arquivo `.env.example` para `.env`:

```bash
copy .env.example .env
```

2. Edite o arquivo `.env` e adicione suas credenciais:

```env
BUSINESSMAP_API_KEY=sua_chave_api_aqui
BUSINESSMAP_API_URL=https://api.businessmap.io
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=sua_chave_secreta_aqui
```

### Passo 5: Executar a aplicação

```bash
python app.py
```

A aplicação estará disponível em `http://localhost:5000`

## 🎯 Uso

### Interface Web

Acesse `http://localhost:5000` no seu navegador para acessar o dashboard.

#### Funcionalidades disponíveis:

1. **Testar Conexão**: Valida a conexão com a API do Businessmap
2. **Informações da Conta**: Exibe dados do usuário autenticado
3. **Quadros**: Lista todos os quadros disponíveis
4. **Ferramentas**: Acesso a automações e integrações

### API Endpoints

#### Autenticação

- **GET** `/api/auth/test-connection` - Testa conexão com API
  ```bash
  curl http://localhost:5000/api/auth/test-connection
  ```

- **GET** `/api/auth/user-info` - Obtém informações do usuário
  ```bash
  curl http://localhost:5000/api/auth/user-info
  ```

#### Dashboard

- **GET** `/api/dashboard/boards` - Lista todos os quadros
  ```bash
  curl http://localhost:5000/api/dashboard/boards
  ```

- **GET** `/api/dashboard/boards/{board_id}` - Obtém detalhes de um quadro
  ```bash
  curl http://localhost:5000/api/dashboard/boards/123
  ```

- **GET** `/api/dashboard/boards/{board_id}/cards` - Lista cartões de um quadro
  ```bash
  curl http://localhost:5000/api/dashboard/boards/123/cards
  ```

- **GET** `/api/dashboard/boards/{board_id}/cards/{card_id}` - Obtém detalhes de um cartão
  ```bash
  curl http://localhost:5000/api/dashboard/boards/123/cards/456
  ```

- **POST** `/api/dashboard/boards/{board_id}/cards` - Cria novo cartão
  ```bash
  curl -X POST http://localhost:5000/api/dashboard/boards/123/cards \
    -H "Content-Type: application/json" \
    -d '{"title": "Novo Cartão", "description": "Descrição"}'
  ```

- **PUT** `/api/dashboard/boards/{board_id}/cards/{card_id}` - Atualiza cartão
  ```bash
  curl -X PUT http://localhost:5000/api/dashboard/boards/123/cards/456 \
    -H "Content-Type: application/json" \
    -d '{"title": "Cartão Atualizado"}'
  ```

- **DELETE** `/api/dashboard/boards/{board_id}/cards/{card_id}` - Deleta cartão
  ```bash
  curl -X DELETE http://localhost:5000/api/dashboard/boards/123/cards/456
  ```

## 📁 Estrutura do Projeto

```
businessmap-lab/
├── app.py                      # Aplicação Flask principal
├── config.py                   # Configurações
├── requirements.txt            # Dependências Python
├── .env.example                # Exemplo de variáveis de ambiente
├── .gitignore                  # Arquivos a ignorar
├── README.md                   # Este arquivo
│
├── businessmap_api/            # Módulo de integração Businessmap
│   ├── __init__.py
│   ├── client.py               # Cliente da API
│   └── endpoints.py            # (futuro) Endpoints específicos
│
├── routes/                     # Rotas Flask
│   ├── __init__.py
│   ├── auth.py                 # Rotas de autenticação
│   └── dashboard.py            # Rotas do dashboard
│
├── templates/                  # Templates HTML
│   ├── base.html               # Template base
│   ├── dashboard.html          # Dashboard principal
│   └── error.html              # Página de erro
│
└── static/                     # Arquivos estáticos
    ├── css/
    │   └── style.css           # Estilos CSS
    └── js/
        └── main.js             # JavaScript do cliente
```

## 🔧 Desenvolvimento

### Adicionar nova rota

1. Crie um novo arquivo em `routes/`:

```python
# routes/nova_rota.py
from flask import Blueprint, jsonify

nova_bp = Blueprint('nova', __name__, url_prefix='/api/nova')

@nova_bp.route('/endpoint', methods=['GET'])
def novo_endpoint():
    return jsonify({'status': 'success', 'data': {}})
```

2. Registre em `routes/__init__.py`:

```python
def register_routes(app):
    from .auth import auth_bp
    from .dashboard import dashboard_bp
    from .nova_rota import nova_bp  # Adicione esta linha
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(nova_bp)  # Adicione esta linha
```

### Adicionar nova funcionalidade ao cliente Businessmap

Edite `businessmap_api/client.py` e adicione novos métodos:

```python
def nova_funcionalidade(self, parametro):
    """Descrição da funcionalidade"""
    return self._make_request('GET', f'/v1/endpoint/{parametro}')
```

## 🐛 Troubleshooting

### Erro: "BUSINESSMAP_API_KEY environment variable is not set"

**Solução**: Certifique-se de que o arquivo `.env` existe e contém a chave de API:

```bash
copy .env.example .env
# Edite .env e adicione sua chave
```

### Erro: "Connection refused"

**Solução**: Verifique se a aplicação está rodando:

```bash
python app.py
```

### Erro: "Module not found"

**Solução**: Reinstale as dependências:

```bash
pip install -r requirements.txt
```

## 📚 Recursos Úteis

- [Documentação Flask](https://flask.palletsprojects.com/)
- [Documentação Requests](https://requests.readthedocs.io/)
- [API Businessmap](https://businessmap.io/api)

## 🚀 Próximas Funcionalidades

- [ ] Autenticação de usuário na interface web
- [ ] Banco de dados para cache de dados
- [ ] Sistema de automações agendadas
- [ ] Integração com outras plataformas
- [ ] Dashboard com gráficos e estatísticas
- [ ] Sistema de logs e auditoria
- [ ] Testes automatizados

## 📝 Licença

Este projeto é de uso pessoal/interno.

## 👤 Autor

Desenvolvido pela equipe Compass UOL

## 📞 Suporte

Para dúvidas ou problemas, consulte a documentação ou entre em contato.

---

**Última atualização**: 19 de março de 2026