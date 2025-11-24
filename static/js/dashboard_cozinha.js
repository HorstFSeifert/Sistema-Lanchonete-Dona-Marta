// ============================================================================
// Dashboard Cozinha - JavaScript
// ============================================================================

const API_BASE = '/cozinha/api';

// Variáveis globais
let currentOrderId = null;
let refreshInterval = null;
let orderDetailsModal = null; // Instância do modal para reutilização

// ============================================================================
// FUNÇÕES UTILITÁRIAS
// ============================================================================

// Função para limpar backdrops presos do Bootstrap
function clearModalBackdrops() {
    // Remover todos os backdrops
    const backdrops = document.querySelectorAll('.modal-backdrop');
    backdrops.forEach(backdrop => backdrop.remove());
    
    // Remover classes do body
    document.body.classList.remove('modal-open');
    document.body.style.overflow = '';
    document.body.style.paddingRight = '';
}

// ============================================================================
// INICIALIZAÇÃO
// ============================================================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🍳 Dashboard Cozinha inicializado');
    
    // Inicializar instância do modal uma vez
    const modalElement = document.getElementById('orderDetailsModal');
    if (modalElement && !orderDetailsModal) {
        orderDetailsModal = new bootstrap.Modal(modalElement);
        
        // Limpar backdrop quando modal for fechado
        modalElement.addEventListener('hidden.bs.modal', function() {
            clearModalBackdrops();
        });
        
        // Limpar backdrop também quando modal for escondido
        modalElement.addEventListener('hide.bs.modal', function() {
            // Garantir que não há múltiplos backdrops
            setTimeout(clearModalBackdrops, 100);
        });
    }
    
    // Carregar dados iniciais
    loadMetrics();
    loadOrders();
    loadItems();
    
    // Auto-refresh a cada 5 segundos (mais frequente para cozinha)
    refreshInterval = setInterval(() => {
        loadMetrics();
        loadOrders();
        loadItems();
    }, 5000);
    
    // Configurar tabs
    const tabEl = document.getElementById('cozinhaTabs');
    if (tabEl) {
        tabEl.addEventListener('shown.bs.tab', function(event) {
            if (event.target.id === 'pedidos-tab') {
                loadOrders();
            } else if (event.target.id === 'itens-tab') {
                loadItems();
            }
        });
    }
});

// Limpar intervalo ao sair da página
window.addEventListener('beforeunload', function() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
});

// ============================================================================
// MÉTRICAS
// ============================================================================

