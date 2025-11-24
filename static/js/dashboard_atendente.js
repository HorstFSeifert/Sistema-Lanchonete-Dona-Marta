/**
 * Dashboard Atendente (PDV) - JavaScript
 * Sistema de Controle de Vendas e Estoque - Lanchonete Dona Marta
 */

// Configurações globais
const API_BASE = '/atendente/api';

// Estado do Carrinho
let cart = {
    sale_id: null,
    items: [],
    subtotal: 0,
    desconto: 0,
    total: 0
};

let allProducts = [];
let allCategories = [];
let selectedPaymentMethod = null;
let currentQuantityProduct = null;

// ============================================================================
// INICIALIZAÇÃO
// ============================================================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🛒 PDV inicializado');
    
    // Carregar dados iniciais
    loadDashboardMetrics();
    loadCategories();
    loadProducts();
    checkCaixaStatus();
    loadLastSales();
    
    // Configurar busca em tempo real
    const searchInput = document.getElementById('search-produtos');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function(e) {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                const term = e.target.value.trim();
                filterProducts(term);
            }, 300);
        });
    }
    
    // Auto-refresh a cada 30 segundos (apenas se o rodapé estiver visível)
    setInterval(() => {
        loadDashboardMetrics();
        checkCaixaStatus();
        // Só atualizar últimas vendas se o rodapé estiver visível
        if (ultimasVendasVisible) {
            loadLastSales();
        }
    }, 30000);
    
    // Verificar se há venda aberta do atendente
    checkOpenSales();
});

// ============================================================================
// DASHBOARD E MÉTRICAS
// ============================================================================

