"""
Configurações do sistema e gerenciamento de conexão MySQL
"""
import os
import mysql.connector
from mysql.connector import pooling, Error
from functools import lru_cache
from dotenv import load_dotenv
import logging

# Carregar variáveis de ambiente
load_dotenv()

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DatabaseConfig:
    """Configurações do banco de dados"""
    
    # Configurações do MySQL
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'lanchonete_dona_marta1')
    
    # Pool de conexões
    POOL_NAME = 'lanchonete_pool'
    POOL_SIZE = int(os.getenv('DB_POOL_SIZE', 5))
    POOL_RESET_SESSION = True
    
    # Configurações Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    HOST = os.getenv('FLASK_HOST', '127.0.0.1')
    PORT = int(os.getenv('FLASK_PORT', 5000))


class DatabasePool:
    """Gerenciador de pool de conexões MySQL"""
    
    _pool = None
    
    @classmethod
    def initialize_pool(cls):
        """Inicializa o pool de conexões"""
        if cls._pool is None:
            try:
                print(f"\n🔌 Conectando ao MySQL...")
                print(f"   Host: {DatabaseConfig.DB_HOST}:{DatabaseConfig.DB_PORT}")
                print(f"   Database: {DatabaseConfig.DB_NAME}")
                print(f"   User: {DatabaseConfig.DB_USER}")
                
                cls._pool = pooling.MySQLConnectionPool(
                    pool_name=DatabaseConfig.POOL_NAME,
                    pool_size=DatabaseConfig.POOL_SIZE,
                    pool_reset_session=DatabaseConfig.POOL_RESET_SESSION,
                    host=DatabaseConfig.DB_HOST,
                    port=DatabaseConfig.DB_PORT,
                    user=DatabaseConfig.DB_USER,
                    password=DatabaseConfig.DB_PASSWORD,
                    database=DatabaseConfig.DB_NAME,
                    charset='utf8mb4',
                    collation='utf8mb4_unicode_ci',
                    autocommit=False,
                    raise_on_warnings=True
                )
                logger.info(f"Pool de conexões MySQL inicializado com sucesso")
                print(f"✅ Conexão estabelecida com sucesso!\n")
            except Error as e:
                logger.error(f"Erro ao inicializar pool de conexões: {e}")
                print(f"\n❌ ERRO ao conectar ao MySQL: {e}\n")
                raise
    
    @classmethod
    def get_connection(cls):
        """Obtém uma conexão do pool"""
        if cls._pool is None:
            cls.initialize_pool()
        
        try:
            connection = cls._pool.get_connection()
            return connection
        except Error as e:
            logger.error(f"Erro ao obter conexão do pool: {e}")
            raise
    
    @classmethod
    def close_pool(cls):
        """Fecha todas as conexões do pool"""
        if cls._pool:
            cls._pool._remove_connections()
            cls._pool = None
            logger.info("Pool de conexões fechado")


@lru_cache(maxsize=1)
def get_db_config():
    """Retorna configuração do banco (cacheado)"""
    return {
        'host': DatabaseConfig.DB_HOST,
        'port': DatabaseConfig.DB_PORT,
        'user': DatabaseConfig.DB_USER,
        'database': DatabaseConfig.DB_NAME
    }


def test_connection():
    """Testa a conexão com o banco de dados"""
    conn = None
    cursor = None
    try:
        # Tentar inicializar pool se ainda não foi inicializado
        if DatabasePool._pool is None:
            DatabasePool.initialize_pool()
        
        conn = DatabasePool.get_connection()
        cursor = conn.cursor(buffered=True)
        cursor.execute("SELECT 1")
        result = cursor.fetchone()  # Consumir o resultado
        logger.info("Conexão com banco de dados testada com sucesso")
        return True
    except Error as e:
        logger.error(f"Erro ao testar conexão: {e}")
        print(f"\n❌ ERRO: Não foi possível conectar ao banco de dados MySQL")
        print(f"   Detalhes: {e}")
        print(f"\n📋 Verifique:")
        print(f"   1. MySQL está rodando no XAMPP?")
        print(f"   2. Arquivo .env existe e está configurado?")
        print(f"   3. Credenciais estão corretas?")
        print(f"   4. Banco de dados '{DatabaseConfig.DB_NAME}' existe?")
        return False
    except Exception as e:
        logger.error(f"Erro inesperado ao testar conexão: {e}")
        print(f"\n❌ ERRO INESPERADO: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