async function loadMetrics() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/metricas`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const metrics = data.data;
            
            document.getElementById('metric-pendentes').textContent = metrics.itens_pendentes || 0;
            document.getElementById('metric-em-preparo').textContent = metrics.itens_em_preparo || 0;
            document.getElementById('metric-prontos').textContent = metrics.itens_prontos || 0;
            // Exibir total de pedidos do dia (não apenas os pendentes)
            document.getElementById('metric-total-pedidos').textContent = metrics.total_pedidos_hoje || metrics.total_pedidos || 0;
        }
    } catch (error) {
        console.error('Erro ao carregar métricas:', error);
    }
}

// ============================================================================
// PEDIDOS
// ============================================================================

async function loadOrders() {
    try {
        showLoading('pedidos', true);
        
        console.log('🔄 Buscando pedidos da cozinha...');
        const response = await fetch(`${API_BASE}/pedidos`);
        const data = await response.json();
        
        console.log('📥 Resposta da API:', data);
        
        showLoading('pedidos', false);
        
        if (data.success && data.data) {
            console.log(`✅ ${data.data.length} pedido(s) recebido(s)`);
            if (data.data.length === 0) {
                console.warn('⚠️ Nenhum pedido encontrado. Verifique se há vendas ABERTAS (não finalizadas) com itens.');
            }
            displayOrders(data.data);
        } else {
            console.warn('⚠️ Nenhum pedido retornado ou erro na resposta');
            showEmpty('pedidos', true);
        }
    } catch (error) {
        console.error('❌ Erro ao carregar pedidos:', error);
        showLoading('pedidos', false);
        showToast('Erro ao carregar pedidos', 'error');
    }
}

function displayOrders(orders) {
    const container = document.getElementById('pedidos-list');
    const emptyEl = document.getElementById('pedidos-empty');
    
    if (!container) {
        console.error('❌ Container pedidos-list não encontrado!');
        return;
    }
    
    console.log('📦 Pedidos recebidos para exibição:', orders);
    
    if (!orders || orders.length === 0) {
        container.innerHTML = '';
        showEmpty('pedidos', true);
        console.log('⚠️ Nenhum pedido para exibir');
        return;
    }
    
    console.log(`✅ Exibindo ${orders.length} pedido(s)`);
    showEmpty('pedidos', false);
    
    container.innerHTML = orders.map(order => {
        // Calcular se é urgente: mais de 15 minutos E ainda tem itens pendentes/em preparo
        const minutosEspera = order.minutos_espera || 0;
        const temPendentes = (order.itens_pendentes || 0) > 0;
        const temEmPreparo = (order.itens_em_preparo || 0) > 0;
        const isUrgente = minutosEspera > 15 && (temPendentes || temEmPreparo);
        const statusClass = isUrgente ? 'pedido-urgente' : '';
        // Usar id_pedido da nova tabela (compatibilidade com id_venda se não existir)
        const pedidoId = order.id_pedido || order.id_venda;
        const numeroPedido = order.numero_pedido || order.numero_venda || `#${pedidoId}`;
        
        console.log(`📋 Pedido ${numeroPedido}: Pendentes=${order.itens_pendentes}, Em Preparo=${order.itens_em_preparo}, Prontos=${order.itens_prontos}, Minutos=${minutosEspera}, Urgente=${isUrgente}`);
        
        return `
        <div class="pedido-card ${statusClass}" onclick="showOrderDetails(${pedidoId})">
            <div class="pedido-header">
                <div>
                    <div class="pedido-numero">${numeroPedido}</div>
                    <div class="pedido-tempo ${isUrgente ? 'urgente' : ''}">
                        <i class="bi bi-clock"></i> ${order.minutos_espera || 0} min
                    </div>
                </div>
                <button class="btn btn-sm btn-outline-primary" onclick="event.stopPropagation(); showOrderDetails(${pedidoId})">
                    <i class="bi bi-eye"></i>
                </button>
            </div>
            
            <div class="pedido-info">
                ${order.nome_cliente ? `
                <div class="pedido-info-item">
                    <i class="bi bi-person"></i>
                    <span>${order.nome_cliente}</span>
                </div>
                ` : ''}
                <div class="pedido-info-item">
                    <i class="bi bi-person-badge"></i>
                    <span>Atendente: ${order.atendente_nome}</span>
                </div>
                ${order.observacoes || order.observacoes_venda ? `
                <div class="pedido-info-item">
                    <i class="bi bi-chat-left-text"></i>
                    <span>${order.observacoes || order.observacoes_venda}</span>
                </div>
                ` : ''}
            </div>
            
            <div class="pedido-status-badges">
                ${order.itens_pendentes > 0 ? `
                <span class="status-badge pendente">
                    <i class="bi bi-hourglass-split"></i> ${order.itens_pendentes} Pendente(s)
                </span>
                ` : ''}
                ${order.itens_em_preparo > 0 ? `
                <span class="status-badge em-preparo">
                    <i class="bi bi-fire"></i> ${order.itens_em_preparo} Em Preparo
                </span>
                ` : ''}
                ${order.itens_prontos > 0 ? `
                <span class="status-badge pronto">
                    <i class="bi bi-check-circle"></i> ${order.itens_prontos} Pronto(s)
                </span>
                ` : ''}
            </div>
            
            <div class="pedido-actions">
                <button class="btn btn-sm btn-primary" onclick="event.stopPropagation(); showOrderDetails(${pedidoId})">
                    <i class="bi bi-eye"></i> Ver Detalhes
                </button>
            </div>
        </div>
        `;
    }).join('');
}