async function loadDashboardMetrics() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/metricas`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const m = data.data;
            const metrics = m.metrics || {};
            
            document.getElementById('metric-faturamento').textContent = formatCurrency(metrics.faturamento_hoje || 0);
            document.getElementById('metric-vendas').textContent = metrics.vendas_hoje || 0;
            document.getElementById('metric-abertas').textContent = m.vendas_abertas || 0;
            document.getElementById('metric-estoque-baixo').textContent = m.produtos_estoque_baixo || 0;
        }
    } catch (error) {
        console.error('Erro ao carregar métricas:', error);
    }
}

async function checkCaixaStatus() {
    try {
        const response = await fetch(`${API_BASE}/caixa/atual`);
        const data = await response.json();
        
        const statusBtn = document.getElementById('caixa-status-btn');
        const statusText = document.getElementById('caixa-status-text');
        const alertCaixaFechado = document.getElementById('caixa-fechado-alert');
        
        if (data.success && data.data) {
            statusText.textContent = 'ABERTO';
            statusBtn.classList.remove('btn-warning', 'btn-danger');
            statusBtn.classList.add('btn-success');
            statusBtn.setAttribute('onclick', 'showCaixaStatus()');
            
            // Ocultar alerta
            if (alertCaixaFechado) {
                alertCaixaFechado.style.display = 'none';
            }
        } else {
            statusText.textContent = 'FECHADO';
            statusBtn.classList.remove('btn-success', 'btn-warning');
            statusBtn.classList.add('btn-danger');
            statusBtn.setAttribute('onclick', 'showCaixaStatus()');
            
            // Mostrar alerta
            if (alertCaixaFechado) {
                alertCaixaFechado.style.display = 'block';
            }
        }
    } catch (error) {
        console.error('Erro ao verificar caixa:', error);
    }
}

async function checkOpenSales() {
    try {
        const response = await fetch(`${API_BASE}/vendas/abertas`);
        const data = await response.json();
        
        if (data.success && data.data && data.data.length > 0) {
            const count = data.data.length;
            showToast(`Você tem ${count} venda(s) aberta(s)`, 'info');
        }
    } catch (error) {
        console.error('Erro ao verificar vendas abertas:', error);
    }
}

// ============================================================================
// PRODUTOS
// ============================================================================

async function loadProducts() {
    try {
        showLoading(true, 'produtos');
        
        const response = await fetch(`${API_BASE}/produtos`);
        const data = await response.json();
        
        showLoading(false, 'produtos');
        
        if (data.success && data.data) {
            allProducts = data.data;
            displayProducts(allProducts);
        } else {
            showEmpty(true, 'produtos');
        }
    } catch (error) {
        console.error('Erro ao carregar produtos:', error);
        showToast('Erro ao carregar produtos', 'error');
        showLoading(false, 'produtos');
        showEmpty(true, 'produtos');
    }
}

async function loadCategories() {
    try {
        const response = await fetch(`${API_BASE}/categorias`);
        const data = await response.json();
        
        if (data.success && data.data) {
            allCategories = data.data;
            displayCategories(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar categorias:', error);
    }
}

function displayCategories(categories) {
    const container = document.getElementById('categories-filter');
    if (!container) return;
    
    // Manter botão "Todos"
    const allBtn = container.querySelector('[data-category="all"]');
    
    // Adicionar categorias
    categories.forEach(cat => {
        const btn = document.createElement('button');
        btn.className = 'category-btn';
        btn.setAttribute('data-category', cat.id_categoria);
        btn.innerHTML = `<i class="bi bi-tag"></i> ${cat.nome_categoria}`;
        btn.onclick = () => filterByCategory(cat.id_categoria);
        container.appendChild(btn);
    });
}

function displayProducts(products) {
    const grid = document.getElementById('produtos-grid');
    const emptyEl = document.getElementById('produtos-empty');
    
    if (!grid) return;
    
    if (products.length === 0) {
        grid.innerHTML = '';
        if (emptyEl) emptyEl.style.display = 'block';
        return;
    }
    
    if (emptyEl) emptyEl.style.display = 'none';
    
    grid.innerHTML = products.map(p => {
        const imagemSrc = p.imagem_url || '/static/img/no-image.svg';
        const isOutOfStock = p.controla_estoque && p.estoque_atual <= 0;
        const isLowStock = p.controla_estoque && p.estoque_atual <= p.estoque_minimo && p.estoque_atual > 0;
        
        return `
        <div class="col-6 col-md-4 col-xl-3">
            <div class="product-card-pdv ${isOutOfStock ? 'out-of-stock' : ''}" 
                 onclick="${isOutOfStock ? '' : `addProductToCart(${p.id_produto})`}">
                <img src="${imagemSrc}" alt="${p.nome_produto}" class="product-image-pdv" 
                     onerror="this.src='/static/img/no-image.svg'">
                <div class="product-info-pdv">
                    <div class="product-name-pdv" title="${p.nome_produto}">${p.nome_produto}</div>
                    <div class="product-price-pdv">${formatCurrency(p.preco_venda)}</div>
                    <div class="product-stock-pdv ${isLowStock ? 'low-stock' : ''}">
                        <i class="bi bi-box-seam"></i>
                        ${isOutOfStock ? 'SEM ESTOQUE' : p.controla_estoque ? `Estoque: ${p.estoque_atual}` : 'Disponível'}
                    </div>
                </div>
            </div>
        </div>
        `;
    }).join('');
}

function filterProducts(searchTerm) {
    const term = searchTerm.toLowerCase();
    
    if (!term) {
        displayProducts(allProducts);
        return;
    }
    
    const filtered = allProducts.filter(p =>
        p.nome_produto.toLowerCase().includes(term) ||
        (p.codigo_barras && p.codigo_barras.includes(term))
    );
    
    displayProducts(filtered);
}

function filterByCategory(categoryId) {
    // Atualizar botões ativos
    document.querySelectorAll('.category-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    const btn = document.querySelector(`[data-category="${categoryId}"]`);
    if (btn) btn.classList.add('active');
    
    // Filtrar produtos
    if (categoryId === 'all') {
        displayProducts(allProducts);
    } else {
        const filtered = allProducts.filter(p => p.id_categoria == categoryId);
        displayProducts(filtered);
    }
}

// ============================================================================
// CARRINHO DE COMPRAS
// ============================================================================

async function addProductToCart(productId) {
    const product = allProducts.find(p => p.id_produto === productId);
    if (!product) {
        showToast('Produto não encontrado', 'error');
        return;
    }
    
    // Verificar estoque
    if (product.controla_estoque && product.estoque_atual <= 0) {
        showToast('Produto sem estoque', 'error');
        return;
    }
    
    // Se não há venda aberta, criar uma (com proteção contra múltiplas criações)
    if (!cart.sale_id) {
        if (isCreatingSale) {
            showToast('Aguarde, criando venda...', 'info');
            return;
        }
        
        try {
            await createNewSale();
            
            // Aguardar um pouco para garantir que a venda foi criada
            if (!cart.sale_id) {
                throw new Error('Falha ao criar venda');
            }
        } catch (error) {
            console.error('Erro ao criar venda:', error);
            return;
        }
    }
    
    // Verificar se produto já está no carrinho
    const existingItem = cart.items.find(i => i.id_produto === productId);
    
    if (existingItem) {
        // Aumentar quantidade
        await updateItemQuantity(existingItem.id_item_venda, existingItem.quantidade + 1);
    } else {
        // Adicionar novo item
        await addItemToSale(productId, 1, product.preco_venda);
    }
}

let isCreatingSale = false;

async function createNewSale() {
    // Evitar múltiplas chamadas simultâneas
    if (isCreatingSale) {
        console.log('⚠️ Já está criando venda, aguardando...');
        await new Promise(resolve => setTimeout(resolve, 500));
        return;
    }
    
    isCreatingSale = true;
    
    try {
        const response = await fetch(`${API_BASE}/vendas`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                forma_pagamento: 'dinheiro'
            })
        });
        
        const data = await response.json();
        
        if (data.success && data.data) {
            cart.sale_id = data.data.id;
            console.log('✅ Nova venda criada:', cart.sale_id);
        } else {
            throw new Error(data.error || 'Erro ao criar venda');
        }
    } catch (error) {
        console.error('Erro ao criar venda:', error);
        showToast('Erro ao criar venda', 'error');
        throw error;
    } finally {
        isCreatingSale = false;
    }
}

async function addItemToSale(productId, quantidade, preco) {
    try {
        const response = await fetch(`${API_BASE}/vendas/${cart.sale_id}/itens`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                id_produto: productId,
                quantidade: quantidade,
                preco_unitario: preco,
                desconto_item: 0
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            await refreshCart();
            // Mostrar mensagem indicando que foi enviado para cozinha
            const message = data.data?.enviado_cozinha 
                ? '✅ Produto adicionado e enviado para cozinha!'
                : '✅ Produto adicionado!';
            showToast(message, 'success', 4000);
        } else {
            showToast(data.error || 'Erro ao adicionar item', 'error');
        }
    } catch (error) {
        console.error('Erro ao adicionar item:', error);
        showToast('Erro ao adicionar item', 'error');
    }
}

async function removeItemFromCart(itemId) {
    try {
        const response = await fetch(`${API_BASE}/vendas/${cart.sale_id}/itens/${itemId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            await refreshCart();
            showToast('Item removido', 'success');
        } else {
            showToast(data.error || 'Erro ao remover item', 'error');
        }
    } catch (error) {
        console.error('Erro ao remover item:', error);
        showToast('Erro ao remover item', 'error');
    }
}

function showQuantityModal(itemId, currentQty, productName) {
    currentQuantityProduct = { itemId, currentQty, productName };
    
    // Começar vazio para facilitar digitação
    document.getElementById('quantity-display').textContent = '';
    document.getElementById('product-name-display').textContent = `${productName} (atual: ${currentQty})`;
    
    const modal = new bootstrap.Modal(document.getElementById('quantityModal'));
    modal.show();
}

function addDigit(digit) {
    const display = document.getElementById('quantity-display');
    let current = display.textContent.trim();
    
    // Se vazio ou apenas "1" inicial, substituir
    if (current === '' || current === '0') {
        display.textContent = digit;
    } else {
        display.textContent = current + digit;
    }
}

function clearQuantity() {
    document.getElementById('quantity-display').textContent = '';
}

function backspace() {
    const display = document.getElementById('quantity-display');
    let current = display.textContent;
    
    if (current.length > 0) {
        display.textContent = current.slice(0, -1);
    }
    
    // Se ficou vazio, deixar vazio mesmo
    if (display.textContent === '') {
        display.textContent = '';
    }
}

