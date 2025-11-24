"""
Dashboard Gerente - Rotas e Controllers
Sistema de Controle de Vendas e Estoque - Lanchonete Dona Marta

Este módulo contém todas as rotas e lógica de negócio específicas
para o perfil de gerente do sistema.
"""

from flask import Blueprint, request, jsonify, session, render_template
from functools import wraps
import logging
from datetime import datetime, date

# Imports de Models
from models import (
    UserModel, CategoryModel, ProductModel, SaleModel,
    SupplierModel, PurchaseModel, ReportModel,
    CaixaModel, MovimentacaoEstoqueModel
)

# Imports de Utils
from utils import (
    require_login, require_role, sanitize_input, api_response,
    validate_email, validate_password, validate_user_role,
    validate_required_product_fields, validate_required_category_fields,
    validate_required_supplier_fields, validate_cnpj, validate_phone,
    validate_price, validate_positive_number, validate_date_range,
    format_currency, format_cnpj, format_phone, format_date,
    calculate_percentage_change, get_current_month, get_previous_month
)

logger = logging.getLogger(__name__)

# Criar Blueprint para organizar rotas
gerente_bp = Blueprint('gerente', __name__, url_prefix='/gerente')


# ============================================================================
# DECORATORS E HELPERS
# ============================================================================

def log_action(action: str, entity: str, entity_id: int = None, details: str = None):
    """
    Registra ação do gerente no log
    
    Args:
        action: Ação realizada (CREATE, UPDATE, DELETE, VIEW)
        entity: Entidade afetada (produto, categoria, etc)
        entity_id: ID da entidade
        details: Detalhes adicionais
    """
    try:
        user_id = session.get('user_id')
        user_name = session.get('user_name', 'Desconhecido')
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        log_msg = f"[{timestamp}] {user_name} (ID: {user_id}) - {action} {entity}"
        if entity_id:
            log_msg += f" (ID: {entity_id})"
        if details:
            log_msg += f" - {details}"
        
        logger.info(log_msg)
    except Exception as e:
        logger.error(f"Erro ao registrar log: {e}")


# ============================================================================
# ROTAS DE DASHBOARD E VISUALIZAÇÃO
# ============================================================================

@gerente_bp.route('/', methods=['GET'])
@gerente_bp.route('/dashboard', methods=['GET'])
@require_login
@require_role('gerente')
def dashboard():
    """Renderiza dashboard do gerente"""
    return render_template('dashboard_gerente.html')


@gerente_bp.route('/api/relatorios/resumo', methods=['GET'])
@require_login
@require_role('gerente')
def get_dashboard_summary():
    """Retorna resumo completo do dashboard"""
    try:
        summary = ReportModel.get_dashboard_summary()
        log_action('VIEW', 'resumo_dashboard')
        return api_response(data=summary)
    except Exception as e:
        logger.error(f"Erro ao buscar resumo do dashboard: {e}")
        return api_response(error="Erro ao buscar resumo", code=500)


@gerente_bp.route('/api/relatorios/comparacao-mensal', methods=['GET'])
@require_login
@require_role('gerente')
def get_monthly_comparison():
    """Retorna comparação entre meses"""
    try:
        current_month = get_current_month()
        previous_month = get_previous_month()
        
        comparison = ReportModel.get_monthly_comparison(current_month, previous_month)
        log_action('VIEW', 'comparacao_mensal')
        
        return api_response(data=comparison)
    except Exception as e:
        logger.error(f"Erro ao buscar comparação mensal: {e}")
        return api_response(error="Erro ao buscar comparação", code=500)


# ============================================================================
# GESTÃO DE PRODUTOS
# ============================================================================

@gerente_bp.route('/api/produtos', methods=['GET'])
@require_login
@require_role('gerente')
def list_products():
    """Lista todos os produtos"""
    try:
        active_only = request.args.get('ativos', 'true').lower() == 'true'
        category_id = request.args.get('categoria', type=int)
        
        products = ProductModel.get_all(
            active_only=active_only,
            category_id=category_id
        )
        
        log_action('VIEW', 'produtos', details=f"Total: {len(products)}")
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao listar produtos: {e}")
        return api_response(error="Erro ao listar produtos", code=500)


