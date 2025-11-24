/**
 * Dashboard Proprietário - Lógica Frontend
 * Sistema de Controle de Vendas e Estoque
 */

// ============================================================================
// CONSTANTES E CONFIGURAÇÃO
// ============================================================================

const API_BASE = '/proprietario/api';
let currentEditingId = null;
let currentEditingType = null;
let categoriesCache = [];

// ============================================================================
// INICIALIZAÇÃO
// ============================================================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Dashboard Proprietário carregado');
    
    // Carregar dados iniciais
    loadDashboardMetrics();
    loadProducts();
    loadMonthlyComparison();
    loadLowStockAlert();
    loadEstoqueAlertBadge();
    
    // Configurar event listeners das tabs
    setupTabListeners();
    
    // Configurar busca de produtos
    setupProductSearch();
    
    // Carregar categorias para os selects
    loadCategoriasForSelect();
    
    // Configurar listener para checkbox de perecível
    const perecivelCheckbox = document.getElementById('product-perecivel');
    if (perecivelCheckbox) {
        perecivelCheckbox.addEventListener('change', toggleDiasValidade);
    }
    
    // Configurar listener para tipo de produto (mostrar/ocultar destaque)
    const tipoSelect = document.getElementById('product-tipo');
    if (tipoSelect) {
        tipoSelect.addEventListener('change', function() {
            const isVitrine = this.value === 'vitrine';
            const destaqueContainer = document.getElementById('product-destaque').closest('.col-md-4');
            if (destaqueContainer) {
                destaqueContainer.style.display = isVitrine ? 'block' : 'none';
                if (!isVitrine) {
                    document.getElementById('product-destaque').checked = false;
                }
            }
        });
    }
    
    // Auto-refresh a cada 60 segundos
    setInterval(loadDashboardMetrics, 60000);
});

// ============================================================================
// SETUP E CONFIGURAÇÕES
// ============================================================================

function setupTabListeners() {
    const tabs = document.querySelectorAll('button[data-bs-toggle="tab"]');
    tabs.forEach(tab => {
        tab.addEventListener('shown.bs.tab', function(event) {
            const target = event.target.getAttribute('data-bs-target');
            
            switch(target) {
                case '#produtos':
                    loadProducts();
                    break;
                case '#categorias':
                    loadCategories();
                    break;
                case '#fornecedores':
                    loadSuppliers();
                    break;
                case '#usuarios':
                    loadUsers();
                    break;
                case '#relatorios':
                    loadReports();
                    break;
                case '#estoque':
                    loadEstoque();
                    break;
            }
        });
    });
}

function setupProductSearch() {
    const searchInput = document.getElementById('search-produtos');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function(e) {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                const term = e.target.value.trim();
                if (term.length >= 2) {
                    searchProducts(term);
                } else if (term.length === 0) {
                    loadProducts();
                }
            }, 300);
        });
    }
}

// ============================================================================
// MÉTRICAS DO DASHBOARD
// ============================================================================

async function loadDashboardMetrics() {
    try {
        const response = await fetch(`${API_BASE}/relatorios/resumo`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const metrics = data.data;
            
            // Atualizar cards de métricas
            updateMetricCard('metric-faturamento', formatCurrency(metrics.faturamento_hoje));
            updateMetricCard('metric-vendas', metrics.vendas_hoje);
            updateMetricCard('metric-ticket', formatCurrency(metrics.ticket_medio_hoje || 0));
            updateMetricCard('metric-estoque-baixo', metrics.produtos_estoque_baixo);
        }
    } catch (error) {
        console.error('Erro ao carregar métricas:', error);
    }
}

async function loadMonthlyComparison() {
    try {
        const response = await fetch(`${API_BASE}/relatorios/comparacao-mensal`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const comp = data.data;
            displayMonthlyComparison(comp);
            
            // Atualizar variações nos cards
            updateChangeIndicator('change-faturamento', comp.variacao_faturamento);
            updateChangeIndicator('change-vendas', comp.variacao_vendas);
        }
    } catch (error) {
        console.error('Erro ao carregar comparação mensal:', error);
    }
}

function displayMonthlyComparison(data) {
    const container = document.getElementById('monthly-comparison');
    if (!container) return;
    
    container.innerHTML = `
        <div class="comparison-item">
            <span class="comparison-label">Faturamento</span>
            <div class="comparison-values">
                <span class="comparison-current">${formatCurrency(data.faturamento_atual)}</span>
                <span class="stat-change ${data.variacao_faturamento >= 0 ? 'positive' : 'negative'}">
                    <i class="bi bi-arrow-${data.variacao_faturamento >= 0 ? 'up' : 'down'}"></i>
                    ${Math.abs(data.variacao_faturamento).toFixed(1)}%
                </span>
            </div>
        </div>
        <div class="comparison-item">
            <span class="comparison-label">Vendas</span>
            <div class="comparison-values">
                <span class="comparison-current">${data.vendas_atual}</span>
                <span class="stat-change ${data.variacao_vendas >= 0 ? 'positive' : 'negative'}">
                    <i class="bi bi-arrow-${data.variacao_vendas >= 0 ? 'up' : 'down'}"></i>
                    ${Math.abs(data.variacao_vendas).toFixed(1)}%
                </span>
            </div>
        </div>
    `;
}