async function confirmQuantity() {
    const qtyText = document.getElementById('quantity-display').textContent.trim();
    const newQty = parseInt(qtyText);
    
    if (!qtyText || isNaN(newQty) || newQty <= 0) {
        showToast('Digite uma quantidade válida', 'error');
        return;
    }
    
    if (currentQuantityProduct) {
        // Atualizar no servidor
        await updateItemQuantity(currentQuantityProduct.itemId, newQty);
        
        bootstrap.Modal.getInstance(document.getElementById('quantityModal')).hide();
    }
}

async function updateItemQuantity(itemId, newQty) {
    // Como não temos rota de UPDATE de item, vamos remover e adicionar novamente
    const item = cart.items.find(i => i.id_item_venda === itemId);
    if (!item) return;
    
    try {
        // Remover item atual
        await removeItemFromCart(itemId);
        
        // Adicionar com nova quantidade
        await addItemToSale(item.id_produto, newQty, item.preco_unitario);
        
    } catch (error) {
        console.error('Erro ao atualizar quantidade:', error);
        showToast('Erro ao atualizar quantidade', 'error');
    }
}

async function refreshCart() {
    if (!cart.sale_id) {
        displayCart([]);
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/vendas/${cart.sale_id}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const sale = data.data;
            cart.items = sale.itens || [];
            cart.subtotal = parseFloat(sale.subtotal || 0);
            cart.desconto = parseFloat(sale.desconto || 0);
            cart.total = parseFloat(sale.valor_total || 0);
            
            displayCart(cart.items);
            updateTotals();
        }
    } catch (error) {
        console.error('Erro ao atualizar carrinho:', error);
    }
}

function displayCart(items) {
    const container = document.getElementById('carrinho-items');
    const emptyCart = document.getElementById('empty-cart');
    const btnClear = document.getElementById('btn-clear-cart');
    const btnFinalizar = document.getElementById('btn-finalizar');
    
    if (!container) {
        console.error('❌ Container carrinho-items não encontrado!');
        return;
    }
    
    if (items.length === 0) {
        // Ocultar todos os itens do carrinho (mas manter emptyCart)
        const cartItems = container.querySelectorAll('.cart-item');
        cartItems.forEach(item => item.remove());
        
        // Mostrar emptyCart
        if (emptyCart) {
            emptyCart.style.display = 'flex';
        } else {
            // Se emptyCart não existe, criar mensagem inline
            container.innerHTML = '<div class="empty-cart text-center py-5"><i class="bi bi-cart-x" style="font-size: 4rem; color: #95a5a6;"></i><p class="mt-3 text-muted">Carrinho vazio</p></div>';
        }
        if (btnClear) btnClear.disabled = true;
        if (btnFinalizar) btnFinalizar.disabled = true;
        return;
    }
    
    // Ocultar emptyCart
    if (emptyCart) emptyCart.style.display = 'none';
    if (btnClear) btnClear.disabled = false;
    if (btnFinalizar) btnFinalizar.disabled = false;
    
    // Remover itens antigos (mas manter emptyCart)
    const cartItems = container.querySelectorAll('.cart-item');
    cartItems.forEach(item => item.remove());
    
    // Adicionar novos itens
    const itemsHTML = items.map(item => {
        const subtotal = parseFloat(item.subtotal_item || 0);
        const statusPreparo = item.status_preparo || 'pendente';
        
        // Ícones e cores para status de preparo
        const statusConfig = {
            'pendente': { icon: 'hourglass-split', color: 'warning', label: 'Pendente' },
            'em_preparo': { icon: 'fire', color: 'info', label: 'Em Preparo' },
            'pronto': { icon: 'check-circle', color: 'success', label: 'Pronto' },
            'entregue': { icon: 'check2-all', color: 'secondary', label: 'Entregue' }
        };
        
        const status = statusConfig[statusPreparo] || statusConfig['pendente'];
        
        return `
        <div class="cart-item">
            <div class="cart-item-header">
                <div class="cart-item-name">${item.nome_produto_snapshot}</div>
                <div class="cart-item-remove" onclick="removeItemFromCart(${item.id_item_venda})" title="Remover">
                    <i class="bi bi-x-circle-fill"></i>
                </div>
            </div>
            <div class="cart-item-details">
                <div class="cart-item-quantity">
                    <button class="qty-btn" onclick="showQuantityModal(${item.id_item_venda}, ${item.quantidade}, '${item.nome_produto_snapshot}')">
                        <i class="bi bi-pencil"></i>
                    </button>
                    <span class="qty-value">${item.quantidade}</span>
                    <span class="text-muted">x ${formatCurrency(item.preco_unitario)}</span>
                </div>
                <div class="d-flex justify-content-between align-items-center w-100">
                    <div class="cart-item-price">${formatCurrency(subtotal)}</div>
                    <span class="badge bg-${status.color} ms-2" title="Status na cozinha">
                        <i class="bi bi-${status.icon}"></i> ${status.label}
                    </span>
                </div>
            </div>
        </div>
        `;
    }).join('');
    
    // Criar um fragmento temporário para adicionar os itens sem remover emptyCart
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = itemsHTML;
    
    // Adicionar cada item ao container (preservando emptyCart)
    while (tempDiv.firstChild) {
        container.appendChild(tempDiv.firstChild);
    }
}

function updateTotals() {
    document.getElementById('cart-subtotal').textContent = formatCurrency(cart.subtotal);
    document.getElementById('cart-desconto').textContent = formatCurrency(cart.desconto);
    document.getElementById('cart-total').textContent = formatCurrency(cart.total);
}

async function clearCart() {
    if (!confirm('Deseja limpar o carrinho?')) return;
    
    if (cart.sale_id) {
        try {
            // Cancelar venda
            const response = await fetch(`${API_BASE}/vendas/${cart.sale_id}/cancelar`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    motivo: 'Carrinho limpo pelo atendente'
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                resetCart();
                showToast('Carrinho limpo', 'success');
            }
        } catch (error) {
            console.error('Erro ao limpar carrinho:', error);
        }
    }
}

