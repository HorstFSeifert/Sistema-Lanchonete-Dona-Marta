"""
Aplicação Flask - Sistema de Controle de Vendas e Estoque
Lanchonete Dona Marta
"""
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from config import DatabaseConfig, DatabasePool, test_connection
from models import UserModel, ProductModel, SaleModel
from utils import (
    hash_password, verify_password, require_login, require_role,
    sanitize_input, api_response, validate_required_fields,
    get_pagination_params, calculate_pagination_offset, format_currency,
    format_date, format_datetime, json_serial, validate_email, validate_password,
    validate_user_role
)
import logging
from functools import lru_cache
import json

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inicializar Flask
app = Flask(__name__)
app.secret_key = DatabaseConfig.SECRET_KEY
app.config['JSON_AS_ASCII'] = False
app.config['JSON_SORT_KEYS'] = False
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max upload

# Inicializar pool de conexões
DatabasePool.initialize_pool()

# Registrar Blueprints
from dashboard_proprietario import init_proprietario_routes
from dashboard_gerente import init_gerente_routes
from dashboard_atendente import init_atendente_routes
from dashboard_cozinha import init_cozinha_routes

init_proprietario_routes(app)
init_gerente_routes(app)
init_atendente_routes(app)
init_cozinha_routes(app)


# ============================================================================
# ROTAS DE AUTENTICAÇÃO
# ============================================================================

