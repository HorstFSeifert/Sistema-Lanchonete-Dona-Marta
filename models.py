"""
Models - Camada de abstração de dados
Centraliza toda a lógica de acesso ao banco de dados
"""
from config import DatabasePool
from mysql.connector import Error
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class BaseModel:
    """Classe base para todos os modelos"""
    
    @staticmethod
    def execute_query(query: str, params: tuple = None, fetch_one: bool = False, 
                     fetch_all: bool = True, commit: bool = True) -> Any:
        """
        Executa query SQL de forma segura
        
        Args:
            query: Query SQL com placeholders
            params: Parâmetros da query
            fetch_one: Retorna um resultado
            fetch_all: Retorna todos os resultados
            commit: Fazer commit da transação
            
        Returns:
            Resultado da query ou None
        """
        conn = None
        cursor = None
        try:
            conn = DatabasePool.get_connection()
            cursor = conn.cursor(dictionary=True, buffered=True)
            
            cursor.execute(query, params or ())
            
            if fetch_one:
                result = cursor.fetchone()
            elif fetch_all:
                result = cursor.fetchall()
            else:
                result = cursor.lastrowid
                
            if commit:
                conn.commit()
                
            return result
            
        except Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Erro ao executar query: {e}")
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
    
    @staticmethod
    def execute_many(query: str, params_list: List[tuple]) -> int:
        """
        Executa query múltiplas vezes (bulk operations)
        
        Args:
            query: Query SQL com placeholders
            params_list: Lista de tuplas com parâmetros
            
        Returns:
            Número de linhas afetadas
        """
        conn = None
        cursor = None
        try:
            conn = DatabasePool.get_connection()
            cursor = conn.cursor(buffered=True)
            
            cursor.executemany(query, params_list)
            conn.commit()
            
            return cursor.rowcount
            
        except Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Erro ao executar query múltipla: {e}")
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