function resetCart() {
    console.log('🔄 Limpando carrinho...');
    cart = {
        sale_id: null,
        items: [],
        subtotal: 0,
        desconto: 0,
        total: 0
    };
    displayCart([]);
    updateTotals();
    
    // Limpar também o selectedPaymentMethod
    selectedPaymentMethod = null;
    
    // Resetar botão de finalizar
    const btnFinalizar = document.getElementById('btn-finalizar-venda');
    if (btnFinalizar) {
        btnFinalizar.disabled = false;
    }
    
    console.log('✅ Carrinho limpo!', cart);
}

// ============================================================================
// DESCONTO
// ============================================================================

function showDiscountModal() {
    if (cart.items.length === 0) {
        showToast('Adicione produtos antes de aplicar desconto', 'warning');
        return;
    }
    
    document.getElementById('discount-value').value = cart.desconto;
    document.getElementById('discount-subtotal').textContent = formatCurrency(cart.subtotal);
    updateDiscountPreview();
    
    const modal = new bootstrap.Modal(document.getElementById('discountModal'));
    modal.show();
    
    // Listener para atualizar preview
    document.getElementById('discount-value').addEventListener('input', updateDiscountPreview);
}

function updateDiscountPreview() {
    const desconto = parseFloat(document.getElementById('discount-value').value) || 0;
    const total = cart.subtotal - desconto;
    
    document.getElementById('discount-amount').textContent = formatCurrency(desconto);
    document.getElementById('discount-total').textContent = formatCurrency(total);
}

