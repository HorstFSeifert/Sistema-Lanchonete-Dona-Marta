"""
Script de inicialização da aplicação
Execute este arquivo para iniciar o servidor Flask
"""
import sys
import os

# Verificar se .env existe
if not os.path.exists('.env'):
    print("\n⚠️  AVISO: Arquivo .env não encontrado!")
    print("   Criando arquivo .env a partir do exemplo...")
    if os.path.exists('env.example.txt'):
        try:
            import shutil
            shutil.copy('env.example.txt', '.env')
            print("   ✅ Arquivo .env criado com sucesso!")
            print("   ⚠️  IMPORTANTE: Edite o arquivo .env com suas credenciais do MySQL\n")
        except Exception as e:
            print(f"   ❌ Erro ao criar .env: {e}\n")
            sys.exit(1)
    else:
        print("   ❌ Arquivo env.example.txt não encontrado!")
        print("   Crie manualmente o arquivo .env com as configurações necessárias.\n")
        sys.exit(1)

from app import app, initialize_app
from config import DatabaseConfig, test_connection
import logging

logger = logging.getLogger(__name__)

# Inicializar aplicação
initialize_app()

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 Iniciando Sistema de Controle - Lanchonete Dona Marta")
    print("="*60)
    
    # Verificar conexão antes de iniciar
    print("\n📡 Testando conexão com banco de dados...")
    if test_connection():
        print(f"\n🌐 Iniciando servidor Flask...")
        print(f"   URL: http://{DatabaseConfig.HOST}:{DatabaseConfig.PORT}")
        print(f"   Debug: {'Ativado' if DatabaseConfig.DEBUG else 'Desativado'}")
        print(f"\n✅ Servidor iniciado! Pressione CTRL+C para parar.\n")
        print("="*60 + "\n")
        
        try:
            app.run(
                host=DatabaseConfig.HOST,
                port=DatabaseConfig.PORT,
                debug=DatabaseConfig.DEBUG
            )
        except KeyboardInterrupt:
            print("\n\n👋 Servidor encerrado pelo usuário.")
        except Exception as e:
            print(f"\n❌ Erro ao iniciar servidor: {e}")
            sys.exit(1)
    else:
        print("\n❌ Não foi possível iniciar a aplicação.")
        print("\n📋 Checklist:")
        print("   1. ✅ MySQL está rodando no XAMPP?")
        print("   2. ✅ Arquivo .env existe e está configurado?")
        print("   3. ✅ Credenciais no .env estão corretas?")
        print("   4. ✅ Banco de dados 'lanchonete_dona_marta' foi criado?")
        print("      (Execute o arquivo database.sql no MySQL)\n")
        sys.exit(1)