async function showOrderDetails(pedidoId) {
    try {
        currentOrderId = pedidoId;
        
        const response = await fetch(`${API_BASE}/pedidos/${pedidoId}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayOrderDetails(data.data);
            
            // Reutilizar instância do modal se já existir, senão criar nova
            const modalElement = document.getElementById('orderDetailsModal');
            if (!orderDetailsModal) {
                orderDetailsModal = new bootstrap.Modal(modalElement);
            }
            
            // Se o modal já estiver aberto, apenas atualizar conteúdo (não abrir novamente)
            const isModalOpen = modalElement.classList.contains('show');
            if (!isModalOpen) {
                orderDetailsModal.show();
            }
        } else {
            showToast('Erro ao carregar detalhes do pedido', 'error');
        }
    } catch (error) {
        console.error('Erro ao carregar detalhes:', error);
        showToast('Erro ao carregar detalhes', 'error');
    }
}

function displayOrderDetails(order) {
    const container = document.getElementById('order-details-content');
    const btnMarcarTodos = document.getElementById('btn-marcar-todos-prontos');
    
    if (!container) return;
    
    // Verificar se há itens pendentes ou em preparo
    const hasPending = order.itens.some(i => {
        const status = i.status_preparo || 'pendente';
        return status === 'pendente' || status === 'em_preparo';
    });
    if (btnMarcarTodos) {
        btnMarcarTodos.style.display = hasPending ? 'inline-block' : 'none';
    }
    
    // Usar campos da nova tabela pedidos (compatibilidade com campos antigos)
    const pedidoId = order.id_pedido || order.id_venda;
    const numeroPedido = order.numero_pedido || order.numero_venda || `#${pedidoId}`;
    const dataHora = order.data_hora_pedido || order.data_hora_venda;
    const atendenteNome = order.atendente_nome || order.vendedor;
    
    container.innerHTML = `
        <div class="order-details-header">
            <h6><i class="bi bi-clipboard-check"></i> Pedido ${numeroPedido}</h6>
            <div class="mt-2">
                <small class="text-muted">
                    <i class="bi bi-clock"></i> ${formatDateTime(dataHora)} | 
                    <i class="bi bi-person-badge"></i> ${atendenteNome}
                    ${order.nome_cliente ? ` | <i class="bi bi-person"></i> ${order.nome_cliente}` : ''}
                </small>
            </div>
            ${order.observacoes || order.observacoes_venda ? `
            <div class="alert alert-info mt-2 mb-0">
                <i class="bi bi-info-circle"></i> ${order.observacoes || order.observacoes_venda}
            </div>
            ` : ''}
        </div>
        
        <div class="order-items-list">
            ${order.itens.map(item => {
                // Garantir que status_preparo não seja null/undefined
                const statusPreparo = item.status_preparo || 'pendente';
                const statusColors = {
                    'pendente': 'warning',
                    'em_preparo': 'info',
                    'pronto': 'success',
                    'entregue': 'secondary'
                };
                const statusIcons = {
                    'pendente': 'hourglass-split',
                    'em_preparo': 'fire',
                    'pronto': 'check-circle',
                    'entregue': 'check2-all'
                };
                const statusLabels = {
                    'pendente': 'Pendente',
                    'em_preparo': 'Em Preparo',
                    'pronto': 'Pronto',
                    'entregue': 'Entregue'
                };
                
                const color = statusColors[statusPreparo] || 'secondary';
                const icon = statusIcons[statusPreparo] || 'circle';
                const label = statusLabels[statusPreparo] || statusPreparo;
                // Usar id_item_pedido da nova tabela (compatibilidade com id_item_venda)
                const itemPedidoId = item.id_item_pedido || item.id_item_venda;
                
                return `
                <div class="order-item">
                    <div class="order-item-info">
                        <div class="order-item-nome">
                            ${item.nome_produto_snapshot} 
                            <span class="badge bg-primary">x${item.quantidade}</span>
                        </div>
                        <div class="order-item-details">
                            ${item.nome_categoria} | ${formatCurrency(item.preco_unitario || 0)} cada
                            ${item.observacoes_item ? ` | <i class="bi bi-chat-left-text"></i> ${item.observacoes_item}` : ''}
                            ${item.cozinheiro_nome ? ` | <i class="bi bi-person"></i> ${item.cozinheiro_nome}` : ''}
                        </div>
                    </div>
                    <div class="order-item-status">
                        <span class="badge bg-${color}">${label}</span>
                        ${statusPreparo === 'pendente' ? `
                        <button class="btn btn-sm btn-warning mt-1" onclick="startPreparation(${itemPedidoId}, event)">
                            <i class="bi bi-play-fill"></i> Iniciar
                        </button>
                        ` : ''}
                        ${statusPreparo === 'em_preparo' ? `
                        <button class="btn btn-sm btn-success mt-1" onclick="markReady(${itemPedidoId}, event)">
                            <i class="bi bi-check"></i> Pronto
                        </button>
                        ` : ''}
                    </div>
                </div>
                `;
            }).join('')}
        </div>
    `;
}

// ============================================================================
// ITENS
// ============================================================================

async function loadItems() {
    try {
        showLoading('itens', true);
        
        const statusFilter = document.getElementById('filter-status')?.value || '';
        
        // Construir URL com parâmetros corretos
        let url = `${API_BASE}/itens`;
        const params = [];
        
        if (statusFilter) {
            params.push(`status=${encodeURIComponent(statusFilter)}`);
        }
        
        if (params.length > 0) {
            url += '?' + params.join('&');
        }
        
        console.log('🔍 Carregando itens com filtro:', statusFilter || 'todos', 'URL:', url);
        
        const response = await fetch(url);
        const data = await response.json();
        
        showLoading('itens', false);
        
        if (data.success && data.data) {
            console.log(`✅ ${data.data.length} item(ns) encontrado(s) com filtro:`, statusFilter || 'todos');
            displayItems(data.data);
        } else {
            console.log('⚠️ Nenhum item encontrado ou erro na resposta');
            showEmpty('itens', true);
        }
    } catch (error) {
        console.error('❌ Erro ao carregar itens:', error);
        showLoading('itens', false);
        showToast('Erro ao carregar itens', 'error');
    }
}

function displayItems(items) {
    const container = document.getElementById('itens-list');
    const emptyEl = document.getElementById('itens-empty');
    
    if (!container) {
        console.error('❌ Container itens-list não encontrado!');
        return;
    }
    
    console.log('📦 Exibindo itens:', items?.length || 0);
    
    if (!items || items.length === 0) {
        container.innerHTML = '';
        showEmpty('itens', true);
        console.log('⚠️ Nenhum item para exibir');
        return;
    }
    
    showEmpty('itens', false);
    
    container.innerHTML = items.map(item => {
        // Garantir que status_preparo não seja null/undefined
        const statusPreparo = item.status_preparo || 'pendente';
        const statusClass = `item-${statusPreparo}`;
        const statusColors = {
            'pendente': 'warning',
            'em_preparo': 'info',
            'pronto': 'success'
        };
        const statusIcons = {
            'pendente': 'hourglass-split',
            'em_preparo': 'fire',
            'pronto': 'check-circle'
        };
        const statusLabels = {
            'pendente': 'Pendente',
            'em_preparo': 'Em Preparo',
            'pronto': 'Pronto'
        };
        
        const color = statusColors[statusPreparo] || 'secondary';
        const icon = statusIcons[statusPreparo] || 'circle';
        const label = statusLabels[statusPreparo] || statusPreparo;
        // Usar id_item_pedido da nova tabela (compatibilidade com id_item_venda)
        const itemPedidoId = item.id_item_pedido || item.id_item_venda;
        // Usar numero_pedido da nova tabela (compatibilidade com numero_venda)
        const numeroPedido = item.numero_pedido || item.numero_venda || `#${item.id_pedido || item.id_venda}`;
        
        return `
        <div class="item-card ${statusClass}">
            <div class="item-header">
                <div class="item-nome">${item.nome_produto_snapshot}</div>
                <span class="item-quantidade">x${item.quantidade}</span>
            </div>
            
            <div class="item-info">
                <div class="item-info-item">
                    <i class="bi bi-tag"></i> ${item.nome_categoria}
                </div>
                <div class="item-info-item">
                    <i class="bi bi-clipboard-check"></i> Pedido: ${numeroPedido}
                </div>
                <div class="item-info-item">
                    <i class="bi bi-clock"></i> ${item.minutos_espera || 0} min de espera
                </div>
                ${item.observacoes_item ? `
                <div class="item-info-item">
                    <i class="bi bi-chat-left-text"></i> ${item.observacoes_item}
                </div>
                ` : ''}
                ${item.cozinheiro_nome ? `
                <div class="item-info-item">
                    <i class="bi bi-person"></i> ${item.cozinheiro_nome}
                </div>
                ` : ''}
            </div>
            
            <div class="item-actions">
                ${statusPreparo === 'pendente' ? `
                <button class="btn btn-sm btn-warning" onclick="startPreparation(${itemPedidoId}, event)">
                    <i class="bi bi-play-fill"></i> Iniciar Preparo
                </button>
                ` : ''}
                ${statusPreparo === 'em_preparo' ? `
                <button class="btn btn-sm btn-success" onclick="markReady(${itemPedidoId}, event)">
                    <i class="bi bi-check"></i> Marcar Pronto
                </button>
                ` : ''}
                ${statusPreparo === 'pronto' ? `
                <span class="badge bg-success">
                    <i class="bi bi-check-circle"></i> Pronto
                </span>
                ` : ''}
            </div>
        </div>
        `;
    }).join('');
}

// ============================================================================
// AÇÕES DE STATUS
// ============================================================================

async function startPreparation(itemId, evt) {
    try {
        // Prevenir múltiplos cliques
        const btn = evt ? evt.target.closest('button') : null;
        let originalText = '';
        if (btn) {
            btn.disabled = true;
            originalText = btn.innerHTML;
            btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Processando...';
        }
        
        const response = await fetch(`${API_BASE}/itens/${itemId}/iniciar-preparo`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        // Reabilitar botão
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
        
        if (data.success) {
            showToast('Preparo iniciado!', 'success');
            loadMetrics();
            loadOrders();
            loadItems();
            
            // Atualizar modal se estiver aberto (sem reabrir)
            if (currentOrderId) {
                const modalElement = document.getElementById('orderDetailsModal');
                const isModalOpen = modalElement && modalElement.classList.contains('show');
                
                if (isModalOpen) {
                    // Se modal está aberto, apenas atualizar conteúdo
                    try {
                        const updateResponse = await fetch(`${API_BASE}/pedidos/${currentOrderId}`);
                        const updateData = await updateResponse.json();
                        if (updateData.success && updateData.data) {
                            displayOrderDetails(updateData.data);
                        }
                    } catch (updateError) {
                        console.error('Erro ao atualizar modal:', updateError);
                    }
                }
            }
        } else {
            showToast(data.error || 'Erro ao iniciar preparo', 'error');
        }
    } catch (error) {
        console.error('Erro ao iniciar preparo:', error);
        showToast('Erro ao iniciar preparo', 'error');
        
        // Reabilitar botão em caso de erro
        if (evt) {
            const btn = evt.target.closest('button');
            if (btn) {
                btn.disabled = false;
            }
        }
    }
}

async function markReady(itemId, evt) {
    try {
        // Prevenir múltiplos cliques
        const btn = evt ? evt.target.closest('button') : null;
        let originalText = '';
        if (btn) {
            btn.disabled = true;
            originalText = btn.innerHTML;
            btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Processando...';
        }
        
        const response = await fetch(`${API_BASE}/itens/${itemId}/marcar-pronto`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        // Reabilitar botão
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
        
        if (data.success) {
            showToast('Item marcado como pronto!', 'success');
            loadMetrics();
            loadOrders();
            loadItems();
            
            // Atualizar modal se estiver aberto (sem reabrir)
            if (currentOrderId) {
                const modalElement = document.getElementById('orderDetailsModal');
                const isModalOpen = modalElement && modalElement.classList.contains('show');
                
                if (isModalOpen) {
                    // Se modal está aberto, apenas atualizar conteúdo
                    try {
                        const updateResponse = await fetch(`${API_BASE}/pedidos/${currentOrderId}`);
                        const updateData = await updateResponse.json();
                        if (updateData.success && updateData.data) {
                            displayOrderDetails(updateData.data);
                        }
                    } catch (updateError) {
                        console.error('Erro ao atualizar modal:', updateError);
                    }
                }
            }
        } else {
            showToast(data.error || 'Erro ao marcar como pronto', 'error');
        }
    } catch (error) {
        console.error('Erro ao marcar como pronto:', error);
        showToast('Erro ao marcar como pronto', 'error');
        
        // Reabilitar botão em caso de erro
        if (evt) {
            const btn = evt.target.closest('button');
            if (btn) {
                btn.disabled = false;
            }
        }
    }
}

async function markAllReady() {
    if (!currentOrderId) return;
    
    if (!confirm('Deseja marcar TODOS os itens deste pedido como prontos?')) {
        return;
    }
    
    try {
        const btn = document.getElementById('btn-marcar-todos-prontos');
        if (btn) {
            btn.disabled = true;
            const originalText = btn.innerHTML;
            btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Processando...';
        }
        
        const response = await fetch(`${API_BASE}/pedidos/${currentOrderId}/marcar-todos-prontos`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        // Reabilitar botão
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
        
        if (data.success) {
            showToast(`${data.data.updated} item(ns) marcado(s) como pronto(s)!`, 'success');
            loadMetrics();
            loadOrders();
            loadItems();
            
            // Atualizar modal se estiver aberto (sem reabrir)
            const modalElement = document.getElementById('orderDetailsModal');
            const isModalOpen = modalElement && modalElement.classList.contains('show');
            
            if (isModalOpen) {
                // Se modal está aberto, apenas atualizar conteúdo
                const response = await fetch(`${API_BASE}/pedidos/${currentOrderId}`);
                const data = await response.json();
                if (data.success && data.data) {
                    displayOrderDetails(data.data);
                }
            }
        } else {
            showToast(data.error || 'Erro ao marcar itens', 'error');
        }
    } catch (error) {
        console.error('Erro ao marcar todos como prontos:', error);
        showToast('Erro ao marcar itens', 'error');
        
        // Reabilitar botão em caso de erro
        const btn = document.getElementById('btn-marcar-todos-prontos');
        if (btn) {
            btn.disabled = false;
        }
    }
}

// ============================================================================
// RELATÓRIOS
// ============================================================================

async function showTimeReport() {
    const modal = new bootstrap.Modal(document.getElementById('timeReportModal'));
    modal.show();
    
    const container = document.getElementById('time-report-content');
    container.innerHTML = `
        <div class="text-center py-5">
            <div class="spinner-border text-primary"></div>
            <p class="mt-3">Carregando relatório...</p>
        </div>
    `;
    
    try {
        const response = await fetch(`${API_BASE}/relatorios/tempo-preparo`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const report = data.data;
            
            // Formatar tempo médio, mínimo e máximo
            const tempoMedio = report.tempo_medio_minutos ? Math.round(report.tempo_medio_minutos) : 0;
            const tempoMinimo = report.tempo_minimo || 0;
            const tempoMaximo = report.tempo_maximo || 0;
            const totalItens = report.total_itens || 0;
            
            container.innerHTML = `
                <div class="alert alert-info">
                    <i class="bi bi-info-circle"></i> 
                    <strong>Tempo de Preparo:</strong> Calculado do momento que o pedido chegou até ficar pronto.
                </div>
                
                <div class="row mb-4">
                    <div class="col-md-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5 class="card-title">Tempo Médio</h5>
                                <h3 class="text-primary">${tempoMedio} min</h3>
                                <small class="text-muted">Média de todos os itens</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5 class="card-title">Tempo Mínimo</h5>
                                <h3 class="text-success">${tempoMinimo} min</h3>
                                <small class="text-muted">Mais rápido</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5 class="card-title">Tempo Máximo</h5>
                                <h3 class="text-warning">${tempoMaximo} min</h3>
                                <small class="text-muted">Mais demorado</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5 class="card-title">Total Itens</h5>
                                <h3 class="text-info">${totalItens}</h3>
                                <small class="text-muted">Finalizados hoje</small>
                            </div>
                        </div>
                    </div>
                </div>
                
                <h6><i class="bi bi-clock-history"></i> Histórico de Preparo (Últimos ${totalItens} itens do dia)</h6>
                ${totalItens > 0 ? `
                <div class="table-responsive">
                    <table class="table table-striped table-hover">
                        <thead class="table-dark">
                            <tr>
                                <th>Item</th>
                                <th>Pedido</th>
                                <th>Cliente</th>
                                <th>Tempo Total</th>
                                <th>Tempo Preparo</th>
                                <th>Status</th>
                                <th>Finalizado em</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${report.itens.map(item => {
                                const tempoTotal = item.tempo_total_minutos || 0;
                                const tempoPreparo = item.tempo_preparo_minutos || 0;
                                const statusBadge = item.status_preparo === 'pronto' ? 'success' : 
                                                   item.status_preparo === 'entregue' ? 'info' : 'secondary';
                                const statusLabel = item.status_preparo === 'pronto' ? 'Pronto' :
                                                   item.status_preparo === 'entregue' ? 'Entregue' : item.status_preparo;
                                const dataHoraPronto = item.data_hora_pronto ? formatDateTime(item.data_hora_pronto) : '-';
                                
                                return `
                                <tr>
                                    <td><strong>${item.nome_produto_snapshot || 'N/A'}</strong></td>
                                    <td>${item.numero_pedido || item.numero_venda || 'N/A'}</td>
                                    <td>${item.nome_cliente || '-'}</td>
                                    <td><span class="badge bg-primary">${tempoTotal} min</span></td>
                                    <td><small>${tempoPreparo} min</small></td>
                                    <td><span class="badge bg-${statusBadge}">${statusLabel}</span></td>
                                    <td><small>${dataHoraPronto}</small></td>
                                </tr>
                                `;
                            }).join('')}
                        </tbody>
                    </table>
                </div>
                ` : `
                <div class="alert alert-warning">
                    <i class="bi bi-exclamation-triangle"></i> 
                    Nenhum item finalizado hoje ainda.
                </div>
                `}
            `;
        } else {
            container.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle"></i> 
                    Erro ao carregar relatório: ${data.error || 'Erro desconhecido'}
                </div>
            `;
        }
    } catch (error) {
        console.error('Erro ao carregar relatório:', error);
        container.innerHTML = `
            <div class="alert alert-danger">
                <i class="bi bi-exclamation-triangle"></i> 
                Erro ao carregar relatório. Tente novamente.
            </div>
        `;
    }
}

// ============================================================================
// UTILITÁRIOS
// ============================================================================

function refreshAll() {
    loadMetrics();
    loadOrders();
    loadItems();
    showToast('Dados atualizados!', 'info', 2000);
}

function showLoading(section, show) {
    const loadingEl = document.getElementById(`${section}-loading`);
    if (loadingEl) {
        if (show) {
            loadingEl.classList.add('show');
        } else {
            loadingEl.classList.remove('show');
        }
    }
}

function showEmpty(section, show) {
    const emptyEl = document.getElementById(`${section}-empty`);
    if (emptyEl) {
        emptyEl.style.display = show ? 'block' : 'none';
    }
}

function formatDateTime(dateString) {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleString('pt-BR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatCurrency(value) {
    if (!value) return 'R$ 0,00';
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(value);
}

function showToast(message, type = 'info', duration = 5000) {
    const toast = document.getElementById('toast');
    const toastTitle = document.getElementById('toast-title');
    const toastBody = document.getElementById('toast-body');
    const toastIcon = document.getElementById('toast-icon');
    
    const config = {
        success: { icon: 'bi-check-circle-fill text-success', title: 'Sucesso' },
        error: { icon: 'bi-x-circle-fill text-danger', title: 'Erro' },
        warning: { icon: 'bi-exclamation-triangle-fill text-warning', title: 'Atenção' },
        info: { icon: 'bi-info-circle-fill text-info', title: 'Informação' }
    };
    
    const settings = config[type] || config.info;
    toastIcon.className = `bi me-2 ${settings.icon}`;
    toastTitle.textContent = settings.title;
    toastBody.textContent = message;
    
    const bsToast = new bootstrap.Toast(toast, {
        delay: duration
    });
    bsToast.show();
}
