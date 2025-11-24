# 🍔 Sistema de Controle de Vendas e Estoque
## Lanchonete Dona Marta

Sistema web completo desenvolvido em Flask + MySQL para gerenciamento de vendas, estoque, pedidos e controle de caixa da Lanchonete Dona Marta. Projeto desenvolvido como Trabalho de Conclusão de Curso (TCC) em Análise e Desenvolvimento de Sistemas.

## 📖 Sobre o Projeto

Este sistema foi desenvolvido para atender as necessidades de uma lanchonete, oferecendo funcionalidades completas de gestão incluindo:

- **Gestão de Usuários**: Sistema de autenticação com diferentes níveis de acesso (Proprietário, Gerente, Atendente, Cozinha)
- **Controle de Produtos**: CRUD completo de produtos com categorias, estoque e imagens
- **Sistema de Vendas**: Processo completo de vendas com múltiplas formas de pagamento
- **Gestão de Pedidos**: Controle de pedidos na cozinha com status de preparo
- **Controle de Estoque**: Movimentações automáticas e manuais de estoque
- **Controle de Caixa**: Abertura e fechamento de caixa com relatórios
- **Relatórios e Dashboards**: Dashboards personalizados por perfil de usuário

## 🚀 Stack Tecnológica

### Backend
- **Python 3.12+** - Linguagem principal
- **Flask 3.0.0** - Framework web
- **MySQL 8.0+** - Banco de dados relacional
- **mysql-connector-python 8.2.0** - Driver MySQL com pool de conexões
- **python-dotenv 1.0.0** - Gerenciamento de variáveis de ambiente
- **Werkzeug 3.0.1** - Segurança e hash de senhas (PBKDF2-SHA256)

### Frontend
- **HTML5 + CSS3** - Interface responsiva
- **JavaScript (Vanilla)** - Interatividade e validações client-side
- **Jinja2** - Template engine do Flask

### Banco de Dados
- **MySQL 8.0+** - Banco de dados principal
- **Stored Procedures** - Lógica de negócio no banco
- **Triggers** - Automação de processos (estoque, caixa, pedidos)

## 📋 Pré-requisitos

Antes de começar, certifique-se de ter instalado:

