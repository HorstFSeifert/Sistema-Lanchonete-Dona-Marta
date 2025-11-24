"""
Dashboard Proprietário - Rotas e Controllers
Sistema de Controle de Vendas e Estoque - Lanchonete Dona Marta

Este módulo contém todas as rotas e lógica de negócio específicas
para o perfil de proprietário do sistema.
"""

from flask import Blueprint, request, jsonify, session, render_template
from functools import wraps
import logging
from datetime import datetime, date

# Imports de Models
from models import (
    UserModel, CategoryModel, ProductModel, SaleModel,
    SupplierModel, PurchaseModel, ReportModel
)

# Imports de Utils
from utils import (
    require_login, require_role, sanitize_input, api_response,
    validate_email, validate_password, validate_user_role,
    validate_required_product_fields, validate_required_category_fields,
    validate_required_supplier_fields, validate_cnpj, validate_phone,
    validate_price, validate_positive_number, validate_date_range,
    format_currency, format_cnpj, format_phone, format_date,
    calculate_percentage_change, get_current_month, get_previous_month,
    hash_password, log_audit, get_client_ip
)

logger = logging.getLogger(__name__)

# Criar Blueprint para organizar rotas
proprietario_bp = Blueprint('proprietario', __name__, url_prefix='/proprietario')


# ============================================================================
# DECORATORS E HELPERS
# ============================================================================

def log_action(action: str, entity: str, entity_id: int = None, details: str = None):
    """
    Registra ação do proprietário no log
    
    Args:
        action: Ação realizada (CREATE, UPDATE, DELETE, VIEW)
        entity: Entidade afetada (produto, categoria, etc)
        entity_id: ID da entidade
        details: Detalhes adicionais
    """
    try:
        user_id = session.get('user_id')
        user_name = session.get('user_name')
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        log_message = f"[{timestamp}] {user_name} (ID: {user_id}) - {action} {entity}"
        if entity_id:
            log_message += f" (ID: {entity_id})"
        if details:
            log_message += f" - {details}"
        
        logger.info(log_message)
    except Exception as e:
        logger.error(f"Erro ao registrar log: {e}")


# ============================================================================
# DASHBOARD PRINCIPAL
# ============================================================================

@proprietario_bp.route('/dashboard')
@require_login
@require_role('proprietario')
def dashboard():
    """Dashboard principal do proprietário"""
    try:
        # Buscar resumo completo usando ReportModel
        summary = ReportModel.get_dashboard_summary()
        
        # Produtos com estoque baixo
        low_stock = ProductModel.get_low_stock_products(limit=10)
        
        # Comparação com mês anterior
        current_month = get_current_month()
        previous_month = get_previous_month()
        comparison = ReportModel.get_monthly_comparison(current_month, previous_month)
        
        # Calcular variações percentuais
        if comparison:
            faturamento_change = calculate_percentage_change(
                comparison['faturamento_atual'],
                comparison['faturamento_anterior']
            )
            vendas_change = calculate_percentage_change(
                comparison['vendas_atual'],
                comparison['vendas_anterior']
            )
        else:
            faturamento_change = 0
            vendas_change = 0
        
        log_action('VIEW', 'dashboard')
        
        return render_template(
            'dashboard_proprietario.html',
            summary=summary,
            low_stock=low_stock,
            comparison=comparison,
            faturamento_change=faturamento_change,
            vendas_change=vendas_change
        )
    except Exception as e:
        logger.error(f"Erro ao carregar dashboard: {e}")
        return render_template('error.html', error="Erro ao carregar dashboard"), 500


# ============================================================================
# GESTÃO DE PRODUTOS
# ============================================================================