@app.route('/')
def index():
    """Página inicial - redireciona para login ou dashboard"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Página de registro de usuário"""
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        
        # Sanitizar entradas
        nome_completo = sanitize_input(data.get('nome_completo', ''))
        email = sanitize_input(data.get('email', ''))
        password = data.get('senha', '')
        cargo = sanitize_input(data.get('cargo', 'atendente'))
        
        # Validações
        errors = []
        
        if not nome_completo or len(nome_completo) < 3:
            errors.append('Nome completo deve ter no mínimo 3 caracteres')
        
        if not validate_email(email):
            errors.append('Email inválido')
        
        if UserModel.email_exists(email):
            errors.append('Email já cadastrado no sistema')
        
        is_valid_password, password_error = validate_password(password)
        if not is_valid_password:
            errors.append(password_error)
        
        if not validate_user_role(cargo):
            errors.append('Tipo de usuário inválido')
        
        if errors:
            if request.is_json:
                return api_response(error='; '.join(errors), code=400)
            for error in errors:
                flash(error, 'error')
            return render_template('register.html')
        
        # Hash da senha
        senha_hash = hash_password(password)
        
        # Criar usuário usando o Model
        try:
            user_id = UserModel.create_user(
                nome_completo=nome_completo,
                email=email,
                senha_hash=senha_hash,
                cargo=cargo
            )
            
            if request.is_json:
                return api_response(
                    data={'user_id': user_id, 'email': email},
                    message='Usuário cadastrado com sucesso',
                    code=201
                )
            
            flash('Usuário cadastrado com sucesso! Faça login para continuar.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            logger.error(f"Erro ao cadastrar usuário: {e}")
            if request.is_json:
                return api_response(error='Erro ao cadastrar usuário', code=500)
            flash('Erro ao cadastrar usuário. Tente novamente.', 'error')
            return render_template('register.html')
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Página de login"""
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        
        email = sanitize_input(data.get('email', ''))
        password = data.get('password', '')
        
        if not email or not password:
            if request.is_json:
                return api_response(error='Email e senha são obrigatórios', code=400)
            flash('Email e senha são obrigatórios', 'error')
            return render_template('login.html')
        
        # Verificar credenciais usando o Model
        user = UserModel.verify_credentials(email, password)
        
        if not user:
            if request.is_json:
                return api_response(error='Credenciais inválidas', code=401)
            flash('Email ou senha incorretos', 'error')
            return render_template('login.html')
        
        # Criar sessão
        session['user_id'] = user['id_usuario']
        session['user_name'] = user['nome_completo']
        session['user_email'] = user['email']
        session['user_role'] = user['cargo']
        
        # Atualizar último acesso
        UserModel.update_last_access(user['id_usuario'])
        
        if request.is_json:
            return api_response(data={
                'user': {
                    'id': user['id_usuario'],
                    'name': user['nome_completo'],
                    'email': user['email'],
                    'role': user['cargo']
                }
            }, message='Login realizado com sucesso')
        
        # Redirecionamento baseado no cargo
        cargo = user['cargo']
        if cargo == 'proprietario':
            return redirect('/dashboard/proprietario')
        elif cargo == 'gerente':
            return redirect('/dashboard/gerente')
        elif cargo == 'atendente':
            return redirect('/dashboard/atendente')
        elif cargo == 'cozinha':
            return redirect('/dashboard/cozinha')
        else:
            return redirect('/dashboard')
    
    return render_template('login.html')


@app.route('/logout', methods=['POST', 'GET'])
def logout():
    """Logout do usuário"""
    session.clear()
    if request.is_json:
        return api_response(message='Logout realizado com sucesso')
    return redirect(url_for('login'))


# ============================================================================
# ROTAS DO DASHBOARD
# ============================================================================

@app.route('/dashboard')
@require_login
def dashboard():
    """Dashboard principal - redireciona baseado no cargo"""
    cargo = session.get('user_role')
    
    if cargo == 'proprietario':
        return redirect('/dashboard/proprietario')
    elif cargo == 'gerente':
        return redirect('/dashboard/gerente')
    elif cargo == 'atendente':
        return redirect('/dashboard/atendente')
    elif cargo == 'cozinha':
        return redirect('/dashboard/cozinha')
    
    # Fallback - dashboard genérico
    return redirect('/dashboard/proprietario')


@app.route('/dashboard/proprietario')
@require_login
@require_role('proprietario')
def dashboard_proprietario():
    """Dashboard para proprietário - acesso completo"""
    # Usar Models para buscar dados
    from utils import execute_query
    
    # Métricas do dia (usando SaleModel)
    metrics_today = SaleModel.get_today_metrics()
    
    # Métricas adicionais
    query_additional = """
        SELECT 
            (SELECT COUNT(*) FROM produtos WHERE estoque_atual <= estoque_minimo AND controla_estoque = TRUE AND ativo = TRUE) AS produtos_estoque_baixo,
            (SELECT COUNT(*) FROM vendas WHERE DATE(data_hora_venda) = CURDATE() AND status_venda = 'aberta') AS vendas_abertas
    """
    metrics_add = execute_query(query_additional, fetch_one=True)
    
    # Combinar métricas
    metrics = {**metrics_today, **metrics_add}
    
    # Produtos com estoque baixo (usando ProductModel)
    produtos_estoque_baixo = ProductModel.get_low_stock_products(limit=10)
    
    # Últimas vendas
    query_vendas = """
        SELECT v.id_venda, v.numero_venda, v.valor_total, v.data_hora_venda,
               v.forma_pagamento, u.nome_completo AS vendedor
        FROM vendas v
        INNER JOIN usuarios u ON v.id_usuario = u.id_usuario
        WHERE DATE(v.data_hora_venda) = CURDATE()
        ORDER BY v.data_hora_venda DESC
        LIMIT 10
    """
    ultimas_vendas = execute_query(query_vendas)
    
    return render_template('dashboard_proprietario.html', 
                         metrics=metrics,
                         produtos_estoque_baixo=produtos_estoque_baixo,
                         ultimas_vendas=ultimas_vendas)


@app.route('/dashboard/gerente')
@require_login
@require_role('gerente', 'proprietario')
def dashboard_gerente():
    """Redireciona para o dashboard do gerente"""
    return redirect('/gerente/dashboard')


@app.route('/dashboard/atendente')
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def dashboard_atendente_redirect():
    """Redireciona para o dashboard do atendente"""
    return redirect('/atendente/dashboard')


@app.route('/dashboard/cozinha')
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def dashboard_cozinha_redirect():
    """Redireciona para o dashboard da cozinha (blueprint)"""
    return redirect('/cozinha/dashboard')


# ============================================================================
# API REST - ENDPOINTS JSON
# ============================================================================

@app.route('/api/health', methods=['GET'])
def api_health():
    """Endpoint de health check"""
    db_status = test_connection()
    return api_response(data={
        'status': 'ok',
        'database': 'connected' if db_status else 'disconnected'
    })


@app.route('/api/auth/register', methods=['POST'])
def api_register():
    """API de registro (JSON)"""
    return register()


@app.route('/api/auth/login', methods=['POST'])
def api_login():
    """API de login (JSON)"""
    return login()


@app.route('/api/auth/logout', methods=['POST'])
def api_logout():
    """API de logout (JSON)"""
    return logout()


@app.route('/api/dashboard/metrics', methods=['GET'])
@require_login
def api_dashboard_metrics():
    """API para métricas do dashboard"""
    from utils import execute_query
    
    # Usar SaleModel
    metrics_today = SaleModel.get_today_metrics()
    
    # Métricas adicionais
    query_add = """
        SELECT 
            (SELECT COUNT(*) FROM produtos WHERE estoque_atual <= estoque_minimo AND controla_estoque = TRUE AND ativo = TRUE) AS produtos_estoque_baixo,
            (SELECT COUNT(*) FROM vendas WHERE DATE(data_hora_venda) = CURDATE() AND status_venda = 'aberta') AS vendas_abertas
    """
    metrics_add = execute_query(query_add, fetch_one=True)
    
    metrics = {**metrics_today, **metrics_add}
    return api_response(data=metrics)


# ============================================================================
# HANDLERS DE ERRO
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handler para 404"""
    if request.is_json or request.path.startswith('/api/'):
        return api_response(error='Recurso não encontrado', code=404)
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handler para 500"""
    logger.error(f"Erro interno: {error}")
    if request.is_json or request.path.startswith('/api/'):
        return api_response(error='Erro interno do servidor', code=500)
    return render_template('500.html'), 500


# ============================================================================
# INICIALIZAÇÃO
# ============================================================================

def initialize_app():
    """Inicialização da aplicação"""
    logger.info("Inicializando aplicação...")
    try:
        if test_connection():
            logger.info("Aplicação inicializada com sucesso")
        else:
            logger.warning("Aviso: Não foi possível conectar ao banco de dados")
    except Exception as e:
        logger.warning(f"Aviso na inicialização: {e}")

# Não inicializar automaticamente - deixar para o run.py fazer isso
# Isso evita erros ao importar o módulo antes de configurar o .env

