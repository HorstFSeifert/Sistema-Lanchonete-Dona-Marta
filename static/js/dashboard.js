/**
 * Script do dashboard
 */

document.addEventListener('DOMContentLoaded', function() {
    // Atualizar métricas a cada 30 segundos
    setInterval(updateMetrics, 30000);
    
    // Animações de entrada
    const metricCards = document.querySelectorAll('.metric-card');
    metricCards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        setTimeout(() => {
            card.style.transition = 'all 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
});

async function updateMetrics() {
    try {
        const response = await API.get('/dashboard/metrics');
        if (response.success && response.data) {
            // Atualizar valores na página
            updateMetricValue('faturamento', response.data.faturamento_hoje);
            updateMetricValue('vendas', response.data.vendas_hoje);
            updateMetricValue('ticket', response.data.ticket_medio_hoje);
            updateMetricValue('estoque', response.data.produtos_estoque_baixo);
        }
    } catch (error) {
        console.error('Erro ao atualizar métricas:', error);
    }
}

function updateMetricValue(type, value) {
    // Implementar atualização dinâmica dos valores
    // Por enquanto apenas log
    console.log(`Atualizando ${type}:`, value);
}