@proprietario_bp.route('/api/produtos', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def list_products():
    """Lista todos os produtos"""
    try:
        category_id = request.args.get('categoria', type=int)
        active_only = request.args.get('ativos', 'true').lower() == 'true'
        
        products = ProductModel.get_all(
            active_only=active_only,
            category_id=category_id
        )
        
        log_action('VIEW', 'produtos', details=f"Total: {len(products)}")
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao listar produtos: {e}")
        return api_response(error="Erro ao listar produtos", code=500)


@proprietario_bp.route('/api/produtos/<int:product_id>', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_product(product_id):
    """Busca produto por ID"""
    try:
        product = ProductModel.get_by_id(product_id)
        
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        log_action('VIEW', 'produto', product_id)
        
        return api_response(data=product)
    except Exception as e:
        logger.error(f"Erro ao buscar produto {product_id}: {e}")
        return api_response(error="Erro ao buscar produto", code=500)


@proprietario_bp.route('/api/produtos', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def create_product():
    """Cria novo produto"""
    try:
        data = request.get_json()
        
        # Sanitizar dados
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Determinar se é produto da vitrine (ativo) ou cozinha (inativo)
        # Se não vier 'ativo' no data, usar padrão True (vitrine)
        ativo = data.get('ativo', True) if 'ativo' in data else True
        
        # Validar campos obrigatórios (ajustar para produtos de cozinha)
        if ativo:
            # Produtos da vitrine: preço de venda obrigatório
            is_valid, error = validate_required_product_fields(data)
            if not is_valid:
                return api_response(error=error, code=400)
        else:
            # Produtos de cozinha: apenas nome e categoria obrigatórios
            if not data.get('nome_produto'):
                return api_response(error="Nome do produto é obrigatório", code=400)
            if not data.get('id_categoria'):
                return api_response(error="Categoria é obrigatória", code=400)
        
        # Criar produto
        product_id = ProductModel.create_product(
            id_categoria=int(data['id_categoria']),
            nome_produto=data['nome_produto'],
            descricao=data.get('descricao'),
            preco_custo=float(data.get('preco_custo', 0)),
            preco_venda=float(data.get('preco_venda', 0)),  # Pode ser 0 para produtos de cozinha
            unidade_medida=data.get('unidade_medida', 'unidade'),
            estoque_minimo=int(data.get('estoque_minimo', 10)),
            estoque_atual=int(data.get('estoque_atual', 0)),
            controla_estoque=data.get('controla_estoque', True),
            perecivel=data.get('perecivel', False),
            dias_validade=int(data['dias_validade']) if data.get('dias_validade') else None,
            codigo_barras=data.get('codigo_barras') if data.get('codigo_barras') else None,
            imagem_url=data.get('imagem_url'),
            destaque=data.get('destaque', False) if ativo else False,  # Destaque apenas para vitrine
            ativo=ativo  # Tipo de produto: True = Vitrine, False = Cozinha
        )
        
        log_action('CREATE', 'produto', product_id, data['nome_produto'])
        
        return api_response(
            data={'id': product_id},
            message='Produto criado com sucesso',
            code=201
        )
    except Exception as e:
        error_msg = str(e)
        if 'Duplicate entry' in error_msg and 'codigo_barras' in error_msg:
            return api_response(error="Código de barras já existe no sistema", code=400)
        logger.error(f"Erro ao criar produto: {e}")
        return api_response(error=f"Erro ao criar produto: {error_msg}", code=500)


@proprietario_bp.route('/api/produtos/<int:product_id>', methods=['PUT'])
@require_login
@require_role('proprietario', 'gerente')
def update_product(product_id):
    """Atualiza produto"""
    try:
        data = request.get_json()
        
        # Sanitizar dados
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Verificar se produto existe
        product = ProductModel.get_by_id(product_id)
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        # Limpar código de barras vazio
        if 'codigo_barras' in data and not data['codigo_barras']:
            data['codigo_barras'] = None
        
        # Atualizar
        success = ProductModel.update_product(product_id, **data)
        
        if success:
            log_action('UPDATE', 'produto', product_id, data.get('nome_produto'))
            return api_response(message='Produto atualizado com sucesso')
        else:
            return api_response(error="Erro ao atualizar produto", code=500)
    except Exception as e:
        error_msg = str(e)
        if 'Duplicate entry' in error_msg and 'codigo_barras' in error_msg:
            return api_response(error="Código de barras já existe no sistema", code=400)
        logger.error(f"Erro ao atualizar produto {product_id}: {e}")
        return api_response(error=f"Erro ao atualizar produto: {error_msg}", code=500)


@proprietario_bp.route('/api/produtos/<int:product_id>', methods=['DELETE'])
@require_login
@require_role('proprietario')
def delete_product(product_id):
    """Desativa produto (soft delete)"""
    try:
        # Verificar se produto existe
        product = ProductModel.get_by_id(product_id)
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        # Desativar
        success = ProductModel.delete_product(product_id)
        
        if success:
            log_action('DELETE', 'produto', product_id, product['nome_produto'])
            return api_response(message='Produto desativado com sucesso')
        else:
            return api_response(error="Erro ao desativar produto", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar produto {product_id}: {e}")
        return api_response(error="Erro ao desativar produto", code=500)


@proprietario_bp.route('/api/produtos/<int:product_id>/estoque', methods=['PUT'])
@require_login
@require_role('proprietario', 'gerente')
def update_product_stock(product_id):
    """Atualiza estoque de produto"""
    try:
        data = request.get_json()
        
        quantity = int(data.get('quantidade', 0))
        operation = data.get('operacao', 'set')  # add, subtract, set
        
        # Validar quantidade
        is_valid, error = validate_positive_number(abs(quantity))
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Atualizar estoque
        success = ProductModel.update_stock(product_id, quantity, operation)
        
        if success:
            log_action('UPDATE', 'estoque', product_id, 
                      f"{operation}: {quantity}")
            return api_response(message='Estoque atualizado com sucesso')
        else:
            return api_response(error="Erro ao atualizar estoque", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar estoque: {e}")
        return api_response(error="Erro ao atualizar estoque", code=500)


@proprietario_bp.route('/api/produtos/buscar', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente', 'atendente')
def search_products():
    """Busca produtos por nome ou código de barras"""
    try:
        search_term = request.args.get('q', '')
        
        if not search_term or len(search_term) < 2:
            return api_response(error="Termo de busca muito curto", code=400)
        
        products = ProductModel.search_products(search_term)
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos: {e}")
        return api_response(error="Erro ao buscar produtos", code=500)


@proprietario_bp.route('/api/produtos/estatisticas', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_product_statistics():
    """Retorna estatísticas de produtos"""
    try:
        stats = ProductModel.get_product_statistics()
        
        return api_response(data=stats)
    except Exception as e:
        logger.error(f"Erro ao buscar estatísticas: {e}")
        return api_response(error="Erro ao buscar estatísticas", code=500)


# ============================================================================
# GESTÃO DE CATEGORIAS
# ============================================================================

@proprietario_bp.route('/api/categorias', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def list_categories():
    """Lista todas as categorias"""
    try:
        with_count = request.args.get('com_contagem', 'false').lower() == 'true'
        
        if with_count:
            categories = CategoryModel.get_with_product_count()
        else:
            active_only = request.args.get('ativos', 'true').lower() == 'true'
            categories = CategoryModel.get_all(active_only=active_only)
        
        log_action('VIEW', 'categorias', details=f"Total: {len(categories)}")
        
        return api_response(data=categories)
    except Exception as e:
        logger.error(f"Erro ao listar categorias: {e}")
        return api_response(error="Erro ao listar categorias", code=500)


@proprietario_bp.route('/api/categorias/<int:category_id>', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_category(category_id):
    """Busca categoria por ID"""
    try:
        category = CategoryModel.get_by_id(category_id)
        
        if not category:
            return api_response(error="Categoria não encontrada", code=404)
        
        log_action('VIEW', 'categoria', category_id)
        
        return api_response(data=category)
    except Exception as e:
        logger.error(f"Erro ao buscar categoria: {e}")
        return api_response(error="Erro ao buscar categoria", code=500)


@proprietario_bp.route('/api/categorias', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def create_category():
    """Cria nova categoria"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Validar
        is_valid, error = validate_required_category_fields(data)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Criar
        category_id = CategoryModel.create_category(
            nome_categoria=data['nome_categoria'],
            descricao=data.get('descricao'),
            ordem_exibicao=int(data.get('ordem_exibicao', 0))
        )
        
        log_action('CREATE', 'categoria', category_id, data['nome_categoria'])
        
        return api_response(
            data={'id': category_id},
            message='Categoria criada com sucesso',
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao criar categoria: {e}")
        return api_response(error="Erro ao criar categoria", code=500)


@proprietario_bp.route('/api/categorias/<int:category_id>', methods=['PUT'])
@require_login
@require_role('proprietario', 'gerente')
def update_category(category_id):
    """Atualiza categoria"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Verificar se existe
        category = CategoryModel.get_by_id(category_id)
        if not category:
            return api_response(error="Categoria não encontrada", code=404)
        
        # Atualizar
        success = CategoryModel.update_category(category_id, **data)
        
        if success:
            log_action('UPDATE', 'categoria', category_id, 
                      data.get('nome_categoria'))
            return api_response(message='Categoria atualizada com sucesso')
        else:
            return api_response(error="Erro ao atualizar categoria", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar categoria: {e}")
        return api_response(error="Erro ao atualizar categoria", code=500)


@proprietario_bp.route('/api/categorias/<int:category_id>', methods=['DELETE'])
@require_login
@require_role('proprietario')
def delete_category(category_id):
    """Desativa categoria (soft delete)"""
    try:
        # Verificar se existe
        category = CategoryModel.get_by_id(category_id)
        if not category:
            return api_response(error="Categoria não encontrada", code=404)
        
        # Desativar
        success = CategoryModel.delete_category(category_id)
        
        if success:
            log_action('DELETE', 'categoria', category_id, 
                      category['nome_categoria'])
            return api_response(message='Categoria desativada com sucesso')
        else:
            return api_response(error="Erro ao desativar categoria", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar categoria: {e}")
        return api_response(error="Erro ao desativar categoria", code=500)


# ============================================================================
# GESTÃO DE FORNECEDORES
# ============================================================================

@proprietario_bp.route('/api/fornecedores', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def list_suppliers():
    """Lista todos os fornecedores"""
    try:
        active_only = request.args.get('ativos', 'true').lower() == 'true'
        
        suppliers = SupplierModel.get_all(active_only=active_only)
        
        log_action('VIEW', 'fornecedores', details=f"Total: {len(suppliers)}")
        
        return api_response(data=suppliers)
    except Exception as e:
        logger.error(f"Erro ao listar fornecedores: {e}")
        return api_response(error="Erro ao listar fornecedores", code=500)


@proprietario_bp.route('/api/fornecedores/<int:supplier_id>', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_supplier(supplier_id):
    """Busca fornecedor por ID"""
    try:
        supplier = SupplierModel.get_by_id(supplier_id)
        
        if not supplier:
            return api_response(error="Fornecedor não encontrado", code=404)
        
        log_action('VIEW', 'fornecedor', supplier_id)
        
        return api_response(data=supplier)
    except Exception as e:
        logger.error(f"Erro ao buscar fornecedor: {e}")
        return api_response(error="Erro ao buscar fornecedor", code=500)


@proprietario_bp.route('/api/fornecedores', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def create_supplier():
    """Cria novo fornecedor"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Validar
        is_valid, error = validate_required_supplier_fields(data)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Criar
        supplier_id = SupplierModel.create_supplier(
            nome_fornecedor=data['nome_fornecedor'],
            nome_fantasia=data.get('nome_fantasia'),
            cnpj=data.get('cnpj'),
            telefone=data.get('telefone'),
            email=data.get('email'),
            endereco=data.get('endereco'),
            cidade=data.get('cidade'),
            estado=data.get('estado'),
            cep=data.get('cep'),
            contato_responsavel=data.get('contato_responsavel'),
            observacoes=data.get('observacoes')
        )
        
        log_action('CREATE', 'fornecedor', supplier_id, data['nome_fornecedor'])
        
        return api_response(
            data={'id': supplier_id},
            message='Fornecedor criado com sucesso',
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao criar fornecedor: {e}")
        return api_response(error="Erro ao criar fornecedor", code=500)


@proprietario_bp.route('/api/fornecedores/<int:supplier_id>', methods=['PUT'])
@require_login
@require_role('proprietario', 'gerente')
def update_supplier(supplier_id):
    """Atualiza fornecedor"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Verificar se existe
        supplier = SupplierModel.get_by_id(supplier_id)
        if not supplier:
            return api_response(error="Fornecedor não encontrado", code=404)
        
        # Atualizar
        success = SupplierModel.update_supplier(supplier_id, **data)
        
        if success:
            log_action('UPDATE', 'fornecedor', supplier_id, 
                      data.get('nome_fornecedor'))
            return api_response(message='Fornecedor atualizado com sucesso')
        else:
            return api_response(error="Erro ao atualizar fornecedor", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar fornecedor: {e}")
        return api_response(error="Erro ao atualizar fornecedor", code=500)


@proprietario_bp.route('/api/fornecedores/<int:supplier_id>', methods=['DELETE'])
@require_login
@require_role('proprietario')
def delete_supplier(supplier_id):
    """Desativa fornecedor (soft delete)"""
    try:
        # Verificar se existe
        supplier = SupplierModel.get_by_id(supplier_id)
        if not supplier:
            return api_response(error="Fornecedor não encontrado", code=404)
        
        # Desativar
        success = SupplierModel.delete_supplier(supplier_id)
        
        if success:
            log_action('DELETE', 'fornecedor', supplier_id, 
                      supplier['nome_fornecedor'])
            return api_response(message='Fornecedor desativado com sucesso')
        else:
            return api_response(error="Erro ao desativar fornecedor", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar fornecedor: {e}")
        return api_response(error="Erro ao desativar fornecedor", code=500)


# ============================================================================
# GESTÃO DE USUÁRIOS
# ============================================================================

@proprietario_bp.route('/api/usuarios', methods=['GET'])
@require_login
@require_role('proprietario')
def list_users():
    """Lista todos os usuários"""
    try:
        active_only = request.args.get('ativos', 'true').lower() == 'true'
        role = request.args.get('cargo')
        
        if role:
            users = UserModel.get_users_by_role(role)
        else:
            users = UserModel.get_all_users(active_only=active_only)
        
        log_action('VIEW', 'usuarios', details=f"Total: {len(users)}")
        
        return api_response(data=users)
    except Exception as e:
        logger.error(f"Erro ao listar usuários: {e}")
        return api_response(error="Erro ao listar usuários", code=500)


@proprietario_bp.route('/api/usuarios/<int:user_id>', methods=['GET'])
@require_login
@require_role('proprietario')
def get_user(user_id):
    """Busca usuário por ID"""
    try:
        user = UserModel.get_user_by_id(user_id)
        
        if not user:
            return api_response(error="Usuário não encontrado", code=404)
        
        # Remover senha do retorno
        if 'senha_hash' in user:
            del user['senha_hash']
        
        log_action('VIEW', 'usuario', user_id)
        
        return api_response(data=user)
    except Exception as e:
        logger.error(f"Erro ao buscar usuário: {e}")
        return api_response(error="Erro ao buscar usuário", code=500)


@proprietario_bp.route('/api/usuarios/<int:user_id>', methods=['PUT'])
@require_login
@require_role('proprietario')
def update_user(user_id):
    """Atualiza usuário"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Verificar se existe
        user = UserModel.get_user_by_id(user_id)
        if not user:
            return api_response(error="Usuário não encontrado", code=404)
        
        # Validar email se fornecido
        if 'email' in data and not validate_email(data['email']):
            return api_response(error="Email inválido", code=400)
        
        # Validar cargo se fornecido
        if 'cargo' in data and not validate_user_role(data['cargo']):
            return api_response(error="Cargo inválido", code=400)
        
        # Atualizar
        success = UserModel.update_user(user_id, **data)
        
        if success:
            log_action('UPDATE', 'usuario', user_id, user['nome_completo'])
            return api_response(message='Usuário atualizado com sucesso')
        else:
            return api_response(error="Erro ao atualizar usuário", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar usuário: {e}")
        return api_response(error="Erro ao atualizar usuário", code=500)


@proprietario_bp.route('/api/usuarios/<int:user_id>/ativar', methods=['PUT'])
@require_login
@require_role('proprietario')
def activate_user(user_id):
    """Ativa usuário"""
    try:
        success = UserModel.activate_user(user_id)
        
        if success:
            log_action('ACTIVATE', 'usuario', user_id)
            return api_response(message='Usuário ativado com sucesso')
        else:
            return api_response(error="Erro ao ativar usuário", code=500)
    except Exception as e:
        logger.error(f"Erro ao ativar usuário: {e}")
        return api_response(error="Erro ao ativar usuário", code=500)


@proprietario_bp.route('/api/usuarios/<int:user_id>/desativar', methods=['PUT'])
@require_login
@require_role('proprietario')
def deactivate_user(user_id):
    """Desativa usuário"""
    try:
        # Não permitir desativar a si mesmo
        if user_id == session.get('user_id'):
            return api_response(
                error="Você não pode desativar seu próprio usuário",
                code=400
            )
        
        success = UserModel.deactivate_user(user_id)
        
        if success:
            log_action('DEACTIVATE', 'usuario', user_id)
            return api_response(message='Usuário desativado com sucesso')
        else:
            return api_response(error="Erro ao desativar usuário", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar usuário: {e}")
        return api_response(error="Erro ao desativar usuário", code=500)


@proprietario_bp.route('/api/usuarios/<int:user_id>/senha', methods=['PUT'])
@require_login
@require_role('proprietario')
def change_user_password(user_id):
    """Altera senha de usuário"""
    try:
        data = request.get_json()
        
        new_password = data.get('nova_senha')
        
        # Validar senha
        is_valid, error = validate_password(new_password)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Hash da nova senha
        new_hash = hash_password(new_password)
        
        # Atualizar
        success = UserModel.change_password(user_id, new_hash)
        
        if success:
            log_action('CHANGE_PASSWORD', 'usuario', user_id)
            return api_response(message='Senha alterada com sucesso')
        else:
            return api_response(error="Erro ao alterar senha", code=500)
    except Exception as e:
        logger.error(f"Erro ao alterar senha: {e}")
        return api_response(error="Erro ao alterar senha", code=500)


# ============================================================================
# RELATÓRIOS E ANALYTICS
# ============================================================================

@proprietario_bp.route('/api/relatorios/resumo', methods=['GET'])
@require_login
@require_role('proprietario')
def get_dashboard_summary():
    """Retorna resumo completo do dashboard"""
    try:
        summary = ReportModel.get_dashboard_summary()
        
        log_action('VIEW', 'resumo_dashboard')
        
        return api_response(data=summary)
    except Exception as e:
        logger.error(f"Erro ao buscar resumo: {e}")
        return api_response(error="Erro ao buscar resumo", code=500)


@proprietario_bp.route('/api/relatorios/vendas', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_sales_report():
    """Retorna relatório de vendas por período"""
    try:
        start_date = request.args.get('data_inicio')
        end_date = request.args.get('data_fim')
        
        if not start_date or not end_date:
            return api_response(
                error="Datas início e fim são obrigatórias",
                code=400
            )
        
        # Validar datas
        is_valid, error = validate_date_range(start_date, end_date)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Buscar vendas
        sales = SaleModel.get_sales_by_period(start_date, end_date)
        summary = SaleModel.get_sales_summary_by_period(start_date, end_date)
        
        log_action('VIEW', 'relatorio_vendas', 
                  details=f"{start_date} a {end_date}")
        
        return api_response(data={
            'vendas': sales,
            'resumo': summary
        })
    except Exception as e:
        logger.error(f"Erro ao gerar relatório de vendas: {e}")
        return api_response(error="Erro ao gerar relatório", code=500)


@proprietario_bp.route('/api/relatorios/produtos-mais-vendidos', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_top_products():
    """Retorna produtos mais vendidos"""
    try:
        start_date = request.args.get('data_inicio')
        end_date = request.args.get('data_fim')
        limit = request.args.get('limite', 10, type=int)
        
        if not start_date or not end_date:
            return api_response(
                error="Datas início e fim são obrigatórias",
                code=400
            )
        
        # Validar datas
        is_valid, error = validate_date_range(start_date, end_date)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Buscar produtos mais vendidos
        products = SaleModel.get_top_products_by_period(
            start_date, end_date, limit
        )
        
        log_action('VIEW', 'produtos_mais_vendidos')
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos mais vendidos: {e}")
        return api_response(error="Erro ao buscar produtos", code=500)


@proprietario_bp.route('/api/relatorios/comparacao-mensal', methods=['GET'])
@require_login
@require_role('proprietario')
def get_monthly_comparison():
    """Retorna comparação entre meses"""
    try:
        current_month = request.args.get('mes_atual', get_current_month())
        previous_month = request.args.get('mes_anterior', get_previous_month())
        
        comparison = ReportModel.get_monthly_comparison(
            current_month, previous_month
        )
        
        if comparison:
            # Calcular variações
            comparison['variacao_faturamento'] = calculate_percentage_change(
                comparison['faturamento_atual'],
                comparison['faturamento_anterior']
            )
            comparison['variacao_vendas'] = calculate_percentage_change(
                comparison['vendas_atual'],
                comparison['vendas_anterior']
            )
        
        log_action('VIEW', 'comparacao_mensal')
        
        return api_response(data=comparison)
    except Exception as e:
        logger.error(f"Erro ao comparar meses: {e}")
        return api_response(error="Erro ao comparar meses", code=500)


@proprietario_bp.route('/api/relatorios/estoque-baixo', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_low_stock_report():
    """Retorna produtos com estoque baixo"""
    try:
        limit = request.args.get('limite', 50, type=int)
        
        products = ProductModel.get_low_stock_products(limit=limit)
        
        log_action('VIEW', 'estoque_baixo')
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar estoque baixo: {e}")
        return api_response(error="Erro ao buscar estoque baixo", code=500)


@proprietario_bp.route('/api/relatorios/compras', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_purchases_report():
    """Retorna relatório de compras"""
    try:
        status = request.args.get('status')
        
        purchases = PurchaseModel.get_all(status=status)
        
        log_action('VIEW', 'relatorio_compras')
        
        return api_response(data=purchases)
    except Exception as e:
        logger.error(f"Erro ao buscar compras: {e}")
        return api_response(error="Erro ao buscar compras", code=500)


# ============================================================================
# EXPORTAÇÃO DE DADOS
# ============================================================================

@proprietario_bp.route('/api/exportar/produtos', methods=['GET'])
@require_login
@require_role('proprietario')
def export_products():
    """Exporta produtos em formato JSON"""
    try:
        products = ProductModel.get_all(active_only=False)
        
        log_action('EXPORT', 'produtos', details=f"Total: {len(products)}")
        
        return jsonify(products)
    except Exception as e:
        logger.error(f"Erro ao exportar produtos: {e}")
        return api_response(error="Erro ao exportar produtos", code=500)


# ============================================================================
# HELPER ROUTES
# ============================================================================

@proprietario_bp.route('/api/validar/email', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def validate_email_availability():
    """Valida se email está disponível"""
    try:
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return api_response(error="Email é obrigatório", code=400)
        
        # Validar formato
        if not validate_email(email):
            return api_response(
                data={'disponivel': False, 'motivo': 'Email inválido'}
            )
        
        # Verificar se existe
        exists = UserModel.email_exists(email)
        
        return api_response(data={
            'disponivel': not exists,
            'motivo': 'Email já cadastrado' if exists else None
        })
    except Exception as e:
        logger.error(f"Erro ao validar email: {e}")
        return api_response(error="Erro ao validar email", code=500)


# ============================================================================
# REGISTRO DO BLUEPRINT
# ============================================================================

@proprietario_bp.route('/api/caixa/abrir', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def open_caixa():
    """Abre novo caixa"""
    try:
        data = request.get_json()
        
        valor_inicial = float(data.get('valor_inicial', 0))
        
        if valor_inicial < 0:
            return api_response(error="Valor inicial não pode ser negativo", code=400)
        
        # Verificar se já existe caixa aberto
        from models import CaixaModel
        caixa_atual = CaixaModel.get_current_caixa()
        if caixa_atual:
            return api_response(
                error=f"Já existe um caixa aberto (ID: {caixa_atual['id_caixa']})",
                code=400
            )
        
        # Abrir caixa
        user_id = session.get('user_id')
        caixa_id = CaixaModel.open_caixa(user_id, valor_inicial)
        
        log_action('OPEN', 'caixa', caixa_id, f"Valor inicial: R$ {valor_inicial}")
        
        return api_response(
            data={'id': caixa_id},
            message='Caixa aberto com sucesso!',
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao abrir caixa: {e}")
        return api_response(error=f"Erro ao abrir caixa: {str(e)}", code=500)


@proprietario_bp.route('/api/caixa/fechar', methods=['POST'])
@require_login
@require_role('proprietario')
def close_caixa():
    """Fecha caixa atual"""
    try:
        data = request.get_json()
        
        valor_informado = float(data.get('valor_informado'))
        observacoes = sanitize_input(data.get('observacoes', ''))
        
        # Buscar caixa aberto
        from models import CaixaModel
        caixa = CaixaModel.get_current_caixa()
        if not caixa:
            return api_response(error="Não há caixa aberto para fechar", code=400)
        
        # Fechar caixa
        user_id = session.get('user_id')
        success = CaixaModel.close_caixa(
            id_caixa=caixa['id_caixa'],
            id_usuario=user_id,
            valor_informado=valor_informado,
            observacoes=observacoes
        )
        
        if success:
            diferenca = valor_informado - float(caixa['valor_esperado'])
            
            log_action('CLOSE', 'caixa', caixa['id_caixa'], 
                      f"Diferença: R$ {diferenca:.2f}")
            
            return api_response(
                data={'diferenca': diferenca},
                message='Caixa fechado com sucesso!'
            )
        else:
            return api_response(error="Erro ao fechar caixa", code=500)
    except Exception as e:
        logger.error(f"Erro ao fechar caixa: {e}")
        return api_response(error=f"Erro ao fechar caixa: {str(e)}", code=500)


# ============================================================================
# CONTROLE DE ESTOQUE
# ============================================================================

@proprietario_bp.route('/api/estoque/produtos', methods=['GET'])
@require_login
@require_role('proprietario')
def list_estoque_products():
    """Lista produtos com controle de estoque (ativos e inativos)"""
    try:
        from models import ProductModel
        
        # Buscar TODOS os produtos (ativos e inativos) com controle de estoque
        products = ProductModel.get_all(active_only=False)
        
        # Filtrar apenas produtos com controle de estoque
        # controla_estoque pode vir como boolean (True/False) ou int (1/0) do MySQL
        estoque_products = [
            p for p in products 
            if bool(p.get('controla_estoque', False))
        ]
        
        # Buscar última movimentação e vencimento de cada produto
        from config import DatabasePool
        conn = DatabasePool.get_connection()
        cursor = conn.cursor(dictionary=True)
        
        for product in estoque_products:
            # Última movimentação
            cursor.execute("""
                SELECT MAX(data_hora_movimentacao) as ultima_movimentacao
                FROM movimentacoes_estoque
                WHERE id_produto = %s
            """, (product['id_produto'],))
            result = cursor.fetchone()
            product['ultima_movimentacao'] = result['ultima_movimentacao'] if result and result['ultima_movimentacao'] else None
            
            # Próximo vencimento (se perecível)
            if bool(product.get('perecivel', False)):
                cursor.execute("""
                    SELECT 
                        MIN(data_validade) as data_validade,
                        DATEDIFF(MIN(data_validade), CURDATE()) as dias_para_vencer
                    FROM movimentacoes_estoque
                    WHERE id_produto = %s
                        AND data_validade IS NOT NULL
                        AND data_validade >= CURDATE()
                        AND quantidade > 0
                    LIMIT 1
                """, (product['id_produto'],))
                vencimento = cursor.fetchone()
                if vencimento and vencimento.get('data_validade'):
                    product['data_validade'] = vencimento['data_validade'].isoformat() if hasattr(vencimento['data_validade'], 'isoformat') else str(vencimento['data_validade'])
                    product['dias_para_vencer'] = vencimento['dias_para_vencer'] if vencimento.get('dias_para_vencer') is not None else None
                else:
                    product['data_validade'] = None
                    product['dias_para_vencer'] = None
            else:
                product['data_validade'] = None
                product['dias_para_vencer'] = None
        
        cursor.close()
        conn.close()
        
        # Ordenar por prioridade (estoque baixo primeiro, depois vencimento próximo)
        estoque_products.sort(key=lambda x: (
            0 if (x.get('estoque_atual', 0) < x.get('estoque_minimo', 0)) else 1,
            0 if (x.get('dias_para_vencer') is not None and x.get('dias_para_vencer', 999) <= 7) else 1,
            x.get('dias_para_vencer', 999) if x.get('dias_para_vencer') is not None else 999,
            x.get('estoque_atual', 0)
        ))
        
        log_action('VIEW', 'controle_estoque', details=f"Total: {len(estoque_products)}")
        
        return api_response(data=estoque_products)
    except Exception as e:
        logger.error(f"Erro ao listar produtos de estoque: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao listar produtos", code=500)


@proprietario_bp.route('/api/estoque/entrada', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def registrar_entrada_estoque():
    """Registra entrada de estoque"""
    try:
        from config import DatabasePool
        from models import ProductModel
        
        data = request.get_json()
        
        produto_id = int(data.get('id_produto'))
        quantidade = float(data.get('quantidade', 0))
        motivo = sanitize_input(data.get('motivo', ''))
        custo_unitario = float(data.get('custo_unitario')) if data.get('custo_unitario') else None
        lote = sanitize_input(data.get('lote')) if data.get('lote') else None
        data_validade = data.get('data_validade') if data.get('data_validade') else None
        
        # Validar
        if quantidade <= 0:
            return api_response(error="Quantidade deve ser maior que zero", code=400)
        
        if not motivo:
            return api_response(error="Motivo é obrigatório", code=400)
        
        # Buscar produto
        product = ProductModel.get_by_id(produto_id)
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        if not bool(product.get('controla_estoque', False)):
            return api_response(error="Produto não possui controle de estoque ativo", code=400)
        
        # Registrar movimentação
        conn = DatabasePool.get_connection()
        cursor = conn.cursor()
        
        try:
            estoque_anterior = int(product['estoque_atual'])
            estoque_novo = estoque_anterior + int(quantidade)
            
            # Calcular valor total se custo fornecido
            valor_total = custo_unitario * quantidade if custo_unitario else None
            
            # Inserir movimentação
            cursor.execute("""
                INSERT INTO movimentacoes_estoque 
                (id_produto, id_usuario, tipo_movimentacao, quantidade, estoque_anterior, 
                 estoque_novo, motivo, custo_unitario, valor_total, data_validade, numero_documento)
                VALUES (%s, %s, 'entrada', %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                produto_id,
                session.get('user_id'),
                quantidade,
                estoque_anterior,
                estoque_novo,
                motivo,
                custo_unitario,
                valor_total,
                data_validade,
                lote
            ))
            
            # Atualizar estoque do produto
            cursor.execute("""
                UPDATE produtos 
                SET estoque_atual = %s 
                WHERE id_produto = %s
            """, (estoque_novo, produto_id))
            
            conn.commit()
            
            # Registrar auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='movimentacoes_estoque',
                id_registro=cursor.lastrowid,
                acao='INSERT',
                dados_novos={
                    'id_produto': produto_id,
                    'tipo_movimentacao': 'entrada',
                    'quantidade': quantidade,
                    'estoque_anterior': estoque_anterior,
                    'estoque_novo': estoque_novo,
                    'motivo': motivo
                },
                ip=get_client_ip(),
                user_agent=request.headers.get('User-Agent')
            )
            
            log_action('ENTRADA', 'estoque', produto_id, 
                      f"Quantidade: {quantidade}, Motivo: {motivo}")
            
            return api_response(message='Entrada registrada com sucesso')
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
            
    except Exception as e:
        logger.error(f"Erro ao registrar entrada: {e}")
        return api_response(error=f"Erro ao registrar entrada: {str(e)}", code=500)


@proprietario_bp.route('/api/estoque/saida', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def registrar_saida_estoque():
    """Registra saída de estoque"""
    try:
        from config import DatabasePool
        from models import ProductModel
        
        data = request.get_json()
        
        produto_id = int(data.get('id_produto'))
        quantidade = float(data.get('quantidade', 0))
        motivo = sanitize_input(data.get('motivo', ''))
        
        # Validar
        if quantidade <= 0:
            return api_response(error="Quantidade deve ser maior que zero", code=400)
        
        if not motivo:
            return api_response(error="Motivo é obrigatório", code=400)
        
        # Buscar produto
        product = ProductModel.get_by_id(produto_id)
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        if not bool(product.get('controla_estoque', False)):
            return api_response(error="Produto não possui controle de estoque ativo", code=400)
        
        estoque_atual = int(product['estoque_atual'])
        
        if quantidade > estoque_atual:
            return api_response(
                error=f"Quantidade não pode ser maior que o estoque atual ({estoque_atual})",
                code=400
            )
        
        # Registrar movimentação
        conn = DatabasePool.get_connection()
        cursor = conn.cursor()
        
        try:
            estoque_anterior = estoque_atual
            estoque_novo = estoque_anterior - int(quantidade)
            
            # Inserir movimentação
            cursor.execute("""
                INSERT INTO movimentacoes_estoque 
                (id_produto, id_usuario, tipo_movimentacao, quantidade, estoque_anterior, 
                 estoque_novo, motivo)
                VALUES (%s, %s, 'saida', %s, %s, %s, %s)
            """, (
                produto_id,
                session.get('user_id'),
                quantidade,
                estoque_anterior,
                estoque_novo,
                motivo
            ))
            
            # Atualizar estoque do produto
            cursor.execute("""
                UPDATE produtos 
                SET estoque_atual = %s 
                WHERE id_produto = %s
            """, (estoque_novo, produto_id))
            
            conn.commit()
            
            # Registrar auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='movimentacoes_estoque',
                id_registro=cursor.lastrowid,
                acao='INSERT',
                dados_novos={
                    'id_produto': produto_id,
                    'tipo_movimentacao': 'saida',
                    'quantidade': quantidade,
                    'estoque_anterior': estoque_anterior,
                    'estoque_novo': estoque_novo,
                    'motivo': motivo
                },
                ip=get_client_ip(),
                user_agent=request.headers.get('User-Agent')
            )
            
            log_action('SAIDA', 'estoque', produto_id, 
                      f"Quantidade: {quantidade}, Motivo: {motivo}")
            
            return api_response(message='Saída registrada com sucesso')
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
            
    except Exception as e:
        logger.error(f"Erro ao registrar saída: {e}")
        return api_response(error=f"Erro ao registrar saída: {str(e)}", code=500)


@proprietario_bp.route('/api/estoque/ajuste', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def registrar_ajuste_estoque():
    """Registra ajuste de estoque"""
    try:
        from config import DatabasePool
        from models import ProductModel
        
        data = request.get_json()
        
        produto_id = int(data.get('id_produto'))
        novo_valor = int(data.get('novo_valor', 0))
        motivo = sanitize_input(data.get('motivo', ''))
        
        # Validar
        if novo_valor < 0:
            return api_response(error="Estoque não pode ser negativo", code=400)
        
        if not motivo:
            return api_response(error="Motivo do ajuste é obrigatório", code=400)
        
        # Buscar produto
        product = ProductModel.get_by_id(produto_id)
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        if not bool(product.get('controla_estoque', False)):
            return api_response(error="Produto não possui controle de estoque ativo", code=400)
        
        estoque_anterior = int(product['estoque_atual'])
        
        if novo_valor == estoque_anterior:
            return api_response(
                error="O novo valor é igual ao estoque atual",
                code=400
            )
        
        # Calcular diferença
        diferenca = novo_valor - estoque_anterior
        quantidade = abs(diferenca)
        tipo = 'entrada' if diferenca > 0 else 'saida'
        
        # Registrar movimentação
        conn = DatabasePool.get_connection()
        cursor = conn.cursor()
        
        try:
            # Inserir movimentação
            cursor.execute("""
                INSERT INTO movimentacoes_estoque 
                (id_produto, id_usuario, tipo_movimentacao, quantidade, estoque_anterior, 
                 estoque_novo, motivo)
                VALUES (%s, %s, 'ajuste', %s, %s, %s, %s)
            """, (
                produto_id,
                session.get('user_id'),
                quantidade,
                estoque_anterior,
                novo_valor,
                f"Ajuste: {motivo}"
            ))
            
            # Atualizar estoque do produto
            cursor.execute("""
                UPDATE produtos 
                SET estoque_atual = %s 
                WHERE id_produto = %s
            """, (novo_valor, produto_id))
            
            conn.commit()
            
            # Registrar auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='movimentacoes_estoque',
                id_registro=cursor.lastrowid,
                acao='INSERT',
                dados_anteriores={'estoque_atual': estoque_anterior},
                dados_novos={
                    'id_produto': produto_id,
                    'tipo_movimentacao': 'ajuste',
                    'quantidade': quantidade,
                    'estoque_anterior': estoque_anterior,
                    'estoque_novo': novo_valor,
                    'motivo': motivo
                },
                ip=get_client_ip(),
                user_agent=request.headers.get('User-Agent')
            )
            
            # Registrar também atualização do produto
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='produtos',
                id_registro=produto_id,
                acao='UPDATE',
                dados_anteriores={'estoque_atual': estoque_anterior},
                dados_novos={'estoque_atual': novo_valor},
                ip=get_client_ip(),
                user_agent=request.headers.get('User-Agent')
            )
            
            log_action('AJUSTE', 'estoque', produto_id, 
                      f"De {estoque_anterior} para {novo_valor}, Motivo: {motivo}")
            
            return api_response(message='Ajuste aplicado com sucesso')
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
            
    except Exception as e:
        logger.error(f"Erro ao aplicar ajuste: {e}")
        return api_response(error=f"Erro ao aplicar ajuste: {str(e)}", code=500)


@proprietario_bp.route('/api/estoque/historico/<int:produto_id>', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_historico_estoque(produto_id):
    """Retorna histórico de movimentações de um produto"""
    try:
        from config import DatabasePool
        
        limite = request.args.get('limite', 10, type=int)
        
        conn = DatabasePool.get_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                me.id_movimentacao,
                me.tipo_movimentacao,
                me.quantidade,
                me.estoque_anterior,
                me.estoque_novo,
                me.motivo,
                me.data_hora_movimentacao,
                u.nome_completo as usuario
            FROM movimentacoes_estoque me
            LEFT JOIN usuarios u ON me.id_usuario = u.id_usuario
            WHERE me.id_produto = %s
            ORDER BY me.data_hora_movimentacao DESC
            LIMIT %s
        """, (produto_id, limite))
        
        movimentacoes = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        log_action('VIEW', 'historico_estoque', produto_id)
        
        return api_response(data=movimentacoes)
    except Exception as e:
        logger.error(f"Erro ao buscar histórico: {e}")
        return api_response(error="Erro ao buscar histórico", code=500)


@proprietario_bp.route('/api/estoque/vencimento-proximo', methods=['GET'])
@require_login
@require_role('proprietario', 'gerente')
def get_vencimento_proximo():
    """Retorna produtos próximos do vencimento"""
    try:
        from config import DatabasePool
        
        # Buscar produtos perecíveis próximos do vencimento (próximos 7 dias)
        conn = DatabasePool.get_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                p.id_produto,
                p.nome_produto,
                c.nome_categoria,
                p.estoque_atual,
                MIN(me.data_validade) as data_validade,
                DATEDIFF(MIN(me.data_validade), CURDATE()) as dias_para_vencer
            FROM produtos p
            INNER JOIN categorias c ON p.id_categoria = c.id_categoria
            INNER JOIN movimentacoes_estoque me ON p.id_produto = me.id_produto
            WHERE p.perecivel = TRUE
                AND p.ativo = TRUE
                AND me.data_validade IS NOT NULL
                AND me.data_validade >= CURDATE()
                AND DATEDIFF(me.data_validade, CURDATE()) <= 7
                AND me.quantidade > 0
            GROUP BY p.id_produto, p.nome_produto, c.nome_categoria, p.estoque_atual
            ORDER BY dias_para_vencer ASC
            LIMIT 20
        """)
        
        produtos = cursor.fetchall()
        
        # Converter data para string
        for produto in produtos:
            if produto['data_validade']:
                if hasattr(produto['data_validade'], 'isoformat'):
                    produto['data_validade'] = produto['data_validade'].isoformat()
                else:
                    produto['data_validade'] = str(produto['data_validade'])
        
        cursor.close()
        conn.close()
        
        log_action('VIEW', 'vencimento_proximo', details=f"Total: {len(produtos)}")
        
        return api_response(data=produtos)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos próximos do vencimento: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao buscar vencimentos", code=500)


@proprietario_bp.route('/api/estoque/exportar/baixo', methods=['GET'])
@require_login
@require_role('proprietario')
def exportar_estoque_baixo():
    """Exporta produtos com estoque baixo"""
    try:
        from models import ProductModel
        
        # Buscar produtos com estoque baixo
        products = ProductModel.get_low_stock_products(limit=1000)
        
        log_action('EXPORT', 'estoque_baixo', details=f"Total: {len(products)}")
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao exportar estoque baixo: {e}")
        return api_response(error="Erro ao exportar estoque baixo", code=500)


@proprietario_bp.route('/api/upload/imagem', methods=['POST'])
@require_login
@require_role('proprietario', 'gerente')
def upload_image():
    """Faz upload de imagem de produto"""
    import os
    from werkzeug.utils import secure_filename
    
    try:
        if 'imagem' not in request.files:
            return api_response(error="Nenhuma imagem enviada", code=400)
        
        file = request.files['imagem']
        
        if file.filename == '':
            return api_response(error="Nenhuma imagem selecionada", code=400)
        
        # Validar extensão
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
        filename = file.filename.lower()
        if not any(filename.endswith(ext) for ext in allowed_extensions):
            return api_response(error="Formato de imagem inválido. Use: PNG, JPG, GIF ou WEBP", code=400)
        
        # Gerar nome único
        import time
        timestamp = str(int(time.time()))
        secure_name = secure_filename(file.filename)
        extension = secure_name.rsplit('.', 1)[1] if '.' in secure_name else 'jpg'
        new_filename = f"produto_{timestamp}.{extension}"
        
        # Caminho de salvamento
        from flask import current_app
        upload_folder = os.path.join(current_app.root_path, 'static', 'img')
        
        # Criar pasta se não existir
        os.makedirs(upload_folder, exist_ok=True)
        
        # Salvar arquivo
        filepath = os.path.join(upload_folder, new_filename)
        file.save(filepath)
        
        # URL da imagem
        image_url = f"/static/img/{new_filename}"
        
        log_action('UPLOAD', 'imagem', details=new_filename)
        
        return api_response(
            data={'url': image_url, 'filename': new_filename},
            message='Imagem enviada com sucesso'
        )
    except Exception as e:
        logger.error(f"Erro ao fazer upload de imagem: {e}")
        return api_response(error="Erro ao fazer upload da imagem", code=500)


def init_proprietario_routes(app):
    """
    Registra o Blueprint no app Flask
    
    Uso:
        from dashboard_proprietario import init_proprietario_routes
        init_proprietario_routes(app)
    """
    app.register_blueprint(proprietario_bp)
    logger.info("Rotas do proprietário registradas com sucesso")

