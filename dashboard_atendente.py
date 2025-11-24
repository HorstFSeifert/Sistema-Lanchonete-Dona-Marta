"""
Dashboard Atendente - Rotas e Controllers
Sistema de Controle de Vendas e Estoque - Lanchonete Dona Marta

Este módulo contém todas as rotas e lógica de negócio específicas
para o perfil de atendente do sistema (PDV - Ponto de Venda).
"""

from flask import Blueprint, request, jsonify, session, render_template
from functools import wraps
import logging
from datetime import datetime, date
from decimal import Decimal

# Imports de Models
from models import (
    ProductModel, CategoryModel, SaleModel, CaixaModel,
    MovimentacaoEstoqueModel, PedidoModel
)

# Imports de Utils
from utils import (
    require_login, require_role, sanitize_input, api_response,
    validate_cpf, validate_sale_payment_method, validate_sale_items,
    validate_price, validate_positive_number,
    format_currency, format_date, format_datetime,
    log_audit, get_client_ip, get_user_agent
)

logger = logging.getLogger(__name__)

# Criar Blueprint para organizar rotas
atendente_bp = Blueprint('atendente', __name__, url_prefix='/atendente')


# ============================================================================
# DECORATORS E HELPERS
# ============================================================================

def log_action(action: str, entity: str, entity_id: int = None, details: str = None):
    """
    Registra ação do atendente no log
    
    Args:
        action: Ação realizada (CREATE, UPDATE, DELETE, VIEW, PAYMENT, etc)
        entity: Entidade afetada (venda, produto, caixa, etc)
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
# DASHBOARD E VISUALIZAÇÃO
# ============================================================================

@atendente_bp.route('/', methods=['GET'])
@atendente_bp.route('/dashboard', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def dashboard():
    """Renderiza dashboard do atendente (PDV)"""
    return render_template('dashboard_atendente.html')


@atendente_bp.route('/api/dashboard/metricas', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_dashboard_metrics():
    """Retorna métricas do turno do atendente"""
    try:
        user_id = session.get('user_id')
        
        # Métricas do dia
        metrics = SaleModel.get_today_metrics()
        
        # Vendas abertas do atendente
        open_sales = SaleModel.get_open_sales(id_usuario=user_id)
        
        # Caixa atual
        caixa_atual = CaixaModel.get_current_caixa()
        
        # Produtos com estoque baixo
        low_stock = ProductModel.get_low_stock_products(limit=5)
        
        result = {
            'metrics': metrics,
            'vendas_abertas': len(open_sales),
            'caixa_status': caixa_atual['status_caixa'] if caixa_atual else 'fechado',
            'produtos_estoque_baixo': len(low_stock)
        }
        
        log_action('VIEW', 'dashboard_metricas')
        
        return api_response(data=result)
    except Exception as e:
        logger.error(f"Erro ao buscar métricas do dashboard: {e}")
        return api_response(error="Erro ao buscar métricas", code=500)


# ============================================================================
# PRODUTOS - CONSULTA PARA VENDA
# ============================================================================

@atendente_bp.route('/api/produtos', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def list_products():
    """Lista produtos ativos (para seleção em vendas)"""
    try:
        category_id = request.args.get('categoria', type=int)
        
        products = ProductModel.get_all(
            active_only=True,
            category_id=category_id
        )
        
        log_action('VIEW', 'produtos_venda', details=f"Total: {len(products)}")
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao listar produtos: {e}")
        return api_response(error="Erro ao listar produtos", code=500)


@atendente_bp.route('/api/produtos/<int:product_id>', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_product(product_id):
    """Busca produto por ID"""
    try:
        product = ProductModel.get_by_id(product_id)
        
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        return api_response(data=product)
    except Exception as e:
        logger.error(f"Erro ao buscar produto {product_id}: {e}")
        return api_response(error="Erro ao buscar produto", code=500)


@atendente_bp.route('/api/produtos/buscar', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def search_products():
    """Busca rápida de produtos (para PDV)"""
    try:
        search_term = request.args.get('q', '').strip()
        
        if len(search_term) < 2:
            return api_response(error="Digite pelo menos 2 caracteres", code=400)
        
        products = ProductModel.search_products(search_term)
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos: {e}")
        return api_response(error="Erro ao buscar produtos", code=500)


@atendente_bp.route('/api/categorias', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def list_categories():
    """Lista categorias ativas"""
    try:
        categories = CategoryModel.get_all(active_only=True)
        return api_response(data=categories)
    except Exception as e:
        logger.error(f"Erro ao listar categorias: {e}")
        return api_response(error="Erro ao listar categorias", code=500)


# ============================================================================
# GESTÃO DE VENDAS - CORE DO PDV
# ============================================================================

@atendente_bp.route('/api/vendas', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def create_sale():
    """Cria nova venda (carrinho vazio)"""
    try:
        data = request.get_json() or {}
        
        user_id = session.get('user_id')
        
        # Sanitizar dados opcionais
        nome_cliente = sanitize_input(data.get('nome_cliente')) if data.get('nome_cliente') else None
        cpf_cliente = sanitize_input(data.get('cpf_cliente')) if data.get('cpf_cliente') else None
        observacoes = sanitize_input(data.get('observacoes')) if data.get('observacoes') else None
        forma_pagamento = data.get('forma_pagamento', 'dinheiro')
        
        # Validar CPF se fornecido
        if cpf_cliente and not validate_cpf(cpf_cliente):
            return api_response(error="CPF inválido", code=400)
        
        # Validar forma de pagamento
        is_valid, error = validate_sale_payment_method(forma_pagamento)
        if not is_valid:
            return api_response(error=error, code=400)
        
        # Criar venda
        try:
            sale_id = SaleModel.create_sale(
                id_usuario=user_id,
                forma_pagamento=forma_pagamento,
                nome_cliente=nome_cliente,
                cpf_cliente=cpf_cliente,
                observacoes=observacoes
            )
        except Exception as e:
            error_msg = str(e)
            if '1062' in error_msg and 'numero_venda' in error_msg:
                logger.error(f"Erro de número de venda duplicado. Execute o script fix_vendas.sql para corrigir!")
                return api_response(
                    error="Erro ao gerar número da venda. Por favor, atualize a página e tente novamente.",
                    code=500
                )
            raise
        
        # NOTA: Pedido será criado automaticamente pelo trigger quando primeiro item for adicionado
        # Não criamos pedido aqui porque venda pode ser criada sem itens
        
        # Log de auditoria
        log_audit(
            id_usuario=user_id,
            tabela='vendas',
            id_registro=sale_id,
            acao='INSERT',
            dados_novos={
                'forma_pagamento': forma_pagamento,
                'nome_cliente': nome_cliente,
                'cpf_cliente': cpf_cliente
            },
            ip=get_client_ip(),
            user_agent=get_user_agent()
        )
        
        log_action('CREATE', 'venda', sale_id, f"Forma: {forma_pagamento}")
        
        return api_response(
            data={'id': sale_id},
            message='Venda criada com sucesso',
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao criar venda: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error=f"Erro ao criar venda: {str(e)}", code=500)


@atendente_bp.route('/api/vendas/<int:sale_id>', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_sale(sale_id):
    """Busca venda por ID com todos os itens"""
    try:
        sale = SaleModel.get_sale_by_id(sale_id)
        
        if not sale:
            return api_response(error="Venda não encontrada", code=404)
        
        # Buscar itens da venda (já inclui status_preparo)
        items = SaleModel.get_sale_items(sale_id)
        
        # Garantir que todos os itens tenham status_preparo (default 'pendente' se não tiver)
        for item in items:
            if 'status_preparo' not in item or item['status_preparo'] is None:
                item['status_preparo'] = 'pendente'
        
        sale['itens'] = items
        
        # Adicionar resumo de status de preparo
        sale['resumo_preparo'] = {
            'pendentes': len([i for i in items if i.get('status_preparo') == 'pendente']),
            'em_preparo': len([i for i in items if i.get('status_preparo') == 'em_preparo']),
            'prontos': len([i for i in items if i.get('status_preparo') == 'pronto']),
            'entregues': len([i for i in items if i.get('status_preparo') == 'entregue'])
        }
        
        return api_response(data=sale)
    except Exception as e:
        logger.error(f"Erro ao buscar venda {sale_id}: {e}")
        return api_response(error="Erro ao buscar venda", code=500)


@atendente_bp.route('/api/vendas/abertas', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_open_sales():
    """Retorna vendas abertas do atendente"""
    try:
        user_id = session.get('user_id')
        only_mine = request.args.get('minhas', 'true').lower() == 'true'
        
        if only_mine:
            sales = SaleModel.get_open_sales(id_usuario=user_id)
        else:
            # Gerente/proprietário pode ver todas
            if session.get('user_role') in ['gerente', 'proprietario']:
                sales = SaleModel.get_open_sales()
            else:
                sales = SaleModel.get_open_sales(id_usuario=user_id)
        
        log_action('VIEW', 'vendas_abertas', details=f"Total: {len(sales)}")
        
        return api_response(data=sales)
    except Exception as e:
        logger.error(f"Erro ao buscar vendas abertas: {e}")
        return api_response(error="Erro ao buscar vendas", code=500)


@atendente_bp.route('/api/vendas/<int:sale_id>/itens', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def add_sale_item(sale_id):
    """Adiciona item à venda"""
    try:
        data = request.get_json()
        
        # Validar campos obrigatórios
        required_fields = ['id_produto', 'quantidade', 'preco_unitario']
        for field in required_fields:
            if field not in data:
                return api_response(error=f"Campo '{field}' é obrigatório", code=400)
        
        # Validar valores
        quantidade = float(data['quantidade'])
        preco_unitario = float(data['preco_unitario'])
        
        if quantidade <= 0:
            return api_response(error="Quantidade deve ser maior que zero", code=400)
        
        if preco_unitario < 0:
            return api_response(error="Preço inválido", code=400)
        
        # Verificar se produto existe e tem estoque
        product = ProductModel.get_by_id(int(data['id_produto']))
        if not product:
            return api_response(error="Produto não encontrado", code=404)
        
        if not product['ativo']:
            return api_response(error="Produto inativo", code=400)
        
        if product['controla_estoque'] and product['estoque_atual'] < quantidade:
            return api_response(error=f"Estoque insuficiente. Disponível: {product['estoque_atual']}", code=400)
        
        # Adicionar item à venda (automaticamente envia para cozinha com status 'pendente')
        item_id = SaleModel.add_item(
            id_venda=sale_id,
            id_produto=int(data['id_produto']),
            quantidade=quantidade,
            preco_unitario=preco_unitario,
            desconto_item=float(data.get('desconto_item', 0)),
            observacoes=sanitize_input(data.get('observacoes'))
        )
        
        # Verificar se o item foi criado corretamente com status_preparo
        from models import BaseModel
        check_query = "SELECT id_item_venda, status_preparo FROM itens_venda WHERE id_item_venda = %s"
        item_check = BaseModel.execute_query(check_query, (item_id,), fetch_one=True)
        if item_check:
            logger.info(f"✅ Item {item_id} criado com status_preparo = '{item_check.get('status_preparo')}'")
        else:
            logger.warning(f"⚠️ Item {item_id} não encontrado após criação!")
        
        # GARANTIR que pedido foi criado (trigger deve criar, mas garantimos aqui)
        # O trigger trg_itens_venda_after_insert_criar_pedido deve criar automaticamente,
        # mas verificamos e criamos se necessário para garantir consistência
        try:
            pedido_id = PedidoModel.garantir_pedido_criado(sale_id, session.get('user_id'))
            if pedido_id:
                logger.info(f"✅ Pedido {pedido_id} garantido para venda {sale_id}")
            else:
                logger.warning(f"⚠️ Não foi possível garantir pedido para venda {sale_id}")
        except Exception as e:
            logger.error(f"Erro ao garantir pedido: {e}")
            # Não falhar a operação se pedido não for criado (trigger deve criar)
        
        # Recalcular totais da venda
        SaleModel.update_sale_totals(sale_id)
        
        # Log de auditoria
        log_audit(
            id_usuario=session.get('user_id'),
            tabela='itens_venda',
            id_registro=item_id,
            acao='INSERT',
            dados_novos={
                'id_venda': sale_id,
                'id_produto': data['id_produto'],
                'quantidade': quantidade,
                'preco_unitario': preco_unitario,
                'status_preparo': 'pendente'  # Item enviado para cozinha
            },
            ip=get_client_ip(),
            user_agent=get_user_agent()
        )
        
        log_action('ADD_ITEM', 'venda', sale_id, 
                  f"Produto {product['nome_produto']} - Enviado para cozinha (Item ID: {item_id})")
        
        # Buscar informações do pedido criado
        pedido_info = None
        try:
            pedido = PedidoModel.get_pedido_by_venda(sale_id)
            if pedido:
                pedido_info = {
                    'id_pedido': pedido['id_pedido'],
                    'numero_pedido': pedido['numero_pedido']
                }
        except Exception as e:
            logger.warning(f"Erro ao buscar pedido: {e}")
        
        return api_response(
            data={
                'id': item_id,
                'status_preparo': item_check.get('status_preparo') if item_check else 'pendente',
                'enviado_cozinha': True,
                'pedido': pedido_info
            },
            message='Item adicionado e enviado para cozinha!',
            code=201
        )
    except Exception as e:
        logger.error(f"Erro ao adicionar item à venda {sale_id}: {e}")
        return api_response(error="Erro ao adicionar item", code=500)


@atendente_bp.route('/api/vendas/<int:sale_id>/itens/<int:item_id>', methods=['DELETE'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def remove_sale_item(sale_id, item_id):
    """Remove item da venda"""
    try:
        # Verificar se item pertence à venda
        items = SaleModel.get_sale_items(sale_id)
        item = next((i for i in items if i['id_item_venda'] == item_id), None)
        
        if not item:
            return api_response(error="Item não encontrado nesta venda", code=404)
        
        # Remover item (CASCADE na FK de itens_pedido remove automaticamente o item_pedido)
        success = SaleModel.remove_item(item_id)
        
        if success:
            # Recalcular totais
            SaleModel.update_sale_totals(sale_id)
            
            # Log de auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='itens_venda',
                id_registro=item_id,
                acao='DELETE',
                dados_anteriores={
                    'id_produto': item['id_produto'],
                    'quantidade': float(item['quantidade']),
                    'subtotal': float(item['subtotal_item'])
                },
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('REMOVE_ITEM', 'venda', sale_id, f"Item {item_id} removido (pedido atualizado automaticamente)")
            
            return api_response(message='Item removido com sucesso')
        else:
            return api_response(error="Erro ao remover item", code=500)
    except Exception as e:
        logger.error(f"Erro ao remover item {item_id} da venda {sale_id}: {e}")
        return api_response(error="Erro ao remover item", code=500)


@atendente_bp.route('/api/vendas/<int:sale_id>/desconto', methods=['PUT'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def apply_sale_discount(sale_id):
    """Aplica desconto na venda"""
    try:
        data = request.get_json()
        
        desconto = float(data.get('desconto', 0))
        
        if desconto < 0:
            return api_response(error="Desconto não pode ser negativo", code=400)
        
        # Buscar venda para validar
        sale = SaleModel.get_sale_by_id(sale_id)
        if not sale:
            return api_response(error="Venda não encontrada", code=404)
        
        if sale['status_venda'] != 'aberta':
            return api_response(error="Apenas vendas abertas podem receber desconto", code=400)
        
        # Verificar se desconto não ultrapassa o subtotal
        if desconto > float(sale['subtotal']):
            return api_response(error="Desconto não pode ser maior que o subtotal", code=400)
        
        # Aplicar desconto
        success = SaleModel.apply_discount(sale_id, desconto)
        
        if success:
            # Log de auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='vendas',
                id_registro=sale_id,
                acao='UPDATE',
                dados_anteriores={'desconto': float(sale['desconto'])},
                dados_novos={'desconto': desconto},
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('APPLY_DISCOUNT', 'venda', sale_id, f"R$ {desconto}")
            
            return api_response(message='Desconto aplicado com sucesso')
        else:
            return api_response(error="Erro ao aplicar desconto", code=500)
    except Exception as e:
        logger.error(f"Erro ao aplicar desconto na venda {sale_id}: {e}")
        return api_response(error="Erro ao aplicar desconto", code=500)


# ============================================================================
# FINALIZAÇÃO DE VENDA E PAGAMENTO
# ============================================================================

@atendente_bp.route('/api/vendas/<int:sale_id>/preparar-pagamento', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def prepare_payment(sale_id):
    """
    PASSO 1: Prepara pagamento e valida venda (NÃO finaliza ainda)
    Retorna QR Code PIX ou confirmação para dinheiro/cartão
    """
    try:
        data = request.get_json() or {}
        
        # Buscar venda
        sale = SaleModel.get_sale_by_id(sale_id)
        if not sale:
            return api_response(error="Venda não encontrada", code=404)
        
        if sale['status_venda'] != 'aberta':
            return api_response(error="Venda já foi finalizada ou cancelada", code=400)
        
        # Verificar se tem itens
        items = SaleModel.get_sale_items(sale_id)
        if len(items) == 0:
            return api_response(error="Venda sem itens", code=400)
        
        # Verificar se há caixa aberto
        caixa = CaixaModel.get_current_caixa()
        if not caixa:
            return api_response(error="Não há caixa aberto. Abra o caixa antes de finalizar vendas", code=400)
        
        # Validar estoque de todos os itens antes de finalizar
        for item in items:
            product = ProductModel.get_by_id(item['id_produto'])
            if product and product['controla_estoque']:
                if product['estoque_atual'] < float(item['quantidade']):
                    return api_response(
                        error=f"Estoque insuficiente para {item['nome_produto_snapshot']}. Disponível: {product['estoque_atual']}",
                        code=400
                    )
        
        # Processar pagamento conforme forma de pagamento
        forma_pagamento = data.get('forma_pagamento', sale['forma_pagamento'])
        payment_result = None
        
        if forma_pagamento == 'pix':
            # IMPORTANTE: Gerar QR Code PIX real do Mercado Pago
            payment_result = process_pix_payment(sale_id, float(sale['valor_total']), data)
            if not payment_result.get('success'):
                return api_response(error=payment_result.get('error', 'Erro ao gerar PIX'), code=400)
            
            # Retornar QR Code para exibição (NÃO FINALIZA AINDA)
            return api_response(
                data={
                    'payment_method': 'pix',
                    'payment_id': payment_result.get('payment_id'),
                    'qr_code': payment_result.get('qr_code'),
                    'qr_code_base64': payment_result.get('qr_code_base64'),
                    'requires_confirmation': True
                },
                message='QR Code gerado. Aguardando pagamento...'
            )
        
        elif forma_pagamento in ['credito', 'debito']:
            # Cartão: Confirmar MANUALMENTE após usar maquininha
            return api_response(
                data={
                    'payment_method': forma_pagamento,
                    'requires_confirmation': True,
                    'message': 'Use a maquininha para processar o pagamento. Clique em CONFIRMAR após aprovação.'
                },
                message='Aguardando confirmação do pagamento na maquininha...'
            )
        
        elif forma_pagamento == 'dinheiro':
            # Dinheiro: Confirmar MANUALMENTE após receber
            return api_response(
                data={
                    'payment_method': 'dinheiro',
                    'requires_confirmation': True,
                    'valor_total': float(sale['valor_total']),
                    'message': 'Receba o dinheiro do cliente. Clique em CONFIRMAR após receber.'
                },
                message='Aguardando confirmação do recebimento...'
            )
        
        else:
            # Vale ou outras formas
            return api_response(
                data={
                    'payment_method': forma_pagamento,
                    'requires_confirmation': True
                },
                message='Clique em CONFIRMAR para finalizar a venda'
            )
        
    except Exception as e:
        logger.error(f"Erro ao preparar pagamento {sale_id}: {e}")
        return api_response(error=f"Erro ao preparar pagamento: {str(e)}", code=500)


@atendente_bp.route('/api/vendas/<int:sale_id>/confirmar-pagamento', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def confirm_payment(sale_id):
    """
    PASSO 2: CONFIRMA pagamento e FINALIZA venda
    Só deve ser chamado APÓS confirmação manual ou aprovação do pagamento PIX
    """
    try:
        data = request.get_json() or {}
        
        # Buscar venda
        sale = SaleModel.get_sale_by_id(sale_id)
        if not sale:
            return api_response(error="Venda não encontrada", code=404)
        
        if sale['status_venda'] != 'aberta':
            return api_response(error="Venda já foi finalizada ou cancelada", code=400)
        
        # Atualizar forma de pagamento se fornecida
        forma_pagamento = data.get('forma_pagamento', sale['forma_pagamento'])
        if forma_pagamento != sale['forma_pagamento']:
            from models import BaseModel
            BaseModel.execute_query(
                "UPDATE vendas SET forma_pagamento = %s WHERE id_venda = %s",
                (forma_pagamento, sale_id),
                fetch_all=False
            )
        
        # FINALIZAR VENDA (dispara triggers de estoque e caixa automaticamente)
        success = SaleModel.finalize_sale(sale_id)
        
        if success:
            # Buscar número da venda gerado pelo trigger
            sale_updated = SaleModel.get_sale_by_id(sale_id)
            
            # Log de auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='vendas',
                id_registro=sale_id,
                acao='UPDATE',
                dados_anteriores={'status_venda': 'aberta'},
                dados_novos={
                    'status_venda': 'finalizada',
                    'forma_pagamento': forma_pagamento,
                    'valor_total': float(sale['valor_total']),
                    'payment_confirmed': True
                },
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('FINALIZE', 'venda', sale_id, 
                      f"{sale_updated['numero_venda']} - R$ {sale['valor_total']}")
            
            return api_response(
                data={
                    'numero_venda': sale_updated['numero_venda'],
                    'valor_total': float(sale['valor_total']),
                    'forma_pagamento': forma_pagamento
                },
                message='✅ Pagamento confirmado! Venda finalizada com sucesso!'
            )
        else:
            return api_response(error="Erro ao finalizar venda", code=500)
    except Exception as e:
        logger.error(f"Erro ao confirmar pagamento {sale_id}: {e}")
        return api_response(error=f"Erro ao confirmar pagamento: {str(e)}", code=500)


@atendente_bp.route('/api/vendas/<int:sale_id>/cancelar', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def cancel_sale(sale_id):
    """Cancela venda (requer motivo)"""
    try:
        data = request.get_json()
        
        motivo = sanitize_input(data.get('motivo', '').strip())
        if not motivo:
            return api_response(error="Motivo do cancelamento é obrigatório", code=400)
        
        # Buscar venda
        sale = SaleModel.get_sale_by_id(sale_id)
        if not sale:
            return api_response(error="Venda não encontrada", code=404)
        
        if sale['status_venda'] == 'cancelada':
            return api_response(error="Venda já está cancelada", code=400)
        
        # Apenas gerente/proprietário pode cancelar venda finalizada
        if sale['status_venda'] == 'finalizada':
            if session.get('user_role') not in ['gerente', 'proprietario']:
                return api_response(error="Apenas gerente ou proprietário pode cancelar venda finalizada", code=403)
        
        # Cancelar venda
        success = SaleModel.cancel_sale(sale_id, motivo)
        
        if success:
            # Log de auditoria
            log_audit(
                id_usuario=session.get('user_id'),
                tabela='vendas',
                id_registro=sale_id,
                acao='UPDATE',
                dados_anteriores={'status_venda': sale['status_venda']},
                dados_novos={
                    'status_venda': 'cancelada',
                    'motivo_cancelamento': motivo
                },
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('CANCEL', 'venda', sale_id, motivo)
            
            return api_response(message='Venda cancelada com sucesso')
        else:
            return api_response(error="Erro ao cancelar venda", code=500)
    except Exception as e:
        logger.error(f"Erro ao cancelar venda {sale_id}: {e}")
        return api_response(error="Erro ao cancelar venda", code=500)


# ============================================================================
# INTEGRAÇÃO COM MERCADO PAGO
# ============================================================================

def process_pix_payment(sale_id: int, valor: float, payment_data: dict) -> dict:
    """
    Gera QR Code PIX usando Mercado Pago API REAL
    
    Args:
        sale_id: ID da venda
        valor: Valor total da venda
        payment_data: Dados do pagamento (nome, cpf, email)
    
    Returns:
        Dict com success, qr_code, qr_code_base64, payment_id
    """
    try:
        import os
        import requests
        
        access_token = os.getenv('MERCADOPAGO_ACCESS_TOKEN')
        
        if not access_token or not access_token.startswith('TEST-') and not access_token.startswith('APP_USR-'):
            logger.warning("MERCADOPAGO_ACCESS_TOKEN não configurado corretamente")
            return {
                'success': False,
                'error': 'Credenciais do Mercado Pago não configuradas. Configure o ACCESS_TOKEN no arquivo .env'
            }
        
        # Usar API REST do Mercado Pago (mais confiável que SDK)
        url = "https://api.mercadopago.com/v1/payments"
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        # Sanitizar CPF
        cpf = payment_data.get('cpf', '') or ''
        cpf_limpo = cpf.replace('.', '').replace('-', '').replace('/', '').strip() if cpf else '00000000000'
        
        # Garantir que CPF tenha 11 dígitos
        if len(cpf_limpo) != 11:
            cpf_limpo = '00000000000'
        
        payload = {
            "transaction_amount": float(valor),
            "description": f"Venda #{sale_id} - Lanchonete Dona Marta",
            "payment_method_id": "pix",
            "payer": {
                "email": payment_data.get('email', 'cliente@lanchonete.com.br'),
                "first_name": payment_data.get('nome', 'Cliente')[:50],  # Mercado Pago limita a 50 caracteres
                "identification": {
                    "type": "CPF",
                    "number": cpf_limpo
                }
            }
        }
        
        logger.info(f"Gerando PIX para venda {sale_id}, valor: R$ {valor}")
        
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        
        if response.status_code == 201:
            payment = response.json()
            
            qr_code_data = payment.get('point_of_interaction', {}).get('transaction_data', {})
            
            return {
                'success': True,
                'payment_id': payment['id'],
                'qr_code': qr_code_data.get('qr_code', ''),
                'qr_code_base64': qr_code_data.get('qr_code_base64', ''),
                'ticket_url': qr_code_data.get('ticket_url', ''),
                'status': payment['status'],
                'mode': 'production'
            }
        else:
            error_detail = response.json() if response.text else {}
            logger.error(f"Erro ao gerar PIX: {response.status_code} - {error_detail}")
            return {
                'success': False,
                'error': f"Erro ao gerar PIX no Mercado Pago: {error_detail.get('message', 'Erro desconhecido')}"
            }
        
    except requests.exceptions.Timeout:
        logger.error("Timeout ao conectar com Mercado Pago")
        return {
            'success': False,
            'error': 'Timeout ao conectar com Mercado Pago. Tente novamente.'
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"Erro de conexão com Mercado Pago: {e}")
        return {
            'success': False,
            'error': f'Erro de conexão: {str(e)}'
        }
    except Exception as e:
        logger.error(f"Erro ao processar pagamento PIX: {e}")
        return {
            'success': False,
            'error': f"Erro ao processar pagamento: {str(e)}"
        }


@atendente_bp.route('/api/vendas/<int:sale_id>/verificar-pix', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def check_pix_payment(sale_id):
    """Verifica se pagamento PIX foi aprovado no Mercado Pago"""
    try:
        payment_id = request.args.get('payment_id')
        
        if not payment_id:
            return api_response(error="payment_id é obrigatório", code=400)
        
        import os
        import requests
        
        access_token = os.getenv('MERCADOPAGO_ACCESS_TOKEN')
        
        if not access_token:
            return api_response(error="Credenciais não configuradas", code=500)
        
        # Consultar status do pagamento
        url = f"https://api.mercadopago.com/v1/payments/{payment_id}"
        headers = {"Authorization": f"Bearer {access_token}"}
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            payment = response.json()
            
            return api_response(data={
                'status': payment['status'],
                'status_detail': payment['status_detail'],
                'approved': payment['status'] == 'approved'
            })
        else:
            return api_response(error="Erro ao verificar pagamento", code=500)
        
    except Exception as e:
        logger.error(f"Erro ao verificar PIX: {e}")
        return api_response(error="Erro ao verificar pagamento", code=500)




# ============================================================================
# GESTÃO DE CAIXA
# ============================================================================

@atendente_bp.route('/api/caixa/atual', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_current_caixa():
    """Retorna status do caixa atual"""
    try:
        caixa = CaixaModel.get_current_caixa()
        
        log_action('VIEW', 'caixa_atual')
        
        return api_response(data=caixa)
    except Exception as e:
        logger.error(f"Erro ao buscar caixa atual: {e}")
        return api_response(error="Erro ao buscar caixa", code=500)


@atendente_bp.route('/api/caixa/abrir', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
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
                error=f"Já existe um caixa aberto (ID: {caixa_atual['id_caixa']}). Feche-o antes de abrir um novo.",
                code=400
            )
        
        # Abrir caixa
        user_id = session.get('user_id')
        caixa_id = CaixaModel.open_caixa(user_id, valor_inicial)
        
        # Log de auditoria
        log_audit(
            id_usuario=user_id,
            tabela='caixa',
            id_registro=caixa_id,
            acao='INSERT',
            dados_novos={
                'valor_inicial': valor_inicial,
                'status_caixa': 'aberto'
            },
            ip=get_client_ip(),
            user_agent=get_user_agent()
        )
        
        log_action('OPEN', 'caixa', caixa_id, f"Valor inicial: R$ {valor_inicial}")
        
        return api_response(
            data={'id': caixa_id},
            message='Caixa aberto com sucesso!',
            code=201
        )
    except Exception as e:
        error_msg = str(e)
        if 'Já existe um caixa aberto' in error_msg:
            return api_response(error=error_msg, code=400)
        logger.error(f"Erro ao abrir caixa: {e}")
        return api_response(error="Erro ao abrir caixa", code=500)


@atendente_bp.route('/api/caixa/fechar', methods=['POST'])
@require_login
@require_role('gerente', 'proprietario')  # Apenas gerente/proprietário pode fechar
def close_caixa():
    """Fecha caixa atual"""
    try:
        data = request.get_json()
        
        valor_informado = float(data.get('valor_informado'))
        observacoes = sanitize_input(data.get('observacoes', ''))
        
        if valor_informado < 0:
            return api_response(error="Valor informado inválido", code=400)
        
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
            # Calcular diferença
            diferenca = valor_informado - float(caixa['valor_esperado'])
            
            # Log de auditoria
            log_audit(
                id_usuario=user_id,
                tabela='caixa',
                id_registro=caixa['id_caixa'],
                acao='UPDATE',
                dados_anteriores={'status_caixa': 'aberto'},
                dados_novos={
                    'status_caixa': 'fechado',
                    'valor_informado': valor_informado,
                    'diferenca': diferenca,
                    'observacoes': observacoes
                },
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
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


@atendente_bp.route('/api/caixa/movimentacao', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def add_caixa_movement():
    """Registra sangria ou suprimento (se permitido)"""
    try:
        data = request.get_json()
        
        # Validar campos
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
        
        # Registrar movimentação
        user_id = session.get('user_id')
        mov_id = CaixaModel.add_movimentacao(
            id_caixa=caixa['id_caixa'],
            id_usuario=user_id,
            tipo=data['tipo'],
            valor=valor,
            motivo=sanitize_input(data['motivo'])
        )
        
        # Log de auditoria
        log_audit(
            id_usuario=user_id,
            tabela='movimentacoes_caixa',
            id_registro=mov_id,
            acao='INSERT',
            dados_novos={
                'id_caixa': caixa['id_caixa'],
                'tipo': data['tipo'],
                'valor': valor,
                'motivo': data['motivo']
            },
            ip=get_client_ip(),
            user_agent=get_user_agent()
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
# RELATÓRIOS OPERACIONAIS DO ATENDENTE
# ============================================================================

@atendente_bp.route('/api/relatorios/minhas-vendas', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_my_sales_report():
    """Retorna vendas do atendente logado"""
    try:
        user_id = session.get('user_id')
        start_date = request.args.get('data_inicio', date.today().isoformat())
        end_date = request.args.get('data_fim', date.today().isoformat())
        
        # Buscar vendas do usuário
        from models import BaseModel
        query = """
            SELECT v.id_venda, v.numero_venda, v.data_hora_venda,
                   v.valor_total, v.forma_pagamento, v.status_venda,
                   v.nome_cliente,
                   (SELECT COUNT(*) FROM itens_venda WHERE id_venda = v.id_venda) as total_itens
            FROM vendas v
            WHERE v.id_usuario = %s
                AND DATE(v.data_hora_venda) BETWEEN %s AND %s
            ORDER BY v.data_hora_venda DESC
        """
        
        sales = BaseModel.execute_query(query, (user_id, start_date, end_date), fetch_all=True) or []
        
        # Calcular totais
        total_vendas = len(sales)
        faturamento_total = sum(float(s['valor_total']) for s in sales if s['status_venda'] == 'finalizada')
        
        result = {
            'vendas': sales,
            'total_vendas': total_vendas,
            'faturamento_total': faturamento_total,
            'periodo': f"{start_date} a {end_date}"
        }
        
        log_action('VIEW', 'minhas_vendas', details=f"{start_date} a {end_date}")
        
        return api_response(data=result)
    except Exception as e:
        logger.error(f"Erro ao gerar relatório de vendas: {e}")
        return api_response(error="Erro ao gerar relatório", code=500)


@atendente_bp.route('/api/relatorios/produtos-mais-vendidos-hoje', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_top_products_today():
    """Retorna produtos mais vendidos hoje"""
    try:
        today = date.today().isoformat()
        
        products = SaleModel.get_top_products_by_period(today, today, limit=10)
        
        log_action('VIEW', 'top_products_today')
        
        return api_response(data=products)
    except Exception as e:
        logger.error(f"Erro ao buscar produtos mais vendidos: {e}")
        return api_response(error="Erro ao buscar produtos", code=500)


@atendente_bp.route('/api/relatorios/ultimas-vendas', methods=['GET'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')
def get_last_sales():
    """Retorna últimas 10 vendas finalizadas do sistema (todas, não apenas do usuário)"""
    try:
        from models import BaseModel
        query = """
            SELECT v.id_venda, v.numero_venda, v.data_hora_venda,
                   v.valor_total, v.forma_pagamento, v.nome_cliente,
                   u.nome_completo as vendedor,
                   (SELECT COUNT(*) FROM itens_venda WHERE id_venda = v.id_venda) as total_itens
            FROM vendas v
            INNER JOIN usuarios u ON v.id_usuario = u.id_usuario
            WHERE v.status_venda = 'finalizada'
                AND DATE(v.data_hora_venda) = CURDATE()
            ORDER BY v.data_hora_venda DESC
            LIMIT 10
        """
        
        sales = BaseModel.execute_query(query, fetch_all=True) or []
        
        return api_response(data=sales)
    except Exception as e:
        logger.error(f"Erro ao buscar últimas vendas: {e}")
        return api_response(error="Erro ao buscar últimas vendas", code=500)


# ============================================================================
# REGISTRO DO BLUEPRINT
# ============================================================================

def init_atendente_routes(app):
    """
    Registra o Blueprint no app Flask
    
    Uso:
        from dashboard_atendente import init_atendente_routes
        init_atendente_routes(app)
    """
    app.register_blueprint(atendente_bp)
    logger.info("Rotas do atendente registradas com sucesso")