- **Python 3.12 ou superior** - [Download Python](https://www.python.org/downloads/)
- **MySQL 8.0+** - Recomendado usar XAMPP ([Download XAMPP](https://www.apachefriends.org/))
- **Git** (opcional) - Para controle de versão
- **Editor de código** - VS Code, PyCharm, etc.

### Verificando Instalações

```bash
# Verificar Python
python --version

# Verificar MySQL (após instalar XAMPP)
mysql --version
```

## 🔧 Instalação

1. **Clone o repositório** (ou baixe os arquivos)

2. **Crie um ambiente virtual:**
```bash
python -m venv venv
```

3. **Ative o ambiente virtual:**
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`

4. **Instale as dependências:**
```bash
pip install -r requirements.txt
```

5. **Configure as variáveis de ambiente:**
   - Copie `.env.example` para `.env`
   - Edite `.env` com suas configurações:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=sua_senha
DB_NAME=lanchonete_dona_marta
SECRET_KEY=sua-chave-secreta-aqui
FLASK_DEBUG=True
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
```

6. **Execute o banco de dados:**
   - Certifique-se de que o MySQL está rodando no XAMPP
   - Execute o script `database.sql` no MySQL

## ▶️ Executando a Aplicação

### Método Recomendado (usando run.py)

```bash
python run.py
```

O script `run.py` irá:
- ✅ Verificar se o arquivo `.env` existe
- ✅ Testar a conexão com o banco de dados
- ✅ Inicializar o servidor Flask automaticamente

### Método Alternativo

```bash
python app.py
```

A aplicação estará disponível em: **`http://127.0.0.1:5000`**

### Primeiro Acesso

Após iniciar o servidor, acesse:
- **URL**: `http://127.0.0.1:5000`
- Você será redirecionado para a página de login

## 👤 Credenciais Padrão

Após executar o `database.sql`, você pode usar:

- **Email:** marta@lanchonetedonamarta.com.br
- **Senha:** admin123

⚠️ **IMPORTANTE:** Altere a senha padrão em produção!

## 📊 Estatísticas do Projeto

### Tamanho e Complexidade

**Backend (Python):**
- `dashboard_proprietario.py` - **1.685 linhas** - Blueprint completo do proprietário
- `dashboard_gerente.py` - **1.237 linhas** - Blueprint do gerente
- `dashboard_atendente.py` - **1.231 linhas** - Blueprint do atendente (PDV)
- `dashboard_cozinha.py` - **553 linhas** - Blueprint da cozinha
- `models.py` - **2.215 linhas** - Todos os Models do sistema
- `app.py` - **377 linhas** - Rotas principais e autenticação
- `utils.py` - Funções auxiliares e validações
- `config.py` - Configurações e pool de conexões

**Frontend (JavaScript):**
- `dashboard_proprietario.js` - **1.869 linhas** - Lógica completa do dashboard proprietário
- `dashboard_atendente.js` - **1.660 linhas** - Lógica do PDV
- `dashboard_gerente.js` - **1.371 linhas** - Lógica do dashboard gerente
- `dashboard_cozinha.js` - **920 linhas** - Lógica do dashboard cozinha
- `main.js` - Funções globais reutilizáveis
- `dashboard.js` - Script base do dashboard

**Total estimado:** ~12.000+ linhas de código Python e JavaScript

### Endpoints da API

- **Proprietário:** 40+ endpoints
- **Gerente:** 30+ endpoints
- **Atendente:** 25+ endpoints
- **Cozinha:** 10+ endpoints
- **Rotas principais:** 10+ endpoints (autenticação, health check)

**Total:** 115+ endpoints REST

---

## 📁 Estrutura do Projeto

```
/projeto
├── 📄 Arquivos Principais
│   ├── app.py                      # Rotas Flask e controladores HTTP
│   ├── models.py                   # Camada de acesso a dados (Models)
│   ├── config.py                    # Configurações e pool de conexões MySQL
│   ├── utils.py                     # Funções auxiliares e validações
│   ├── run.py                       # Script de inicialização (recomendado)
│   ├── requirements.txt             # Dependências Python
│   ├── .env                         # Variáveis de ambiente (não versionado)
│   └── .gitignore                   # Arquivos ignorados pelo Git
│
├── 📊 Dashboards (Blueprints)
│   ├── dashboard_proprietario.py   # Rotas do dashboard do proprietário
│   ├── dashboard_gerente.py         # Rotas do dashboard do gerente
│   ├── dashboard_atendente.py       # Rotas do dashboard do atendente
│   └── dashboard_cozinha.py        # Rotas do dashboard da cozinha
│
├── 🗄️ Banco de Dados
│   └── /migrations                   # Scripts SQL de migração
│       ├── database.sql             # Script principal do banco
│       ├── add_tabela_pedidos.sql
│       └── ...
│
├── 🎨 Templates HTML
│   └── /templates
│       ├── base.html                # Template base
│       ├── login.html               # Página de login
│       ├── register.html             # Página de registro
│       ├── dashboard_proprietario.html
│       ├── dashboard_gerente.html
│       ├── dashboard_atendente.html
│       ├── dashboard_cozinha.html
│       ├── 404.html                  # Página de erro 404
│       └── 500.html                  # Página de erro 500
│
└── 🎨 Arquivos Estáticos
    └── /static
        ├── /css                      # Estilos CSS
        │   ├── main.css
        │   ├── login.css
        │   └── dashboard_*.css
        ├── /js                       # Scripts JavaScript
        │   ├── main.js
        │   ├── login.js
        │   ├── register.js
        │   └── dashboard_*.js
        └── /img                      # Imagens e uploads
            └── produto_*.jpg/png
```

## 🔐 Segurança

O sistema implementa múltiplas camadas de segurança:

### Autenticação e Autorização
- ✅ **Hash de senhas**: PBKDF2-SHA256 com salt (via Werkzeug)
- ✅ **Sessões seguras**: Gerenciamento de sessão via Flask
- ✅ **Controle de acesso baseado em funções (RBAC)**: 4 níveis (Proprietário, Gerente, Atendente, Cozinha)
- ✅ **Decorators de proteção**: `@require_login` e `@require_role()`

### Proteção contra Ataques
- ✅ **SQL Injection**: Prepared statements em todas as queries
- ✅ **XSS (Cross-Site Scripting)**: Sanitização de inputs e escape automático do Jinja2
- ✅ **Validação de entrada**: Validação de email, senha, dados numéricos, etc.
- ✅ **Sanitização**: Função `sanitize_input()` para limpar dados de entrada

### Boas Práticas
- ✅ **Variáveis de ambiente**: Credenciais não versionadas no código
- ✅ **Pool de conexões**: Gerenciamento seguro de conexões MySQL
- ✅ **Logging estruturado**: Registro de ações importantes para auditoria
- ✅ **Tratamento de erros**: Mensagens de erro não expõem informações sensíveis

## 📡 API REST

A aplicação fornece endpoints REST para integração mobile e outras aplicações:

### Endpoints de Autenticação
- `GET /api/health` - Health check do sistema
- `POST /api/auth/register` - Registro de novo usuário
- `POST /api/auth/login` - Login (retorna dados do usuário)
- `POST /api/auth/logout` - Logout

### Endpoints de Dashboard
- `GET /api/dashboard/metrics` - Métricas gerais do dashboard

### Formato de Resposta

**Sucesso:**
```json
{
  "success": true,
  "message": "Operação realizada com sucesso",
  "data": { ... }
}
```

**Erro:**
```json
{
  "success": false,
  "error": "Mensagem de erro descritiva",
  "code": 400
}
```

> 💡 **Nota**: Mais endpoints estão disponíveis nos dashboards específicos (proprietário, gerente, etc.)

## 🛠️ Desenvolvimento

### Arquitetura em Camadas

O projeto segue uma arquitetura modular profissional (MVC):

#### 1. **Camada de Apresentação** (`/templates` + `/static`)
- Templates HTML com Jinja2
- CSS e JavaScript para interface
- Design responsivo

#### 2. **Camada de Controle** (`app.py` + `dashboard_*.py`)
- Rotas HTTP e controladores
- Validação de entrada
- Gerenciamento de sessões
- Aplicação de decorators de segurança

#### 3. **Camada de Modelo** (`models.py`)
- Abstração de acesso a dados
- Lógica de negócio
- Models disponíveis:
  - `UserModel` - Gestão de usuários
  - `ProductModel` - Gestão de produtos
  - `CategoryModel` - Gestão de categorias
  - `SaleModel` - Gestão de vendas
  - `PedidoModel` - Gestão de pedidos
  - `CaixaModel` - Controle de caixa
  - `SupplierModel` - Gestão de fornecedores
  - `MovimentacaoEstoqueModel` - Movimentações de estoque
  - `ReportModel` - Relatórios e analytics

#### 4. **Camada de Utilitários** (`utils.py`)
- Funções de segurança (hash, validação)
- Formatação (moeda, data, etc.)
- Helpers para API

#### 5. **Camada de Configuração** (`config.py`)
- Configurações do sistema
- Pool de conexões MySQL
- Variáveis de ambiente

📖 **Consulte `arquitetura.md` para detalhes completos da arquitetura.**

---

### 🏗️ Arquitetura de Blueprints e Dashboards

O sistema utiliza **Flask Blueprints** para organizar as rotas por perfil de usuário, garantindo código modular e manutenível.

#### Estrutura de Blueprints

Cada dashboard é um Blueprint independente registrado no `app.py`:

```python
# Em app.py
from dashboard_proprietario import init_proprietario_routes
from dashboard_gerente import init_gerente_routes
from dashboard_atendente import init_atendente_routes
from dashboard_cozinha import init_cozinha_routes

init_proprietario_routes(app)
init_gerente_routes(app)
init_atendente_routes(app)
init_cozinha_routes(app)
```

#### 📊 Dashboard do Proprietário (`dashboard_proprietario.py`)

**URL Prefix:** `/proprietario`

**Funcionalidades Principais:**
- ✅ **Gestão Completa de Produtos** - CRUD, upload de imagens, controle de estoque
- ✅ **Gestão de Categorias** - Organização de produtos
- ✅ **Gestão de Fornecedores** - Cadastro e controle
- ✅ **Gestão de Usuários** - CRUD completo, ativação/desativação, alteração de senha
- ✅ **Controle de Estoque** - Entradas, saídas, ajustes, histórico, alertas de vencimento
- ✅ **Controle de Caixa** - Abertura e fechamento
- ✅ **Relatórios Avançados** - Vendas, produtos mais vendidos, comparação mensal
- ✅ **Exportação de Dados** - Exportação de produtos e estoque baixo

**Endpoints Principais:**
- `GET /proprietario/dashboard` - Dashboard principal
- `GET /proprietario/api/produtos` - Lista produtos
- `POST /proprietario/api/produtos` - Cria produto
- `PUT /proprietario/api/produtos/<id>` - Atualiza produto
- `DELETE /proprietario/api/produtos/<id>` - Desativa produto
- `POST /proprietario/api/estoque/entrada` - Registra entrada de estoque
- `POST /proprietario/api/estoque/saida` - Registra saída de estoque
- `POST /proprietario/api/estoque/ajuste` - Ajusta estoque
- `GET /proprietario/api/relatorios/vendas` - Relatório de vendas
- E mais 30+ endpoints...

**Arquivo JavaScript:** `static/js/dashboard_proprietario.js` (1869 linhas)

---

#### 👔 Dashboard do Gerente (`dashboard_gerente.py`)

**URL Prefix:** `/gerente`

**Funcionalidades Principais:**
- ✅ **Gestão de Produtos** - CRUD (sem deletar, apenas desativar)
- ✅ **Gestão de Categorias** - CRUD completo
- ✅ **Gestão de Fornecedores** - CRUD completo
- ✅ **Gestão de Compras** - Visualização de compras
- ✅ **Gestão de Vendas** - Consulta e visualização (sem criar/finalizar)
- ✅ **Controle de Caixa** - Abertura, fechamento, movimentações
- ✅ **Movimentações de Estoque** - Registro manual, histórico, estatísticas
- ✅ **Relatórios** - Vendas, produtos mais vendidos, estoque baixo
- ✅ **Visualização de Usuários** - Apenas atendentes e cozinha

**Endpoints Principais:**
- `GET /gerente/dashboard` - Dashboard principal
- `GET /gerente/api/produtos` - Lista produtos
- `POST /gerente/api/caixa/abrir` - Abre caixa
- `POST /gerente/api/caixa/fechar` - Fecha caixa
- `POST /gerente/api/movimentacoes-estoque` - Registra movimentação
- `GET /gerente/api/relatorios/vendas` - Relatório de vendas
- E mais 25+ endpoints...

**Arquivo JavaScript:** `static/js/dashboard_gerente.js` (1371 linhas)

---

#### 🍳 Dashboard da Cozinha (`dashboard_cozinha.py`)

**URL Prefix:** `/cozinha`

**Funcionalidades Principais:**
- ✅ **Visualização de Pedidos** - Lista pedidos pendentes
- ✅ **Gestão de Preparo** - Iniciar preparo, marcar como pronto
- ✅ **Status de Itens** - Controle granular de cada item do pedido
- ✅ **Métricas de Tempo** - Tempo médio de preparo, tempo de espera
- ✅ **Relatórios de Performance** - Tempo de preparo por item

**Endpoints Principais:**
- `GET /cozinha/dashboard` - Dashboard principal
- `GET /cozinha/api/pedidos` - Lista pedidos pendentes
- `GET /cozinha/api/pedidos/<id>` - Detalhes do pedido
- `GET /cozinha/api/itens` - Lista itens pendentes
- `POST /cozinha/api/itens/<id>/iniciar-preparo` - Inicia preparo
- `POST /cozinha/api/itens/<id>/marcar-pronto` - Marca como pronto
- `POST /cozinha/api/pedidos/<id>/marcar-todos-prontos` - Marca todos como prontos
- `GET /cozinha/api/relatorios/tempo-preparo` - Relatório de tempo

**Arquivo JavaScript:** `static/js/dashboard_cozinha.js` (920 linhas)

---

#### 💼 Dashboard do Atendente (`dashboard_atendente.py`)

**URL Prefix:** `/atendente`

**Funcionalidades Principais:**
- ✅ **PDV (Ponto de Venda)** - Interface completa de vendas
- ✅ **Gestão de Vendas** - Criar, adicionar itens, aplicar desconto, finalizar
- ✅ **Busca de Produtos** - Busca rápida por nome ou código de barras
- ✅ **Carrinho de Compras** - Adicionar/remover itens, atualizar quantidades
- ✅ **Pagamentos** - Dinheiro, Débito, Crédito, PIX (com integração Mercado Pago)
- ✅ **Controle de Caixa** - Abrir caixa, registrar movimentações
- ✅ **Vendas Abertas** - Gerenciar múltiplas vendas simultâneas
- ✅ **Relatórios Pessoais** - Minhas vendas, produtos mais vendidos hoje

**Endpoints Principais:**
- `GET /atendente/dashboard` - Dashboard principal (PDV)
- `POST /atendente/api/vendas` - Cria nova venda
- `POST /atendente/api/vendas/<id>/itens` - Adiciona item à venda
- `DELETE /atendente/api/vendas/<id>/itens/<item_id>` - Remove item
- `POST /atendente/api/vendas/<id>/preparar-pagamento` - Prepara pagamento
- `POST /atendente/api/vendas/<id>/confirmar-pagamento` - Finaliza venda
- `POST /atendente/api/vendas/<id>/verificar-pix` - Verifica pagamento PIX
- `GET /atendente/api/vendas/abertas` - Lista vendas abertas
- E mais 20+ endpoints...

**Arquivo JavaScript:** `static/js/dashboard_atendente.js` (1660 linhas)

---

#### 📁 Estrutura de Arquivos JavaScript

Cada dashboard possui seu próprio arquivo JavaScript para manter o código organizado:

```
/static/js
├── main.js                    # Funções globais reutilizáveis
├── login.js                   # Script da página de login
├── register.js                # Script da página de registro
├── dashboard.js               # Script base do dashboard
├── dashboard_proprietario.js  # Lógica do dashboard proprietário (1869 linhas)
├── dashboard_gerente.js       # Lógica do dashboard gerente (1371 linhas)
├── dashboard_cozinha.js       # Lógica do dashboard cozinha (920 linhas)
└── dashboard_atendente.js     # Lógica do dashboard atendente (1660 linhas)
```

**Características dos Scripts:**
- ✅ **API Helper** - Função `API` centralizada para requisições
- ✅ **Formatação** - Funções para moeda, data, datetime
- ✅ **Toast Notifications** - Sistema de notificações
- ✅ **Validações Client-Side** - Validação antes de enviar ao servidor
- ✅ **Auto-refresh** - Atualização automática de dados (cozinha, métricas)
- ✅ **Modais Dinâmicos** - Criação e gerenciamento de modais

---

#### 🔐 Sistema de Permissões por Blueprint

Cada Blueprint implementa controle de acesso via decorators:

```python
@require_login                    # Requer autenticação
@require_role('proprietario')     # Apenas proprietário
@require_role('gerente', 'proprietario')  # Gerente ou proprietário
```

**Hierarquia de Permissões:**
1. **Proprietário** - Acesso total a todos os módulos
2. **Gerente** - Acesso a gestão operacional (sem deletar usuários/produtos)
3. **Atendente** - Acesso apenas ao PDV e vendas
4. **Cozinha** - Acesso apenas ao módulo de pedidos

---

#### 🎯 Vantagens da Arquitetura de Blueprints

✅ **Modularidade** - Cada perfil isolado em seu próprio arquivo  
✅ **Manutenibilidade** - Fácil localizar e modificar funcionalidades  
✅ **Escalabilidade** - Adicionar novos perfis é simples  
✅ **Testabilidade** - Testes isolados por módulo  
✅ **Organização** - Código limpo e bem estruturado  
✅ **Performance** - Carregamento otimizado por perfil

### Adicionar novo Model

1. Crie a classe em `models.py`:
```python
class NovoModel(BaseModel):
    TABLE = 'tabela'
    
    @classmethod
    def metodo(cls, params):
        query = "SELECT ..."
        return cls.execute_query(query, params)
```

2. Importe e use nas rotas:
```python
from models import NovoModel
dados = NovoModel.metodo()
```

### Adicionar novas rotas em um Blueprint

1. **Escolha o Blueprint apropriado** (`dashboard_proprietario.py`, `dashboard_gerente.py`, etc.)

2. **Adicione a rota com decorators:**
```python
@proprietario_bp.route('/api/nova-funcionalidade', methods=['GET', 'POST'])
@require_login
@require_role('proprietario', 'gerente')  # Permissões necessárias
def nova_funcionalidade():
    try:
        # Sua lógica aqui
        data = request.get_json() if request.method == 'POST' else {}
        
        # Usar Models para acesso a dados
        resultado = ProductModel.get_all()
        
        # Retornar resposta padronizada
        return api_response(data=resultado)
    except Exception as e:
        logger.error(f"Erro: {e}")
        return api_response(error="Erro ao processar", code=500)
```

3. **Adicione a função JavaScript correspondente** no arquivo JS do dashboard:
```javascript
async function novaFuncionalidade() {
    try {
        const response = await API.get('/proprietario/api/nova-funcionalidade');
        if (response.success) {
            // Processar dados
            console.log(response.data);
        }
    } catch (error) {
        showToast('Erro ao carregar dados', 'error');
    }
}
```

### Criar novo Blueprint (Novo Perfil)

1. **Crie o arquivo** `dashboard_novoperfil.py`:
```python
from flask import Blueprint, request, jsonify, session, render_template
from utils import require_login, require_role, api_response
from models import ProductModel, SaleModel

logger = logging.getLogger(__name__)

# Criar Blueprint
novoperfil_bp = Blueprint('novoperfil', __name__, url_prefix='/novoperfil')

@novoperfil_bp.route('/dashboard')
@require_login
@require_role('novoperfil')
def dashboard():
    return render_template('dashboard_novoperfil.html')

# Adicionar rotas...

def init_novoperfil_routes(app):
    app.register_blueprint(novoperfil_bp)
    logger.info("Rotas do novo perfil registradas")
```

2. **Registre no `app.py`:**
```python
from dashboard_novoperfil import init_novoperfil_routes
init_novoperfil_routes(app)
```

3. **Crie o template HTML** em `/templates/dashboard_novoperfil.html`

4. **Crie o JavaScript** em `/static/js/dashboard_novoperfil.js`

## ✨ Funcionalidades Implementadas

### ✅ Sistema de Autenticação
- [x] Login e logout
- [x] Registro de usuários
- [x] Controle de acesso por cargo (RBAC)
- [x] Hash seguro de senhas

### ✅ Gestão de Produtos
- [x] CRUD completo de produtos
- [x] Categorias de produtos
- [x] Upload de imagens
- [x] Controle de estoque (mínimo, atual)
- [x] Produtos perecíveis com validade
- [x] Código de barras
- [x] Produtos em destaque

### ✅ Sistema de Vendas
- [x] Criação de vendas
- [x] Adição/remoção de itens
- [x] Múltiplas formas de pagamento (Dinheiro, Débito, Crédito, PIX)
- [x] Aplicação de descontos
- [x] Finalização de vendas
- [x] Cancelamento de vendas
- [x] Número único de venda por dia

### ✅ Gestão de Pedidos (Cozinha)
- [x] Criação automática de pedidos
- [x] Status de preparo (pendente, em_preparo, pronto, entregue)
- [x] Dashboard da cozinha
- [x] Atribuição de cozinheiro
- [x] Prioridades de pedidos

### ✅ Controle de Estoque
- [x] Movimentações automáticas (via triggers)
- [x] Movimentações manuais
- [x] Histórico de movimentações
- [x] Alertas de estoque baixo
- [x] Tipos: entrada, saída, venda, perda, ajuste

### ✅ Controle de Caixa
- [x] Abertura de caixa
- [x] Fechamento de caixa
- [x] Sangrias e suprimentos
- [x] Histórico de caixas
- [x] Relatórios de fechamento

### ✅ Dashboards Personalizados
- [x] Dashboard do Proprietário (visão completa)
- [x] Dashboard do Gerente
- [x] Dashboard do Atendente
- [x] Dashboard da Cozinha

### ✅ Relatórios e Analytics
- [x] Métricas do dia
- [x] Faturamento por período
- [x] Produtos mais vendidos
- [x] Comparativo mensal
- [x] Resumo de vendas

### ✅ API REST
- [x] Endpoints de autenticação
- [x] Endpoints de dashboard
- [x] Respostas JSON padronizadas

## 🚧 Melhorias Futuras

- [ ] Implementar testes automatizados (pytest)
- [ ] Adicionar CSRF Protection
- [ ] Implementar Rate Limiting
- [ ] Adicionar exportação de relatórios (PDF, Excel)
- [ ] Implementar notificações em tempo real
- [ ] Adicionar gráficos interativos
- [ ] Implementar backup automático
- [ ] Adicionar modo offline

## 📚 Documentação Adicional

### 📖 Documentação Disponível
- **`arquitetura.md`** - 📐 Arquitetura detalhada do projeto e padrões utilizados
- **`COMANDOS_GIT.md`** - 🔧 Guia rápido de comandos Git para versionamento
- **`GUIA_GITHUB.md`** - 📘 Guia completo para trabalhar com GitHub

### 📝 Estrutura de Models

O sistema possui os seguintes Models principais:

- **`UserModel`**: Gestão completa de usuários (CRUD, autenticação, permissões)
- **`ProductModel`**: Gestão de produtos (CRUD, busca, estoque, estatísticas)
- **`CategoryModel`**: Gestão de categorias
- **`SaleModel`**: Sistema completo de vendas (criação, itens, finalização, relatórios)
- **`PedidoModel`**: Gestão de pedidos para cozinha (status, itens, prioridades)
- **`CaixaModel`**: Controle de caixa (abertura, fechamento, movimentações)
- **`SupplierModel`**: Gestão de fornecedores
- **`MovimentacaoEstoqueModel`**: Histórico e controle de movimentações de estoque
- **`ReportModel`**: Relatórios e analytics do sistema

Todos os Models herdam de `BaseModel` que fornece métodos seguros de acesso ao banco de dados.

## 🎯 Características Técnicas

### Qualidade de Código
- ✅ **Arquitetura em camadas (MVC)**: Separação clara de responsabilidades
- ✅ **Models para abstração de dados**: Toda interação com DB via Models
- ✅ **Prepared statements**: Prevenção de SQL Injection
- ✅ **Hash de senhas (PBKDF2-SHA256)**: Segurança robusta
- ✅ **Pool de conexões MySQL**: Performance otimizada
- ✅ **Controle de acesso baseado em funções (RBAC)**: 4 níveis de permissão
- ✅ **API REST completa**: Endpoints JSON padronizados
- ✅ **Código modular e reutilizável**: Fácil manutenção e extensão
- ✅ **Logging estruturado**: Rastreabilidade de operações
- ✅ **Tratamento de erros robusto**: Sistema resiliente
- ✅ **Documentação completa**: Código auto-documentado

### Performance
- ✅ Pool de conexões MySQL (reutilização)
- ✅ Buffered cursors (evita "Unread result found")
- ✅ Queries otimizadas com índices
- ✅ Cache de configurações (`@lru_cache`)

### Manutenibilidade
- ✅ Código organizado por responsabilidade
- ✅ Nomenclatura clara e consistente
- ✅ Comentários e docstrings
- ✅ Estrutura de pastas lógica

## 🐛 Solução de Problemas

### Erro de Conexão com MySQL
```
❌ ERRO: Não foi possível conectar ao banco de dados MySQL
```

**Soluções:**
1. Verifique se o MySQL está rodando no XAMPP
2. Confirme as credenciais no arquivo `.env`
3. Verifique se o banco de dados foi criado (execute `database.sql`)
4. Confirme a porta MySQL (padrão: 3306)

### Erro ao Importar Módulos
```bash
ModuleNotFoundError: No module named 'flask'
```

**Solução:**
```bash
# Ative o ambiente virtual e instale as dependências
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### Erro de Permissão
```
PermissionError: [Errno 13] Permission denied
```

**Solução:**
- Verifique permissões de escrita na pasta do projeto
- No Windows, execute o terminal como Administrador se necessário

## 📞 Suporte

Para dúvidas ou problemas:
1. Consulte a documentação adicional (`arquitetura.md`, etc.)
2. Verifique os logs do sistema no terminal
3. Revise a seção de Solução de Problemas acima

## 📄 Licença

Este projeto foi desenvolvido para fins acadêmicos como Trabalho de Conclusão de Curso (TCC) em **Análise e Desenvolvimento de Sistemas**.

## 👨‍💻 Autor

Desenvolvido para a **Lanchonete Dona Marta** como projeto de conclusão de curso.

---

<div align="center">

**⭐ Se este projeto foi útil, considere dar uma estrela! ⭐**

Desenvolvido com ❤️ para a Lanchonete Dona Marta

</div>