async function applyDiscount() {
    const desconto = parseFloat(document.getElementById('discount-value').value) || 0;
    
    if (desconto < 0) {
        showToast('Desconto não pode ser negativo', 'error');
        return;
    }
    
    if (desconto > cart.subtotal) {
        showToast('Desconto não pode ser maior que o subtotal', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/vendas/${cart.sale_id}/desconto`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ desconto })
        });
        
        const data = await response.json();
        
        if (data.success) {
            await refreshCart();
            bootstrap.Modal.getInstance(document.getElementById('discountModal')).hide();
            showToast('Desconto aplicado!', 'success');
        } else {
            showToast(data.error || 'Erro ao aplicar desconto', 'error');
        }
    } catch (error) {
        console.error('Erro ao aplicar desconto:', error);
        showToast('Erro ao aplicar desconto', 'error');
    }
}

// ============================================================================
// PAGAMENTO E FINALIZAÇÃO
// ============================================================================

function showPaymentModal() {
    if (cart.items.length === 0) {
        showToast('Adicione produtos antes de finalizar', 'warning');
        return;
    }
    
    // Limpar intervalo de verificação PIX se existir
    stopPixPaymentCheck();
    
    // Resetar estado do modal completamente
    selectedPaymentMethod = null;
    currentPaymentId = null;
    
    document.querySelectorAll('.payment-method-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    document.getElementById('pix-section').style.display = 'none';
    document.getElementById('payment-confirmation').style.display = 'none';
    document.getElementById('btn-process-payment').style.display = 'none';
    document.getElementById('btn-process-payment').onclick = processPayment;
    document.getElementById('btn-process-payment').textContent = 'Confirmar Pagamento';
    
    // Limpar campos
    document.getElementById('payment-nome-cliente').value = '';
    document.getElementById('payment-cpf-cliente').value = '';
    
    // Atualizar total
    document.getElementById('payment-total').textContent = formatCurrency(cart.total);
    
    const modal = new bootstrap.Modal(document.getElementById('paymentModal'));
    modal.show();
}

function selectPaymentMethod(method) {
    selectedPaymentMethod = method;
    
    // Atualizar visual dos botões
    document.querySelectorAll('.payment-method-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    event.target.closest('.payment-method-btn').classList.add('selected');
    
    // Mostrar botão de confirmar
    document.getElementById('btn-process-payment').style.display = 'block';
    
    // Ocultar seção PIX
    document.getElementById('pix-section').style.display = 'none';
}

let currentPaymentId = null;
let pixCheckInterval = null;

async function processPayment() {
    if (!selectedPaymentMethod) {
        showToast('Selecione uma forma de pagamento', 'warning');
        return;
    }
    
    const nomeCliente = document.getElementById('payment-nome-cliente').value.trim();
    const cpfCliente = document.getElementById('payment-cpf-cliente').value.trim();
    
    try {
        showLoadingOverlay(true);
        
        const paymentData = {
            forma_pagamento: selectedPaymentMethod,
            nome: nomeCliente || 'Cliente',
            cpf: cpfCliente || null,
            email: 'cliente@lanchonete.com.br'
        };
        
        // PASSO 1: Preparar pagamento (NÃO finaliza ainda)
        const response = await fetch(`${API_BASE}/vendas/${cart.sale_id}/preparar-pagamento`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(paymentData)
        });
        
        const data = await response.json();
        
        showLoadingOverlay(false);
        
        if (!data.success) {
            showToast(data.error || 'Erro ao preparar pagamento', 'error');
            return;
        }
        
        const paymentInfo = data.data;
        
        // PIX: Mostrar QR Code REAL e aguardar confirmação MANUAL
        if (selectedPaymentMethod === 'pix') {
            document.getElementById('pix-section').style.display = 'block';
            
            // Exibir QR Code do Mercado Pago
            if (paymentInfo.qr_code_base64) {
                document.getElementById('pix-qr-code').src = paymentInfo.qr_code_base64;
                currentPaymentId = paymentInfo.payment_id;
                
                // Mostrar botão de confirmação manual (após cliente pagar)
                document.getElementById('btn-process-payment').textContent = '✅ Confirmar Pagamento PIX Recebido';
                document.getElementById('btn-process-payment').onclick = confirmManualPayment;
                document.getElementById('btn-process-payment').style.display = 'block';
                document.getElementById('btn-process-payment').classList.remove('btn-success');
                document.getElementById('btn-process-payment').classList.add('btn-primary');
                
                // TAMBÉM iniciar verificação automática em paralelo (a cada 5 segundos)
                startPixPaymentCheck();
                
                showToast('QR Code gerado! Cliente deve escanear e pagar. Clique em CONFIRMAR após verificar o pagamento no app.', 'info', 8000);
            } else {
                showToast('Erro ao gerar QR Code PIX', 'error');
                return;
            }
        }
        
        // DINHEIRO/CARTÃO: Mostrar botão de confirmação manual
        else {
            document.getElementById('btn-process-payment').textContent = 'Confirmar Pagamento Recebido';
            document.getElementById('btn-process-payment').onclick = confirmManualPayment;
            document.getElementById('btn-process-payment').style.display = 'block';
            
            showToast(paymentInfo.message || 'Aguardando confirmação...', 'info');
        }
        
    } catch (error) {
        console.error('Erro ao processar pagamento:', error);
        showLoadingOverlay(false);
        showToast('Erro ao processar pagamento', 'error');
    }
}

function startPixPaymentCheck() {
    // Salvar sale_id para usar no intervalo
    const saleIdForCheck = cart.sale_id;
    
    if (!saleIdForCheck) {
        console.error('❌ Erro: cart.sale_id está null ao iniciar verificação PIX!');
        return;
    }
    
    // Verificar status a cada 5 segundos (para não sobrecarregar API)
    pixCheckInterval = setInterval(async () => {
        try {
            // Usar sale_id salvo, não cart.sale_id (pode ter sido limpo)
            const response = await fetch(`${API_BASE}/vendas/${saleIdForCheck}/verificar-pix?payment_id=${currentPaymentId}`);
            const data = await response.json();
            
            if (data.success && data.data) {
                if (data.data.approved) {
                    // PAGAMENTO APROVADO AUTOMATICAMENTE!
                    stopPixPaymentCheck();
                    showToast('🎉 Pagamento PIX aprovado! Finalizando venda...', 'success', 5000);
                    
                    // Aguardar 1 segundo e finalizar
                    setTimeout(async () => {
                        await confirmManualPayment();
                    }, 1000);
                }
            }
        } catch (error) {
            console.error('Erro ao verificar PIX:', error);
        }
    }, 5000);
}

function stopPixPaymentCheck() {
    if (pixCheckInterval) {
        clearInterval(pixCheckInterval);
        pixCheckInterval = null;
    }
}

async function confirmManualPayment() {
    try {
        // IMPORTANTE: Salvar sale_id ANTES de qualquer coisa
        const saleIdToConfirm = cart.sale_id;
        
        if (!saleIdToConfirm) {
            console.error('❌ Erro: cart.sale_id está null!');
            showToast('Erro: Venda não encontrada. Recarregue a página.', 'error', 5000);
            return;
        }
        
        showLoadingOverlay(true);
        stopPixPaymentCheck();
        
        console.log('🔄 Confirmando pagamento para venda:', saleIdToConfirm);
        
        // PASSO 2: CONFIRMAR pagamento e FINALIZAR venda
        const response = await fetch(`${API_BASE}/vendas/${saleIdToConfirm}/confirmar-pagamento`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                forma_pagamento: selectedPaymentMethod
            })
        });
        
        // Ler resposta uma única vez
        const text = await response.text();
        console.log('📥 Resposta do servidor (raw):', text);
        
        // Verificar se a resposta é OK
        if (!response.ok) {
            console.error('❌ Erro HTTP:', response.status, text);
            showLoadingOverlay(false);
            
            // Tentar parsear erro para mensagem mais clara
            try {
                const errorData = JSON.parse(text);
                showToast(errorData.error || `Erro ao confirmar pagamento (${response.status})`, 'error', 5000);
            } catch {
                showToast(`Erro ao confirmar pagamento (${response.status})`, 'error', 5000);
            }
            return;
        }
        
        // Tentar parsear JSON
        let data;
        try {
            data = JSON.parse(text);
            console.log('📥 Resposta do servidor (parsed):', data);
        } catch (parseError) {
            console.error('❌ Erro ao parsear JSON:', parseError, 'Texto:', text);
            showLoadingOverlay(false);
            showToast('Erro ao processar resposta do servidor', 'error', 5000);
            return;
        }
        
        showLoadingOverlay(false);
        
        // Verificar se foi sucesso
        if (data.success && data.data) {
            console.log('✅ Pagamento confirmado com sucesso!', data);
            
            const numeroVenda = data.data.numero_venda || `#${saleIdToConfirm}`;
            const valorTotal = data.data.valor_total || cart.total;
            
            // Ocultar tudo e mostrar confirmação
            const pixSection = document.getElementById('pix-section');
            const btnProcess = document.getElementById('btn-process-payment');
            const paymentConfirmation = document.getElementById('payment-confirmation');
            const numeroVendaConfirmado = document.getElementById('numero-venda-confirmado');
            
            if (pixSection) pixSection.style.display = 'none';
            if (btnProcess) btnProcess.style.display = 'none';
            if (paymentConfirmation) {
                paymentConfirmation.style.display = 'block';
            }
            if (numeroVendaConfirmado) {
                numeroVendaConfirmado.textContent = numeroVenda;
            }
            
            // IMPORTANTE: Limpar carrinho IMEDIATAMENTE após sucesso
            console.log('🔄 Limpando carrinho após pagamento confirmado...');
            resetCart();
            
            // Fechar modal e atualizar dados após 2 segundos
            setTimeout(() => {
                const modal = bootstrap.Modal.getInstance(document.getElementById('paymentModal'));
                if (modal) {
                    modal.hide();
                }
                
                // Resetar modal para próximo uso
                if (pixSection) pixSection.style.display = 'none';
                if (paymentConfirmation) paymentConfirmation.style.display = 'none';
                if (btnProcess) {
                    btnProcess.style.display = 'block';
                    btnProcess.textContent = 'Confirmar Pagamento';
                    btnProcess.onclick = null; // Resetar onclick
                }
                
                // Atualizar dados
                loadDashboardMetrics();
                loadLastSales();
                
                showToast(`✅ Venda ${numeroVenda} finalizada! Total: ${formatCurrency(valorTotal)}`, 'success', 7000);
            }, 2000);
        } else {
            // Erro retornado pelo servidor
            const errorMsg = data.error || data.message || 'Erro ao finalizar venda';
            console.error('❌ Erro do servidor:', errorMsg, 'Data completa:', data);
            
            // IMPORTANTE: Se a venda foi finalizada no backend mas retornou erro no frontend,
            // ainda assim limpar o carrinho para evitar inconsistências
            if (response.ok && response.status === 200) {
                console.warn('⚠️ Venda pode ter sido finalizada no backend, mas resposta não está correta. Limpando carrinho por segurança.');
                resetCart();
            }
            
            showToast(errorMsg, 'error', 5000);
        }
    } catch (error) {
        console.error('Erro ao confirmar pagamento:', error);
        showLoadingOverlay(false);
        stopPixPaymentCheck();
        showToast(`Erro ao confirmar pagamento: ${error.message}`, 'error', 5000);
    }
}