class UserModel(BaseModel):
    """Modelo de Usuário - Gerencia todas as operações relacionadas a usuários"""
    
    TABLE = 'usuarios'
    
    @classmethod
    def create_user(cls, nome_completo: str, email: str, senha_hash: str, 
                   cargo: str = 'atendente') -> int:
        """
        Cria um novo usuário
        
        Args:
            nome_completo: Nome completo do usuário
            email: Email único
            senha_hash: Hash da senha (já deve estar hasheada)
            cargo: Tipo de usuário (proprietario, gerente, atendente, cozinha)
            
        Returns:
            ID do usuário criado
            
        Raises:
            Error: Se email já existe ou erro ao inserir
        """
        try:
            query = """
                INSERT INTO usuarios (nome_completo, email, senha_hash, cargo, ativo)
                VALUES (%s, %s, %s, %s, TRUE)
            """
            user_id = cls.execute_query(
                query, 
                (nome_completo, email, senha_hash, cargo),
                fetch_all=False,
                commit=True
            )
            
            logger.info(f"Usuário criado com sucesso: {email} (ID: {user_id})")
            return user_id
            
        except Error as e:
            logger.error(f"Erro ao criar usuário {email}: {e}")
            raise
    
    @classmethod
    def get_user_by_id(cls, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Busca usuário por ID
        
        Args:
            user_id: ID do usuário
            
        Returns:
            Dicionário com dados do usuário ou None
        """
        try:
            query = """
                SELECT id_usuario, nome_completo, email, senha_hash, cargo, 
                       ativo, data_criacao, data_atualizacao, ultimo_acesso
                FROM usuarios
                WHERE id_usuario = %s
            """
            return cls.execute_query(query, (user_id,), fetch_one=True)
            
        except Error as e:
            logger.error(f"Erro ao buscar usuário ID {user_id}: {e}")
            return None
    
    @classmethod
    def get_user_by_email(cls, email: str, include_password: bool = True) -> Optional[Dict[str, Any]]:
        """
        Busca usuário por email
        
        Args:
            email: Email do usuário
            include_password: Se deve incluir o hash da senha
            
        Returns:
            Dicionário com dados do usuário ou None
        """
        try:
            if include_password:
                query = """
                    SELECT id_usuario, nome_completo, email, senha_hash, cargo, 
                           ativo, data_criacao, data_atualizacao, ultimo_acesso
                    FROM usuarios
                    WHERE email = %s
                """
            else:
                query = """
                    SELECT id_usuario, nome_completo, email, cargo, 
                           ativo, data_criacao, data_atualizacao, ultimo_acesso
                    FROM usuarios
                    WHERE email = %s
                """
            
            return cls.execute_query(query, (email,), fetch_one=True)
            
        except Error as e:
            logger.error(f"Erro ao buscar usuário por email {email}: {e}")
            return None
    
    @classmethod
    def email_exists(cls, email: str) -> bool:
        """
        Verifica se email já está cadastrado
        
        Args:
            email: Email a verificar
            
        Returns:
            True se email existe, False caso contrário
        """
        try:
            query = "SELECT COUNT(*) as count FROM usuarios WHERE email = %s"
            result = cls.execute_query(query, (email,), fetch_one=True)
            return result['count'] > 0
            
        except Error as e:
            logger.error(f"Erro ao verificar email {email}: {e}")
            return False
    
    @classmethod
    def verify_credentials(cls, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Verifica credenciais de login
        
        Args:
            email: Email do usuário
            password: Senha em texto plano
            
        Returns:
            Dados do usuário se credenciais válidas, None caso contrário
        """
        from utils import verify_password
        
        try:
            user = cls.get_user_by_email(email, include_password=True)
            
            if not user:
                logger.warning(f"Tentativa de login com email inexistente: {email}")
                return None
            
            if not user['ativo']:
                logger.warning(f"Tentativa de login com usuário inativo: {email}")
                return None
            
            if not verify_password(user['senha_hash'], password):
                logger.warning(f"Tentativa de login com senha incorreta: {email}")
                return None
            
            # Remover senha_hash antes de retornar
            user_data = user.copy()
            del user_data['senha_hash']
            
            logger.info(f"Login bem-sucedido: {email}")
            return user_data
            
        except Exception as e:
            logger.error(f"Erro ao verificar credenciais para {email}: {e}")
            return None
    
    @classmethod
    def update_last_access(cls, user_id: int) -> bool:
        """
        Atualiza o timestamp de último acesso do usuário
        
        Args:
            user_id: ID do usuário
            
        Returns:
            True se atualizado com sucesso
        """
        try:
            query = "UPDATE usuarios SET ultimo_acesso = NOW() WHERE id_usuario = %s"
            cls.execute_query(query, (user_id,), fetch_all=False, commit=True)
            return True
            
        except Error as e:
            logger.error(f"Erro ao atualizar último acesso do usuário {user_id}: {e}")
            return False
    
    @classmethod
    def get_all_users(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        """
        Lista todos os usuários
        
        Args:
            active_only: Se deve retornar apenas usuários ativos
            
        Returns:
            Lista de usuários
        """
        try:
            if active_only:
                query = """
                    SELECT id_usuario, nome_completo, email, cargo, 
                           ativo, data_criacao, ultimo_acesso
                    FROM usuarios
                    WHERE ativo = TRUE
                    ORDER BY nome_completo
                """
            else:
                query = """
                    SELECT id_usuario, nome_completo, email, cargo, 
                           ativo, data_criacao, ultimo_acesso
                    FROM usuarios
                    ORDER BY nome_completo
                """
            
            return cls.execute_query(query, fetch_all=True) or []
            
        except Error as e:
            logger.error(f"Erro ao listar usuários: {e}")
            return []
    
    @classmethod
    def update_user(cls, user_id: int, **kwargs) -> bool:
        """
        Atualiza dados do usuário
        
        Args:
            user_id: ID do usuário
            **kwargs: Campos a atualizar (nome_completo, email, cargo, ativo)
            
        Returns:
            True se atualizado com sucesso
        """
        try:
            # Campos permitidos para atualização
            allowed_fields = ['nome_completo', 'email', 'cargo', 'ativo']
            
            # Filtrar apenas campos permitidos
            updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
            
            if not updates:
                logger.warning("Nenhum campo válido para atualizar")
                return False
            
            # Construir query dinamicamente
            set_clause = ", ".join([f"{field} = %s" for field in updates.keys()])
            query = f"UPDATE usuarios SET {set_clause} WHERE id_usuario = %s"
            
            # Valores na ordem correta
            values = list(updates.values()) + [user_id]
            
            cls.execute_query(query, tuple(values), fetch_all=False, commit=True)
            logger.info(f"Usuário {user_id} atualizado com sucesso")
            return True
            
        except Error as e:
            logger.error(f"Erro ao atualizar usuário {user_id}: {e}")
            return False
    
    @classmethod
    def deactivate_user(cls, user_id: int) -> bool:
        """
        Desativa um usuário (soft delete)
        
        Args:
            user_id: ID do usuário
            
        Returns:
            True se desativado com sucesso
        """
        try:
            query = "UPDATE usuarios SET ativo = FALSE WHERE id_usuario = %s"
            cls.execute_query(query, (user_id,), fetch_all=False, commit=True)
            logger.info(f"Usuário {user_id} desativado")
            return True
            
        except Error as e:
            logger.error(f"Erro ao desativar usuário {user_id}: {e}")
            return False
    
    @classmethod
    def activate_user(cls, user_id: int) -> bool:
        """
        Ativa um usuário
        
        Args:
            user_id: ID do usuário
            
        Returns:
            True se ativado com sucesso
        """
        try:
            query = "UPDATE usuarios SET ativo = TRUE WHERE id_usuario = %s"
            cls.execute_query(query, (user_id,), fetch_all=False, commit=True)
            logger.info(f"Usuário {user_id} ativado")
            return True
            
        except Error as e:
            logger.error(f"Erro ao ativar usuário {user_id}: {e}")
            return False
    
    @classmethod
    def change_password(cls, user_id: int, new_password_hash: str) -> bool:
        """
        Altera a senha do usuário
        
        Args:
            user_id: ID do usuário
            new_password_hash: Novo hash da senha
            
        Returns:
            True se alterado com sucesso
        """
        try:
            query = "UPDATE usuarios SET senha_hash = %s WHERE id_usuario = %s"
            cls.execute_query(query, (new_password_hash, user_id), fetch_all=False, commit=True)
            logger.info(f"Senha do usuário {user_id} alterada")
            return True
            
        except Error as e:
            logger.error(f"Erro ao alterar senha do usuário {user_id}: {e}")
            return False
    
    @classmethod
    def get_users_by_role(cls, cargo: str) -> List[Dict[str, Any]]:
        """
        Lista usuários por cargo
        
        Args:
            cargo: Cargo a filtrar (proprietario, gerente, atendente, cozinha)
            
        Returns:
            Lista de usuários do cargo especificado
        """
        try:
            query = """
                SELECT id_usuario, nome_completo, email, cargo, 
                       ativo, data_criacao, ultimo_acesso
                FROM usuarios
                WHERE cargo = %s AND ativo = TRUE
                ORDER BY nome_completo
            """
            return cls.execute_query(query, (cargo,), fetch_all=True) or []
            
        except Error as e:
            logger.error(f"Erro ao listar usuários por cargo {cargo}: {e}")
            return []


class CategoryModel(BaseModel):
    """Modelo de Categoria"""
    
    TABLE = 'categorias'
    
    @classmethod
    def create_category(cls, nome_categoria: str, descricao: str = None, 
                       ordem_exibicao: int = 0) -> int:
        """Cria nova categoria"""
        try:
            query = """
                INSERT INTO categorias (nome_categoria, descricao, ordem_exibicao, ativo)
                VALUES (%s, %s, %s, TRUE)
            """
            category_id = cls.execute_query(
                query, 
                (nome_categoria, descricao, ordem_exibicao),
                fetch_all=False
            )
            logger.info(f"Categoria criada: {nome_categoria} (ID: {category_id})")
            return category_id
        except Error as e:
            logger.error(f"Erro ao criar categoria: {e}")
            raise
    
    @classmethod
    def get_all(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        """Retorna todas as categorias"""
        try:
            if active_only:
                query = """
                    SELECT id_categoria, nome_categoria, descricao, 
                           ordem_exibicao, ativo, data_criacao
                    FROM categorias
                    WHERE ativo = TRUE
                    ORDER BY ordem_exibicao, nome_categoria
                """
            else:
                query = """
                    SELECT id_categoria, nome_categoria, descricao, 
                           ordem_exibicao, ativo, data_criacao
                    FROM categorias
                    ORDER BY ordem_exibicao, nome_categoria
                """
            return cls.execute_query(query, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao listar categorias: {e}")
            return []
    
    @classmethod
    def get_by_id(cls, category_id: int) -> Optional[Dict[str, Any]]:
        """Busca categoria por ID"""
        try:
            query = """
                SELECT id_categoria, nome_categoria, descricao, 
                       ordem_exibicao, ativo, data_criacao
                FROM categorias
                WHERE id_categoria = %s
            """
            return cls.execute_query(query, (category_id,), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar categoria {category_id}: {e}")
            return None
    
    @classmethod
    def update_category(cls, category_id: int, **kwargs) -> bool:
        """Atualiza categoria"""
        try:
            allowed_fields = ['nome_categoria', 'descricao', 'ordem_exibicao', 'ativo']
            updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
            
            if not updates:
                return False
            
            set_clause = ", ".join([f"{field} = %s" for field in updates.keys()])
            query = f"UPDATE categorias SET {set_clause} WHERE id_categoria = %s"
            values = list(updates.values()) + [category_id]
            
            cls.execute_query(query, tuple(values), fetch_all=False)
            logger.info(f"Categoria {category_id} atualizada")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar categoria {category_id}: {e}")
            return False
    
    @classmethod
    def delete_category(cls, category_id: int) -> bool:
        """Desativa categoria (soft delete)"""
        try:
            query = "UPDATE categorias SET ativo = FALSE WHERE id_categoria = %s"
            cls.execute_query(query, (category_id,), fetch_all=False)
            logger.info(f"Categoria {category_id} desativada")
            return True
        except Error as e:
            logger.error(f"Erro ao desativar categoria: {e}")
            return False
    
    @classmethod
    def get_with_product_count(cls) -> List[Dict[str, Any]]:
        """Retorna categorias com contagem de produtos"""
        try:
            query = """
                SELECT c.id_categoria, c.nome_categoria, c.descricao,
                       COUNT(p.id_produto) as total_produtos,
                       SUM(CASE WHEN p.ativo = TRUE THEN 1 ELSE 0 END) as produtos_ativos
                FROM categorias c
                LEFT JOIN produtos p ON c.id_categoria = p.id_categoria
                WHERE c.ativo = TRUE
                GROUP BY c.id_categoria, c.nome_categoria, c.descricao
                ORDER BY c.ordem_exibicao, c.nome_categoria
            """
            return cls.execute_query(query, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar categorias com contagem: {e}")
            return []


class ProductModel(BaseModel):
    """Modelo de Produto"""
    
    TABLE = 'produtos'
    
    @classmethod
    def create_product(cls, id_categoria: int, nome_produto: str, descricao: str = None,
                      preco_custo: float = 0.0, preco_venda: float = 0.0,
                      unidade_medida: str = 'unidade', estoque_minimo: int = 10,
                      estoque_atual: int = 0, controla_estoque: bool = True,
                      perecivel: bool = False, dias_validade: int = None,
                      codigo_barras: str = None, imagem_url: str = None,
                      destaque: bool = False, ativo: bool = True) -> int:
        """Cria novo produto"""
        try:
            query = """
                INSERT INTO produtos (
                    id_categoria, nome_produto, descricao, preco_custo, preco_venda,
                    unidade_medida, estoque_minimo, estoque_atual, controla_estoque,
                    perecivel, dias_validade, codigo_barras, imagem_url, destaque, ativo
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            product_id = cls.execute_query(
                query,
                (id_categoria, nome_produto, descricao, preco_custo, preco_venda,
                 unidade_medida, estoque_minimo, estoque_atual, controla_estoque,
                 perecivel, dias_validade, codigo_barras, imagem_url, destaque, ativo),
                fetch_all=False
            )
            logger.info(f"Produto criado: {nome_produto} (ID: {product_id}, Tipo: {'Vitrine' if ativo else 'Cozinha'})")
            return product_id
        except Error as e:
            logger.error(f"Erro ao criar produto: {e}")
            raise
    
    @classmethod
    def get_all(cls, active_only: bool = True, category_id: int = None) -> List[Dict[str, Any]]:
        """Retorna todos os produtos"""
        try:
            base_query = """
                SELECT p.id_produto, p.id_categoria, p.nome_produto, p.descricao,
                       p.preco_custo, p.preco_venda, p.margem_lucro, p.unidade_medida,
                       p.estoque_minimo, p.estoque_atual, p.controla_estoque,
                       p.perecivel, p.dias_validade, p.codigo_barras, p.imagem_url,
                       p.ativo, p.destaque, c.nome_categoria,
                       p.data_criacao, p.data_atualizacao
                FROM produtos p
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                WHERE 1=1
            """
            
            conditions = []
            params = []
            
            if active_only:
                conditions.append("p.ativo = TRUE")
            
            if category_id:
                conditions.append("p.id_categoria = %s")
                params.append(category_id)
            
            if conditions:
                base_query += " AND " + " AND ".join(conditions)
            
            base_query += " ORDER BY c.ordem_exibicao, p.nome_produto"
            
            return cls.execute_query(base_query, tuple(params) if params else None, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao listar produtos: {e}")
            return []
    
    @classmethod
    def get_by_id(cls, product_id: int) -> Optional[Dict[str, Any]]:
        """Busca produto por ID"""
        try:
            query = """
                SELECT p.*, c.nome_categoria
                FROM produtos p
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                WHERE p.id_produto = %s
            """
            return cls.execute_query(query, (product_id,), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar produto {product_id}: {e}")
            return None
    
    @classmethod
    def update_product(cls, product_id: int, **kwargs) -> bool:
        """Atualiza produto"""
        try:
            allowed_fields = [
                'id_categoria', 'nome_produto', 'descricao', 'preco_custo', 'preco_venda',
                'unidade_medida', 'estoque_minimo', 'estoque_atual', 'controla_estoque',
                'perecivel', 'dias_validade', 'codigo_barras', 'imagem_url', 'ativo', 'destaque'
            ]
            updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
            
            if not updates:
                return False
            
            set_clause = ", ".join([f"{field} = %s" for field in updates.keys()])
            query = f"UPDATE produtos SET {set_clause} WHERE id_produto = %s"
            values = list(updates.values()) + [product_id]
            
            cls.execute_query(query, tuple(values), fetch_all=False)
            logger.info(f"Produto {product_id} atualizado")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar produto {product_id}: {e}")
            return False
    
    @classmethod
    def delete_product(cls, product_id: int) -> bool:
        """Desativa produto (soft delete)"""
        try:
            query = "UPDATE produtos SET ativo = FALSE WHERE id_produto = %s"
            cls.execute_query(query, (product_id,), fetch_all=False)
            logger.info(f"Produto {product_id} desativado")
            return True
        except Error as e:
            logger.error(f"Erro ao desativar produto: {e}")
            return False
    
    @classmethod
    def get_low_stock_products(cls, limit: int = 10) -> List[Dict[str, Any]]:
        """Retorna produtos com estoque baixo"""
        try:
            query = """
                SELECT p.id_produto, p.nome_produto, c.nome_categoria,
                       p.estoque_atual, p.estoque_minimo,
                       (p.estoque_minimo - p.estoque_atual) AS quantidade_repor,
                       p.preco_custo, p.preco_venda
                FROM produtos p
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                WHERE p.estoque_atual <= p.estoque_minimo
                    AND p.controla_estoque = TRUE
                    AND p.ativo = TRUE
                ORDER BY quantidade_repor DESC
                LIMIT %s
            """
            return cls.execute_query(query, (limit,), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar produtos com estoque baixo: {e}")
            return []
    
    @classmethod
    def update_stock(cls, product_id: int, quantity: int, operation: str = 'add') -> bool:
        """Atualiza estoque de produto"""
        try:
            if operation == 'add':
                query = "UPDATE produtos SET estoque_atual = estoque_atual + %s WHERE id_produto = %s"
            elif operation == 'subtract':
                query = "UPDATE produtos SET estoque_atual = estoque_atual - %s WHERE id_produto = %s"
            elif operation == 'set':
                query = "UPDATE produtos SET estoque_atual = %s WHERE id_produto = %s"
            else:
                return False
            
            cls.execute_query(query, (quantity, product_id), fetch_all=False)
            logger.info(f"Estoque do produto {product_id} atualizado ({operation}: {quantity})")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar estoque: {e}")
            return False
    
    @classmethod
    def search_products(cls, search_term: str) -> List[Dict[str, Any]]:
        """Busca produtos por nome ou código de barras"""
        try:
            query = """
                SELECT p.id_produto, p.nome_produto, c.nome_categoria,
                       p.preco_venda, p.estoque_atual, p.codigo_barras
                FROM produtos p
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                WHERE (p.nome_produto LIKE %s OR p.codigo_barras LIKE %s)
                    AND p.ativo = TRUE
                ORDER BY p.nome_produto
                LIMIT 50
            """
            search_pattern = f"%{search_term}%"
            return cls.execute_query(query, (search_pattern, search_pattern), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar produtos: {e}")
            return []
    
    @classmethod
    def get_product_statistics(cls) -> Optional[Dict[str, Any]]:
        """Retorna estatísticas gerais de produtos"""
        try:
            query = """
                SELECT 
                    COUNT(*) as total_produtos,
                    SUM(CASE WHEN ativo = TRUE THEN 1 ELSE 0 END) as produtos_ativos,
                    SUM(CASE WHEN estoque_atual <= estoque_minimo AND controla_estoque = TRUE THEN 1 ELSE 0 END) as produtos_estoque_baixo,
                    SUM(CASE WHEN perecivel = TRUE THEN 1 ELSE 0 END) as produtos_pereciveis,
                    AVG(margem_lucro) as margem_lucro_media
                FROM produtos
            """
            return cls.execute_query(query, fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar estatísticas de produtos: {e}")
            return None


class SaleModel(BaseModel):
    """Modelo de Venda"""
    
    TABLE = 'vendas'
    
    @classmethod
    def create_sale(cls, id_usuario: int, forma_pagamento: str = 'dinheiro',
                   nome_cliente: str = None, cpf_cliente: str = None,
                   observacoes: str = None) -> int:
        """Cria nova venda (status inicial: aberta)"""
        from config import DatabasePool
        import time
        
        conn = None
        cursor = None
        tentativas = 0
        max_tentativas = 50  # Aumentado para garantir que encontre um número único
        
        while tentativas < max_tentativas:
            try:
                conn = DatabasePool.get_connection()
                cursor = conn.cursor(dictionary=True, buffered=True)
                
                # Iniciar transação com lock
                cursor.execute("START TRANSACTION")
                
                # Buscar TODOS os números de venda do dia (não apenas o máximo)
                cursor.execute("""
                    SELECT numero_venda
                    FROM vendas
                    WHERE DATE(data_hora_venda) = CURDATE()
                    FOR UPDATE
                """)
                numeros_existentes = {row['numero_venda'] for row in cursor.fetchall()}
                
                # Buscar o maior número do dia
                cursor.execute("""
                    SELECT COALESCE(MAX(CAST(SUBSTRING(numero_venda, 4) AS UNSIGNED)), 0) as ultimo_numero
                    FROM vendas
                    WHERE DATE(data_hora_venda) = CURDATE()
                """)
                result = cursor.fetchone()
                ultimo_numero = result['ultimo_numero'] if result and 'ultimo_numero' in result else 0
                
                # Gerar número único: começar do último + 1 e incrementar até encontrar um disponível
                novo_numero_int = ultimo_numero + 1
                novo_numero = f"VND{str(novo_numero_int).zfill(6)}"
                
                # Verificar se o número já existe e incrementar até encontrar um disponível
                while novo_numero in numeros_existentes:
                    novo_numero_int += 1
                    novo_numero = f"VND{str(novo_numero_int).zfill(6)}"
                    if novo_numero_int > 999999:  # Limite de segurança
                        raise Error("Limite de números de venda excedido para o dia")
                
                logger.info(f"Tentando criar venda com número: {novo_numero} (tentativa {tentativas + 1}/{max_tentativas})")
                
                # Inserir venda com número gerado
                # O trigger não deve executar se já passarmos um número, mas vamos garantir
                cursor.execute("""
                    INSERT INTO vendas 
                    (id_usuario, numero_venda, subtotal, desconto, valor_total, forma_pagamento, 
                     status_venda, nome_cliente, cpf_cliente, observacoes)
                    VALUES (%s, %s, 0.00, 0.00, 0.00, %s, 'aberta', %s, %s, %s)
                """, (id_usuario, novo_numero, forma_pagamento, nome_cliente, cpf_cliente, observacoes))
                
                sale_id = cursor.lastrowid
                
                conn.commit()
                
                logger.info(f"✅ Venda criada com sucesso (ID: {sale_id}, Número: {novo_numero}) - Usuário: {id_usuario}")
                
                cursor.close()
                conn.close()
                
                return sale_id
                
            except Error as e:
                if conn:
                    try:
                        conn.rollback()
                    except:
                        pass
                
                if cursor:
                    try:
                        cursor.close()
                    except:
                        pass
                if conn:
                    try:
                        conn.close()
                    except:
                        pass
                
                # Se for erro de duplicata, tentar novamente
                error_str = str(e)
                if '1062' in error_str and 'numero_venda' in error_str:
                    tentativas += 1
                    logger.warning(f"⚠️ Número de venda duplicado: {novo_numero} (tentativa {tentativas}/{max_tentativas}). Gerando novo número...")
                    
                    # Pequena pausa antes de tentar novamente
                    time.sleep(0.1 * min(tentativas, 5))
                    
                    continue
                else:
                    logger.error(f"❌ Erro ao criar venda: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
        
        # Se chegou aqui, excedeu o número de tentativas
        error_msg = f"Não foi possível gerar número de venda único após {max_tentativas} tentativas. Execute o script fix_vendas.sql para limpar duplicatas."
        logger.error(error_msg)
        raise Error(error_msg)
    
    @classmethod
    def add_item(cls, id_venda: int, id_produto: int, quantidade: float,
                preco_unitario: float, desconto_item: float = 0.0,
                observacoes: str = None) -> int:
        """Adiciona item à venda"""
        try:
            # Buscar nome do produto para snapshot
            product = cls.execute_query(
                "SELECT nome_produto FROM produtos WHERE id_produto = %s",
                (id_produto,),
                fetch_one=True
            )
            
            if not product:
                raise ValueError(f"Produto {id_produto} não encontrado")
            
            query = """
                INSERT INTO itens_venda 
                (id_venda, id_produto, nome_produto_snapshot, quantidade, 
                 preco_unitario, desconto_item, observacoes, status_preparo)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'pendente')
            """
            item_id = cls.execute_query(
                query,
                (id_venda, id_produto, product['nome_produto'], quantidade,
                 preco_unitario, desconto_item, observacoes),
                fetch_all=False
            )
            logger.info(f"Item adicionado à venda {id_venda}: {product['nome_produto']}")
            return item_id
        except Error as e:
            logger.error(f"Erro ao adicionar item à venda: {e}")
            raise
    
    @classmethod
    def remove_item(cls, item_id: int) -> bool:
        """Remove item da venda"""
        try:
            query = "DELETE FROM itens_venda WHERE id_item_venda = %s"
            cls.execute_query(query, (item_id,), fetch_all=False)
            logger.info(f"Item {item_id} removido da venda")
            return True
        except Error as e:
            logger.error(f"Erro ao remover item: {e}")
            return False
    
    @classmethod
    def update_sale_totals(cls, id_venda: int) -> bool:
        """Recalcula totais da venda com base nos itens"""
        try:
            query = """
                UPDATE vendas v
                SET 
                    subtotal = (
                        SELECT COALESCE(SUM(subtotal_item), 0)
                        FROM itens_venda
                        WHERE id_venda = v.id_venda
                    ),
                    valor_total = (
                        SELECT COALESCE(SUM(subtotal_item), 0)
                        FROM itens_venda
                        WHERE id_venda = v.id_venda
                    ) - v.desconto
                WHERE v.id_venda = %s
            """
            cls.execute_query(query, (id_venda,), fetch_all=False)
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar totais da venda {id_venda}: {e}")
            return False
    
    @classmethod
    def apply_discount(cls, id_venda: int, desconto: float) -> bool:
        """Aplica desconto na venda"""
        try:
            query = """
                UPDATE vendas 
                SET desconto = %s,
                    valor_total = subtotal - %s
                WHERE id_venda = %s AND status_venda = 'aberta'
            """
            cls.execute_query(query, (desconto, desconto, id_venda), fetch_all=False)
            logger.info(f"Desconto aplicado na venda {id_venda}: R$ {desconto}")
            return True
        except Error as e:
            logger.error(f"Erro ao aplicar desconto: {e}")
            return False
    
    @classmethod
    def finalize_sale(cls, id_venda: int) -> bool:
        """Finaliza venda (dispara triggers de estoque e caixa)"""
        try:
            query = """
                UPDATE vendas 
                SET status_venda = 'finalizada'
                WHERE id_venda = %s AND status_venda = 'aberta'
            """
            cls.execute_query(query, (id_venda,), fetch_all=False)
            logger.info(f"Venda {id_venda} finalizada")
            return True
        except Error as e:
            logger.error(f"Erro ao finalizar venda {id_venda}: {e}")
            return False
    
    @classmethod
    def cancel_sale(cls, id_venda: int, motivo: str) -> bool:
        """Cancela venda"""
        try:
            query = """
                UPDATE vendas 
                SET status_venda = 'cancelada',
                    data_cancelamento = NOW(),
                    motivo_cancelamento = %s
                WHERE id_venda = %s
            """
            cls.execute_query(query, (motivo, id_venda), fetch_all=False)
            logger.info(f"Venda {id_venda} cancelada: {motivo}")
            return True
        except Error as e:
            logger.error(f"Erro ao cancelar venda {id_venda}: {e}")
            return False
    
    @classmethod
    def get_sale_items(cls, id_venda: int) -> List[Dict[str, Any]]:
        """Retorna itens de uma venda (incluindo status de preparo)"""
        try:
            query = """
                SELECT iv.*, p.imagem_url,
                       u_cozinha.nome_completo as cozinheiro_nome
                FROM itens_venda iv
                LEFT JOIN produtos p ON iv.id_produto = p.id_produto
                LEFT JOIN usuarios u_cozinha ON iv.id_usuario_cozinha = u_cozinha.id_usuario
                WHERE iv.id_venda = %s
                ORDER BY iv.id_item_venda
            """
            return cls.execute_query(query, (id_venda,), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar itens da venda {id_venda}: {e}")
            return []
    
    @classmethod
    def get_open_sales(cls, id_usuario: int = None) -> List[Dict[str, Any]]:
        """Retorna vendas abertas"""
        try:
            query = """
                SELECT v.*, u.nome_completo as vendedor,
                       (SELECT COUNT(*) FROM itens_venda WHERE id_venda = v.id_venda) as total_itens
                FROM vendas v
                INNER JOIN usuarios u ON v.id_usuario = u.id_usuario
                WHERE v.status_venda = 'aberta'
            """
            params = ()
            
            if id_usuario:
                query += " AND v.id_usuario = %s"
                params = (id_usuario,)
            
            query += " ORDER BY v.data_hora_venda DESC"
            
            return cls.execute_query(query, params if params else None, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar vendas abertas: {e}")
            return []
    
    @classmethod
    def get_today_metrics(cls) -> Optional[Dict[str, Any]]:
        """Retorna métricas de vendas do dia"""
        try:
            query = """
                SELECT 
                    COUNT(*) as vendas_hoje,
                    COALESCE(SUM(valor_total), 0) as faturamento_hoje,
                    COALESCE(AVG(valor_total), 0) as ticket_medio_hoje
                FROM vendas
                WHERE DATE(data_hora_venda) = CURDATE()
                    AND status_venda = 'finalizada'
            """
            return cls.execute_query(query, fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar métricas do dia: {e}")
            return None
    
    @classmethod
    def get_sales_by_period(cls, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Retorna vendas por período"""
        try:
            query = """
                SELECT v.id_venda, v.numero_venda, v.data_hora_venda,
                       v.valor_total, v.forma_pagamento, v.status_venda,
                       u.nome_completo as vendedor, v.nome_cliente
                FROM vendas v
                INNER JOIN usuarios u ON v.id_usuario = u.id_usuario
                WHERE DATE(v.data_hora_venda) BETWEEN %s AND %s
                ORDER BY v.data_hora_venda DESC
            """
            return cls.execute_query(query, (start_date, end_date), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar vendas por período: {e}")
            return []
    
    @classmethod
    def get_sales_summary_by_period(cls, start_date: str, end_date: str) -> Optional[Dict[str, Any]]:
        """Retorna resumo de vendas por período"""
        try:
            query = """
                SELECT 
                    COUNT(*) as total_vendas,
                    COALESCE(SUM(valor_total), 0) as faturamento_total,
                    COALESCE(AVG(valor_total), 0) as ticket_medio,
                    SUM(CASE WHEN forma_pagamento = 'dinheiro' THEN valor_total ELSE 0 END) as total_dinheiro,
                    SUM(CASE WHEN forma_pagamento = 'debito' THEN valor_total ELSE 0 END) as total_debito,
                    SUM(CASE WHEN forma_pagamento = 'credito' THEN valor_total ELSE 0 END) as total_credito,
                    SUM(CASE WHEN forma_pagamento = 'pix' THEN valor_total ELSE 0 END) as total_pix
                FROM vendas
                WHERE DATE(data_hora_venda) BETWEEN %s AND %s
                    AND status_venda = 'finalizada'
            """
            return cls.execute_query(query, (start_date, end_date), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar resumo de vendas: {e}")
            return None
    
    @classmethod
    def get_top_products_by_period(cls, start_date: str, end_date: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Retorna produtos mais vendidos no período"""
        try:
            query = """
                SELECT p.id_produto, p.nome_produto, c.nome_categoria,
                       SUM(iv.quantidade) as quantidade_vendida,
                       SUM(iv.subtotal_item) as faturamento_total,
                       COUNT(DISTINCT v.id_venda) as numero_vendas
                FROM itens_venda iv
                INNER JOIN vendas v ON iv.id_venda = v.id_venda
                INNER JOIN produtos p ON iv.id_produto = p.id_produto
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                WHERE DATE(v.data_hora_venda) BETWEEN %s AND %s
                    AND v.status_venda = 'finalizada'
                GROUP BY p.id_produto, p.nome_produto, c.nome_categoria
                ORDER BY quantidade_vendida DESC
                LIMIT %s
            """
            return cls.execute_query(query, (start_date, end_date, limit), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar produtos mais vendidos: {e}")
            return []
    
    @classmethod
    def get_sale_by_id(cls, sale_id: int) -> Optional[Dict[str, Any]]:
        """Busca venda por ID com itens"""
        try:
            # Buscar cabeçalho da venda
            query_header = """
                SELECT v.*, u.nome_completo as vendedor
                FROM vendas v
                INNER JOIN usuarios u ON v.id_usuario = u.id_usuario
                WHERE v.id_venda = %s
            """
            sale = cls.execute_query(query_header, (sale_id,), fetch_one=True)
            
            if not sale:
                return None
            
            # Buscar itens da venda
            query_items = """
                SELECT iv.*, p.nome_produto, c.nome_categoria,
                       u_cozinha.nome_completo as cozinheiro_nome
                FROM itens_venda iv
                INNER JOIN produtos p ON iv.id_produto = p.id_produto
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                LEFT JOIN usuarios u_cozinha ON iv.id_usuario_cozinha = u_cozinha.id_usuario
                WHERE iv.id_venda = %s
                ORDER BY iv.id_item_venda
            """
            items = cls.execute_query(query_items, (sale_id,), fetch_all=True)
            
            sale['itens'] = items
            return sale
        except Error as e:
            logger.error(f"Erro ao buscar venda {sale_id}: {e}")
            return None
    
    @classmethod
    def update_item_preparation_status(cls, item_id: int, status: str, 
                                      id_usuario_cozinha: int = None) -> bool:
        """
        Atualiza status de preparo de um item
        
        Args:
            item_id: ID do item
            status: Novo status ('pendente', 'em_preparo', 'pronto', 'entregue')
            id_usuario_cozinha: ID do usuário da cozinha (opcional)
            
        Returns:
            True se atualizado com sucesso
        """
        try:
            valid_statuses = ['pendente', 'em_preparo', 'pronto', 'entregue']
            if status not in valid_statuses:
                raise ValueError(f"Status inválido. Use: {', '.join(valid_statuses)}")
            
            # Construir query dinamicamente
            updates = ["status_preparo = %s"]
            params = [status]
            
            if id_usuario_cozinha:
                updates.append("id_usuario_cozinha = %s")
                params.append(id_usuario_cozinha)
            
            query = f"UPDATE itens_venda SET {', '.join(updates)} WHERE id_item_venda = %s"
            params.append(item_id)
            
            cls.execute_query(query, tuple(params), fetch_all=False)
            logger.info(f"Status do item {item_id} atualizado para: {status}")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar status do item {item_id}: {e}")
            return False
    
    @classmethod
    def get_kitchen_pending_orders(cls) -> List[Dict[str, Any]]:
        """Retorna pedidos pendentes para a cozinha"""
        try:
            query = """
                SELECT 
                    v.id_venda,
                    v.numero_venda,
                    v.data_hora_venda,
                    v.nome_cliente,
                    v.observacoes as observacoes_venda,
                    COUNT(DISTINCT iv.id_item_venda) as total_itens,
                    COUNT(DISTINCT CASE WHEN COALESCE(iv.status_preparo, 'pendente') = 'pendente' THEN iv.id_item_venda END) as itens_pendentes,
                    COUNT(DISTINCT CASE WHEN iv.status_preparo = 'em_preparo' THEN iv.id_item_venda END) as itens_em_preparo,
                    COUNT(DISTINCT CASE WHEN iv.status_preparo = 'pronto' THEN iv.id_item_venda END) as itens_prontos,
                    COUNT(DISTINCT CASE WHEN iv.status_preparo = 'entregue' THEN iv.id_item_venda END) as itens_entregues,
                    u.nome_completo as atendente_nome,
                    TIMESTAMPDIFF(MINUTE, v.data_hora_venda, NOW()) as minutos_espera
                FROM vendas v
                INNER JOIN usuarios u ON v.id_usuario = u.id_usuario
                LEFT JOIN itens_venda iv ON v.id_venda = iv.id_venda
                WHERE v.status_venda = 'aberta'
                    AND (
                        COALESCE(iv.status_preparo, 'pendente') IN ('pendente', 'em_preparo', 'pronto')
                        OR iv.id_item_venda IS NULL
                    )
                GROUP BY v.id_venda, v.numero_venda, v.data_hora_venda, v.nome_cliente, 
                         v.observacoes, u.nome_completo
                HAVING total_itens > 0 AND (itens_pendentes > 0 OR itens_em_preparo > 0 OR itens_prontos > 0)
                ORDER BY v.data_hora_venda ASC
            """
            return cls.execute_query(query, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar pedidos pendentes: {e}")
            return []
    
    @classmethod
    def get_kitchen_pending_items(cls, sale_id: int = None) -> List[Dict[str, Any]]:
        """
        Retorna itens pendentes de preparo (detalhado)
        
        Args:
            sale_id: ID da venda (opcional, se None retorna todos)
        """
        try:
            query = """
                SELECT 
                    iv.id_item_venda,
                    iv.id_venda,
                    v.numero_venda,
                    iv.id_produto,
                    iv.nome_produto_snapshot,
                    iv.quantidade,
                    iv.observacoes as observacoes_item,
                    v.observacoes as observacoes_venda,
                    COALESCE(iv.status_preparo, 'pendente') as status_preparo,
                    iv.id_usuario_cozinha,
                    u_cozinha.nome_completo as cozinheiro_nome,
                    iv.data_hora_inicio_preparo,
                    iv.data_hora_pronto,
                    iv.data_hora_entregue,
                    v.data_hora_venda,
                    TIMESTAMPDIFF(MINUTE, v.data_hora_venda, NOW()) as minutos_espera,
                    p.id_categoria,
                    c.nome_categoria
                FROM itens_venda iv
                INNER JOIN vendas v ON iv.id_venda = v.id_venda
                INNER JOIN produtos p ON iv.id_produto = p.id_produto
                INNER JOIN categorias c ON p.id_categoria = c.id_categoria
                LEFT JOIN usuarios u_cozinha ON iv.id_usuario_cozinha = u_cozinha.id_usuario
                WHERE v.status_venda = 'aberta'
                    AND COALESCE(iv.status_preparo, 'pendente') IN ('pendente', 'em_preparo', 'pronto')
            """
            
            params = []
            if sale_id:
                query += " AND iv.id_venda = %s"
                params.append(sale_id)
            
            query += """
                ORDER BY 
                    CASE COALESCE(iv.status_preparo, 'pendente')
                        WHEN 'pendente' THEN 1
                        WHEN 'em_preparo' THEN 2
                        WHEN 'pronto' THEN 3
                    END,
                    v.data_hora_venda ASC
            """
            
            return cls.execute_query(query, tuple(params) if params else None, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar itens pendentes: {e}")
            return []


class SupplierModel(BaseModel):
    """Modelo de Fornecedor"""
    
    TABLE = 'fornecedores'
    
    @classmethod
    def create_supplier(cls, nome_fornecedor: str, nome_fantasia: str = None,
                       cnpj: str = None, telefone: str = None, email: str = None,
                       endereco: str = None, cidade: str = None, estado: str = None,
                       cep: str = None, contato_responsavel: str = None,
                       observacoes: str = None) -> int:
        """Cria novo fornecedor"""
        try:
            query = """
                INSERT INTO fornecedores (
                    nome_fornecedor, nome_fantasia, cnpj, telefone, email,
                    endereco, cidade, estado, cep, contato_responsavel, observacoes, ativo
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
            """
            supplier_id = cls.execute_query(
                query,
                (nome_fornecedor, nome_fantasia, cnpj, telefone, email,
                 endereco, cidade, estado, cep, contato_responsavel, observacoes),
                fetch_all=False
            )
            logger.info(f"Fornecedor criado: {nome_fornecedor} (ID: {supplier_id})")
            return supplier_id
        except Error as e:
            logger.error(f"Erro ao criar fornecedor: {e}")
            raise
    
    @classmethod
    def get_all(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        """Retorna todos os fornecedores"""
        try:
            if active_only:
                query = """
                    SELECT * FROM fornecedores
                    WHERE ativo = TRUE
                    ORDER BY nome_fornecedor
                """
            else:
                query = "SELECT * FROM fornecedores ORDER BY nome_fornecedor"
            
            return cls.execute_query(query, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao listar fornecedores: {e}")
            return []
    
    @classmethod
    def get_by_id(cls, supplier_id: int) -> Optional[Dict[str, Any]]:
        """Busca fornecedor por ID"""
        try:
            query = "SELECT * FROM fornecedores WHERE id_fornecedor = %s"
            return cls.execute_query(query, (supplier_id,), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar fornecedor {supplier_id}: {e}")
            return None
    
    @classmethod
    def update_supplier(cls, supplier_id: int, **kwargs) -> bool:
        """Atualiza fornecedor"""
        try:
            allowed_fields = [
                'nome_fornecedor', 'nome_fantasia', 'cnpj', 'telefone', 'email',
                'endereco', 'cidade', 'estado', 'cep', 'contato_responsavel', 
                'observacoes', 'ativo'
            ]
            updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
            
            if not updates:
                return False
            
            set_clause = ", ".join([f"{field} = %s" for field in updates.keys()])
            query = f"UPDATE fornecedores SET {set_clause} WHERE id_fornecedor = %s"
            values = list(updates.values()) + [supplier_id]
            
            cls.execute_query(query, tuple(values), fetch_all=False)
            logger.info(f"Fornecedor {supplier_id} atualizado")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar fornecedor {supplier_id}: {e}")
            return False
    
    @classmethod
    def delete_supplier(cls, supplier_id: int) -> bool:
        """Desativa fornecedor (soft delete)"""
        try:
            query = "UPDATE fornecedores SET ativo = FALSE WHERE id_fornecedor = %s"
            cls.execute_query(query, (supplier_id,), fetch_all=False)
            logger.info(f"Fornecedor {supplier_id} desativado")
            return True
        except Error as e:
            logger.error(f"Erro ao desativar fornecedor: {e}")
            return False


class PurchaseModel(BaseModel):
    """Modelo de Compra"""
    
    TABLE = 'compras'
    
    @classmethod
    def get_all(cls, status: str = None) -> List[Dict[str, Any]]:
        """Retorna todas as compras"""
        try:
            base_query = """
                SELECT c.*, f.nome_fornecedor, u.nome_completo as responsavel
                FROM compras c
                INNER JOIN fornecedores f ON c.id_fornecedor = f.id_fornecedor
                INNER JOIN usuarios u ON c.id_usuario = u.id_usuario
                WHERE 1=1
            """
            
            params = []
            if status:
                base_query += " AND c.status_compra = %s"
                params.append(status)
            
            base_query += " ORDER BY c.data_criacao DESC"
            
            return cls.execute_query(base_query, tuple(params) if params else None, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao listar compras: {e}")
            return []
    
    @classmethod
    def get_by_id(cls, purchase_id: int) -> Optional[Dict[str, Any]]:
        """Busca compra por ID com itens"""
        try:
            # Cabeçalho da compra
            query_header = """
                SELECT c.*, f.nome_fornecedor, u.nome_completo as responsavel
                FROM compras c
                INNER JOIN fornecedores f ON c.id_fornecedor = f.id_fornecedor
                INNER JOIN usuarios u ON c.id_usuario = u.id_usuario
                WHERE c.id_compra = %s
            """
            purchase = cls.execute_query(query_header, (purchase_id,), fetch_one=True)
            
            if not purchase:
                return None
            
            # Itens da compra
            query_items = """
                SELECT ic.*, p.nome_produto
                FROM itens_compra ic
                INNER JOIN produtos p ON ic.id_produto = p.id_produto
                WHERE ic.id_compra = %s
            """
            items = cls.execute_query(query_items, (purchase_id,), fetch_all=True)
            
            purchase['itens'] = items
            return purchase
        except Error as e:
            logger.error(f"Erro ao buscar compra {purchase_id}: {e}")
            return None


class ReportModel(BaseModel):
    """Modelo para Relatórios e Analytics"""
    
    @classmethod
    def get_dashboard_summary(cls) -> Optional[Dict[str, Any]]:
        """Retorna resumo completo do dashboard do proprietário"""
        try:
            query = """
                SELECT 
                    (SELECT COUNT(*) FROM produtos WHERE ativo = TRUE) as total_produtos,
                    (SELECT COUNT(*) FROM categorias WHERE ativo = TRUE) as total_categorias,
                    (SELECT COUNT(*) FROM fornecedores WHERE ativo = TRUE) as total_fornecedores,
                    (SELECT COUNT(*) FROM usuarios WHERE ativo = TRUE) as total_usuarios,
                    (SELECT COUNT(*) FROM vendas WHERE DATE(data_hora_venda) = CURDATE() AND status_venda = 'finalizada') as vendas_hoje,
                    (SELECT COALESCE(SUM(valor_total), 0) FROM vendas WHERE DATE(data_hora_venda) = CURDATE() AND status_venda = 'finalizada') as faturamento_hoje,
                    (SELECT COUNT(*) FROM produtos WHERE estoque_atual <= estoque_minimo AND controla_estoque = TRUE AND ativo = TRUE) as produtos_estoque_baixo,
                    (SELECT COUNT(*) FROM vendas WHERE DATE(data_hora_venda) = CURDATE() AND status_venda = 'aberta') as vendas_abertas
            """
            return cls.execute_query(query, fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar resumo do dashboard: {e}")
            return None
    
    @classmethod
    def get_monthly_comparison(cls, current_month: str, previous_month: str) -> Optional[Dict[str, Any]]:
        """Compara métricas entre meses"""
        try:
            query = """
                SELECT 
                    (SELECT COALESCE(SUM(valor_total), 0) FROM vendas 
                     WHERE DATE_FORMAT(data_hora_venda, '%%Y-%%m') = %s AND status_venda = 'finalizada') as faturamento_atual,
                    (SELECT COALESCE(SUM(valor_total), 0) FROM vendas 
                     WHERE DATE_FORMAT(data_hora_venda, '%%Y-%%m') = %s AND status_venda = 'finalizada') as faturamento_anterior,
                    (SELECT COUNT(*) FROM vendas 
                     WHERE DATE_FORMAT(data_hora_venda, '%%Y-%%m') = %s AND status_venda = 'finalizada') as vendas_atual,
                    (SELECT COUNT(*) FROM vendas 
                     WHERE DATE_FORMAT(data_hora_venda, '%%Y-%%m') = %s AND status_venda = 'finalizada') as vendas_anterior
            """
            return cls.execute_query(query, (current_month, previous_month, current_month, previous_month), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao comparar meses: {e}")
            return None


class CaixaModel(BaseModel):
    """Modelo de Caixa"""
    
    TABLE = 'caixa'
    
    @classmethod
    def get_current_caixa(cls) -> Optional[Dict[str, Any]]:
        """Retorna o caixa aberto atualmente"""
        try:
            query = """
                SELECT c.*, 
                       ua.nome_completo as usuario_abertura_nome
                FROM caixa c
                INNER JOIN usuarios ua ON c.id_usuario_abertura = ua.id_usuario
                WHERE c.status_caixa = 'aberto'
                ORDER BY c.data_hora_abertura DESC
                LIMIT 1
            """
            return cls.execute_query(query, fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar caixa atual: {e}")
            return None
    
    @classmethod
    def get_all(cls, limit: int = 30) -> List[Dict[str, Any]]:
        """Retorna histórico de caixas"""
        try:
            query = """
                SELECT c.*,
                       ua.nome_completo as usuario_abertura_nome,
                       uf.nome_completo as usuario_fechamento_nome,
                       TIMESTAMPDIFF(HOUR, c.data_hora_abertura, c.data_hora_fechamento) as horas_operacao
                FROM caixa c
                INNER JOIN usuarios ua ON c.id_usuario_abertura = ua.id_usuario
                LEFT JOIN usuarios uf ON c.id_usuario_fechamento = uf.id_usuario
                ORDER BY c.data_hora_abertura DESC
                LIMIT %s
            """
            return cls.execute_query(query, (limit,), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao listar caixas: {e}")
            return []
    
    @classmethod
    def get_by_id(cls, caixa_id: int) -> Optional[Dict[str, Any]]:
        """Busca caixa por ID"""
        try:
            query = """
                SELECT c.*,
                       ua.nome_completo as usuario_abertura_nome,
                       uf.nome_completo as usuario_fechamento_nome
                FROM caixa c
                INNER JOIN usuarios ua ON c.id_usuario_abertura = ua.id_usuario
                LEFT JOIN usuarios uf ON c.id_usuario_fechamento = uf.id_usuario
                WHERE c.id_caixa = %s
            """
            return cls.execute_query(query, (caixa_id,), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar caixa {caixa_id}: {e}")
            return None
    
    @classmethod
    def add_movimentacao(cls, id_caixa: int, id_usuario: int, 
                        tipo: str, valor: float, motivo: str) -> int:
        """Adiciona movimentação de caixa (sangria ou suprimento)"""
        try:
            query = """
                INSERT INTO movimentacoes_caixa 
                (id_caixa, id_usuario, tipo_movimentacao, valor, motivo)
                VALUES (%s, %s, %s, %s, %s)
            """
            mov_id = cls.execute_query(
                query,
                (id_caixa, id_usuario, tipo, valor, motivo),
                fetch_all=False
            )
            logger.info(f"Movimentação de caixa registrada: {tipo} - R$ {valor}")
            return mov_id
        except Error as e:
            logger.error(f"Erro ao registrar movimentação de caixa: {e}")
            raise
    
    @classmethod
    def get_movimentacoes(cls, caixa_id: int) -> List[Dict[str, Any]]:
        """Retorna movimentações de um caixa"""
        try:
            query = """
                SELECT mc.*, u.nome_completo as usuario_nome
                FROM movimentacoes_caixa mc
                INNER JOIN usuarios u ON mc.id_usuario = u.id_usuario
                WHERE mc.id_caixa = %s
                ORDER BY mc.data_hora_movimentacao DESC
            """
            return cls.execute_query(query, (caixa_id,), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar movimentações do caixa {caixa_id}: {e}")
            return []
    
    @classmethod
    def open_caixa(cls, id_usuario: int, valor_inicial: float) -> int:
        """
        Abre novo caixa usando stored procedure
        
        Args:
            id_usuario: ID do usuário que está abrindo
            valor_inicial: Valor inicial do caixa
            
        Returns:
            ID do caixa criado
        """
        conn = None
        cursor = None
        try:
            conn = DatabasePool.get_connection()
            cursor = conn.cursor(dictionary=True, buffered=True)
            
            # Chamar stored procedure sp_abrir_caixa
            cursor.callproc('sp_abrir_caixa', [id_usuario, valor_inicial])
            
            # Obter resultado
            for result in cursor.stored_results():
                row = result.fetchone()
                if row and 'id_caixa' in row:
                    caixa_id = row['id_caixa']
                    conn.commit()
                    logger.info(f"Caixa {caixa_id} aberto por usuário {id_usuario} com R$ {valor_inicial}")
                    return caixa_id
            
            # Se não retornou via procedure, buscar último ID
            cursor.execute("SELECT LAST_INSERT_ID() as id_caixa")
            result = cursor.fetchone()
            conn.commit()
            
            caixa_id = result['id_caixa'] if result else None
            logger.info(f"Caixa {caixa_id} aberto por usuário {id_usuario}")
            return caixa_id
            
        except Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Erro ao abrir caixa: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
    
    @classmethod
    def close_caixa(cls, id_caixa: int, id_usuario: int, 
                   valor_informado: float, observacoes: str = None) -> bool:
        """
        Fecha caixa usando stored procedure
        
        Args:
            id_caixa: ID do caixa a fechar
            id_usuario: ID do usuário que está fechando
            valor_informado: Valor contado no fechamento
            observacoes: Observações do fechamento
            
        Returns:
            True se fechado com sucesso
        """
        conn = None
        cursor = None
        try:
            conn = DatabasePool.get_connection()
            cursor = conn.cursor(dictionary=True, buffered=True)
            
            # Chamar stored procedure sp_fechar_caixa
            cursor.callproc('sp_fechar_caixa', [id_caixa, id_usuario, valor_informado, observacoes])
            
            conn.commit()
            logger.info(f"Caixa {id_caixa} fechado por usuário {id_usuario}")
            return True
            
        except Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Erro ao fechar caixa: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


class MovimentacaoEstoqueModel(BaseModel):
    """Modelo de Movimentação de Estoque"""
    
    TABLE = 'movimentacoes_estoque'
    
    @classmethod
    def get_all(cls, limit: int = 50, tipo: str = None, 
                produto_id: int = None) -> List[Dict[str, Any]]:
        """Retorna movimentações de estoque"""
        try:
            query = """
                SELECT me.*,
                       p.nome_produto,
                       u.nome_completo as usuario_nome,
                       v.numero_venda
                FROM movimentacoes_estoque me
                INNER JOIN produtos p ON me.id_produto = p.id_produto
                INNER JOIN usuarios u ON me.id_usuario = u.id_usuario
                LEFT JOIN vendas v ON me.id_venda = v.id_venda
                WHERE 1=1
            """
            params = []
            
            if tipo:
                query += " AND me.tipo_movimentacao = %s"
                params.append(tipo)
            
            if produto_id:
                query += " AND me.id_produto = %s"
                params.append(produto_id)
            
            query += " ORDER BY me.data_hora_movimentacao DESC LIMIT %s"
            params.append(limit)
            
            return cls.execute_query(query, tuple(params), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao listar movimentações de estoque: {e}")
            return []
    
    @classmethod
    def get_by_product(cls, product_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        """Retorna movimentações de um produto específico"""
        try:
            query = """
                SELECT me.*,
                       u.nome_completo as usuario_nome
                FROM movimentacoes_estoque me
                INNER JOIN usuarios u ON me.id_usuario = u.id_usuario
                WHERE me.id_produto = %s
                ORDER BY me.data_hora_movimentacao DESC
                LIMIT %s
            """
            return cls.execute_query(query, (product_id, limit), fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar movimentações do produto {product_id}: {e}")
            return []
    
    @classmethod
    def create_movimentacao(cls, id_produto: int, id_usuario: int,
                          tipo: str, quantidade: float, estoque_anterior: int,
                          estoque_novo: int, motivo: str = None,
                          numero_documento: str = None, data_validade: str = None,
                          custo_unitario: float = None, valor_total: float = None,
                          id_venda: int = None) -> int:
        """Registra movimentação de estoque"""
        try:
            query = """
                INSERT INTO movimentacoes_estoque 
                (id_produto, id_usuario, tipo_movimentacao, quantidade, 
                 estoque_anterior, estoque_novo, motivo, numero_documento,
                 data_validade, custo_unitario, valor_total, id_venda)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            mov_id = cls.execute_query(
                query,
                (id_produto, id_usuario, tipo, quantidade, estoque_anterior,
                 estoque_novo, motivo, numero_documento, data_validade,
                 custo_unitario, valor_total, id_venda),
                fetch_all=False
            )
            logger.info(f"Movimentação de estoque registrada: {tipo} - Produto {id_produto}")
            return mov_id
        except Error as e:
            logger.error(f"Erro ao registrar movimentação de estoque: {e}")
            raise
    
    @classmethod
    def get_statistics_by_period(cls, start_date: str, end_date: str) -> Optional[Dict[str, Any]]:
        """Retorna estatísticas de movimentações por período"""
        try:
            query = """
                SELECT 
                    COUNT(*) as total_movimentacoes,
                    SUM(CASE WHEN tipo_movimentacao = 'entrada' THEN quantidade ELSE 0 END) as total_entradas,
                    SUM(CASE WHEN tipo_movimentacao = 'saida' THEN quantidade ELSE 0 END) as total_saidas,
                    SUM(CASE WHEN tipo_movimentacao = 'venda' THEN quantidade ELSE 0 END) as total_vendas,
                    SUM(CASE WHEN tipo_movimentacao = 'perda' THEN quantidade ELSE 0 END) as total_perdas,
                    SUM(CASE WHEN tipo_movimentacao = 'ajuste' THEN quantidade ELSE 0 END) as total_ajustes
                FROM movimentacoes_estoque
                WHERE DATE(data_hora_movimentacao) BETWEEN %s AND %s
            """
            return cls.execute_query(query, (start_date, end_date), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar estatísticas de movimentações: {e}")
            return None


class PedidoModel(BaseModel):
    """Modelo de Pedido - Gerencia pedidos para cozinha"""
    
    TABLE = 'pedidos'
    
    @classmethod
    def create_pedido(cls, id_venda: int, id_usuario_atendente: int,
                     nome_cliente: str = None, observacoes: str = None,
                     prioridade: str = 'normal') -> int:
        """
        Cria novo pedido (geralmente chamado pelo trigger, mas pode ser manual)
        
        Args:
            id_venda: ID da venda associada
            id_usuario_atendente: ID do atendente
            nome_cliente: Nome do cliente (opcional)
            observacoes: Observações do pedido (opcional)
            prioridade: Prioridade (normal, alta, urgente)
            
        Returns:
            ID do pedido criado
        """
        try:
            # Verificar se já existe pedido para esta venda
            existing = cls.get_pedido_by_venda(id_venda)
            if existing:
                logger.info(f"Pedido já existe para venda {id_venda}: {existing['id_pedido']}")
                return existing['id_pedido']
            
            query = """
                INSERT INTO pedidos 
                (id_venda, id_usuario_atendente, nome_cliente, observacoes, prioridade, status_pedido)
                VALUES (%s, %s, %s, %s, %s, 'pendente')
            """
            pedido_id = cls.execute_query(
                query,
                (id_venda, id_usuario_atendente, nome_cliente, observacoes, prioridade),
                fetch_all=False
            )
            logger.info(f"✅ Pedido criado (ID: {pedido_id}) para venda {id_venda}")
            return pedido_id
        except Error as e:
            logger.error(f"Erro ao criar pedido para venda {id_venda}: {e}")
            raise
    
    @classmethod
    def get_pedido_by_venda(cls, id_venda: int) -> Optional[Dict[str, Any]]:
        """Busca pedido por ID da venda"""
        try:
            query = """
                SELECT p.*, u_atendente.nome_completo as atendente_nome,
                       u_cozinha.nome_completo as cozinheiro_responsavel_nome
                FROM pedidos p
                INNER JOIN usuarios u_atendente ON p.id_usuario_atendente = u_atendente.id_usuario
                LEFT JOIN usuarios u_cozinha ON p.id_usuario_cozinha_responsavel = u_cozinha.id_usuario
                WHERE p.id_venda = %s
                LIMIT 1
            """
            return cls.execute_query(query, (id_venda,), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar pedido por venda {id_venda}: {e}")
            return None
    
    @classmethod
    def get_pedido_by_id(cls, pedido_id: int) -> Optional[Dict[str, Any]]:
        """Busca pedido por ID"""
        try:
            query = """
                SELECT p.*, 
                       u_atendente.nome_completo as atendente_nome,
                       u_cozinha.nome_completo as cozinheiro_responsavel_nome,
                       v.numero_venda
                FROM pedidos p
                INNER JOIN vendas v ON p.id_venda = v.id_venda
                INNER JOIN usuarios u_atendente ON p.id_usuario_atendente = u_atendente.id_usuario
                LEFT JOIN usuarios u_cozinha ON p.id_usuario_cozinha_responsavel = u_cozinha.id_usuario
                WHERE p.id_pedido = %s
            """
            return cls.execute_query(query, (pedido_id,), fetch_one=True)
        except Error as e:
            logger.error(f"Erro ao buscar pedido {pedido_id}: {e}")
            return None
    
    @classmethod
    def get_pedidos_pendentes_cozinha(cls) -> List[Dict[str, Any]]:
        """
        Retorna pedidos pendentes para a cozinha
        IMPORTANTE: Mostra apenas pedidos com itens pendentes ou em preparo.
        Pedidos com todos os itens prontos NÃO aparecem (já foram finalizados pela cozinha).
        
        Returns:
            Lista de pedidos com contagem de itens por status
        """
        try:
            # Query alinhada com o banco de dados atual
            # Mostra pedidos de vendas abertas OU pedidos pendentes de vendas finalizadas
            query = """
                SELECT 
                    p.id_pedido,
                    p.numero_pedido,
                    p.id_venda,
                    v.numero_venda,
                    p.data_hora_pedido,
                    p.nome_cliente,
                    p.observacoes,
                    p.status_pedido,
                    p.prioridade,
                    p.data_hora_inicio_preparo,
                    p.data_hora_pronto,
                    p.tempo_estimado_preparo,
                    p.tempo_real_preparo,
                    TIMESTAMPDIFF(MINUTE, p.data_hora_pedido, NOW()) as minutos_espera,
                    COUNT(DISTINCT ip.id_item_pedido) as total_itens,
                    COUNT(DISTINCT CASE WHEN ip.status_preparo = 'pendente' THEN ip.id_item_pedido END) as itens_pendentes,
                    COUNT(DISTINCT CASE WHEN ip.status_preparo = 'em_preparo' THEN ip.id_item_pedido END) as itens_em_preparo,
                    COUNT(DISTINCT CASE WHEN ip.status_preparo = 'pronto' THEN ip.id_item_pedido END) as itens_prontos,
                    COUNT(DISTINCT CASE WHEN ip.status_preparo = 'entregue' THEN ip.id_item_pedido END) as itens_entregues,
                    u_atendente.nome_completo as atendente_nome,
                    u_cozinha.nome_completo as cozinheiro_responsavel,
                    v.status_venda as status_venda
                FROM pedidos p
                INNER JOIN vendas v ON p.id_venda = v.id_venda
                INNER JOIN usuarios u_atendente ON p.id_usuario_atendente = u_atendente.id_usuario
                LEFT JOIN usuarios u_cozinha ON p.id_usuario_cozinha_responsavel = u_cozinha.id_usuario
                LEFT JOIN itens_pedido ip ON p.id_pedido = ip.id_pedido
                WHERE p.status_pedido IN ('pendente', 'em_preparo', 'pronto')
                    AND p.status_pedido != 'cancelado'
                    AND (v.status_venda = 'aberta' OR (v.status_venda = 'finalizada' AND p.status_pedido IN ('pendente', 'em_preparo')))
                GROUP BY p.id_pedido, p.numero_pedido, p.id_venda, v.numero_venda,
                         p.data_hora_pedido, p.nome_cliente, p.observacoes, p.status_pedido,
                         p.prioridade, p.data_hora_inicio_preparo, p.data_hora_pronto,
                         p.tempo_estimado_preparo, p.tempo_real_preparo,
                         u_atendente.nome_completo, u_cozinha.nome_completo, v.status_venda
                HAVING total_itens > 0 AND (itens_pendentes > 0 OR itens_em_preparo > 0)
                ORDER BY 
                    CASE p.prioridade
                        WHEN 'urgente' THEN 1
                        WHEN 'alta' THEN 2
                        WHEN 'normal' THEN 3
                    END,
                    p.data_hora_pedido ASC
            """
            orders = cls.execute_query(query, fetch_all=True) or []
            
            # Log detalhado para debug
            logger.info(f"🔍 Query executada: {len(orders)} pedidos encontrados")
            if orders:
                for order in orders:
                    logger.info(f"   Pedido {order.get('numero_pedido')} (Venda: {order.get('status_venda')}): "
                              f"Pendentes={order.get('itens_pendentes')}, Em Preparo={order.get('itens_em_preparo')}, "
                              f"Prontos={order.get('itens_prontos')}, Total={order.get('total_itens')}")
            else:
                # Log de diagnóstico se não encontrar pedidos
                logger.warning("⚠️ Nenhum pedido encontrado. Verificando dados no banco...")
                diag_query = """
                    SELECT 
                        COUNT(*) as total_pedidos,
                        COUNT(CASE WHEN status_pedido IN ('pendente', 'em_preparo', 'pronto') THEN 1 END) as pedidos_ativos,
                        (SELECT COUNT(*) FROM pedidos p 
                         INNER JOIN vendas v ON p.id_venda = v.id_venda 
                         WHERE v.status_venda = 'aberta' AND p.status_pedido IN ('pendente', 'em_preparo', 'pronto')) as pedidos_venda_aberta,
                        (SELECT COUNT(*) FROM itens_pedido WHERE status_preparo IN ('pendente', 'em_preparo')) as itens_pendentes_ou_em_preparo
                    FROM pedidos
                """
                diag = cls.execute_query(diag_query, fetch_one=True)
                if diag:
                    logger.warning(f"   Total pedidos: {diag.get('total_pedidos', 0)}, "
                                 f"Ativos: {diag.get('pedidos_ativos', 0)}, "
                                 f"Venda aberta: {diag.get('pedidos_venda_aberta', 0)}, "
                                 f"Itens pendentes/em preparo: {diag.get('itens_pendentes_ou_em_preparo', 0)}")
            
            return orders
        except Error as e:
            logger.error(f"Erro ao buscar pedidos pendentes: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    @classmethod
    def get_itens_pedido(cls, pedido_id: int = None, id_venda: int = None, status_preparo: str = None) -> List[Dict[str, Any]]:
        """
        Retorna itens de pedido(s)
        
        Args:
            pedido_id: ID do pedido (opcional)
            id_venda: ID da venda (opcional, busca pedido pela venda)
            status_preparo: Filtro por status de preparo (opcional: 'pendente', 'em_preparo', 'pronto', 'entregue')
        """
        try:
            # Se fornecido id_venda, buscar pedido primeiro
            if id_venda and not pedido_id:
                pedido = cls.get_pedido_by_venda(id_venda)
                if pedido:
                    pedido_id = pedido['id_pedido']
                else:
                    return []
            
            query = """
                SELECT 
                    ip.*,
                    p.numero_pedido,
                    p.id_pedido,
                    p.id_venda,
                    v.numero_venda,
                    prod.nome_produto,
                    cat.nome_categoria,
                    u_cozinha.nome_completo as cozinheiro_nome,
                    TIMESTAMPDIFF(MINUTE, p.data_hora_pedido, NOW()) as minutos_espera,
                    iv.preco_unitario
                FROM itens_pedido ip
                INNER JOIN pedidos p ON ip.id_pedido = p.id_pedido
                INNER JOIN vendas v ON p.id_venda = v.id_venda
                INNER JOIN itens_venda iv ON ip.id_item_venda = iv.id_item_venda
                INNER JOIN produtos prod ON ip.id_produto = prod.id_produto
                INNER JOIN categorias cat ON prod.id_categoria = cat.id_categoria
                LEFT JOIN usuarios u_cozinha ON ip.id_usuario_cozinha = u_cozinha.id_usuario
                WHERE 1=1
            """
            params = []
            
            if pedido_id:
                query += " AND ip.id_pedido = %s"
                params.append(pedido_id)
            
            # Filtro por status de preparo
            if status_preparo:
                query += " AND ip.status_preparo = %s"
                params.append(status_preparo)
            else:
                # Se não há filtro, mostrar apenas itens ativos (pendente, em_preparo, pronto)
                query += " AND ip.status_preparo IN ('pendente', 'em_preparo', 'pronto')"
            
            query += """
                AND p.status_pedido IN ('pendente', 'em_preparo', 'pronto')
                AND p.status_pedido != 'cancelado'
            """
            
            # Ajustar filtro de venda baseado no status do item
            # Se o item está "pronto", pode ser de venda finalizada também
            if status_preparo == 'pronto':
                # Itens prontos podem ser de vendas abertas ou finalizadas
                query += " AND (v.status_venda = 'aberta' OR v.status_venda = 'finalizada')"
            else:
                # Itens pendentes ou em preparo devem ser de vendas abertas ou pedidos ainda pendentes
                query += " AND (v.status_venda = 'aberta' OR (v.status_venda = 'finalizada' AND p.status_pedido IN ('pendente', 'em_preparo')))"
            
            query += """
                ORDER BY 
                    CASE ip.prioridade_item
                        WHEN 'urgente' THEN 1
                        WHEN 'alta' THEN 2
                        WHEN 'normal' THEN 3
                    END,
                    CASE ip.status_preparo
                        WHEN 'pendente' THEN 1
                        WHEN 'em_preparo' THEN 2
                        WHEN 'pronto' THEN 3
                    END,
                    p.data_hora_pedido ASC
            """
            
            return cls.execute_query(query, tuple(params) if params else None, fetch_all=True) or []
        except Error as e:
            logger.error(f"Erro ao buscar itens do pedido: {e}")
            return []
    
    @classmethod
    def update_status_pedido(cls, pedido_id: int, status: str,
                            id_usuario_cozinha: int = None) -> bool:
        """
        Atualiza status do pedido
        
        Args:
            pedido_id: ID do pedido
            status: Novo status (pendente, em_preparo, pronto, entregue, cancelado)
            id_usuario_cozinha: ID do cozinheiro responsável (opcional)
        """
        try:
            valid_statuses = ['pendente', 'em_preparo', 'pronto', 'entregue', 'cancelado']
            if status not in valid_statuses:
                raise ValueError(f"Status inválido. Use: {', '.join(valid_statuses)}")
            
            updates = ["status_pedido = %s"]
            params = [status]
            
            if id_usuario_cozinha:
                updates.append("id_usuario_cozinha_responsavel = %s")
                params.append(id_usuario_cozinha)
            
            query = f"UPDATE pedidos SET {', '.join(updates)} WHERE id_pedido = %s"
            params.append(pedido_id)
            
            cls.execute_query(query, tuple(params), fetch_all=False)
            logger.info(f"Status do pedido {pedido_id} atualizado para: {status}")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar status do pedido {pedido_id}: {e}")
            return False
    
    @classmethod
    def update_status_item_pedido(cls, item_pedido_id: int, status: str,
                                  id_usuario_cozinha: int = None) -> bool:
        """
        Atualiza status de preparo de um item do pedido
        
        Args:
            item_pedido_id: ID do item do pedido
            status: Novo status (pendente, em_preparo, pronto, entregue)
            id_usuario_cozinha: ID do cozinheiro (opcional)
        """
        try:
            valid_statuses = ['pendente', 'em_preparo', 'pronto', 'entregue']
            if status not in valid_statuses:
                raise ValueError(f"Status inválido. Use: {', '.join(valid_statuses)}")
            
            updates = ["status_preparo = %s"]
            params = [status]
            
            if id_usuario_cozinha:
                updates.append("id_usuario_cozinha = %s")
                params.append(id_usuario_cozinha)
            
            query = f"UPDATE itens_pedido SET {', '.join(updates)} WHERE id_item_pedido = %s"
            params.append(item_pedido_id)
            
            cls.execute_query(query, tuple(params), fetch_all=False)
            logger.info(f"Status do item_pedido {item_pedido_id} atualizado para: {status}")
            return True
        except Error as e:
            logger.error(f"Erro ao atualizar status do item_pedido {item_pedido_id}: {e}")
            return False
    
    @classmethod
    def get_pedido_com_itens(cls, pedido_id: int) -> Optional[Dict[str, Any]]:
        """Busca pedido completo com todos os itens"""
        try:
            pedido = cls.get_pedido_by_id(pedido_id)
            if not pedido:
                return None
            
            # Buscar itens do pedido
            itens = cls.get_itens_pedido(pedido_id=pedido_id)
            pedido['itens'] = itens
            
            # Adicionar resumo de status
            pedido['resumo_preparo'] = {
                'pendentes': len([i for i in itens if i.get('status_preparo') == 'pendente']),
                'em_preparo': len([i for i in itens if i.get('status_preparo') == 'em_preparo']),
                'prontos': len([i for i in itens if i.get('status_preparo') == 'pronto']),
                'entregues': len([i for i in itens if i.get('status_preparo') == 'entregue'])
            }
            
            return pedido
        except Error as e:
            logger.error(f"Erro ao buscar pedido completo {pedido_id}: {e}")
            return None
    
    @classmethod
    def garantir_pedido_criado(cls, id_venda: int, id_usuario: int) -> Optional[int]:
        """
        Garante que existe um pedido para a venda (cria se não existir)
        Útil quando trigger não funcionou ou para garantir consistência
        
        Args:
            id_venda: ID da venda
            id_usuario: ID do usuário atendente
            
        Returns:
            ID do pedido (existente ou criado)
        """
        try:
            # Verificar se já existe
            pedido = cls.get_pedido_by_venda(id_venda)
            if pedido:
                return pedido['id_pedido']
            
            # Buscar dados da venda para criar pedido
            venda = SaleModel.get_sale_by_id(id_venda)
            if not venda:
                logger.warning(f"Venda {id_venda} não encontrada para criar pedido")
                return None
            
            # Criar pedido
            pedido_id = cls.create_pedido(
                id_venda=id_venda,
                id_usuario_atendente=id_usuario,
                nome_cliente=venda.get('nome_cliente'),
                observacoes=venda.get('observacoes')
            )
            
            # Criar itens_pedido para itens_venda existentes
            itens_venda = SaleModel.get_sale_items(id_venda)
            for item_venda in itens_venda:
                try:
                    query_item = """
                        INSERT INTO itens_pedido 
                        (id_pedido, id_item_venda, id_produto, nome_produto_snapshot,
                         quantidade, observacoes_item, status_preparo)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """
                    cls.execute_query(
                        query_item,
                        (
                            pedido_id,
                            item_venda['id_item_venda'],
                            item_venda['id_produto'],
                            item_venda['nome_produto_snapshot'],
                            item_venda['quantidade'],
                            item_venda.get('observacoes'),
                            item_venda.get('status_preparo', 'pendente')
                        ),
                        fetch_all=False
                    )
                except Error as e:
                    logger.warning(f"Erro ao criar item_pedido para item_venda {item_venda['id_item_venda']}: {e}")
                    # Continuar com próximo item
            
            logger.info(f"✅ Pedido {pedido_id} garantido para venda {id_venda}")
            return pedido_id
            
        except Error as e:
            logger.error(f"Erro ao garantir pedido para venda {id_venda}: {e}")
            return None