@gerente_bp.route('/api/produtos/<int:product_id>', methods=['GET'])
@require_login
@require_role('gerente')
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


@gerente_bp.route('/api/produtos', methods=['POST'])
@require_login
@require_role('gerente')
def create_product():
    """Cria novo produto"""
    try:
        data = request.get_json()
        
        # Sanitizar dados
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Validar campos obrigatórios
        is_valid, error = validate_required_product_fields(data)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Criar produto
        product_id = ProductModel.create_product(
            id_categoria=int(data['id_categoria']),
            nome_produto=data['nome_produto'],
            descricao=data.get('descricao'),
            preco_custo=float(data.get('preco_custo', 0)),
            preco_venda=float(data['preco_venda']),
            unidade_medida=data.get('unidade_medida', 'unidade'),
            estoque_minimo=int(data.get('estoque_minimo', 10)),
            estoque_atual=int(data.get('estoque_atual', 0)),
            controla_estoque=data.get('controla_estoque', True),
            perecivel=data.get('perecivel', False),
            dias_validade=int(data['dias_validade']) if data.get('dias_validade') else None,
            codigo_barras=data.get('codigo_barras') if data.get('codigo_barras') else None,
            imagem_url=data.get('imagem_url'),
            destaque=data.get('destaque', False)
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


@gerente_bp.route('/api/produtos/<int:product_id>', methods=['PUT'])
@require_login
@require_role('gerente')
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


@gerente_bp.route('/api/produtos/<int:product_id>', methods=['DELETE'])
@require_login
@require_role('gerente')
def deactivate_product(product_id):
    """Desativa produto (soft delete)"""
    try:
        product = ProductModel.get_by_id(product_id)
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        success = ProductModel.delete_product(product_id)
        
        if success:
            log_action('DELETE', 'produto', product_id, product['nome_produto'])
            return api_response(message='Produto desativado com sucesso')
        else:
            return api_response(error="Erro ao desativar produto", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar produto {product_id}: {e}")
        return api_response(error="Erro ao desativar produto", code=500)


@gerente_bp.route('/api/produtos/<int:product_id>/estoque', methods=['PUT'])
@require_login
@require_role('gerente')
def update_product_stock(product_id):
    """Atualiza estoque do produto"""
    try:
        data = request.get_json()
        
        quantity = int(data.get('quantidade', 0))
        operation = data.get('operacao', 'add')  # add, subtract, set
        
        if quantity <= 0 and operation != 'set':
            return api_response(error="Quantidade deve ser maior que zero", code=400)
        
        success = ProductModel.update_stock(product_id, quantity, operation)
        
        if success:
            log_action('UPDATE', 'estoque_produto', product_id, f"{operation}: {quantity}")
            return api_response(message='Estoque atualizado com sucesso')
        else:
            return api_response(error="Erro ao atualizar estoque", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar estoque do produto {product_id}: {e}")
        return api_response(error="Erro ao atualizar estoque", code=500)


@gerente_bp.route('/api/produtos/buscar', methods=['GET'])
@require_login
@require_role('gerente')
def search_products():
    """Busca produtos por nome ou código"""
    try:
        search_term = request.args.get('q', '').strip()
        
        if len(search_term) < 2:
            return api_response(error="Digite pelo menos 2 caracteres", code=400)
        
        products = ProductModel.search_products(search_term)
        
        log_action('SEARCH', 'produtos', details=f"Termo: {search_term}")
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos: {e}")
        return api_response(error="Erro ao buscar produtos", code=500)


@gerente_bp.route('/api/produtos/statistics', methods=['GET'])
@require_login
@require_role('gerente')
def get_product_statistics():
    """Retorna estatísticas de produtos"""
    try:
        stats = ProductModel.get_product_statistics()
        log_action('VIEW', 'estatisticas_produtos')
        return api_response(data=stats)
    except Exception as e:
        logger.error(f"Erro ao buscar estatísticas: {e}")
        return api_response(error="Erro ao buscar estatísticas", code=500)


# ============================================================================
# GESTÃO DE CATEGORIAS
# ============================================================================

@gerente_bp.route('/api/categorias', methods=['GET'])
@require_login
@require_role('gerente')
def list_categories():
    """Lista todas as categorias"""
    try:
        with_count = request.args.get('com_contagem', 'false').lower() == 'true'
        
        if with_count:
            categories = CategoryModel.get_with_product_count()
        else:
            categories = CategoryModel.get_all()
        
        log_action('VIEW', 'categorias', details=f"Total: {len(categories)}")
        
        return api_response(data=categories)
    except Exception as e:
        logger.error(f"Erro ao listar categorias: {e}")
        return api_response(error="Erro ao listar categorias", code=500)


@gerente_bp.route('/api/categorias/<int:category_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_category(category_id):
    """Busca categoria por ID"""
    try:
        category = CategoryModel.get_by_id(category_id)
        
        if not category:
            return api_response(error="Categoria não encontrada", code=404)
        
        log_action('VIEW', 'categoria', category_id)
        
        return api_response(data=category)
    except Exception as e:
        logger.error(f"Erro ao buscar categoria {category_id}: {e}")
        return api_response(error="Erro ao buscar categoria", code=500)


@gerente_bp.route('/api/categorias', methods=['POST'])
@require_login
@require_role('gerente')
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


@gerente_bp.route('/api/categorias/<int:category_id>', methods=['PUT'])
@require_login
@require_role('gerente')
def update_category(category_id):
    """Atualiza categoria"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Verificar existência
        category = CategoryModel.get_by_id(category_id)
        if not category:
            return api_response(error="Categoria não encontrada", code=404)
        
        # Atualizar
        success = CategoryModel.update_category(category_id, **data)
        
        if success:
            log_action('UPDATE', 'categoria', category_id, data.get('nome_categoria'))
            return api_response(message='Categoria atualizada com sucesso')
        else:
            return api_response(error="Erro ao atualizar categoria", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar categoria {category_id}: {e}")
        return api_response(error="Erro ao atualizar categoria", code=500)


@gerente_bp.route('/api/categorias/<int:category_id>', methods=['DELETE'])
@require_login
@require_role('gerente')
def delete_category(category_id):
    """Desativa categoria (soft delete)"""
    try:
        category = CategoryModel.get_by_id(category_id)
        if not category:
            return api_response(error="Categoria não encontrada", code=404)
        
        success = CategoryModel.delete_category(category_id)
        
        if success:
            log_action('DELETE', 'categoria', category_id, category['nome_categoria'])
            return api_response(message='Categoria desativada com sucesso')
        else:
            return api_response(error="Erro ao desativar categoria", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar categoria {category_id}: {e}")
        return api_response(error="Erro ao desativar categoria", code=500)


# ============================================================================
# GESTÃO DE FORNECEDORES
# ============================================================================

@gerente_bp.route('/api/fornecedores', methods=['GET'])
@require_login
@require_role('gerente')
def list_suppliers():
    """Lista todos os fornecedores"""
    try:
        suppliers = SupplierModel.get_all()
        
        log_action('VIEW', 'fornecedores', details=f"Total: {len(suppliers)}")
        
        return api_response(data=suppliers)
    except Exception as e:
        logger.error(f"Erro ao listar fornecedores: {e}")
        return api_response(error="Erro ao listar fornecedores", code=500)


@gerente_bp.route('/api/fornecedores/<int:supplier_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_supplier(supplier_id):
    """Busca fornecedor por ID"""
    try:
        supplier = SupplierModel.get_by_id(supplier_id)
        
        if not supplier:
            return api_response(error="Fornecedor não encontrado", code=404)
        
        log_action('VIEW', 'fornecedor', supplier_id)
        
        return api_response(data=supplier)
    except Exception as e:
        logger.error(f"Erro ao buscar fornecedor {supplier_id}: {e}")
        return api_response(error="Erro ao buscar fornecedor", code=500)


@gerente_bp.route('/api/fornecedores', methods=['POST'])
@require_login
@require_role('gerente')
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
        
        # Validar CNPJ se fornecido
        if data.get('cnpj'):
            if not validate_cnpj(data['cnpj']):
                return api_response(error="CNPJ inválido", code=400)
        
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


@gerente_bp.route('/api/fornecedores/<int:supplier_id>', methods=['PUT'])
@require_login
@require_role('gerente')
def update_supplier(supplier_id):
    """Atualiza fornecedor"""
    try:
        data = request.get_json()
        
        # Sanitizar
        data = {k: sanitize_input(v) if isinstance(v, str) else v 
                for k, v in data.items()}
        
        # Verificar existência
        supplier = SupplierModel.get_by_id(supplier_id)
        if not supplier:
            return api_response(error="Fornecedor não encontrado", code=404)
        
        # Validar CNPJ se alterado
        if 'cnpj' in data and data['cnpj']:
            if not validate_cnpj(data['cnpj']):
                return api_response(error="CNPJ inválido", code=400)
        
        # Atualizar
        success = SupplierModel.update_supplier(supplier_id, **data)
        
        if success:
            log_action('UPDATE', 'fornecedor', supplier_id, data.get('nome_fornecedor'))
            return api_response(message='Fornecedor atualizado com sucesso')
        else:
            return api_response(error="Erro ao atualizar fornecedor", code=500)
    except Exception as e:
        logger.error(f"Erro ao atualizar fornecedor {supplier_id}: {e}")
        return api_response(error="Erro ao atualizar fornecedor", code=500)


@gerente_bp.route('/api/fornecedores/<int:supplier_id>', methods=['DELETE'])
@require_login
@require_role('gerente')
def delete_supplier(supplier_id):
    """Desativa fornecedor (soft delete)"""
    try:
        supplier = SupplierModel.get_by_id(supplier_id)
        if not supplier:
            return api_response(error="Fornecedor não encontrado", code=404)
        
        success = SupplierModel.delete_supplier(supplier_id)
        
        if success:
            log_action('DELETE', 'fornecedor', supplier_id, supplier['nome_fornecedor'])
            return api_response(message='Fornecedor desativado com sucesso')
        else:
            return api_response(error="Erro ao desativar fornecedor", code=500)
    except Exception as e:
        logger.error(f"Erro ao desativar fornecedor {supplier_id}: {e}")
        return api_response(error="Erro ao desativar fornecedor", code=500)


# ============================================================================
# GESTÃO DE COMPRAS
# ============================================================================

@gerente_bp.route('/api/compras', methods=['GET'])
@require_login
@require_role('gerente')
def list_purchases():
    """Lista compras"""
    try:
        status = request.args.get('status')
        
        purchases = PurchaseModel.get_all(status=status)
        
        log_action('VIEW', 'compras', details=f"Total: {len(purchases)}")
        
        return api_response(data=purchases)
    except Exception as e:
        logger.error(f"Erro ao listar compras: {e}")
        return api_response(error="Erro ao listar compras", code=500)


@gerente_bp.route('/api/compras/<int:purchase_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_purchase(purchase_id):
    """Busca compra por ID"""
    try:
        purchase = PurchaseModel.get_by_id(purchase_id)
        
        if not purchase:
            return api_response(error="Compra não encontrada", code=404)
        
        log_action('VIEW', 'compra', purchase_id)
        
        return api_response(data=purchase)
    except Exception as e:
        logger.error(f"Erro ao buscar compra {purchase_id}: {e}")
        return api_response(error="Erro ao buscar compra", code=500)


# ============================================================================
# GESTÃO DE VENDAS (CONSULTA APENAS)
# ============================================================================

@gerente_bp.route('/api/vendas', methods=['GET'])
@require_login
@require_role('gerente')
def list_sales():
    """Lista vendas por período"""
    try:
        start_date = request.args.get('data_inicio', date.today().isoformat())
        end_date = request.args.get('data_fim', date.today().isoformat())
        
        # Validar datas
        is_valid, error = validate_date_range(start_date, end_date)
        if not is_valid:
            return api_response(error=error, code=400)
        
        sales = SaleModel.get_sales_by_period(start_date, end_date)
        
        log_action('VIEW', 'vendas', details=f"{start_date} a {end_date}")
        
        return api_response(data=sales)
    except Exception as e:
        logger.error(f"Erro ao listar vendas: {e}")
        return api_response(error="Erro ao listar vendas", code=500)


@gerente_bp.route('/api/vendas/<int:sale_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_sale(sale_id):
    """Busca venda por ID"""
    try:
        sale = SaleModel.get_sale_by_id(sale_id)
        
        if not sale:
            return api_response(error="Venda não encontrada", code=404)
        
        log_action('VIEW', 'venda', sale_id)
        
        return api_response(data=sale)
    except Exception as e:
        logger.error(f"Erro ao buscar venda {sale_id}: {e}")
        return api_response(error="Erro ao buscar venda", code=500)


# ============================================================================
# GESTÃO DE CAIXA
# ============================================================================

@gerente_bp.route('/api/caixa/atual', methods=['GET'])
@require_login
@require_role('gerente')
def get_current_caixa():
    """Retorna caixa aberto atualmente"""
    try:
        caixa = CaixaModel.get_current_caixa()
        
        log_action('VIEW', 'caixa_atual')
        
        return api_response(data=caixa)
    except Exception as e:
        logger.error(f"Erro ao buscar caixa atual: {e}")
        return api_response(error="Erro ao buscar caixa", code=500)


@gerente_bp.route('/api/caixa', methods=['GET'])
@require_login
@require_role('gerente')
def list_caixas():
    """Lista histórico de caixas"""
    try:
        limit = request.args.get('limite', 30, type=int)
        
        caixas = CaixaModel.get_all(limit=limit)
        
        log_action('VIEW', 'caixas', details=f"Limite: {limit}")
        
        return api_response(data=caixas)
    except Exception as e:
        logger.error(f"Erro ao listar caixas: {e}")
        return api_response(error="Erro ao listar caixas", code=500)


@gerente_bp.route('/api/caixa/<int:caixa_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_caixa(caixa_id):
    """Busca caixa por ID"""
    try:
        caixa = CaixaModel.get_by_id(caixa_id)
        
        if not caixa:
            return api_response(error="Caixa não encontrado", code=404)
        
        log_action('VIEW', 'caixa', caixa_id)
        
        return api_response(data=caixa)
    except Exception as e:
        logger.error(f"Erro ao buscar caixa {caixa_id}: {e}")
        return api_response(error="Erro ao buscar caixa", code=500)


@gerente_bp.route('/api/caixa/<int:caixa_id>/movimentacoes', methods=['GET'])
@require_login
@require_role('gerente')
def list_caixa_movimentacoes(caixa_id):
    """Lista movimentações de um caixa"""
    try:
        movimentacoes = CaixaModel.get_movimentacoes(caixa_id)
        
        log_action('VIEW', 'movimentacoes_caixa', caixa_id)
        
        return api_response(data=movimentacoes)
    except Exception as e:
        logger.error(f"Erro ao listar movimentações do caixa {caixa_id}: {e}")
        return api_response(error="Erro ao listar movimentações", code=500)


@gerente_bp.route('/api/caixa/abrir', methods=['POST'])
@require_login
@require_role('gerente', 'proprietario')
def open_caixa():
    """Abre novo caixa"""
    try:
        data = request.get_json()
        
        valor_inicial = float(data.get('valor_inicial', 0))
        
        if valor_inicial < 0:
            return api_response(error="Valor inicial não pode ser negativo", code=400)
        
        # Verificar se já existe caixa aberto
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


@gerente_bp.route('/api/caixa/fechar', methods=['POST'])
@require_login
@require_role('gerente', 'proprietario')
def close_caixa():
    """Fecha caixa atual"""
    try:
        data = request.get_json()
        
        valor_informado = float(data.get('valor_informado'))
        observacoes = sanitize_input(data.get('observacoes', ''))
        
        # Buscar caixa aberto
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


@gerente_bp.route('/api/caixa/movimentacao', methods=['POST'])
@require_login
@require_role('gerente')
def add_caixa_movimentacao():
    """Adiciona movimentação ao caixa (sangria ou suprimento)"""
    try:
        data = request.get_json()
        
        # Validar campos obrigatórios
        required_fields = ['tipo', 'valor', 'motivo']
        for field in required_fields:
            if field not in data:
                return api_response(error=f"Campo '{field}' é obrigatório", code=400)
        
        # Validar tipo
        if data['tipo'] not in ['suprimento', 'sangria']:
            return api_response(error="Tipo deve ser 'suprimento' ou 'sangria'", code=400)
        
        # Validar valor
        valor = float(data['valor'])
        if valor <= 0:
            return api_response(error="Valor deve ser maior que zero", code=400)
        
        # Buscar caixa aberto
        caixa = CaixaModel.get_current_caixa()
        if not caixa:
            return api_response(error="Não há caixa aberto", code=400)
        
        # Adicionar movimentação
        user_id = session.get('user_id')
        mov_id = CaixaModel.add_movimentacao(
            id_caixa=caixa['id_caixa'],
            id_usuario=user_id,
            tipo=data['tipo'],
            valor=valor,
            motivo=sanitize_input(data['motivo'])
        )
        
        log_action('CREATE', 'movimentacao_caixa', mov_id, 
                  f"{data['tipo'].upper()} - R$ {valor}")
        
        return api_response(
            data={'id': mov_id},
            message=f"{data['tipo'].capitalize()} registrado com sucesso",
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao adicionar movimentação de caixa: {e}")
        return api_response(error="Erro ao registrar movimentação", code=500)


# ============================================================================
# GESTÃO DE MOVIMENTAÇÕES DE ESTOQUE
# ============================================================================

@gerente_bp.route('/api/movimentacoes-estoque', methods=['GET'])
@require_login
@require_role('gerente')
def list_stock_movements():
    """Lista movimentações de estoque"""
    try:
        limit = request.args.get('limite', 50, type=int)
        tipo = request.args.get('tipo')
        produto_id = request.args.get('produto_id', type=int)
        
        movimentacoes = MovimentacaoEstoqueModel.get_all(
            limit=limit,
            tipo=tipo,
            produto_id=produto_id
        )
        
        log_action('VIEW', 'movimentacoes_estoque', details=f"Total: {len(movimentacoes)}")
        
        return api_response(data=movimentacoes)
    except Exception as e:
        logger.error(f"Erro ao listar movimentações de estoque: {e}")
        return api_response(error="Erro ao listar movimentações", code=500)


@gerente_bp.route('/api/movimentacoes-estoque/produto/<int:product_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_product_stock_movements(product_id):
    """Lista movimentações de um produto específico"""
    try:
        limit = request.args.get('limite', 20, type=int)
        
        movimentacoes = MovimentacaoEstoqueModel.get_by_product(product_id, limit)
        
        log_action('VIEW', 'movimentacoes_produto', product_id)
        
        return api_response(data=movimentacoes)
    except Exception as e:
        logger.error(f"Erro ao listar movimentações do produto {product_id}: {e}")
        return api_response(error="Erro ao listar movimentações", code=500)


@gerente_bp.route('/api/movimentacoes-estoque', methods=['POST'])
@require_login
@require_role('gerente')
def create_stock_movement():
    """Registra movimentação manual de estoque"""
    try:
        data = request.get_json()
        
        # Validar campos obrigatórios
        required_fields = ['id_produto', 'tipo', 'quantidade', 'motivo']
        for field in required_fields:
            if field not in data:
                return api_response(error=f"Campo '{field}' é obrigatório", code=400)
        
        # Validar tipo
        valid_types = ['entrada', 'saida', 'ajuste', 'perda']
        if data['tipo'] not in valid_types:
            return api_response(error=f"Tipo deve ser um de: {', '.join(valid_types)}", code=400)
        
        # Validar quantidade
        quantidade = float(data['quantidade'])
        if quantidade <= 0:
            return api_response(error="Quantidade deve ser maior que zero", code=400)
        
        # Buscar produto para obter estoque atual
        product = ProductModel.get_by_id(int(data['id_produto']))
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        estoque_anterior = product['estoque_atual']
        
        # Calcular novo estoque
        if data['tipo'] in ['entrada', 'ajuste']:
            estoque_novo = estoque_anterior + int(quantidade)
        elif data['tipo'] in ['saida', 'perda']:
            estoque_novo = estoque_anterior - int(quantidade)
            if estoque_novo < 0:
                return api_response(error="Estoque insuficiente", code=400)
        
        # Atualizar estoque do produto
        ProductModel.update_stock(
            product_id=int(data['id_produto']),
            quantity=int(quantidade),
            operation='add' if data['tipo'] in ['entrada', 'ajuste'] else 'subtract'
        )
        
        # Registrar movimentação
        user_id = session.get('user_id')
        mov_id = MovimentacaoEstoqueModel.create_movimentacao(
            id_produto=int(data['id_produto']),
            id_usuario=user_id,
            tipo=data['tipo'],
            quantidade=quantidade,
            estoque_anterior=estoque_anterior,
            estoque_novo=estoque_novo,
            motivo=sanitize_input(data['motivo']),
            numero_documento=data.get('numero_documento'),
            data_validade=data.get('data_validade'),
            custo_unitario=float(data['custo_unitario']) if data.get('custo_unitario') else None,
            valor_total=float(data['valor_total']) if data.get('valor_total') else None
        )
        
        log_action('CREATE', 'movimentacao_estoque', mov_id,
                  f"{data['tipo'].upper()} - Produto {data['id_produto']}")
        
        return api_response(
            data={'id': mov_id, 'estoque_novo': estoque_novo},
            message='Movimentação de estoque registrada com sucesso',
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao registrar movimentação de estoque: {e}")
        return api_response(error="Erro ao registrar movimentação", code=500)


@gerente_bp.route('/api/movimentacoes-estoque/estatisticas', methods=['GET'])
@require_login
@require_role('gerente')
def get_stock_movement_statistics():
    """Retorna estatísticas de movimentações de estoque"""
    try:
        start_date = request.args.get('data_inicio', date.today().isoformat())
        end_date = request.args.get('data_fim', date.today().isoformat())
        
        # Validar datas
        is_valid, error = validate_date_range(start_date, end_date)
        if not is_valid:
            return api_response(error=error, code=400)
        
        stats = MovimentacaoEstoqueModel.get_statistics_by_period(start_date, end_date)
        
        log_action('VIEW', 'estatisticas_movimentacoes', 
                  details=f"{start_date} a {end_date}")
        
        return api_response(data=stats)
    except Exception as e:
        logger.error(f"Erro ao buscar estatísticas de movimentações: {e}")
        return api_response(error="Erro ao buscar estatísticas", code=500)


# ============================================================================
# USUÁRIOS (VISUALIZAÇÃO APENAS - ATENDENTES E COZINHA)
# ============================================================================

@gerente_bp.route('/api/usuarios', methods=['GET'])
@require_login
@require_role('gerente')
def list_users():
    """Lista usuários atendentes e cozinha apenas"""
    try:
        # Gerente só pode ver atendentes e cozinha
        users = UserModel.get_all_users(active_only=True)
        
        # Filtrar apenas atendentes e cozinha
        filtered_users = [
            u for u in users 
            if u.get('cargo') in ['atendente', 'cozinha']
        ]
        
        log_action('VIEW', 'usuarios', details=f"Total: {len(filtered_users)}")
        
        return api_response(data=filtered_users)
    except Exception as e:
        logger.error(f"Erro ao listar usuários: {e}")
        return api_response(error="Erro ao listar usuários", code=500)


@gerente_bp.route('/api/usuarios/<int:user_id>', methods=['GET'])
@require_login
@require_role('gerente')
def get_user(user_id):
    """Busca usuário por ID (apenas atendente/cozinha)"""
    try:
        user = UserModel.get_user_by_id(user_id)
        
        if not user:
            return api_response(error="Usuário não encontrado", code=404)
        
        # Verificar se é atendente ou cozinha
        if user.get('cargo') not in ['atendente', 'cozinha']:
            return api_response(error="Sem permissão para visualizar este usuário", code=403)
        
        log_action('VIEW', 'usuario', user_id)
        
        return api_response(data=user)
    except Exception as e:
        logger.error(f"Erro ao buscar usuário {user_id}: {e}")
        return api_response(error="Erro ao buscar usuário", code=500)


# ============================================================================
# RELATÓRIOS E ANALYTICS
# ============================================================================

@gerente_bp.route('/api/relatorios/vendas', methods=['GET'])
@require_login
@require_role('gerente')
def get_sales_report():
    """Retorna relatório de vendas por período"""
    try:
        start_date = request.args.get('data_inicio', date.today().isoformat())
        end_date = request.args.get('data_fim', date.today().isoformat())
        
        # Validar datas
        is_valid, error = validate_date_range(start_date, end_date)
        if not is_valid:
            return api_response(error=error, code=400)
        
        summary = SaleModel.get_sales_summary_by_period(start_date, end_date)
        
        log_action('VIEW', 'relatorio_vendas', details=f"{start_date} a {end_date}")
        
        return api_response(data=summary)
    except Exception as e:
        logger.error(f"Erro ao gerar relatório de vendas: {e}")
        return api_response(error="Erro ao gerar relatório", code=500)


@gerente_bp.route('/api/relatorios/produtos-mais-vendidos', methods=['GET'])
@require_login
@require_role('gerente')
def get_top_products():
    """Retorna produtos mais vendidos"""
    try:
        start_date = request.args.get('data_inicio', date.today().isoformat())
        end_date = request.args.get('data_fim', date.today().isoformat())
        limit = request.args.get('limite', 10, type=int)
        
        # Validar datas
        is_valid, error = validate_date_range(start_date, end_date)
        if not is_valid:
            return api_response(error=error, code=400)
        
        products = SaleModel.get_top_products_by_period(start_date, end_date, limit)
        
        log_action('VIEW', 'produtos_mais_vendidos')
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos mais vendidos: {e}")
        return api_response(error="Erro ao buscar produtos", code=500)


@gerente_bp.route('/api/relatorios/estoque-baixo', methods=['GET'])
@require_login
@require_role('gerente')
def get_low_stock_report():
    """Retorna relatório de produtos com estoque baixo"""
    try:
        limit = request.args.get('limite', 10, type=int)
        
        products = ProductModel.get_low_stock_products(limit)
        
        log_action('VIEW', 'estoque_baixo')
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos com estoque baixo: {e}")
        return api_response(error="Erro ao buscar relatório", code=500)


# ============================================================================
# UPLOAD DE IMAGEM
# ============================================================================

@gerente_bp.route('/api/upload/imagem', methods=['POST'])
@require_login
@require_role('gerente')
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


# ============================================================================
# REGISTRO DO BLUEPRINT
# ============================================================================

def init_gerente_routes(app):
    """
    Registra o Blueprint no app Flask
    
    Uso:
        from dashboard_gerente import init_gerente_routes
        init_gerente_routes(app)
    """
    app.register_blueprint(gerente_bp)
    logger.info("Rotas do gerente registradas com sucesso")