// Limpar intervalo ao fechar modal
document.addEventListener('DOMContentLoaded', function() {
    const paymentModal = document.getElementById('paymentModal');
    if (paymentModal) {
        paymentModal.addEventListener('hidden.bs.modal', function() {
            stopPixPaymentCheck();
        });
    }
});

// ============================================================================
// VENDAS ABERTAS
// ============================================================================

async function showOpenSales() {
    const modal = new bootstrap.Modal(document.getElementById('openSalesModal'));
    modal.show();
    
    await loadOpenSales();
}

async function loadOpenSales() {
    try {
        const response = await fetch(`${API_BASE}/vendas/abertas`);
        const data = await response.json();
        
        const tbody = document.getElementById('open-sales-table');
        
        if (data.success && data.data) {
            if (data.data.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" class="text-center">Nenhuma venda aberta</td></tr>';
                return;
            }
            
            tbody.innerHTML = data.data.map(v => `
                <tr>
                    <td>${v.id_venda}</td>
                    <td>${formatDateTime(v.data_hora_venda)}</td>
                    <td>${v.nome_cliente || '-'}</td>
                    <td><span class="badge bg-info">${v.total_itens}</span></td>
                    <td class="text-success"><strong>${formatCurrency(v.valor_total)}</strong></td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="loadSale(${v.id_venda})">
                            <i class="bi bi-arrow-right"></i> Continuar
                        </button>
                        <button class="btn btn-sm btn-danger" onclick="cancelSale(${v.id_venda})">
                            <i class="bi bi-x"></i>
                        </button>
                    </td>
                </tr>
            `).join('');
        }
    } catch (error) {
        console.error('Erro ao carregar vendas abertas:', error);
    }
}

async function loadSale(saleId) {
    try {
        const response = await fetch(`${API_BASE}/vendas/${saleId}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            cart.sale_id = saleId;
            cart.items = data.data.itens || [];
            cart.subtotal = parseFloat(data.data.subtotal || 0);
            cart.desconto = parseFloat(data.data.desconto || 0);
            cart.total = parseFloat(data.data.valor_total || 0);
            
            displayCart(cart.items);
            updateTotals();
            
            bootstrap.Modal.getInstance(document.getElementById('openSalesModal')).hide();
            showToast('Venda carregada!', 'success');
        }
    } catch (error) {
        console.error('Erro ao carregar venda:', error);
        showToast('Erro ao carregar venda', 'error');
    }
}

async function cancelSale(saleId) {
    if (!confirm('Deseja realmente cancelar esta venda?')) return;
    
    const motivo = prompt('Motivo do cancelamento:');
    if (!motivo) return;
    
    try {
        const response = await fetch(`${API_BASE}/vendas/${saleId}/cancelar`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ motivo })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('Venda cancelada', 'success');
            
            if (cart.sale_id === saleId) {
                resetCart();
            }
            
            await loadOpenSales();
            loadDashboardMetrics();
        } else {
            showToast(data.error || 'Erro ao cancelar venda', 'error');
        }
    } catch (error) {
        console.error('Erro ao cancelar venda:', error);
        showToast('Erro ao cancelar venda', 'error');
    }
}

// ============================================================================
// ÚLTIMAS VENDAS (RODAPÉ)
// ============================================================================

let ultimasVendasVisible = false;

function toggleUltimasVendas() {
    const footer = document.getElementById('ultimas-vendas-footer');
    const btnText = document.getElementById('btn-vendas-text');
    const btnToggle = document.getElementById('btn-toggle-vendas');
    const pdvMain = document.querySelector('.pdv-main');
    
    if (!footer) return;
    
    ultimasVendasVisible = !ultimasVendasVisible;
    
    if (ultimasVendasVisible) {
        // Mostrar rodapé
        footer.style.display = 'flex';
        // Forçar reflow para animação funcionar
        setTimeout(() => {
            footer.classList.add('show');
            // Adicionar padding ao conteúdo principal para não ficar escondido
            if (pdvMain) {
                pdvMain.style.paddingBottom = '300px';
            }
        }, 10);
        
        // Atualizar botão
        if (btnText) btnText.textContent = 'Ocultar Vendas';
        if (btnToggle) {
            btnToggle.classList.remove('btn-secondary');
            btnToggle.classList.add('btn-light');
            btnToggle.querySelector('i').className = 'bi bi-chevron-up';
        }
        
        // Carregar vendas se ainda não foram carregadas
        loadLastSales();
    } else {
        // Ocultar rodapé
        footer.classList.remove('show');
        // Remover padding do conteúdo principal
        if (pdvMain) {
            pdvMain.style.paddingBottom = '0';
        }
        setTimeout(() => {
            footer.style.display = 'none';
        }, 300); // Aguardar animação terminar
        
        // Atualizar botão
        if (btnText) btnText.textContent = 'Ver Vendas';
        if (btnToggle) {
            btnToggle.classList.remove('btn-light');
            btnToggle.classList.add('btn-secondary');
            btnToggle.querySelector('i').className = 'bi bi-clock-history';
        }
    }
}

async function loadLastSales() {
    try {
        const response = await fetch(`${API_BASE}/relatorios/ultimas-vendas`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayLastSales(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar últimas vendas:', error);
    }
}

function displayLastSales(vendas) {
    const container = document.getElementById('ultimas-vendas-list');
    const totalEl = document.getElementById('total-vendas-hoje');
    
    if (!container) return;
    
    if (!Array.isArray(vendas) || vendas.length === 0) {
        container.innerHTML = `
            <div class="text-center py-2">
                <small class="text-muted">Nenhuma venda finalizada hoje</small>
            </div>
        `;
        if (totalEl) totalEl.textContent = '0 vendas hoje';
        return;
    }
    
    // Atualizar contador
    const totalValue = vendas.reduce((sum, v) => sum + parseFloat(v.valor_total || 0), 0);
    if (totalEl) {
        totalEl.textContent = `${vendas.length} vendas | Total: ${formatCurrency(totalValue)}`;
    }
    
    container.innerHTML = vendas.map(v => {
        const paymentIcons = {
            'dinheiro': 'cash-stack',
            'pix': 'qr-code',
            'debito': 'credit-card',
            'credito': 'credit-card-2-front',
            'vale': 'ticket-perforated'
        };
        
        const paymentColors = {
            'dinheiro': 'success',
            'pix': 'info',
            'debito': 'primary',
            'credito': 'warning',
            'vale': 'secondary'
        };
        
        const icon = paymentIcons[v.forma_pagamento] || 'cash';
        const color = paymentColors[v.forma_pagamento] || 'secondary';
        
        return `
        <div class="venda-item">
            <div class="venda-item-info">
                <div class="venda-numero">${v.numero_venda || `#${v.id_venda}`}</div>
                <div class="venda-details">
                    <i class="bi bi-clock"></i> ${formatDateTime(v.data_hora_venda)}
                    ${v.nome_cliente ? ` | <i class="bi bi-person"></i> ${v.nome_cliente}` : ''}
                    | <i class="bi bi-basket"></i> ${v.total_itens} itens
                </div>
            </div>
            <div class="text-end">
                <div class="venda-valor">${formatCurrency(v.valor_total)}</div>
                <span class="badge bg-${color} venda-badge">
                    <i class="bi bi-${icon}"></i> ${v.forma_pagamento.toUpperCase()}
                </span>
            </div>
        </div>
        `;
    }).join('');
}

async function refreshLastSales() {
    showToast('Atualizando vendas...', 'info', 2000);
    await loadLastSales();
    showToast('Vendas atualizadas!', 'success', 2000);
}

// ============================================================================
// RELATÓRIOS
// ============================================================================

async function showMyReports() {
    const modal = new bootstrap.Modal(document.getElementById('myReportsModal'));
    modal.show();
    
    await loadMyReports();
}

async function loadMyReports() {
    try {
        const today = new Date().toISOString().split('T')[0];
        
        const response = await fetch(`${API_BASE}/relatorios/minhas-vendas?data_inicio=${today}&data_fim=${today}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const report = data.data;
            
            document.getElementById('my-total-vendas').textContent = report.total_vendas;
            document.getElementById('my-faturamento').textContent = formatCurrency(report.faturamento_total);
            document.getElementById('my-periodo').textContent = 'Hoje';
            
            const tbody = document.getElementById('my-sales-table');
            
            if (report.vendas.length === 0) {
                tbody.innerHTML = '<tr><td colspan="7" class="text-center">Nenhuma venda hoje</td></tr>';
                return;
            }
            
            tbody.innerHTML = report.vendas.map(v => {
                const statusClass = {
                    'finalizada': 'success',
                    'aberta': 'warning',
                    'cancelada': 'danger'
                };
                
                return `
                <tr>
                    <td><strong>${v.numero_venda || v.id_venda}</strong></td>
                    <td>${formatDateTime(v.data_hora_venda)}</td>
                    <td>${v.nome_cliente || '-'}</td>
                    <td><span class="badge bg-info">${v.total_itens}</span></td>
                    <td><span class="badge bg-secondary">${v.forma_pagamento.toUpperCase()}</span></td>
                    <td class="text-success"><strong>${formatCurrency(v.valor_total)}</strong></td>
                    <td><span class="badge bg-${statusClass[v.status_venda]}">${v.status_venda.toUpperCase()}</span></td>
                </tr>
                `;
            }).join('');
        }
    } catch (error) {
        console.error('Erro ao carregar relatório:', error);
    }
}

