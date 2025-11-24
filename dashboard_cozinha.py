"""
Dashboard Cozinha - Rotas e Controllers
Sistema de Controle de Vendas e Estoque - Lanchonete Dona Marta

Este módulo contém todas as rotas e lógica de negócio específicas
para o perfil de cozinha do sistema (preparo de pedidos).
"""

from flask import Blueprint, request, jsonify, session, render_template
from functools import wraps
import logging
from datetime import datetime, date

# Imports de Models
from models import (
    SaleModel, PedidoModel
)

# Imports de Utils
from utils import (
    require_login, require_role, sanitize_input, api_response,
    format_currency, format_date, format_datetime,
    log_audit, get_client_ip, get_user_agent
)

logger = logging.getLogger(__name__)

# Criar Blueprint para organizar rotas
cozinha_bp = Blueprint('cozinha', __name__, url_prefix='/cozinha')


# ============================================================================
# DECORATORS E HELPERS
# ============================================================================

def log_action(action: str, entity: str, entity_id: int = None, details: str = None):
    """
    Registra ação da cozinha no log
    
    Args:
        action: Ação realizada (START_PREP, FINISH_PREP, MARK_READY, etc)
        entity: Entidade afetada (item_venda, pedido, etc)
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

@cozinha_bp.route('/', methods=['GET'])
@cozinha_bp.route('/dashboard', methods=['GET'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def dashboard():
    """Renderiza dashboard da cozinha"""
    return render_template('dashboard_cozinha.html')


@cozinha_bp.route('/api/dashboard/metricas', methods=['GET'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def get_dashboard_metrics():
    """Retorna métricas do dashboard da cozinha"""
    try:
        from models import BaseModel
        
        # Buscar pedidos pendentes da nova tabela pedidos
        orders = PedidoModel.get_pedidos_pendentes_cozinha()
        
        # Contar itens por status (apenas dos pedidos pendentes)
        items = PedidoModel.get_itens_pedido()
        
        # Garantir que status_preparo não seja None
        pendentes = len([i for i in items if (i.get('status_preparo') or 'pendente') == 'pendente'])
        em_preparo = len([i for i in items if i.get('status_preparo') == 'em_preparo'])
        prontos = len([i for i in items if i.get('status_preparo') == 'pronto'])
        
        # Contar TODOS os pedidos do dia (não apenas os pendentes)
        query_total_pedidos = """
            SELECT COUNT(*) as total_pedidos_hoje
            FROM pedidos p
            WHERE DATE(p.data_hora_pedido) = CURDATE()
                AND p.status_pedido != 'cancelado'
        """
        total_pedidos_hoje = BaseModel.execute_query(query_total_pedidos, fetch_one=True)
        total_pedidos_dia = total_pedidos_hoje.get('total_pedidos_hoje', 0) if total_pedidos_hoje else 0
        
        result = {
            'total_pedidos': len(orders),  # Pedidos pendentes no momento
            'total_pedidos_hoje': total_pedidos_dia,  # Todos os pedidos do dia
            'itens_pendentes': pendentes,
            'itens_em_preparo': em_preparo,
            'itens_prontos': prontos,
            'tempo_medio_espera': sum([o.get('minutos_espera', 0) for o in orders]) / len(orders) if orders else 0
        }
        
        log_action('VIEW', 'dashboard_metricas')
        
        return api_response(data=result)
    except Exception as e:
        logger.error(f"Erro ao buscar métricas do dashboard: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao buscar métricas", code=500)


# ============================================================================
# PEDIDOS E ITENS
# ============================================================================

@cozinha_bp.route('/api/pedidos', methods=['GET'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def get_orders():
    """Retorna lista de pedidos pendentes da tabela pedidos"""
    try:
        orders = PedidoModel.get_pedidos_pendentes_cozinha()
        
        # Log detalhado para debug
        logger.info(f"🍳 Pedidos encontrados para cozinha: {len(orders)}")
        if orders:
            for idx, order in enumerate(orders[:5]):  # Log dos primeiros 5
                logger.info(f"   Pedido {idx+1}: ID={order.get('id_pedido')}, Número={order.get('numero_pedido')}, "
                          f"Pendentes={order.get('itens_pendentes')}, Em Preparo={order.get('itens_em_preparo')}, "
                          f"Prontos={order.get('itens_prontos')}, Total={order.get('total_itens')}, "
                          f"Minutos Espera={order.get('minutos_espera')}")
        else:
            # Verificar se há pedidos na tabela mas que não atendem os critérios
            from models import BaseModel
            check_query = """
                SELECT 
                    COUNT(*) as total_pedidos,
                    COUNT(CASE WHEN status_pedido IN ('pendente', 'em_preparo', 'pronto') THEN 1 END) as pedidos_ativos,
                    (SELECT COUNT(*) FROM pedidos p 
                     INNER JOIN vendas v ON p.id_venda = v.id_venda 
                     WHERE v.status_venda = 'aberta' AND p.status_pedido IN ('pendente', 'em_preparo', 'pronto')) as pedidos_venda_aberta,
                    (SELECT COUNT(*) FROM pedidos p 
                     INNER JOIN vendas v ON p.id_venda = v.id_venda 
                     WHERE v.status_venda = 'finalizada' AND p.status_pedido IN ('pendente', 'em_preparo')) as pedidos_venda_finalizada_pendentes,
                    (SELECT COUNT(*) FROM itens_pedido WHERE status_preparo IN ('pendente', 'em_preparo')) as itens_pendentes_ou_em_preparo
                FROM pedidos
            """
            check = BaseModel.execute_query(check_query, fetch_one=True)
            if check:
                logger.warning(f"⚠️ Nenhum pedido encontrado. Total na tabela: {check.get('total_pedidos', 0)}, "
                             f"Ativos: {check.get('pedidos_ativos', 0)}, "
                             f"Venda aberta: {check.get('pedidos_venda_aberta', 0)}, "
                             f"Venda finalizada com pedido pendente: {check.get('pedidos_venda_finalizada_pendentes', 0)}, "
                             f"Itens pendentes/em preparo: {check.get('itens_pendentes_ou_em_preparo', 0)}")
        
        log_action('VIEW', 'pedidos_pendentes', details=f"Total: {len(orders)}")
        
        return api_response(data=orders)
    except Exception as e:
        logger.error(f"Erro ao buscar pedidos: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao buscar pedidos", code=500)


@cozinha_bp.route('/api/pedidos/<int:pedido_id>', methods=['GET'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def get_order_details(pedido_id):
    """Retorna detalhes de um pedido específico da tabela pedidos"""
    try:
        # Buscar pedido completo com itens da nova tabela
        pedido = PedidoModel.get_pedido_com_itens(pedido_id)
        
        if not pedido:
            return api_response(error="Pedido não encontrado", code=404)
        
        # Verificar se venda ainda está aberta
        if pedido.get('status_pedido') == 'cancelado':
            return api_response(error="Pedido foi cancelado", code=400)
        
        log_action('VIEW', 'pedido_detalhes', pedido_id)
        
        return api_response(data=pedido)
    except Exception as e:
        logger.error(f"Erro ao buscar detalhes do pedido {pedido_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao buscar pedido", code=500)


@cozinha_bp.route('/api/itens', methods=['GET'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def get_items():
    """Retorna lista de itens pendentes de preparo da tabela itens_pedido"""
    try:
        pedido_id = request.args.get('pedido', type=int)
        id_venda = request.args.get('venda', type=int)  # Para compatibilidade
        status_filter = request.args.get('status', type=str)  # Filtro por status
        
        # Validar status se fornecido
        if status_filter and status_filter not in ['pendente', 'em_preparo', 'pronto', 'entregue']:
            return api_response(error="Status inválido", code=400)
        
        # Se fornecido id_venda, buscar pedido primeiro
        if id_venda and not pedido_id:
            pedido = PedidoModel.get_pedido_by_venda(id_venda)
            if pedido:
                pedido_id = pedido['id_pedido']
        
        items = PedidoModel.get_itens_pedido(
            pedido_id=pedido_id, 
            id_venda=id_venda,
            status_preparo=status_filter
        )
        
        log_action('VIEW', 'itens_pendentes', details=f"Total: {len(items)}, Filtro: {status_filter or 'todos'}")
        
        return api_response(data=items)
    except Exception as e:
        logger.error(f"Erro ao buscar itens: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao buscar itens", code=500)


# ============================================================================
# GERENCIAMENTO DE STATUS DE PREPARO
# ============================================================================

@cozinha_bp.route('/api/itens/<int:item_pedido_id>/iniciar-preparo', methods=['POST'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def start_preparation(item_pedido_id):
    """Marca item do pedido como 'em_preparo'"""
    try:
        user_id = session.get('user_id')
        
        # Verificar se item existe e está pendente
        items = PedidoModel.get_itens_pedido()
        item = next((i for i in items if i['id_item_pedido'] == item_pedido_id), None)
        
        if not item:
            return api_response(error="Item não encontrado", code=404)
        
        if item['status_preparo'] not in ['pendente', 'em_preparo']:
            return api_response(
                error=f"Item já está {item['status_preparo']}. Não é possível iniciar preparo.",
                code=400
            )
        
        # Atualizar status na tabela itens_pedido
        success = PedidoModel.update_status_item_pedido(
            item_pedido_id=item_pedido_id,
            status='em_preparo',
            id_usuario_cozinha=user_id
        )
        
        if success:
            # Log de auditoria
            log_audit(
                id_usuario=user_id,
                tabela='itens_pedido',
                id_registro=item_pedido_id,
                acao='UPDATE',
                dados_anteriores={'status_preparo': item['status_preparo']},
                dados_novos={
                    'status_preparo': 'em_preparo',
                    'id_usuario_cozinha': user_id
                },
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('START_PREP', 'item_pedido', item_pedido_id, item['nome_produto_snapshot'])
            
            return api_response(
                message='Preparo iniciado com sucesso!',
                data={'status': 'em_preparo'}
            )
        else:
            return api_response(error="Erro ao iniciar preparo", code=500)
    except Exception as e:
        logger.error(f"Erro ao iniciar preparo do item {item_pedido_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao iniciar preparo", code=500)


@cozinha_bp.route('/api/itens/<int:item_pedido_id>/marcar-pronto', methods=['POST'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def mark_ready(item_pedido_id):
    """Marca item do pedido como 'pronto'"""
    try:
        user_id = session.get('user_id')
        
        # Verificar se item existe
        items = PedidoModel.get_itens_pedido()
        item = next((i for i in items if i['id_item_pedido'] == item_pedido_id), None)
        
        if not item:
            return api_response(error="Item não encontrado", code=404)
        
        if item['status_preparo'] not in ['em_preparo', 'pronto']:
            return api_response(
                error=f"Item está {item['status_preparo']}. Deve estar em preparo para marcar como pronto.",
                code=400
            )
        
        # Atualizar status na tabela itens_pedido
        success = PedidoModel.update_status_item_pedido(
            item_pedido_id=item_pedido_id,
            status='pronto',
            id_usuario_cozinha=user_id
        )
        
        if success:
            # Log de auditoria
            log_audit(
                id_usuario=user_id,
                tabela='itens_pedido',
                id_registro=item_pedido_id,
                acao='UPDATE',
                dados_anteriores={'status_preparo': item['status_preparo']},
                dados_novos={
                    'status_preparo': 'pronto',
                    'id_usuario_cozinha': user_id
                },
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('MARK_READY', 'item_pedido', item_pedido_id, item['nome_produto_snapshot'])
            
            return api_response(
                message='Item marcado como pronto!',
                data={'status': 'pronto'}
            )
        else:
            return api_response(error="Erro ao marcar como pronto", code=500)
    except Exception as e:
        logger.error(f"Erro ao marcar item {item_pedido_id} como pronto: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao marcar como pronto", code=500)


@cozinha_bp.route('/api/itens/<int:item_pedido_id>/marcar-entregue', methods=['POST'])
@require_login
@require_role('atendente', 'gerente', 'proprietario')  # Atendente também pode marcar como entregue
def mark_delivered(item_pedido_id):
    """Marca item do pedido como 'entregue' (chamado pelo atendente ao retirar)"""
    try:
        user_id = session.get('user_id')
        
        # Verificar se item existe
        items = PedidoModel.get_itens_pedido()
        item = next((i for i in items if i['id_item_pedido'] == item_pedido_id), None)
        
        if not item:
            # Pode ser que o item já foi entregue, buscar diretamente
            from models import BaseModel
            query = "SELECT * FROM itens_pedido WHERE id_item_pedido = %s"
            item_db = BaseModel.execute_query(query, (item_pedido_id,), fetch_one=True)
            
            if not item_db:
                return api_response(error="Item não encontrado", code=404)
            
            if item_db.get('status_preparo') == 'entregue':
                return api_response(error="Item já foi entregue", code=400)
        
        # Atualizar status na tabela itens_pedido
        success = PedidoModel.update_status_item_pedido(
            item_pedido_id=item_pedido_id,
            status='entregue',
            id_usuario_cozinha=None  # Não precisa de cozinheiro para entregar
        )
        
        if success:
            # Log de auditoria
            log_audit(
                id_usuario=user_id,
                tabela='itens_pedido',
                id_registro=item_pedido_id,
                acao='UPDATE',
                dados_anteriores={'status_preparo': item.get('status_preparo', 'pronto') if item else 'pronto'},
                dados_novos={'status_preparo': 'entregue'},
                ip=get_client_ip(),
                user_agent=get_user_agent()
            )
            
            log_action('MARK_DELIVERED', 'item_pedido', item_pedido_id)
            
            return api_response(
                message='Item marcado como entregue!',
                data={'status': 'entregue'}
            )
        else:
            return api_response(error="Erro ao marcar como entregue", code=500)
    except Exception as e:
        logger.error(f"Erro ao marcar item {item_pedido_id} como entregue: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao marcar como entregue", code=500)


@cozinha_bp.route('/api/pedidos/<int:pedido_id>/marcar-todos-prontos', methods=['POST'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def mark_all_ready(pedido_id):
    """Marca todos os itens de um pedido como 'pronto'"""
    try:
        user_id = session.get('user_id')
        
        # Buscar itens do pedido da nova tabela
        items = PedidoModel.get_itens_pedido(pedido_id=pedido_id)
        
        if not items:
            return api_response(error="Pedido não encontrado ou sem itens pendentes", code=404)
        
        # Marcar todos os itens em preparo como prontos
        updated = 0
        for item in items:
            if item['status_preparo'] in ['em_preparo', 'pendente']:
                success = PedidoModel.update_status_item_pedido(
                    item_pedido_id=item['id_item_pedido'],
                    status='pronto',
                    id_usuario_cozinha=user_id
                )
                if success:
                    updated += 1
                    
                    # Log de auditoria
                    log_audit(
                        id_usuario=user_id,
                        tabela='itens_pedido',
                        id_registro=item['id_item_pedido'],
                        acao='UPDATE',
                        dados_anteriores={'status_preparo': item['status_preparo']},
                        dados_novos={'status_preparo': 'pronto'},
                        ip=get_client_ip(),
                        user_agent=get_user_agent()
                    )
        
        log_action('MARK_ALL_READY', 'pedido', pedido_id, f"{updated} itens")
        
        return api_response(
            message=f'{updated} item(ns) marcado(s) como pronto(s)!',
            data={'updated': updated}
        )
    except Exception as e:
        logger.error(f"Erro ao marcar todos como prontos do pedido {pedido_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao marcar itens como prontos", code=500)


# ============================================================================
# RELATÓRIOS E ESTATÍSTICAS
# ============================================================================

@cozinha_bp.route('/api/relatorios/tempo-preparo', methods=['GET'])
@require_login
@require_role('cozinha', 'gerente', 'proprietario')
def get_preparation_time_report():
    """Retorna relatório de tempo de preparo - do momento que o pedido chegou até o término"""
    try:
        from models import BaseModel
        from datetime import datetime, timedelta
        
        # Buscar itens finalizados hoje da tabela itens_pedido
        # Tempo calculado do momento que o pedido chegou (data_hora_pedido) até ficar pronto (data_hora_pronto)
        query = """
            SELECT 
                ip.id_item_pedido,
                ip.id_pedido,
                p.numero_pedido,
                ip.nome_produto_snapshot,
                ip.status_preparo,
                p.data_hora_pedido,
                ip.data_hora_inicio_preparo,
                ip.data_hora_pronto,
                TIMESTAMPDIFF(MINUTE, p.data_hora_pedido, ip.data_hora_pronto) as tempo_total_minutos,
                TIMESTAMPDIFF(MINUTE, ip.data_hora_inicio_preparo, ip.data_hora_pronto) as tempo_preparo_minutos,
                v.numero_venda,
                p.nome_cliente
            FROM itens_pedido ip
            INNER JOIN pedidos p ON ip.id_pedido = p.id_pedido
            INNER JOIN vendas v ON p.id_venda = v.id_venda
            WHERE DATE(p.data_hora_pedido) = CURDATE()
                AND ip.status_preparo IN ('pronto', 'entregue')
                AND ip.data_hora_pronto IS NOT NULL
                AND p.data_hora_pedido IS NOT NULL
            ORDER BY ip.data_hora_pronto DESC
            LIMIT 50
        """
        
        items = BaseModel.execute_query(query, fetch_all=True) or []
        
        # Calcular estatísticas usando tempo_total (do pedido até pronto)
        tempos = [i['tempo_total_minutos'] for i in items if i.get('tempo_total_minutos') is not None]
        
        tempo_medio = sum(tempos) / len(tempos) if tempos else 0
        tempo_minimo = min(tempos) if tempos else 0
        tempo_maximo = max(tempos) if tempos else 0
        
        result = {
            'itens': items,
            'total_itens': len(items),
            'tempo_medio_minutos': round(tempo_medio, 2),
            'tempo_minimo': tempo_minimo,
            'tempo_maximo': tempo_maximo
        }
        
        log_action('VIEW', 'relatorio_tempo_preparo')
        
        return api_response(data=result)
    except Exception as e:
        logger.error(f"Erro ao gerar relatório de tempo: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return api_response(error="Erro ao gerar relatório", code=500)


# ============================================================================
# REGISTRO DO BLUEPRINT
# ============================================================================

def init_cozinha_routes(app):
    """
    Registra o Blueprint no app Flask
    
    Uso:
        from dashboard_cozinha import init_cozinha_routes
        init_cozinha_routes(app)
    """
    app.register_blueprint(cozinha_bp)
    logger.info("Rotas da cozinha registradas com sucesso")

