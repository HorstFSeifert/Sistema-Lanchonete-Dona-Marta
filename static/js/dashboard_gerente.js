/**
 * Dashboard Gerente - JavaScript
 * Sistema de Controle de Vendas e Estoque - Lanchonete Dona Marta
 */

// Configurações globais
const API_BASE = '/gerente/api';

// Variáveis globais
let currentEditingId = null;
let currentEditingType = null;
let currentFilter = 'todas';

// ============================================================================
// INICIALIZAÇÃO
// ============================================================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Dashboard Gerente inicializado');
    
    // Carregar dados iniciais
    loadDashboardMetrics();
    loadProducts();
    loadCategories();
    loadMonthlyComparison();
    loadLowStockProducts();
    
    // Configurar listeners de tabs
    const tabs = document.querySelectorAll('[data-bs-toggle="tab"]');
    tabs.forEach(tab => {
        tab.addEventListener('shown.bs.tab', function(event) {
            const targetId = event.target.getAttribute('data-bs-target').substring(1);
            handleTabChange(targetId);
        });
    });
    
    // Configurar busca de produtos
    const searchInput = document.getElementById('search-produtos');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function(e) {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                const term = e.target.value.trim();
                if (term.length === 0) {
                    loadProducts();
                } else if (term.length >= 2) {
                    searchProducts(term);
                }
            }, 500);
        });
    }
    
    // Configurar datas dos relatórios
    const today = new Date();
    const startDate = new Date();
    startDate.setDate(today.getDate() - 30);
    
    const startInput = document.getElementById('report-start-date');
    const endInput = document.getElementById('report-end-date');
    
    if (startInput) startInput.valueAsDate = startDate;
    if (endInput) endInput.valueAsDate = today;
    
    // Auto-refresh a cada 60 segundos
    setInterval(() => {
        loadDashboardMetrics();
    }, 60000);
});

function handleTabChange(tabId) {
    console.log('📋 Tab alterada:', tabId);
    
    switch(tabId) {
        case 'fornecedores':
            loadSuppliers();
            break;
        case 'estoque':
            loadStockMovements();
            break;
        case 'caixa':
            loadCurrentCaixa();
            loadCaixas();
            break;
        case 'relatorios':
            loadTopProducts();
            break;
    }
}

// ============================================================================
// DASHBOARD E MÉTRICAS
// ============================================================================

async function loadDashboardMetrics() {
    try {
        const response = await fetch(`${API_BASE}/relatorios/resumo`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const metrics = data.data;
            
            // Atualizar cards
            document.getElementById('metric-faturamento').textContent = formatCurrency(metrics.faturamento_hoje || 0);
            document.getElementById('metric-vendas').textContent = metrics.vendas_hoje || 0;
            document.getElementById('metric-ticket').textContent = formatCurrency(metrics.ticket_medio_hoje || 0);
            document.getElementById('metric-estoque-baixo').textContent = metrics.produtos_estoque_baixo || 0;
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
            displayMonthlyComparison(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar comparação mensal:', error);
    }
}

function displayMonthlyComparison(data) {
    const container = document.getElementById('monthly-comparison');
    if (!container) return;
    
    const atual = data.faturamento_atual || 0;
    const anterior = data.faturamento_anterior || 0;
    const variacao = anterior > 0 ? ((atual - anterior) / anterior * 100) : 0;
    const isPositive = variacao >= 0;
    
    container.innerHTML = `
        <div class="row text-center">
            <div class="col-6">
                <h6 class="text-muted">Mês Anterior</h6>
                <h4>${formatCurrency(anterior)}</h4>
                <small>${data.vendas_anterior || 0} vendas</small>
            </div>
            <div class="col-6">
                <h6 class="text-muted">Mês Atual</h6>
                <h4>${formatCurrency(atual)}</h4>
                <small>${data.vendas_atual || 0} vendas</small>
            </div>
            <div class="col-12 mt-3">
                <span class="badge ${isPositive ? 'bg-success' : 'bg-danger'} fs-6">
                    <i class="bi ${isPositive ? 'bi-arrow-up' : 'bi-arrow-down'}"></i>
                    ${Math.abs(variacao).toFixed(1)}%
                </span>
            </div>
        </div>
    `;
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
    
    // Reset image preview
    document.getElementById('upload-placeholder').style.display = 'block';
    document.getElementById('image-preview').style.display = 'none';
    
    // Carregar categorias
    loadCategoriesForSelect();
    
    const modal = new bootstrap.Modal(document.getElementById('productModal'));
    modal.show();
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
            document.getElementById('product-controla-estoque').checked = p.controla_estoque;
            document.getElementById('product-destaque').checked = p.destaque;
            
            // Mostrar preview da imagem se existir
            if (p.imagem_url) {
                document.getElementById('preview-img').src = p.imagem_url;
                document.getElementById('upload-placeholder').style.display = 'none';
                document.getElementById('image-preview').style.display = 'block';
            } else {
                clearImagePreview();
            }
            
            // Carregar categorias
            loadCategoriesForSelect();
            
            const modal = new bootstrap.Modal(document.getElementById('productModal'));
            modal.show();
        }
    } catch (error) {
        console.error('Erro ao carregar produto:', error);
        showToast('Erro ao carregar produto', 'error');
    }
}