// ============================================================================
// CAIXA
// ============================================================================

async function showCaixaStatus() {
    const modal = new bootstrap.Modal(document.getElementById('caixaModal'));
    modal.show();
    
    await loadCaixaStatus();
}

async function loadCaixaStatus() {
    try {
        const response = await fetch(`${API_BASE}/caixa/atual`);
        const data = await response.json();
        
        const container = document.getElementById('caixa-modal-content');
        const footer = document.getElementById('caixa-modal-footer');
        
        if (data.success && data.data) {
            const c = data.data;
            container.innerHTML = `
                <div class="row text-center">
                    <div class="col-md-3">
                        <h6 class="text-muted">Status</h6>
                        <h4><span class="badge bg-success">ABERTO</span></h4>
                    </div>
                    <div class="col-md-3">
                        <h6 class="text-muted">Valor Inicial</h6>
                        <h4>${formatCurrency(c.valor_inicial)}</h4>
                    </div>
                    <div class="col-md-3">
                        <h6 class="text-muted">Vendas</h6>
                        <h4 class="text-success">${formatCurrency(c.valor_vendas)}</h4>
                    </div>
                    <div class="col-md-3">
                        <h6 class="text-muted">Total Esperado</h6>
                        <h4 class="text-primary">${formatCurrency(c.valor_esperado)}</h4>
                    </div>
                    <div class="col-12 mt-3">
                        <small class="text-muted">
                            <i class="bi bi-person"></i> Aberto por: ${c.usuario_abertura_nome}
                            <br>
                            <i class="bi bi-clock"></i> ${formatDateTime(c.data_hora_abertura)}
                        </small>
                    </div>
                </div>
            `;
            
            // Mostrar botão de fechar apenas para gerente/proprietário
            footer.innerHTML = `
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fechar</button>
            `;
        } else {
            container.innerHTML = `
                <div class="alert alert-warning text-center">
                    <i class="bi bi-exclamation-triangle" style="font-size: 2rem;"></i>
                    <h5 class="mt-3">Caixa Fechado</h5>
                    <p class="mb-0">Não é possível realizar vendas com o caixa fechado.</p>
                    <p class="mt-2">Abra o caixa para iniciar o atendimento.</p>
                </div>
            `;
            
            // Mostrar botão de abrir
            footer.innerHTML = `
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fechar</button>
                <button type="button" class="btn btn-success btn-lg" onclick="showOpenCaixaModal()">
                    <i class="bi bi-unlock"></i> Abrir Caixa
                </button>
            `;
        }
    } catch (error) {
        console.error('Erro ao carregar status do caixa:', error);
    }
}

