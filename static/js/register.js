/**
 * Script da página de registro
 */

document.addEventListener('DOMContentLoaded', function() {
    const registerForm = document.getElementById('registerForm');
    
    if (registerForm) {
        registerForm.addEventListener('submit', function(e) {
            const nome = document.getElementById('nome_completo').value.trim();
            const email = document.getElementById('email').value.trim();
            const senha = document.getElementById('senha').value;
            const cargo = document.getElementById('cargo').value;
            
            // Validações básicas
            if (nome.length < 3) {
                e.preventDefault();
                alert('Nome deve ter no mínimo 3 caracteres');
                return false;
            }
            
            if (!email || !email.includes('@')) {
                e.preventDefault();
                alert('Email inválido');
                return false;
            }
            
            if (senha.length < 6) {
                e.preventDefault();
                alert('Senha deve ter no mínimo 6 caracteres');
                return false;
            }
            
            if (!cargo) {
                e.preventDefault();
                alert('Selecione um tipo de usuário');
                return false;
            }
        });
    }
});