async function saveProduct() {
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
        destaque: document.getElementById('product-destaque').checked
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
    
    if (!productData.preco_venda || productData.preco_venda <= 0) {
        showToast('Preço de venda inválido', 'error');
        return;
    }
    
    try {
        const productId = document.getElementById('product-id').value;
        const url = productId ? `${API_BASE}/produtos/${productId}` : `${API_BASE}/produtos`;
        const method = productId ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(productData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast(data.message || 'Produto salvo com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
            loadProducts();
            loadDashboardMetrics();
        } else {
            showToast(data.error || 'Erro ao salvar produto', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar produto:', error);
        showToast('Erro ao salvar produto', 'error');
    }
}

async function deleteProduct(productId, productName) {
    if (!confirm(`Deseja realmente desativar o produto "${productName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/produtos/${productId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('Produto desativado com sucesso!', 'success');
            loadProducts();
            loadDashboardMetrics();
        } else {
            showToast(data.error || 'Erro ao desativar produto', 'error');
        }
    } catch (error) {
        console.error('Erro ao desativar produto:', error);
        showToast('Erro ao desativar produto', 'error');
    }
}

function viewProduct(productId) {
    // Redirecionar para visualização detalhada ou mostrar modal
    showToast('Funcionalidade em desenvolvimento', 'info');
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
            <td><span class="badge bg-info">${c.total_produtos || c.produtos_ativos || 0}</span></td>
            <td>${c.ordem_exibicao}</td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="editCategory(${c.id_categoria})" title="Editar">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-danger" onclick="deleteCategory(${c.id_categoria}, '${c.nome_categoria.replace(/'/g, "\\'")}')" title="Desativar">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

async function loadCategoriesForSelect() {
    try {
        const response = await fetch(`${API_BASE}/categorias`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const select = document.getElementById('product-categoria');
            if (select) {
                select.innerHTML = '<option value="">Selecione...</option>' +
                    data.data.map(c => `<option value="${c.id_categoria}">${c.nome_categoria}</option>`).join('');
            }
            
            // Também preencher select de movimentação de estoque
            const stockSelect = document.getElementById('stock-produto');
            if (stockSelect) {
                const productsResponse = await fetch(`${API_BASE}/produtos`);
                const productsData = await productsResponse.json();
                if (productsData.success && productsData.data) {
                    stockSelect.innerHTML = '<option value="">Selecione...</option>' +
                        productsData.data.map(p => `<option value="${p.id_produto}">${p.nome_produto}</option>`).join('');
                }
            }
        }
    } catch (error) {
        console.error('Erro ao carregar categorias:', error);
    }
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
        const categoryId = document.getElementById('category-id').value;
        const url = categoryId ? `${API_BASE}/categorias/${categoryId}` : `${API_BASE}/categorias`;
        const method = categoryId ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(categoryData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast(data.message || 'Categoria salva com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('categoryModal')).hide();
            loadCategories();
            loadDashboardMetrics();
        } else {
            showToast(data.error || 'Erro ao salvar categoria', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar categoria:', error);
        showToast('Erro ao salvar categoria', 'error');
    }
}

async function deleteCategory(categoryId, categoryName) {
    if (!confirm(`Deseja realmente desativar a categoria "${categoryName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/categorias/${categoryId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('Categoria desativada com sucesso!', 'success');
            loadCategories();
            loadDashboardMetrics();
        } else {
            showToast(data.error || 'Erro ao desativar categoria', 'error');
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
            <td><strong>${s.nome_fornecedor}</strong>${s.nome_fantasia ? `<br><small class="text-muted">${s.nome_fantasia}</small>` : ''}</td>
            <td>${s.cnpj || '-'}</td>
            <td>${s.telefone || '-'}</td>
            <td>${s.email || '-'}</td>
            <td>${s.cidade || '-'}${s.estado ? ` / ${s.estado}` : ''}</td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="editSupplier(${s.id_fornecedor})" title="Editar">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-danger" onclick="deleteSupplier(${s.id_fornecedor}, '${s.nome_fornecedor.replace(/'/g, "\\'")}')" title="Desativar">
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
        const supplierId = document.getElementById('supplier-id').value;
        const url = supplierId ? `${API_BASE}/fornecedores/${supplierId}` : `${API_BASE}/fornecedores`;
        const method = supplierId ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(supplierData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast(data.message || 'Fornecedor salvo com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('supplierModal')).hide();
            loadSuppliers();
        } else {
            showToast(data.error || 'Erro ao salvar fornecedor', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar fornecedor:', error);
        showToast('Erro ao salvar fornecedor', 'error');
    }
}

async function deleteSupplier(supplierId, supplierName) {
    if (!confirm(`Deseja realmente desativar o fornecedor "${supplierName}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/fornecedores/${supplierId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('Fornecedor desativado com sucesso!', 'success');
            loadSuppliers();
        } else {
            showToast(data.error || 'Erro ao desativar fornecedor', 'error');
        }
    } catch (error) {
        console.error('Erro ao desativar fornecedor:', error);
        showToast('Erro ao desativar fornecedor', 'error');
    }
}

// ============================================================================
// MOVIMENTAÇÕES DE ESTOQUE
// ============================================================================

async function loadStockMovements(tipo = null) {
    try {
        let url = `${API_BASE}/movimentacoes-estoque?limite=50`;
        if (tipo && tipo !== 'todas') {
            url += `&tipo=${tipo}`;
        }
        
        const response = await fetch(url);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayStockMovements(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar movimentações:', error);
        showToast('Erro ao carregar movimentações', 'error');
    }
}

function displayStockMovements(movements) {
    const tbody = document.getElementById('estoque-table-body');
    if (!tbody) return;
    
    if (movements.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center">Nenhuma movimentação encontrada</td></tr>';
        return;
    }
    
    tbody.innerHTML = movements.map(m => {
        const tipoClass = {
            'entrada': 'success',
            'saida': 'danger',
            'ajuste': 'warning',
            'perda': 'danger',
            'venda': 'info'
        };
        
        const tipoIcon = {
            'entrada': 'arrow-down-circle',
            'saida': 'arrow-up-circle',
            'ajuste': 'gear',
            'perda': 'x-circle',
            'venda': 'cart'
        };
        
        return `
        <tr>
            <td>${m.id_movimentacao}</td>
            <td>${formatDateTime(m.data_hora_movimentacao)}</td>
            <td>${m.nome_produto}</td>
            <td>
                <span class="badge bg-${tipoClass[m.tipo_movimentacao] || 'secondary'}">
                    <i class="bi bi-${tipoIcon[m.tipo_movimentacao] || 'circle'}"></i>
                    ${m.tipo_movimentacao.toUpperCase()}
                </span>
            </td>
            <td><strong>${m.quantidade}</strong></td>
            <td>${m.estoque_anterior} → ${m.estoque_novo}</td>
            <td><small>${m.usuario_nome}</small></td>
            <td><small>${m.motivo || '-'}</small></td>
        </tr>
    `;
    }).join('');
}

function filterStockMovements(tipo) {
    currentFilter = tipo;
    
    // Atualizar botões ativos
    document.querySelectorAll('#estoque .btn-group button').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');
    
    loadStockMovements(tipo === 'todas' ? null : tipo);
}

function showCreateStockMovementModal() {
    document.getElementById('stockMovementForm').reset();
    
    // Carregar produtos
    loadCategoriesForSelect();
    
    const modal = new bootstrap.Modal(document.getElementById('stockMovementModal'));
    modal.show();
}

async function saveStockMovement() {
    const movementData = {
        id_produto: parseInt(document.getElementById('stock-produto').value),
        tipo: document.getElementById('stock-tipo').value,
        quantidade: parseFloat(document.getElementById('stock-quantidade').value),
        motivo: document.getElementById('stock-motivo').value.trim(),
        custo_unitario: parseFloat(document.getElementById('stock-custo').value) || null,
        numero_documento: document.getElementById('stock-documento').value.trim() || null
    };
    
    // Validações
    if (!movementData.id_produto) {
        showToast('Selecione um produto', 'error');
        return;
    }
    
    if (!movementData.tipo) {
        showToast('Selecione o tipo de movimentação', 'error');
        return;
    }
    
    if (!movementData.quantidade || movementData.quantidade <= 0) {
        showToast('Quantidade inválida', 'error');
        return;
    }
    
    if (!movementData.motivo) {
        showToast('Motivo é obrigatório', 'error');
        return;
    }
    
    // Calcular valor total se houver custo
    if (movementData.custo_unitario) {
        movementData.valor_total = movementData.custo_unitario * movementData.quantidade;
    }
    
    try {
        const response = await fetch(`${API_BASE}/movimentacoes-estoque`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(movementData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast(data.message || 'Movimentação registrada com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('stockMovementModal')).hide();
            loadStockMovements(currentFilter === 'todas' ? null : currentFilter);
            loadProducts();
            loadDashboardMetrics();
        } else {
            showToast(data.error || 'Erro ao registrar movimentação', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar movimentação:', error);
        showToast('Erro ao registrar movimentação', 'error');
    }
}

// ============================================================================
// GESTÃO DE CAIXA
// ============================================================================

async function loadCurrentCaixa() {
    try {
        const response = await fetch(`${API_BASE}/caixa/atual`);
        const data = await response.json();
        
        const container = document.getElementById('caixa-atual-content');
        if (!container) return;
        
        if (data.success && data.data) {
            const c = data.data;
            container.innerHTML = `
                <div class="row">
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
                        <h6 class="text-muted">Esperado</h6>
                        <h4 class="text-primary">${formatCurrency(c.valor_esperado)}</h4>
                    </div>
                    <div class="col-12 mt-3">
                        <small class="text-muted">
                            <i class="bi bi-person"></i> Aberto por: ${c.usuario_abertura_nome} em ${formatDateTime(c.data_hora_abertura)}
                        </small>
                    </div>
                </div>
            `;
        } else {
            container.innerHTML = '<p class="text-muted text-center">Não há caixa aberto no momento</p>';
        }
    } catch (error) {
        console.error('Erro ao carregar caixa atual:', error);
    }
}

async function loadCaixas() {
    try {
        const response = await fetch(`${API_BASE}/caixa?limite=20`);
        const data = await response.json();
        
        if (data.success && data.data) {
            displayCaixas(data.data);
        }
    } catch (error) {
        console.error('Erro ao carregar histórico de caixas:', error);
    }
}

function displayCaixas(caixas) {
    const tbody = document.getElementById('caixas-table-body');
    if (!tbody) return;
    
    if (caixas.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" class="text-center">Nenhum caixa encontrado</td></tr>';
        return;
    }
    
    tbody.innerHTML = caixas.map(c => {
        const diferenca = c.diferenca || 0;
        const diferencaClass = Math.abs(diferenca) <= 5 ? 'text-success' : Math.abs(diferenca) <= 20 ? 'text-warning' : 'text-danger';
        
        return `
        <tr>
            <td>${c.id_caixa}</td>
            <td><small>${formatDateTime(c.data_hora_abertura)}</small></td>
            <td><small>${c.data_hora_fechamento ? formatDateTime(c.data_hora_fechamento) : '-'}</small></td>
            <td>${formatCurrency(c.valor_inicial)}</td>
            <td class="text-success">${formatCurrency(c.valor_vendas)}</td>
            <td class="text-primary">${formatCurrency(c.valor_esperado)}</td>
            <td class="${diferencaClass}"><strong>${formatCurrency(diferenca)}</strong></td>
            <td>
                <span class="badge ${c.status_caixa === 'aberto' ? 'bg-success' : 'bg-secondary'}">
                    ${c.status_caixa.toUpperCase()}
                </span>
            </td>
            <td>
                <button class="btn btn-sm btn-info" onclick="viewCaixaDetails(${c.id_caixa})" title="Ver detalhes">
                    <i class="bi bi-eye"></i>
                </button>
            </td>
        </tr>
    `;
    }).join('');
}

function showCaixaMovementModal() {
    document.getElementById('caixaMovementForm').reset();
    
    const modal = new bootstrap.Modal(document.getElementById('caixaMovementModal'));
    modal.show();
}

async function saveCaixaMovement() {
    const movementData = {
        tipo: document.getElementById('caixa-tipo').value,
        valor: parseFloat(document.getElementById('caixa-valor').value),
        motivo: document.getElementById('caixa-motivo').value.trim()
    };
    
    // Validações
    if (!movementData.tipo) {
        showToast('Selecione o tipo de movimentação', 'error');
        return;
    }
    
    if (!movementData.valor || movementData.valor <= 0) {
        showToast('Valor inválido', 'error');
        return;
    }
    
    if (!movementData.motivo) {
        showToast('Motivo é obrigatório', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/caixa/movimentacao`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(movementData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast(data.message || 'Movimentação registrada com sucesso!', 'success');
            bootstrap.Modal.getInstance(document.getElementById('caixaMovementModal')).hide();
            loadCurrentCaixa();
            loadCaixas();
        } else {
            showToast(data.error || 'Erro ao registrar movimentação', 'error');
        }
    } catch (error) {
        console.error('Erro ao salvar movimentação de caixa:', error);
        showToast('Erro ao registrar movimentação', 'error');
    }
}

function viewCaixaDetails(caixaId) {
    showToast('Funcionalidade em desenvolvimento', 'info');
}

// ============================================================================
// RELATÓRIOS
// ============================================================================

async function loadSalesReport() {
    const startDate = document.getElementById('report-start-date').value;
    const endDate = document.getElementById('report-end-date').value;
    
    if (!startDate || !endDate) {
        showToast('Selecione o período', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/relatorios/vendas?data_inicio=${startDate}&data_fim=${endDate}`);
        const data = await response.json();
        
        if (data.success && data.data) {
            showToast(`Vendas: ${data.data.total_vendas} | Faturamento: ${formatCurrency(data.data.total_faturamento)}`, 'success');
        } else {
            showToast(data.error || 'Erro ao gerar relatório', 'error');
        }
    } catch (error) {
        console.error('Erro ao gerar relatório:', error);
        showToast('Erro ao gerar relatório', 'error');
    }
}

async function loadTopProducts() {
    const startDate = document.getElementById('report-start-date')?.value;
    const endDate = document.getElementById('report-end-date')?.value;
    
    if (!startDate || !endDate) {
        const today = new Date();
        const start = new Date();
        start.setDate(today.getDate() - 30);
        
        await loadTopProductsData(start.toISOString().split('T')[0], today.toISOString().split('T')[0]);
    } else {
        await loadTopProductsData(startDate, endDate);
    }
}

async function loadTopProductsData(startDate, endDate) {
    try {
        const response = await fetch(`${API_BASE}/relatorios/produtos-mais-vendidos?data_inicio=${startDate}&data_fim=${endDate}&limite=5`);
        const data = await response.json();
        
        const container = document.getElementById('top-products-list');
        if (!container) return;
        
        if (data.success && data.data && data.data.length > 0) {
            container.innerHTML = data.data.map((p, idx) => `
                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                    <div>
                        <span class="badge bg-primary me-2">${idx + 1}º</span>
                        <strong>${p.nome_produto}</strong>
                        <br><small class="text-muted">${p.quantidade_vendida} vendidos</small>
                    </div>
                    <div class="text-end">
                        <strong class="text-success">${formatCurrency(p.faturamento_total)}</strong>
                    </div>
                </div>
            `).join('');
        } else {
            container.innerHTML = '<p class="text-muted text-center">Nenhum dado disponível</p>';
        }
    } catch (error) {
        console.error('Erro ao carregar produtos mais vendidos:', error);
    }
}

async function loadLowStockProducts() {
    try {
        const response = await fetch(`${API_BASE}/relatorios/estoque-baixo?limite=10`);
        const data = await response.json();
        
        const container = document.getElementById('low-stock-list');
        if (!container) return;
        
        if (data.success && data.data && data.data.length > 0) {
            container.innerHTML = data.data.map(p => `
                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                    <div>
                        <strong>${p.nome_produto}</strong>
                        <br><small class="text-muted">${p.nome_categoria}</small>
                    </div>
                    <div class="text-end">
                        <span class="badge bg-danger">${p.estoque_atual}</span>
                        <small class="text-muted d-block">Mín: ${p.estoque_minimo}</small>
                    </div>
                </div>
            `).join('');
        } else {
            container.innerHTML = '<p class="text-success text-center"><i class="bi bi-check-circle"></i> Estoque OK!</p>';
        }
    } catch (error) {
        console.error('Erro ao carregar produtos com estoque baixo:', error);
    }
}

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

function getStockBadgeClass(atual, minimo) {
    if (atual <= 0) return 'bg-danger';
    if (atual <= minimo) return 'bg-warning';
    return 'bg-success';
}

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const toastTitle = document.getElementById('toast-title');
    const toastBody = document.getElementById('toast-body');
    const toastIcon = document.getElementById('toast-icon');
    
    // Configurar ícone e título baseado no tipo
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
    
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
}

// ============================================================================
// CONSOLE DEBUG INFO
// ============================================================================

console.log('📦 Dashboard Gerente JS carregado');
console.log('📡 API Base:', API_BASE);
console.log('✅ Todas as funções disponíveis');