function showOpenCaixaModal() {
    // Fechar modal de status
    const statusModal = bootstrap.Modal.getInstance(document.getElementById('caixaModal'));
    if (statusModal) statusModal.hide();
    
    // Abrir modal de abertura
    document.getElementById('open-caixa-valor').value = '0.00';
    
    const modal = new bootstrap.Modal(document.getElementById('openCaixaModal'));
    modal.show();
    
    // Focar no input
    setTimeout(() => {
        document.getElementById('open-caixa-valor').focus();
        document.getElementById('open-caixa-valor').select();
    }, 500);
}

async function confirmOpenCaixa() {
    const valor = parseFloat(document.getElementById('open-caixa-valor').value);
    
    if (isNaN(valor) || valor < 0) {
        showToast('Valor inicial inválido', 'error');
        return;
    }
    
    try {
        showLoadingOverlay(true);
        
        const response = await fetch(`${API_BASE}/caixa/abrir`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                valor_inicial: valor
            })
        });
        
        const data = await response.json();
        
        showLoadingOverlay(false);
        
        if (data.success) {
            showToast('Caixa aberto com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('openCaixaModal')).hide();
            checkCaixaStatus();
        } else {
            showToast(data.error || 'Erro ao abrir caixa', 'error');
        }
    } catch (error) {
        console.error('Erro ao abrir caixa:', error);
        showLoadingOverlay(false);
        showToast('Erro ao abrir caixa', 'error');
    }
}

function showCloseCaixaModal() {
    // Buscar caixa atual para mostrar resumo
    fetch(`${API_BASE}/caixa/atual`)
        .then(res => res.json())
        .then(data => {
            if (data.success && data.data) {
                const c = data.data;
                
                document.getElementById('close-caixa-summary').innerHTML = `
                    <div class="col-md-3 text-center">
                        <h6 class="text-muted">Valor Inicial</h6>
                        <h4>${formatCurrency(c.valor_inicial)}</h4>
                    </div>
                    <div class="col-md-3 text-center">
                        <h6 class="text-muted">Vendas</h6>
                        <h4 class="text-success">${formatCurrency(c.valor_vendas)}</h4>
                    </div>
                    <div class="col-md-3 text-center">
                        <h6 class="text-muted">Retiradas</h6>
                        <h4 class="text-danger">${formatCurrency(c.valor_retiradas || 0)}</h4>
                    </div>
                    <div class="col-md-3 text-center">
                        <h6 class="text-muted">Esperado</h6>
                        <h4 class="text-primary"><strong>${formatCurrency(c.valor_esperado)}</strong></h4>
                    </div>
                `;
                
                // Preencher campo com valor esperado
                document.getElementById('close-caixa-valor').value = parseFloat(c.valor_esperado).toFixed(2);
                
                // Listener para calcular diferença
                document.getElementById('close-caixa-valor').addEventListener('input', function() {
                    const valorInformado = parseFloat(this.value) || 0;
                    const diferenca = valorInformado - parseFloat(c.valor_esperado);
                    
                    document.getElementById('diferenca-valor').textContent = formatCurrency(diferenca);
                    document.getElementById('diferenca-valor').className = diferenca >= 0 ? 'text-success' : 'text-danger';
                    document.getElementById('close-caixa-diferenca').style.display = 'block';
                });
                
                const modal = new bootstrap.Modal(document.getElementById('closeCaixaModal'));
                modal.show();
            } else {
                showToast('Não há caixa aberto para fechar', 'warning');
            }
        })
        .catch(error => {
            console.error('Erro:', error);
            showToast('Erro ao carregar dados do caixa', 'error');
        });
}

async function confirmCloseCaixa() {
    const valorInformado = parseFloat(document.getElementById('close-caixa-valor').value);
    const observacoes = document.getElementById('close-caixa-obs').value.trim();
    
    if (isNaN(valorInformado) || valorInformado < 0) {
        showToast('Valor informado inválido', 'error');
        return;
    }
    
    if (!confirm('Confirma o fechamento do caixa? Esta ação não pode ser desfeita.')) {
        return;
    }
    
    try {
        showLoadingOverlay(true);
        
        const response = await fetch(`${API_BASE}/caixa/fechar`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                valor_informado: valorInformado,
                observacoes: observacoes
            })
        });
        
        const data = await response.json();
        
        showLoadingOverlay(false);
        
        if (data.success) {
            const diferenca = data.data.diferenca || 0;
            const diferencaMsg = diferenca >= 0 
                ? `Sobra: ${formatCurrency(diferenca)}` 
                : `Falta: ${formatCurrency(Math.abs(diferenca))}`;
            
            showToast(`Caixa fechado! ${diferencaMsg}`, diferenca >= 0 ? 'success' : 'warning');
            bootstrap.Modal.getInstance(document.getElementById('closeCaixaModal')).hide();
            checkCaixaStatus();
        } else {
            showToast(data.error || 'Erro ao fechar caixa', 'error');
        }
    } catch (error) {
        console.error('Erro ao fechar caixa:', error);
        showLoadingOverlay(false);
        showToast('Erro ao fechar caixa', 'error');
    }
}

// ============================================================================
// FUNÇÕES UTILITÁRIAS
// ============================================================================

function formatCurrency(value) {
    const num = parseFloat(value) || 0;
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(num);
}

function formatDateTime(dateString) {
    if (!dateString) return '-';
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('pt-BR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    }).format(date);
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
    
    // Aumentar tempo de exibição
    const bsToast = new bootstrap.Toast(toast, {
        delay: duration
    });
    bsToast.show();
}

function showLoading(show, section) {
    const loadingEl = document.getElementById(`${section}-loading`);
    if (loadingEl) {
        loadingEl.style.display = show ? 'block' : 'none';
    }
}

function showEmpty(show, section) {
    const emptyEl = document.getElementById(`${section}-empty`);
    if (emptyEl) {
        emptyEl.style.display = show ? 'block' : 'none';
    }
}

function showLoadingOverlay(show) {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.style.display = show ? 'flex' : 'none';
    }
}

// ============================================================================
// CONSOLE DEBUG
// ============================================================================

console.log('🛒 PDV - Dashboard Atendente JS carregado');
console.log('📡 API Base:', API_BASE);
console.log('✅ Sistema pronto para vendas');