async function loadLowStockAlert() {
    try {
        const response = await fetch(`${API_BASE}/relatorios/estoque-baixo?limite=10`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayLowStockProducts(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar estoque baixo:', error);
    }
}

async function loadEstoqueAlertBadge() {
    try {
        const response = await fetch(`${API_BASE}/estoque/produtos`);
        const data = await response.json();
        
        if (data.success && data.data) {
            updateEstoqueAlertBadge(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar badge de estoque:', error);
    }
}

function displayLowStockProducts(products) {
    const container = document.getElementById('low-stock-list');
    if (!container) return;
    
    if (products.length === 0) {
        container.innerHTML = '<div class="empty-state"><i class="bi bi-check-circle"></i><h5>Todos os estoques OK!</h5></div>';
        return;
    }
    
    container.innerHTML = products.map(p => `
        <div class="list-item">
            <div>
                <div class="list-item-title">${p.nome_produto}</div>
                <div class="list-item-subtitle">${p.nome_categoria}</div>
            </div>
            <div class="text-end">
                <div class="list-item-value text-danger">${p.estoque_atual}</div>
                <div class="list-item-subtitle">Mín: ${p.estoque_minimo}</div>
            </div>
        </div>
    `).join('');
}

function updateMetricCard(elementId, value) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = value;
        element.classList.add('pulse-animation');
        setTimeout(() => element.classList.remove('pulse-animation'), 1000);
    }
}

function updateChangeIndicator(elementId, value) {
    const element = document.getElementById(elementId);
    if (element && value !== undefined) {
        const isPositive = value >= 0;
        element.className = `metric-change ${isPositive ? 'positive' : 'negative'}`;
        element.innerHTML = `
            <i class="bi bi-arrow-${isPositive ? 'up' : 'down'}"></i>
            ${Math.abs(value).toFixed(1)}%
        `;
    }
}

// ============================================================================
// GESTÃO DE PRODUTOS
// ============================================================================

async function loadProducts() {
    try {
        const loadingEl = document.getElementById('produtos-loading');
        const gridEl = document.getElementById('produtos-grid');
        const emptyEl = document.getElementById('produtos-empty');
        
        if (loadingEl) loadingEl.style.display = 'block';
        if (gridEl) gridEl.innerHTML = '';
        if (emptyEl) emptyEl.style.display = 'none';
        
        const response = await fetch(`${API_BASE}/produtos`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (loadingEl) loadingEl.style.display = 'none';
        
        if (data && data.success && Array.isArray(data.data)) {
            if (data.data.length === 0) {
                if (emptyEl) emptyEl.style.display = 'block';
                if (gridEl) gridEl.innerHTML = '';
            } else {
                displayProducts(data.data);
            }
        } else {
            const errorMsg = data?.error || 'Erro ao carregar produtos';
            console.error('Erro na resposta da API:', data);
            showToast(errorMsg, 'error');
            if (emptyEl) emptyEl.style.display = 'block';
            if (gridEl) gridEl.innerHTML = '';
        }
    } catch (error) {
        console.error('Erro ao carregar produtos:', error);
        showToast(`Erro ao carregar produtos: ${error.message}`, 'error');
        const loadingEl = document.getElementById('produtos-loading');
        const gridEl = document.getElementById('produtos-grid');
        const emptyEl = document.getElementById('produtos-empty');
        if (loadingEl) loadingEl.style.display = 'none';
        if (emptyEl) emptyEl.style.display = 'block';
        if (gridEl) gridEl.innerHTML = '';
    }
}

function displayProducts(products) {
    const gridEl = document.getElementById('produtos-grid');
    const emptyEl = document.getElementById('produtos-empty');
    
    if (!gridEl) {
        console.error('Elemento produtos-grid não encontrado');
        return;
    }
    
    if (!Array.isArray(products) || products.length === 0) {
        if (emptyEl) emptyEl.style.display = 'block';
        gridEl.innerHTML = '';
        return;
    }
    
    if (emptyEl) emptyEl.style.display = 'none';
    
    try {
        gridEl.innerHTML = products.map(p => {
            // Validação e sanitização de dados
            if (!p || !p.nome_produto) {
                console.warn('Produto inválido:', p);
                return '';
            }
            
            const nomeProdutoEscaped = String(p.nome_produto).replace(/'/g, "\\'").replace(/"/g, '&quot;');
            const imagemSrc = (p.imagem_url && p.imagem_url.trim()) ? p.imagem_url : '/static/img/no-image.svg';
            const margemLucro = p.margem_lucro ? parseFloat(p.margem_lucro) : 0;
            const estoqueAtual = p.estoque_atual !== undefined ? parseInt(p.estoque_atual) : 0;
            const estoqueMinimo = p.estoque_minimo !== undefined ? parseInt(p.estoque_minimo) : 0;
            const isLowStock = estoqueAtual <= estoqueMinimo && (p.controla_estoque !== false);
        
        return `
        <div class="col-md-6 col-lg-4 col-xl-3">
            <div class="product-card ${!p.ativo ? 'inactive' : ''} ${p.destaque ? 'featured' : ''}">
                <div class="product-image-container">
                    <img src="${imagemSrc}" alt="${nomeProdutoEscaped}" class="product-image" onerror="this.src='/static/img/no-image.svg'">
                    ${p.destaque ? '<span class="product-badge featured-badge"><i class="bi bi-star-fill"></i> Destaque</span>' : ''}
                    ${!p.ativo ? '<span class="product-badge inactive-badge">Inativo</span>' : ''}
                    ${isLowStock ? '<span class="product-badge stock-badge"><i class="bi bi-exclamation-triangle"></i> Estoque Baixo</span>' : ''}
                </div>
                <div class="product-body">
                    <div class="product-header">
                        <h5 class="product-title" title="${nomeProdutoEscaped}">${nomeProdutoEscaped}</h5>
                        <span class="product-id">#${p.id_produto}</span>
                    </div>
                    <div class="product-category">
                        <i class="bi bi-tag"></i> ${p.nome_categoria || 'Sem categoria'}
                    </div>
                    ${p.descricao ? `<p class="product-description" title="${p.descricao.replace(/"/g, '&quot;')}">${p.descricao.length > 60 ? p.descricao.substring(0, 60) + '...' : p.descricao}</p>` : ''}
                    <div class="product-info">
                        <div class="product-price">
                            <span class="price-label">Preço Venda</span>
                            <span class="price-value">${formatCurrency(p.preco_venda)}</span>
                        </div>
                        <div class="product-margin">
                            <span class="margin-label">Margem</span>
                            <span class="badge ${margemLucro > 100 ? 'bg-success' : margemLucro > 50 ? 'bg-warning' : 'bg-danger'}">
                                ${margemLucro.toFixed(1)}%
                            </span>
                        </div>
                    </div>
                    <div class="product-stock">
                        <div class="stock-info">
                            <i class="bi bi-box-seam"></i>
                            <span>Estoque: <strong class="${isLowStock ? 'text-danger' : 'text-success'}">${estoqueAtual}</strong> / Mín: ${estoqueMinimo}</span>
                        </div>
                        ${p.codigo_barras ? `<div class="product-barcode"><small><i class="bi bi-upc"></i> ${p.codigo_barras}</small></div>` : ''}
                    </div>
                    <div class="product-actions">
                        <button class="btn btn-sm btn-primary" onclick="editProduct(${p.id_produto})" title="Editar">
                            <i class="bi bi-pencil"></i> Editar
                        </button>
                        <button class="btn btn-sm btn-info" onclick="viewProduct(${p.id_produto})" title="Ver detalhes">
                            <i class="bi bi-eye"></i>
                        </button>
                        <button class="btn btn-sm btn-danger" onclick="deleteProduct(${p.id_produto}, '${nomeProdutoEscaped}')" title="Desativar">
                            <i class="bi bi-trash"></i>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
        }).filter(card => card !== '').join('');
    } catch (error) {
        console.error('Erro ao renderizar produtos:', error);
        showToast('Erro ao exibir produtos', 'error');
        if (emptyEl) emptyEl.style.display = 'block';
        gridEl.innerHTML = '';
    }
}

async function searchProducts(term) {
    try {
        const loadingEl = document.getElementById('produtos-loading');
        const gridEl = document.getElementById('produtos-grid');
        const emptyEl = document.getElementById('produtos-empty');
        
        if (!term || term.trim() === '') {
            loadProducts();
            return;
        }
        
        if (loadingEl) loadingEl.style.display = 'block';
        if (gridEl) gridEl.innerHTML = '';
        if (emptyEl) emptyEl.style.display = 'none';
        
        const response = await fetch(`${API_BASE}/produtos/buscar?q=${encodeURIComponent(term)}`);
        const data = await response.json();
        
        if (loadingEl) loadingEl.style.display = 'none';
        
        if (data.success && data.data) {
            if (data.data.length === 0) {
                if (emptyEl) emptyEl.style.display = 'block';
            } else {
                displayProducts(data.data);
            }
        } else {
            showToast(data.error || 'Erro ao buscar produtos', 'error');
        }
    } catch (error) {
        console.error('Erro ao buscar produtos:', error);
        showToast('Erro ao buscar produtos', 'error');
        const loadingEl = document.getElementById('produtos-loading');
        const emptyEl = document.getElementById('produtos-empty');
        if (loadingEl) loadingEl.style.display = 'none';
        if (emptyEl) emptyEl.style.display = 'block';
    }
}

function showCreateProductModal() {
    currentEditingId = null;
    currentEditingType = 'product';
    
    document.getElementById('productModalTitle').innerHTML = '<i class="bi bi-box-seam"></i> Novo Produto';
    document.getElementById('productForm').reset();
    document.getElementById('product-id').value = '';
    document.getElementById('product-imagem-url').value = '';
    document.getElementById('product-tipo').value = 'vitrine'; // Padrão: vitrine
    document.getElementById('product-controla-estoque').checked = true; // Padrão: controla estoque
    
    // Reset image preview
    document.getElementById('upload-placeholder').style.display = 'block';
    document.getElementById('image-preview').style.display = 'none';
    
    // Ocultar campo de dias de validade inicialmente
    toggleDiasValidade();
    
    const modal = new bootstrap.Modal(document.getElementById('productModal'));
    modal.show();
}

function toggleDiasValidade() {
    const perecivel = document.getElementById('product-perecivel').checked;
    const container = document.getElementById('dias-validade-container');
    if (container) {
        container.style.display = perecivel ? 'block' : 'none';
        if (!perecivel) {
            document.getElementById('product-dias-validade').value = '';
        }
    }
}

async function editProduct(productId) {
    try {
        const response = await fetch(`${API_BASE}/produtos/${productId}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const p = data.data;
            currentEditingId = productId;
            currentEditingType = 'product';
            
            document.getElementById('productModalTitle').innerHTML = '<i class="bi bi-pencil"></i> Editar Produto';
            document.getElementById('product-id').value = p.id_produto;
            document.getElementById('product-nome').value = p.nome_produto;
            document.getElementById('product-categoria').value = p.id_categoria;
            document.getElementById('product-descricao').value = p.descricao || '';
            document.getElementById('product-preco-custo').value = p.preco_custo;
            document.getElementById('product-preco-venda').value = p.preco_venda;
            document.getElementById('product-unidade').value = p.unidade_medida;
            document.getElementById('product-estoque-atual').value = p.estoque_atual;
            document.getElementById('product-estoque-minimo').value = p.estoque_minimo;
            document.getElementById('product-codigo-barras').value = p.codigo_barras || '';
            document.getElementById('product-imagem-url').value = p.imagem_url || '';
            document.getElementById('product-controla-estoque').checked = bool(p.controla_estoque);
            document.getElementById('product-perecivel').checked = bool(p.perecivel);
            document.getElementById('product-dias-validade').value = p.dias_validade || '';
            document.getElementById('product-destaque').checked = bool(p.destaque);
            
            // Definir tipo de produto (vitrine/cozinha)
            document.getElementById('product-tipo').value = bool(p.ativo) ? 'vitrine' : 'cozinha';
            
            // Mostrar/ocultar campo de dias de validade
            toggleDiasValidade();
            
            // Mostrar preview da imagem se existir
            if (p.imagem_url) {
                document.getElementById('preview-img').src = p.imagem_url;
                document.getElementById('upload-placeholder').style.display = 'none';
                document.getElementById('image-preview').style.display = 'block';
            } else {
                clearImagePreview();
            }
            
            const modal = new bootstrap.Modal(document.getElementById('productModal'));
            modal.show();
        }
    } catch (error) {
        console.error('Erro ao carregar produto:', error);
        showToast('Erro ao carregar produto', 'error');
    }
}

async function saveProduct() {
    const tipoProduto = document.getElementById('product-tipo').value;
    const isVitrine = tipoProduto === 'vitrine';
    
    const productData = {
        id_categoria: parseInt(document.getElementById('product-categoria').value),
        nome_produto: document.getElementById('product-nome').value.trim(),
        descricao: document.getElementById('product-descricao').value.trim(),
        preco_custo: parseFloat(document.getElementById('product-preco-custo').value) || 0,
        preco_venda: parseFloat(document.getElementById('product-preco-venda').value),
        unidade_medida: document.getElementById('product-unidade').value,
        estoque_atual: parseInt(document.getElementById('product-estoque-atual').value) || 0,
        estoque_minimo: parseInt(document.getElementById('product-estoque-minimo').value) || 10,
        codigo_barras: document.getElementById('product-codigo-barras').value.trim() || null,
        imagem_url: document.getElementById('product-imagem-url').value || null,
        controla_estoque: document.getElementById('product-controla-estoque').checked,
        perecivel: document.getElementById('product-perecivel').checked,
        dias_validade: document.getElementById('product-dias-validade').value ? parseInt(document.getElementById('product-dias-validade').value) : null,
        ativo: isVitrine, // ativo = true para vitrine, false para cozinha
        destaque: isVitrine ? document.getElementById('product-destaque').checked : false // destaque apenas para vitrine
    };
    
    // Validação básica
    if (!productData.nome_produto) {
        showToast('Nome do produto é obrigatório', 'error');
        return;
    }
    
    if (!productData.id_categoria) {
        showToast('Selecione uma categoria', 'error');
        return;
    }
    
    // Preço de venda obrigatório apenas para produtos da vitrine
    if (isVitrine && (!productData.preco_venda || productData.preco_venda <= 0)) {
        showToast('Preço de venda deve ser maior que zero para produtos da vitrine', 'error');
        return;
    }
    
    // Dias de validade obrigatório se perecível
    if (productData.perecivel && !productData.dias_validade) {
        showToast('Informe os dias de validade para produtos perecíveis', 'error');
        return;
    }
    
    try {
        let response;
        
        if (currentEditingId) {
            // Atualizar produto existente
            response = await fetch(`${API_BASE}/produtos/${currentEditingId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(productData)
            });
        } else {
            // Criar novo produto
            response = await fetch(`${API_BASE}/produtos`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(productData)
            });
        }
        
        const result = await response.json();
        
        if (result.success) {
            showToast(result.message || 'Produto salvo com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
            loadProducts();
            loadDashboardMetrics();
        } else {
            showToast(result.error || 'Erro ao salvar produto', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar produto:', error);
        showToast('Erro ao salvar produto', 'error');
    }
}

async function deleteProduct(productId, productName) {
    if (!confirm(`Tem certeza que deseja desativar o produto "${productName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/produtos/${productId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Produto desativado com sucesso!', 'success');
            loadProducts();
            loadDashboardMetrics();
        } else {
            showToast(result.error || 'Erro ao desativar produto', 'error');
        }
    } catch (error) {
        console.error('Erro ao desativar produto:', error);
        showToast('Erro ao desativar produto', 'error');
    }
}

async function viewProduct(productId) {
    try {
        const response = await fetch(`${API_BASE}/produtos/${productId}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const p = data.data;
            alert(`
Produto: ${p.nome_produto}
Categoria: ${p.nome_categoria}
Preço Venda: ${formatCurrency(p.preco_venda)}
Preço Custo: ${formatCurrency(p.preco_custo)}
Margem: ${p.margem_lucro ? p.margem_lucro.toFixed(1) : 0}%
Estoque: ${p.estoque_atual}
            `.trim());
        }
    } catch (error) {
        console.error('Erro ao visualizar produto:', error);
    }
}

function getStockBadgeClass(atual, minimo) {
    if (atual <= 0) return 'estoque-critico';
    if (atual <= minimo) return 'estoque-baixo';
    return 'estoque-ok';
}

// ============================================================================
// GESTÃO DE CATEGORIAS
// ============================================================================

async function loadCategories() {
    try {
        const response = await fetch(`${API_BASE}/categorias?com_contagem=true`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayCategories(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar categorias:', error);
        showToast('Erro ao carregar categorias', 'error');
    }
}

async function loadCategoriasForSelect() {
    try {
        const response = await fetch(`${API_BASE}/categorias`);
        const data = await response.json();
        
        if (data.success && data.data) {
            categoriesCache = data.data;
            const select = document.getElementById('product-categoria');
            if (select) {
                select.innerHTML = '<option value="">Selecione...</option>' +
                    data.data.map(c => `<option value="${c.id_categoria}">${c.nome_categoria}</option>`).join('');
            }
        }
    } catch (error) {
        console.error('Erro ao carregar categorias:', error);
    }
}

function displayCategories(categories) {
    const tbody = document.getElementById('categorias-table-body');
    if (!tbody) return;
    
    if (categories.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">Nenhuma categoria encontrada</td></tr>';
        return;
    }
    
    tbody.innerHTML = categories.map(c => `
        <tr>
            <td>${c.id_categoria}</td>
            <td><strong>${c.nome_categoria}</strong></td>
            <td>${c.descricao || '-'}</td>
            <td>
                <span class="badge bg-info">${c.total_produtos || 0} total</span>
                <span class="badge bg-success">${c.produtos_ativos || 0} ativos</span>
            </td>
            <td>${c.ordem_exibicao || 0}</td>
            <td>
                <button class="btn-action btn-edit" onclick="editCategory(${c.id_categoria})" title="Editar">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn-action btn-delete" onclick="deleteCategory(${c.id_categoria}, '${c.nome_categoria}')" title="Desativar">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function showCreateCategoryModal() {
    currentEditingId = null;
    currentEditingType = 'category';
    
    document.getElementById('categoryModalTitle').innerHTML = '<i class="bi bi-tags"></i> Nova Categoria';
    document.getElementById('categoryForm').reset();
    document.getElementById('category-id').value = '';
    
    const modal = new bootstrap.Modal(document.getElementById('categoryModal'));
    modal.show();
}

async function editCategory(categoryId) {
    try {
        const response = await fetch(`${API_BASE}/categorias/${categoryId}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const c = data.data;
            currentEditingId = categoryId;
            currentEditingType = 'category';
            
            document.getElementById('categoryModalTitle').innerHTML = '<i class="bi bi-pencil"></i> Editar Categoria';
            document.getElementById('category-id').value = c.id_categoria;
            document.getElementById('category-nome').value = c.nome_categoria;
            document.getElementById('category-descricao').value = c.descricao || '';
            document.getElementById('category-ordem').value = c.ordem_exibicao || 0;
            
            const modal = new bootstrap.Modal(document.getElementById('categoryModal'));
            modal.show();
        }
    } catch (error) {
        console.error('Erro ao carregar categoria:', error);
        showToast('Erro ao carregar categoria', 'error');
    }
}

async function saveCategory() {
    const categoryData = {
        nome_categoria: document.getElementById('category-nome').value.trim(),
        descricao: document.getElementById('category-descricao').value.trim(),
        ordem_exibicao: parseInt(document.getElementById('category-ordem').value) || 0
    };
    
    if (!categoryData.nome_categoria) {
        showToast('Nome da categoria é obrigatório', 'error');
        return;
    }
    
    try {
        let response;
        
        if (currentEditingId) {
            response = await fetch(`${API_BASE}/categorias/${currentEditingId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(categoryData)
            });
        } else {
            response = await fetch(`${API_BASE}/categorias`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(categoryData)
            });
        }
        
        const result = await response.json();
        
        if (result.success) {
            showToast(result.message || 'Categoria salva com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('categoryModal')).hide();
            loadCategories();
            loadCategoriasForSelect();
        } else {
            showToast(result.error || 'Erro ao salvar categoria', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar categoria:', error);
        showToast('Erro ao salvar categoria', 'error');
    }
}

async function deleteCategory(categoryId, categoryName) {
    if (!confirm(`Tem certeza que deseja desativar a categoria "${categoryName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/categorias/${categoryId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Categoria desativada com sucesso!', 'success');
            loadCategories();
            loadCategoriasForSelect();
        } else {
            showToast(result.error || 'Erro ao desativar categoria', 'error');
        }
    } catch (error) {
        console.error('Erro ao desativar categoria:', error);
        showToast('Erro ao desativar categoria', 'error');
    }
}

// ============================================================================
// GESTÃO DE FORNECEDORES
// ============================================================================

async function loadSuppliers() {
    try {
        const response = await fetch(`${API_BASE}/fornecedores`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displaySuppliers(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar fornecedores:', error);
        showToast('Erro ao carregar fornecedores', 'error');
    }
}

function displaySuppliers(suppliers) {
    const tbody = document.getElementById('fornecedores-table-body');
    if (!tbody) return;
    
    if (suppliers.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">Nenhum fornecedor encontrado</td></tr>';
        return;
    }
    
    tbody.innerHTML = suppliers.map(s => `
        <tr>
            <td>${s.id_fornecedor}</td>
            <td>
                <strong>${s.nome_fornecedor}</strong>
                ${s.nome_fantasia ? `<br><small class="text-muted">${s.nome_fantasia}</small>` : ''}
            </td>
            <td>${s.cnpj || '-'}</td>
            <td>${s.telefone || '-'}</td>
            <td>${s.email || '-'}</td>
            <td>${s.cidade || '-'}, ${s.estado || ''}</td>
            <td>
                <button class="btn-action btn-edit" onclick="editSupplier(${s.id_fornecedor})" title="Editar">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn-action btn-delete" onclick="deleteSupplier(${s.id_fornecedor}, '${s.nome_fornecedor}')" title="Desativar">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function showCreateSupplierModal() {
    currentEditingId = null;
    currentEditingType = 'supplier';
    
    document.getElementById('supplierModalTitle').innerHTML = '<i class="bi bi-truck"></i> Novo Fornecedor';
    document.getElementById('supplierForm').reset();
    document.getElementById('supplier-id').value = '';
    
    const modal = new bootstrap.Modal(document.getElementById('supplierModal'));
    modal.show();
}

async function editSupplier(supplierId) {
    try {
        const response = await fetch(`${API_BASE}/fornecedores/${supplierId}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const s = data.data;
            currentEditingId = supplierId;
            currentEditingType = 'supplier';
            
            document.getElementById('supplierModalTitle').innerHTML = '<i class="bi bi-pencil"></i> Editar Fornecedor';
            document.getElementById('supplier-id').value = s.id_fornecedor;
            document.getElementById('supplier-nome').value = s.nome_fornecedor;
            document.getElementById('supplier-fantasia').value = s.nome_fantasia || '';
            document.getElementById('supplier-cnpj').value = s.cnpj || '';
            document.getElementById('supplier-telefone').value = s.telefone || '';
            document.getElementById('supplier-email').value = s.email || '';
            document.getElementById('supplier-cidade').value = s.cidade || '';
            document.getElementById('supplier-endereco').value = s.endereco || '';
            document.getElementById('supplier-contato').value = s.contato_responsavel || '';
            
            const modal = new bootstrap.Modal(document.getElementById('supplierModal'));
            modal.show();
        }
    } catch (error) {
        console.error('Erro ao carregar fornecedor:', error);
        showToast('Erro ao carregar fornecedor', 'error');
    }
}

async function saveSupplier() {
    const supplierData = {
        nome_fornecedor: document.getElementById('supplier-nome').value.trim(),
        nome_fantasia: document.getElementById('supplier-fantasia').value.trim(),
        cnpj: document.getElementById('supplier-cnpj').value.trim(),
        telefone: document.getElementById('supplier-telefone').value.trim(),
        email: document.getElementById('supplier-email').value.trim(),
        cidade: document.getElementById('supplier-cidade').value.trim(),
        endereco: document.getElementById('supplier-endereco').value.trim(),
        contato_responsavel: document.getElementById('supplier-contato').value.trim()
    };
    
    if (!supplierData.nome_fornecedor) {
        showToast('Nome do fornecedor é obrigatório', 'error');
        return;
    }
    
    try {
        let response;
        
        if (currentEditingId) {
            response = await fetch(`${API_BASE}/fornecedores/${currentEditingId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(supplierData)
            });
        } else {
            response = await fetch(`${API_BASE}/fornecedores`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(supplierData)
            });
        }
        
        const result = await response.json();
        
        if (result.success) {
            showToast(result.message || 'Fornecedor salvo com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('supplierModal')).hide();
            loadSuppliers();
        } else {
            showToast(result.error || 'Erro ao salvar fornecedor', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar fornecedor:', error);
        showToast('Erro ao salvar fornecedor', 'error');
    }
}

async function deleteSupplier(supplierId, supplierName) {
    if (!confirm(`Tem certeza que deseja desativar o fornecedor "${supplierName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/fornecedores/${supplierId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Fornecedor desativado com sucesso!', 'success');
            loadSuppliers();
        } else {
            showToast(result.error || 'Erro ao desativar fornecedor', 'error');
        }
    } catch (error) {
        console.error('Erro ao desativar fornecedor:', error);
        showToast('Erro ao desativar fornecedor', 'error');
    }
}

// ============================================================================
// GESTÃO DE USUÁRIOS
// ============================================================================

async function loadUsers() {
    try {
        const response = await fetch(`${API_BASE}/usuarios`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayUsers(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar usuários:', error);
        showToast('Erro ao carregar usuários', 'error');
    }
}

function displayUsers(users) {
    const tbody = document.getElementById('usuarios-table-body');
    if (!tbody) return;
    
    if (users.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">Nenhum usuário encontrado</td></tr>';
        return;
    }
    
    tbody.innerHTML = users.map(u => `
        <tr>
            <td>${u.id_usuario}</td>
            <td><strong>${u.nome_completo}</strong></td>
            <td>${u.email}</td>
            <td>
                <span class="badge bg-primary">${u.cargo}</span>
            </td>
            <td>${u.ultimo_acesso ? formatDateTime(u.ultimo_acesso) : 'Nunca'}</td>
            <td>
                <span class="badge ${u.ativo ? 'status-ativo' : 'status-inativo'}">
                    ${u.ativo ? 'Ativo' : 'Inativo'}
                </span>
            </td>
            <td>
                ${u.ativo ? 
                    `<button class="btn-action btn-delete" onclick="deactivateUser(${u.id_usuario}, '${u.nome_completo}')" title="Desativar">
                        <i class="bi bi-x-circle"></i>
                    </button>` :
                    `<button class="btn-action btn-edit" onclick="activateUser(${u.id_usuario}, '${u.nome_completo}')" title="Ativar">
                        <i class="bi bi-check-circle"></i>
                    </button>`
                }
            </td>
        </tr>
    `).join('');
}

async function deactivateUser(userId, userName) {
    if (!confirm(`Desativar o usuário "${userName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/usuarios/${userId}/desativar`, {
            method: 'PUT'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Usuário desativado com sucesso!', 'success');
            loadUsers();
        } else {
            showToast(result.error || 'Erro ao desativar usuário', 'error');
        }
    } catch (error) {
        console.error('Erro ao desativar usuário:', error);
        showToast('Erro ao desativar usuário', 'error');
    }
}

async function activateUser(userId, userName) {
    if (!confirm(`Ativar o usuário "${userName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/usuarios/${userId}/ativar`, {
            method: 'PUT'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Usuário ativado com sucesso!', 'success');
            loadUsers();
        } else {
            showToast(result.error || 'Erro ao ativar usuário', 'error');
        }
    } catch (error) {
        console.error('Erro ao ativar usuário:', error);
        showToast('Erro ao ativar usuário', 'error');
    }
}

// ============================================================================
// RELATÓRIOS
// ============================================================================

function loadReports() {
    // Definir datas padrão (últimos 30 dias)
    const today = new Date();
    const thirtyDaysAgo = new Date(today);
    thirtyDaysAgo.setDate(today.getDate() - 30);
    
    document.getElementById('report-start-date').value = thirtyDaysAgo.toISOString().split('T')[0];
    document.getElementById('report-end-date').value = today.toISOString().split('T')[0];
    
    // Carregar dados
    loadTopProducts();
}

async function loadSalesReport() {
    const startDate = document.getElementById('report-start-date').value;
    const endDate = document.getElementById('report-end-date').value;
    
    if (!startDate || !endDate) {
        showToast('Selecione as datas de início e fim', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/relatorios/vendas?data_inicio=${startDate}&data_fim=${endDate}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            console.log('Relatório de vendas:', data.data);
            showToast(`Período: ${startDate} a ${endDate} - ${data.data.resumo.total_vendas} vendas, Total: ${formatCurrency(data.data.resumo.faturamento_total)}`, 'info');
        }
    } catch (error) {
        console.error('Erro ao carregar relatório:', error);
        showToast('Erro ao carregar relatório', 'error');
    }
}

async function loadTopProducts() {
    const startDate = document.getElementById('report-start-date').value;
    const endDate = document.getElementById('report-end-date').value;
    
    try {
        const response = await fetch(`${API_BASE}/relatorios/produtos-mais-vendidos?data_inicio=${startDate}&data_fim=${endDate}&limite=5`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayTopProducts(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar produtos mais vendidos:', error);
    }
}

function displayTopProducts(products) {
    const container = document.getElementById('top-products-list');
    if (!container) return;
    
    if (products.length === 0) {
        container.innerHTML = '<div class="empty-state"><i class="bi bi-graph-down"></i><h5>Nenhum produto vendido no período</h5></div>';
        return;
    }
    
    container.innerHTML = products.map((p, index) => `
        <div class="top-product-item">
            <div class="top-product-rank rank-${index + 1}">${index + 1}</div>
            <div class="top-product-info">
                <div class="top-product-name">${p.nome_produto}</div>
                <div class="top-product-category">${p.nome_categoria}</div>
            </div>
            <div class="top-product-value">
                <div class="top-product-quantity">${p.quantidade_vendida} un</div>
                <div class="top-product-revenue">${formatCurrency(p.faturamento_total)}</div>
            </div>
        </div>
    `).join('');
}

// ============================================================================
// UTILITÁRIOS E HELPERS
// ============================================================================

function formatCurrency(value) {
    if (value === null || value === undefined) return 'R$ 0,00';
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(value);
}

function formatDateTime(dateString) {
    if (!dateString) return '-';
    const date = new Date(dateString);
    return date.toLocaleString('pt-BR');
}

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const toastBody = document.getElementById('toast-body');
    const toastTitle = document.getElementById('toast-title');
    const toastIcon = document.getElementById('toast-icon');
    
    // Definir tipo
    toast.className = `toast toast-${type}`;
    
    // Definir ícone
    const icons = {
        success: 'bi-check-circle-fill',
        error: 'bi-x-circle-fill',
        warning: 'bi-exclamation-triangle-fill',
        info: 'bi-info-circle-fill'
    };
    toastIcon.className = `bi me-2 ${icons[type] || icons.info}`;
    
    // Definir título
    const titles = {
        success: 'Sucesso',
        error: 'Erro',
        warning: 'Atenção',
        info: 'Informação'
    };
    toastTitle.textContent = titles[type] || 'Notificação';
    
    // Definir mensagem
    toastBody.textContent = message;
    
    // Mostrar toast
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
}

// ============================================================================
// EXPORTAÇÃO
// ============================================================================

async function exportProducts() {
    try {
        const response = await fetch(`${API_BASE}/exportar/produtos`);
        const data = await response.json();
        
        // Criar arquivo para download
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `produtos_${new Date().toISOString().split('T')[0]}.json`;
        a.click();
        URL.revokeObjectURL(url);
        
        showToast('Produtos exportados com sucesso!', 'success');
    } catch (error) {
        console.error('Erro ao exportar produtos:', error);
        showToast('Erro ao exportar produtos', 'error');
    }
}

// ============================================================================
// MÁSCARAS DE INPUT (opcional)
// ============================================================================

// Máscara de CNPJ
document.addEventListener('DOMContentLoaded', function() {
    const cnpjInput = document.getElementById('supplier-cnpj');
    if (cnpjInput) {
        cnpjInput.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length <= 14) {
                value = value.replace(/^(\d{2})(\d)/, '$1.$2');
                value = value.replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3');
                value = value.replace(/\.(\d{3})(\d)/, '.$1/$2');
                value = value.replace(/(\d{4})(\d)/, '$1-$2');
                e.target.value = value;
            }
        });
    }
    
    // Máscara de telefone
    const telInput = document.getElementById('supplier-telefone');
    if (telInput) {
        telInput.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length <= 11) {
                if (value.length > 10) {
                    value = value.replace(/^(\d{2})(\d{5})(\d{4})/, '($1) $2-$3');
                } else if (value.length > 6) {
                    value = value.replace(/^(\d{2})(\d{4})(\d{0,4})/, '($1) $2-$3');
                } else if (value.length > 2) {
                    value = value.replace(/^(\d{2})(\d{0,5})/, '($1) $2');
                }
                e.target.value = value;
            }
        });
    }
});

// ============================================================================
// UPLOAD DE IMAGEM
// ============================================================================

async function handleImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    // Validar tipo de arquivo
    const validTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/webp'];
    if (!validTypes.includes(file.type)) {
        showToast('Formato de imagem inválido. Use PNG, JPG, GIF ou WEBP', 'error');
        return;
    }
    
    // Validar tamanho (máx 5MB)
    if (file.size > 5 * 1024 * 1024) {
        showToast('Imagem muito grande. Máximo 5MB', 'error');
        return;
    }
    
    // Mostrar preview local imediatamente
    const reader = new FileReader();
    reader.onload = function(e) {
        document.getElementById('preview-img').src = e.target.result;
        document.getElementById('upload-placeholder').style.display = 'none';
        document.getElementById('image-preview').style.display = 'block';
    };
    reader.readAsDataURL(file);
    
    // Upload para o servidor
    const formData = new FormData();
    formData.append('imagem', file);
    
    try {
        const response = await fetch(`${API_BASE}/upload/imagem`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success && result.data) {
            document.getElementById('product-imagem-url').value = result.data.url;
            showToast('Imagem carregada com sucesso!', 'success');
        } else {
            showToast(result.error || 'Erro ao fazer upload', 'error');
            clearImagePreview();
        }
    } catch (error) {
        console.error('Erro ao fazer upload:', error);
        showToast('Erro ao enviar imagem', 'error');
        clearImagePreview();
    }
}

function clearImage(event) {
    event.stopPropagation();
    event.preventDefault();
    clearImagePreview();
    document.getElementById('product-imagem-url').value = '';
    document.getElementById('product-imagem-file').value = '';
}

function clearImagePreview() {
    document.getElementById('upload-placeholder').style.display = 'block';
    document.getElementById('image-preview').style.display = 'none';
    document.getElementById('preview-img').src = '';
}

// ============================================================================
// CONTROLE DE ESTOQUE
// ============================================================================

let estoqueFiltroAtual = 'todos';
let todosProdutosEstoque = [];

async function loadEstoque() {
    try {
        const tbody = document.getElementById('estoque-table-body');
        if (!tbody) return;
        
        tbody.innerHTML = '<tr><td colspan="10" class="text-center"><div class="spinner-border" role="status"></div></td></tr>';
        
        const response = await fetch(`${API_BASE}/estoque/produtos`);
        const data = await response.json();
        
        if (data.success && data.data) {
            todosProdutosEstoque = data.data;
            displayEstoqueProducts(todosProdutosEstoque);
            updateEstoqueAlertBadge(todosProdutosEstoque);
            loadVencimentoProximo();
        } else {
            tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted">Erro ao carregar produtos</td></tr>';
        }
    } catch (error) {
        console.error('Erro ao carregar estoque:', error);
        showToast('Erro ao carregar controle de estoque', 'error');
    }
}

function filtrarEstoque(tipo) {
    estoqueFiltroAtual = tipo;
    
    // Atualizar botões ativos
    document.querySelectorAll('[id^="filtro-"]').forEach(btn => {
        btn.classList.remove('active');
    });
    document.getElementById(`filtro-${tipo}`).classList.add('active');
    
    // Filtrar produtos
    let produtosFiltrados = todosProdutosEstoque;
    
    if (tipo === 'vitrine') {
        produtosFiltrados = todosProdutosEstoque.filter(p => bool(p.ativo));
    } else if (tipo === 'cozinha') {
        produtosFiltrados = todosProdutosEstoque.filter(p => !bool(p.ativo));
    }
    
    displayEstoqueProducts(produtosFiltrados);
}

function bool(value) {
    if (value === true || value === 1 || value === '1') return true;
    if (value === false || value === 0 || value === '0') return false;
    return Boolean(value);
}

async function loadVencimentoProximo() {
    try {
        const response = await fetch(`${API_BASE}/estoque/vencimento-proximo`);
        const data = await response.json();
        
        if (data.success && data.data && data.data.length > 0) {
            displayVencimentoAlerta(data.data);
        } else {
            document.getElementById('alerta-vencimento').style.display = 'none';
        }
    } catch (error) {
        console.error('Erro ao carregar vencimentos:', error);
    }
}

function displayVencimentoAlerta(produtos) {
    const container = document.getElementById('lista-vencimento');
    const alerta = document.getElementById('alerta-vencimento');
    
    if (!container || !alerta) return;
    
    container.innerHTML = produtos.map(p => {
        const dias = p.dias_para_vencer || 0;
        const alertClass = dias <= 2 ? 'danger' : dias <= 4 ? 'warning' : 'info';
        
        return `
            <div class="alert alert-${alertClass} mb-2">
                <strong>${p.nome_produto}</strong> (${p.nome_categoria}) - 
                Vence em <strong>${dias} dia${dias !== 1 ? 's' : ''}</strong>
                ${p.data_validade ? ` - Data: ${formatDate(p.data_validade)}` : ''}
            </div>
        `;
    }).join('');
    
    alerta.style.display = 'block';
}

function displayEstoqueProducts(products) {
    const tbody = document.getElementById('estoque-table-body');
    if (!tbody) return;
    
    if (products.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted">Nenhum produto encontrado</td></tr>';
        return;
    }
    
    tbody.innerHTML = products.map(p => {
        const estoqueAtual = parseInt(p.estoque_atual) || 0;
        const estoqueMinimo = parseInt(p.estoque_minimo) || 0;
        const limiteAlerta = estoqueMinimo + Math.max(2, Math.ceil(estoqueMinimo * 0.2));
        
        // Tipo de produto (Vitrine/Cozinha)
        const isVitrine = bool(p.ativo);
        const tipoBadge = isVitrine 
            ? '<span class="badge bg-primary"><i class="bi bi-shop"></i> Vitrine</span>'
            : '<span class="badge bg-secondary"><i class="bi bi-egg-fried"></i> Cozinha</span>';
        
        // Status de estoque
        let statusClass = 'success';
        let statusIcon = '🟢';
        let statusText = 'OK';
        
        if (estoqueAtual < estoqueMinimo) {
            statusClass = 'danger';
            statusIcon = '🔴';
            statusText = 'Crítico';
        } else if (estoqueAtual <= limiteAlerta) {
            statusClass = 'warning';
            statusIcon = '🟡';
            statusText = 'Atenção';
        }
        
        // Vencimento
        let vencimentoHtml = '-';
        if (p.dias_para_vencer !== undefined && p.dias_para_vencer !== null) {
            const dias = parseInt(p.dias_para_vencer);
            if (dias <= 7) {
                const vencClass = dias <= 2 ? 'danger' : dias <= 4 ? 'warning' : 'info';
                vencimentoHtml = `<span class="badge bg-${vencClass}">${dias} dia${dias !== 1 ? 's' : ''}</span>`;
                if (p.data_validade) {
                    vencimentoHtml += `<br><small class="text-muted">${formatDate(p.data_validade)}</small>`;
                }
            }
        }
        
        const quantidadeRepor = estoqueAtual < estoqueMinimo ? estoqueMinimo - estoqueAtual : 0;
        const ultimaMovimentacao = p.ultima_movimentacao ? formatDateTime(p.ultima_movimentacao) : 'Nunca';
        
        return `
            <tr>
                <td>${tipoBadge}</td>
                <td>
                    <span class="badge bg-${statusClass}" title="${statusText}">${statusIcon} ${statusText}</span>
                </td>
                <td><strong>${p.nome_produto}</strong></td>
                <td>${p.nome_categoria || '-'}</td>
                <td class="fw-bold ${estoqueAtual < estoqueMinimo ? 'text-danger' : ''}">${estoqueAtual}</td>
                <td>${estoqueMinimo}</td>
                <td>
                    ${quantidadeRepor > 0 ? `<span class="badge bg-danger">${quantidadeRepor}</span>` : '-'}
                </td>
                <td>${vencimentoHtml}</td>
                <td><small class="text-muted">${ultimaMovimentacao}</small></td>
                <td>
                    <div class="btn-group btn-group-sm" role="group">
                        <button class="btn btn-success btn-sm" onclick="abrirModalEntrada(${p.id_produto}, '${p.nome_produto.replace(/'/g, "\\'")}', ${estoqueAtual})" title="Entrada">
                            <i class="bi bi-plus-lg"></i>
                        </button>
                        <button class="btn btn-danger btn-sm" onclick="abrirModalSaida(${p.id_produto}, '${p.nome_produto.replace(/'/g, "\\'")}', ${estoqueAtual})" title="Saída">
                            <i class="bi bi-dash-lg"></i>
                        </button>
                        <button class="btn btn-warning btn-sm" onclick="abrirModalAjuste(${p.id_produto}, '${p.nome_produto.replace(/'/g, "\\'")}', ${estoqueAtual})" title="Ajuste">
                            <i class="bi bi-pencil"></i>
                        </button>
                        <button class="btn btn-info btn-sm" onclick="abrirModalHistorico(${p.id_produto}, '${p.nome_produto.replace(/'/g, "\\'")}')" title="Histórico">
                            <i class="bi bi-clock-history"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}

function formatDate(dateString) {
    if (!dateString) return '-';
    const date = new Date(dateString);
    return date.toLocaleDateString('pt-BR');
}

function updateEstoqueAlertBadge(products) {
    const badge = document.getElementById('estoque-alert-badge');
    if (!badge) return;
    
    const produtosBaixo = products.filter(p => {
        const estoqueAtual = parseInt(p.estoque_atual) || 0;
        const estoqueMinimo = parseInt(p.estoque_minimo) || 0;
        return estoqueAtual < estoqueMinimo;
    });
    
    if (produtosBaixo.length > 0) {
        badge.textContent = produtosBaixo.length;
        badge.style.display = 'inline-block';
    } else {
        badge.style.display = 'none';
    }
}

function abrirModalEntrada(produtoId, produtoNome, estoqueAtual) {
    document.getElementById('estoque-entrada-produto-id').value = produtoId;
    document.getElementById('estoque-entrada-produto-nome').value = produtoNome;
    document.getElementById('estoque-entrada-estoque-atual').value = estoqueAtual;
    document.getElementById('estoqueEntradaForm').reset();
    document.getElementById('estoque-entrada-produto-id').value = produtoId;
    document.getElementById('estoque-entrada-produto-nome').value = produtoNome;
    document.getElementById('estoque-entrada-estoque-atual').value = estoqueAtual;
    
    const modal = new bootstrap.Modal(document.getElementById('estoqueEntradaModal'));
    modal.show();
    
    setTimeout(() => {
        document.getElementById('estoque-entrada-quantidade').focus();
    }, 300);
}

function abrirModalSaida(produtoId, produtoNome, estoqueAtual) {
    document.getElementById('estoque-saida-produto-id').value = produtoId;
    document.getElementById('estoque-saida-produto-nome').value = produtoNome;
    document.getElementById('estoque-saida-estoque-atual').value = estoqueAtual;
    document.getElementById('estoque-saida-maximo').textContent = estoqueAtual;
    document.getElementById('estoqueSaidaForm').reset();
    document.getElementById('estoque-saida-produto-id').value = produtoId;
    document.getElementById('estoque-saida-produto-nome').value = produtoNome;
    document.getElementById('estoque-saida-estoque-atual').value = estoqueAtual;
    document.getElementById('estoque-saida-maximo').textContent = estoqueAtual;
    document.getElementById('estoque-saida-quantidade').max = estoqueAtual;
    
    const modal = new bootstrap.Modal(document.getElementById('estoqueSaidaModal'));
    modal.show();
    
    setTimeout(() => {
        document.getElementById('estoque-saida-quantidade').focus();
    }, 300);
}

function abrirModalAjuste(produtoId, produtoNome, estoqueAtual) {
    document.getElementById('estoque-ajuste-produto-id').value = produtoId;
    document.getElementById('estoque-ajuste-produto-nome').value = produtoNome;
    document.getElementById('estoque-ajuste-estoque-atual').value = estoqueAtual;
    document.getElementById('estoque-ajuste-novo-valor').value = estoqueAtual;
    document.getElementById('estoqueAjusteForm').reset();
    document.getElementById('estoque-ajuste-produto-id').value = produtoId;
    document.getElementById('estoque-ajuste-produto-nome').value = produtoNome;
    document.getElementById('estoque-ajuste-estoque-atual').value = estoqueAtual;
    document.getElementById('estoque-ajuste-novo-valor').value = estoqueAtual;
    
    const modal = new bootstrap.Modal(document.getElementById('estoqueAjusteModal'));
    modal.show();
    
    setTimeout(() => {
        document.getElementById('estoque-ajuste-novo-valor').focus();
    }, 300);
}

async function abrirModalHistorico(produtoId, produtoNome) {
    document.getElementById('historico-produto-nome').textContent = produtoNome;
    const tbody = document.getElementById('historico-table-body');
    tbody.innerHTML = '<tr><td colspan="7" class="text-center"><div class="spinner-border spinner-border-sm" role="status"></div></td></tr>';
    
    const modal = new bootstrap.Modal(document.getElementById('estoqueHistoricoModal'));
    modal.show();
    
    try {
        const response = await fetch(`${API_BASE}/estoque/historico/${produtoId}?limite=10`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayHistorico(data.data);
        } else {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">Nenhuma movimentação encontrada</td></tr>';
        }
    } catch (error) {
        console.error('Erro ao carregar histórico:', error);
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger">Erro ao carregar histórico</td></tr>';
    }
}

function displayHistorico(movimentacoes) {
    const tbody = document.getElementById('historico-table-body');
    if (!tbody) return;
    
    if (movimentacoes.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">Nenhuma movimentação encontrada</td></tr>';
        return;
    }
    
    const tipoLabels = {
        'entrada': '<span class="badge bg-success">Entrada</span>',
        'saida': '<span class="badge bg-danger">Saída</span>',
        'ajuste': '<span class="badge bg-warning">Ajuste</span>',
        'venda': '<span class="badge bg-info">Venda</span>',
        'perda': '<span class="badge bg-dark">Perda</span>'
    };
    
    tbody.innerHTML = movimentacoes.map(m => `
        <tr>
            <td><small>${formatDateTime(m.data_hora_movimentacao)}</small></td>
            <td>${tipoLabels[m.tipo_movimentacao] || m.tipo_movimentacao}</td>
            <td>${m.quantidade}</td>
            <td>${m.estoque_anterior}</td>
            <td><strong>${m.estoque_novo}</strong></td>
            <td>${m.usuario || '-'}</td>
            <td><small>${m.motivo || '-'}</small></td>
        </tr>
    `).join('');
}

async function salvarEntradaEstoque() {
    const produtoId = document.getElementById('estoque-entrada-produto-id').value;
    const quantidade = parseFloat(document.getElementById('estoque-entrada-quantidade').value);
    const motivo = document.getElementById('estoque-entrada-motivo').value.trim();
    const custoUnitario = document.getElementById('estoque-entrada-custo').value ? parseFloat(document.getElementById('estoque-entrada-custo').value) : null;
    const lote = document.getElementById('estoque-entrada-lote').value.trim() || null;
    const dataValidade = document.getElementById('estoque-entrada-validade').value || null;
    
    if (!quantidade || quantidade <= 0) {
        showToast('Quantidade deve ser maior que zero', 'error');
        return;
    }
    
    if (!motivo) {
        showToast('Motivo é obrigatório', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/estoque/entrada`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                id_produto: parseInt(produtoId),
                quantidade: quantidade,
                motivo: motivo,
                custo_unitario: custoUnitario,
                lote: lote,
                data_validade: dataValidade
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Entrada registrada com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('estoqueEntradaModal')).hide();
            loadEstoque();
            loadDashboardMetrics();
        } else {
            showToast(result.error || 'Erro ao registrar entrada', 'error');
        }
    } catch (error) {
        console.error('Erro ao registrar entrada:', error);
        showToast('Erro ao registrar entrada', 'error');
    }
}

async function salvarSaidaEstoque() {
    const produtoId = document.getElementById('estoque-saida-produto-id').value;
    const quantidade = parseFloat(document.getElementById('estoque-saida-quantidade').value);
    const motivo = document.getElementById('estoque-saida-motivo').value.trim();
    const estoqueAtual = parseFloat(document.getElementById('estoque-saida-estoque-atual').value);
    
    if (!quantidade || quantidade <= 0) {
        showToast('Quantidade deve ser maior que zero', 'error');
        return;
    }
    
    if (quantidade > estoqueAtual) {
        showToast(`Quantidade não pode ser maior que o estoque atual (${estoqueAtual})`, 'error');
        return;
    }
    
    if (!motivo) {
        showToast('Motivo é obrigatório', 'error');
        return;
    }
    
    // Confirmar se saída é maior que 50% do estoque
    if (quantidade > estoqueAtual * 0.5) {
        if (!confirm(`Atenção! Você está retirando mais de 50% do estoque atual (${quantidade} de ${estoqueAtual}). Deseja continuar?`)) {
            return;
        }
    }
    
    try {
        const response = await fetch(`${API_BASE}/estoque/saida`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                id_produto: parseInt(produtoId),
                quantidade: quantidade,
                motivo: motivo
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Saída registrada com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('estoqueSaidaModal')).hide();
            loadEstoque();
            loadDashboardMetrics();
        } else {
            showToast(result.error || 'Erro ao registrar saída', 'error');
        }
    } catch (error) {
        console.error('Erro ao registrar saída:', error);
        showToast('Erro ao registrar saída', 'error');
    }
}

async function salvarAjusteEstoque() {
    const produtoId = document.getElementById('estoque-ajuste-produto-id').value;
    const novoValor = parseInt(document.getElementById('estoque-ajuste-novo-valor').value);
    const motivo = document.getElementById('estoque-ajuste-motivo').value.trim();
    const estoqueAtual = parseInt(document.getElementById('estoque-ajuste-estoque-atual').value);
    
    if (novoValor < 0) {
        showToast('Estoque não pode ser negativo', 'error');
        return;
    }
    
    if (!motivo) {
        showToast('Motivo do ajuste é obrigatório', 'error');
        return;
    }
    
    if (novoValor === estoqueAtual) {
        showToast('O novo valor é igual ao estoque atual', 'warning');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/estoque/ajuste`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                id_produto: parseInt(produtoId),
                novo_valor: novoValor,
                motivo: motivo
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Ajuste aplicado com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('estoqueAjusteModal')).hide();
            loadEstoque();
            loadDashboardMetrics();
        } else {
            showToast(result.error || 'Erro ao aplicar ajuste', 'error');
        }
    } catch (error) {
        console.error('Erro ao aplicar ajuste:', error);
        showToast('Erro ao aplicar ajuste', 'error');
    }
}

async function exportarEstoqueBaixo() {
    try {
        const response = await fetch(`${API_BASE}/estoque/exportar/baixo`);
        const data = await response.json();
        
        if (data.success && data.data) {
            // Criar CSV
            const produtos = data.data;
            let csv = 'Nome do Produto,Categoria,Estoque Atual,Estoque Mínimo,Quantidade a Repor\n';
            
            produtos.forEach(p => {
                const quantidadeRepor = Math.max(0, p.estoque_minimo - p.estoque_atual);
                csv += `"${p.nome_produto}","${p.nome_categoria || ''}",${p.estoque_atual},${p.estoque_minimo},${quantidadeRepor}\n`;
            });
            
            // Download
            const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `estoque_baixo_${new Date().toISOString().split('T')[0]}.csv`;
            a.click();
            URL.revokeObjectURL(url);
            
            showToast('Exportação realizada com sucesso!', 'success');
        } else {
            showToast('Erro ao exportar dados', 'error');
        }
    } catch (error) {
        console.error('Erro ao exportar:', error);
        showToast('Erro ao exportar estoque baixo', 'error');
    }
}

// ============================================================================
// CONSOLE DEBUG INFO
// ============================================================================

console.log('📦 Dashboard Proprietário JS carregado');
console.log('📡 API Base:', API_BASE);
console.log('✅ Todas as funções disponíveis');

