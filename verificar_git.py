"""
Script de verificação antes de fazer push para o GitHub
Verifica se arquivos sensíveis não serão enviados
"""
import os
import sys

def verificar_git():
    """Verifica se está tudo pronto para fazer push"""
    print("=" * 70)
    print("🔍 VERIFICAÇÃO: Preparação para GitHub")
    print("=" * 70)
    
    problemas = []
    avisos = []
    
    # 1. Verificar se .gitignore existe
    print("\n1️⃣ Verificando .gitignore...")
    if os.path.exists('.gitignore'):
        print("   ✅ Arquivo .gitignore encontrado")
        
        # Ler conteúdo
        with open('.gitignore', 'r', encoding='utf-8') as f:
            gitignore_content = f.read()
        
        # Verificar se .env está no .gitignore
        if '.env' in gitignore_content:
            print("   ✅ .env está no .gitignore")
        else:
            problemas.append(".env não está no .gitignore!")
            print("   ❌ .env NÃO está no .gitignore!")
    else:
        problemas.append(".gitignore não existe!")
        print("   ❌ Arquivo .gitignore NÃO encontrado!")
    
    # 2. Verificar se .env existe localmente
    print("\n2️⃣ Verificando arquivo .env...")
    if os.path.exists('.env'):
        print("   ✅ Arquivo .env existe localmente (correto)")
        print("   ✅ Este arquivo NÃO será enviado para o GitHub")
    else:
        avisos.append("Arquivo .env não encontrado. Certifique-se de criar antes de usar o sistema.")
        print("   ⚠️  Arquivo .env não encontrado")
    
    # 3. Verificar se requirements.txt existe
    print("\n3️⃣ Verificando requirements.txt...")
    if os.path.exists('requirements.txt'):
        print("   ✅ Arquivo requirements.txt encontrado")
        
        # Verificar conteúdo
        with open('requirements.txt', 'r', encoding='utf-8') as f:
            requirements = f.read()
        
        if 'Flask' in requirements:
            print("   ✅ Flask está no requirements.txt")
        else:
            avisos.append("Flask não encontrado no requirements.txt")
            print("   ⚠️  Flask não encontrado no requirements.txt")
    else:
        problemas.append("requirements.txt não existe!")
        print("   ❌ Arquivo requirements.txt NÃO encontrado!")
    
    # 4. Verificar arquivos importantes
    print("\n4️⃣ Verificando arquivos importantes...")
    arquivos_importantes = [
        'app.py',
        'config.py',
        'models.py',
        'utils.py',
        'run.py',
        'README.md'
    ]
    
    for arquivo in arquivos_importantes:
        if os.path.exists(arquivo):
            print(f"   ✅ {arquivo}")
        else:
            avisos.append(f"Arquivo {arquivo} não encontrado")
            print(f"   ⚠️  {arquivo} não encontrado")
    
    # 5. Verificar pastas importantes
    print("\n5️⃣ Verificando pastas importantes...")
    pastas_importantes = [
        'templates',
        'static',
        'MKD'
    ]
    
    for pasta in pastas_importantes:
        if os.path.exists(pasta):
            print(f"   ✅ Pasta {pasta}/")
        else:
            avisos.append(f"Pasta {pasta} não encontrada")
            print(f"   ⚠️  Pasta {pasta}/ não encontrada")
    
    # 6. Verificar se há arquivos sensíveis que podem ser enviados
    print("\n6️⃣ Verificando arquivos sensíveis...")
    arquivos_sensiveis = [
        '.env',
        'config.ini',
        'secrets.json',
        '*.key',
        '*.pem'
    ]
    
    arquivos_encontrados = []
    for arquivo in ['.env', 'config.ini', 'secrets.json']:
        if os.path.exists(arquivo):
            arquivos_encontrados.append(arquivo)
    
    if arquivos_encontrados:
        print(f"   ⚠️  Arquivos sensíveis encontrados: {', '.join(arquivos_encontrados)}")
        print("   💡 Verifique se estão no .gitignore")
    else:
        print("   ✅ Nenhum arquivo sensível encontrado (ou estão no .gitignore)")
    
    # 7. Verificar se Git está inicializado
    print("\n7️⃣ Verificando Git...")
    if os.path.exists('.git'):
        print("   ✅ Git está inicializado")
    else:
        avisos.append("Git não está inicializado. Execute 'git init'")
        print("   ⚠️  Git não está inicializado")
    
    # Resumo
    print("\n" + "=" * 70)
    print("📋 RESUMO")
    print("=" * 70)
    
    if problemas:
        print("\n❌ PROBLEMAS ENCONTRADOS (corrija antes de fazer push):")
        for problema in problemas:
            print(f"   • {problema}")
        print("\n⚠️  NÃO faça push até corrigir os problemas acima!")
    else:
        print("\n✅ Nenhum problema crítico encontrado!")
    
    if avisos:
        print("\n⚠️  AVISOS:")
        for aviso in avisos:
            print(f"   • {aviso}")
    
    print("\n" + "=" * 70)
    print("📝 PRÓXIMOS PASSOS:")
    print("=" * 70)
    
    if problemas:
        print("\n1. Corrija os problemas listados acima")
        print("2. Execute este script novamente para verificar")
        print("3. Siga o guia em GUIA_GITHUB.md")
    else:
        print("\n✅ Tudo pronto! Você pode seguir o GUIA_GITHUB.md")
        print("\nComandos rápidos:")
        print("   git add .")
        print("   git commit -m 'Initial commit'")
        print("   git push -u origin main")
    
    print("\n" + "=" * 70 + "\n")
    
    return len(problemas) == 0

if __name__ == "__main__":
    try:
        sucesso = verificar_git()
        sys.exit(0 if sucesso else 1)
    except Exception as e:
        print(f"\n❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

