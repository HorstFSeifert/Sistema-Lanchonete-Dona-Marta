# 🚀 Comandos Git - Resumo Rápido

## 📋 Comandos Essenciais para Subir no GitHub

### 1️⃣ Primeira Vez (Setup Inicial)

```bash
# Navegar até a pasta do projeto
cd "C:\Users\Horst\Desktop\Trabalho da Faculdade"

# Verificar se está tudo pronto
python verificar_git.py

# Inicializar Git (se ainda não foi feito)
git init

# Configurar Git (primeira vez apenas)
git config --global user.name "Seu Nome"
git config --global user.email "seu.email@exemplo.com"

# Adicionar todos os arquivos
git add .

# Fazer primeiro commit
git commit -m "Initial commit: Sistema Lanchonete Dona Marta"

# Conectar ao GitHub (substitua SEU_USUARIO)
git remote add origin https://github.com/SEU_USUARIO/lanchonete-dona-marta.git

# Enviar para o GitHub
git branch -M main
git push -u origin main
```

---

### 2️⃣ Atualizações Futuras (Quando Fizer Mudanças)

```bash
# Ver o que mudou
git status

# Adicionar mudanças
git add .

# Fazer commit
git commit -m "Descrição das mudanças"

# Enviar para o GitHub
git push
```

**Exemplo:**
```bash
git add .
git commit -m "Adicionada funcionalidade de relatórios"
git push
```

---

### 3️⃣ Comandos Úteis

```bash
# Ver histórico de commits
git log

# Ver diferenças entre arquivos
git diff

# Ver status atual
git status

# Verificar remoto configurado
git remote -v

# Desfazer mudanças não commitadas
git checkout -- arquivo.py

# Ver branch atual
git branch
```

---

### 4️⃣ Solução de Problemas

```bash
# Se o remote já existe e quer trocar
git remote remove origin
git remote add origin https://github.com/SEU_USUARIO/novo-repositorio.git

# Se precisar forçar push (CUIDADO!)
git push -f origin main

# Clonar um repositório
git clone https://github.com/SEU_USUARIO/lanchonete-dona-marta.git

# Atualizar repositório local
git pull
```

---

## ⚠️ IMPORTANTE

**NUNCA faça commit de:**
- ❌ Arquivo `.env` (credenciais)
- ❌ Senhas ou tokens
- ❌ Arquivos temporários (`__pycache__`, `*.pyc`)

**SEMPRE verifique antes de fazer push:**
```bash
git status
```

---

## 📚 Documentação Completa

Para instruções detalhadas, consulte: **GUIA_GITHUB.md**

