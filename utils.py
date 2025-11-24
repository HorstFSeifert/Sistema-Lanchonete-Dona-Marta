"""
Funções auxiliares reutilizáveis
"""
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask import session, jsonify, request
import mysql.connector
from mysql.connector import Error
from config import DatabasePool
import logging
from datetime import datetime, date
from typing import Tuple, Optional
import json
import re

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    """Gera hash seguro da senha usando werkzeug"""
    return generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)


def verify_password(password_hash: str, password: str) -> bool:
    """Verifica se a senha corresponde ao hash"""
    return check_password_hash(password_hash, password)


def require_login(f):
    """Decorator para rotas que exigem autenticação"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': 'Não autenticado', 'code': 401}), 401
            from flask import redirect, url_for
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def require_role(*allowed_roles):
    """Decorator para rotas que exigem cargo específico"""
    def decorator(f):
        @wraps(f)
        @require_login
        def decorated_function(*args, **kwargs):
            user_role = session.get('user_role')
            if user_role not in allowed_roles:
                if request.is_json or request.path.startswith('/api/'):
                    return jsonify({'error': 'Acesso negado', 'code': 403}), 403
                from flask import abort
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_db_connection():
    """Obtém conexão do pool"""
    return DatabasePool.get_connection()


def execute_query(query: str, params: tuple = None, fetch_one: bool = False, fetch_all: bool = True):
    """
    Executa query SQL de forma segura usando prepared statements
    
    Args:
        query: Query SQL com placeholders (%s)
        params: Tupla com parâmetros
        fetch_one: Retorna apenas um resultado
        fetch_all: Retorna todos os resultados
    
    Returns:
        Resultado da query ou None
    """
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True, buffered=True)
        
        cursor.execute(query, params or ())
        
        if fetch_one:
            result = cursor.fetchone()
        elif fetch_all:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.lastrowid
        
        if not (fetch_one or fetch_all):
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


def execute_many(query: str, params_list: list):
    """
    Executa query múltiplas vezes (bulk insert/update)
    
    Args:
        query: Query SQL com placeholders
        params_list: Lista de tuplas com parâmetros
    """
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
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


def sanitize_input(value):
    """Sanitiza entrada do usuário"""
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip()
    return value


def validate_email(email: str) -> bool:
    """Valida formato de email"""
    import re
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password: str) -> tuple:
    """
    Valida senha
    Retorna (is_valid, error_message)
    """
    if not password:
        return False, "Senha é obrigatória"
    
    if len(password) < 6:
        return False, "Senha deve ter no mínimo 6 caracteres"
    
    return True, None


def validate_user_role(role: str) -> bool:
    """Valida se o cargo/tipo de usuário é válido"""
    valid_roles = ['proprietario', 'gerente', 'atendente', 'cozinha']
    return role in valid_roles


def validate_cnpj(cnpj: str) -> bool:
    """Valida formato de CNPJ"""
    import re
    if not cnpj:
        return False
    # Remove caracteres não numéricos
    cnpj = re.sub(r'[^0-9]', '', cnpj)
    return len(cnpj) == 14


def validate_phone(phone: str) -> bool:
    """Valida formato de telefone"""
    import re
    if not phone:
        return False
    # Remove caracteres não numéricos
    phone = re.sub(r'[^0-9]', '', phone)
    return len(phone) >= 10 and len(phone) <= 11


def validate_price(price: float) -> tuple:
    """Valida preço"""
    if price < 0:
        return False, "Preço não pode ser negativo"
    return True, None


def validate_positive_number(value: int) -> tuple:
    """Valida número positivo"""
    if value < 0:
        return False, "Valor não pode ser negativo"
    return True, None


def validate_required_product_fields(data: dict) -> tuple:
    """Valida campos obrigatórios de produto"""
    required = ['nome_produto', 'id_categoria', 'preco_venda']
    missing = [field for field in required if not data.get(field)]
    
    if missing:
        return False, f"Campos obrigatórios faltando: {', '.join(missing)}"
    
    # Validar preços
    if 'preco_venda' in data:
        is_valid, error = validate_price(float(data['preco_venda']))
        if not is_valid:
            return False, error
    
    if 'preco_custo' in data and data['preco_custo']:
        is_valid, error = validate_price(float(data['preco_custo']))
        if not is_valid:
            return False, error
    
    return True, None


def validate_required_category_fields(data: dict) -> tuple:
    """Valida campos obrigatórios de categoria"""
    if not data.get('nome_categoria'):
        return False, "Nome da categoria é obrigatório"
    
    if len(data['nome_categoria']) < 3:
        return False, "Nome da categoria deve ter no mínimo 3 caracteres"
    
    return True, None


def validate_required_supplier_fields(data: dict) -> tuple:
    """Valida campos obrigatórios de fornecedor"""
    if not data.get('nome_fornecedor'):
        return False, "Nome do fornecedor é obrigatório"
    
    if len(data['nome_fornecedor']) < 3:
        return False, "Nome do fornecedor deve ter no mínimo 3 caracteres"
    
    # Validar CNPJ se fornecido
    if data.get('cnpj') and not validate_cnpj(data['cnpj']):
        return False, "CNPJ inválido"
    
    # Validar telefone se fornecido
    if data.get('telefone') and not validate_phone(data['telefone']):
        return False, "Telefone inválido"
    
    # Validar email se fornecido
    if data.get('email') and not validate_email(data['email']):
        return False, "Email inválido"
    
    return True, None


def format_cnpj(cnpj: str) -> str:
    """Formata CNPJ"""
    import re
    if not cnpj:
        return ""
    cnpj = re.sub(r'[^0-9]', '', cnpj)
    if len(cnpj) == 14:
        return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:14]}"
    return cnpj


def format_phone(phone: str) -> str:
    """Formata telefone"""
    import re
    if not phone:
        return ""
    phone = re.sub(r'[^0-9]', '', phone)
    if len(phone) == 11:
        return f"({phone[:2]}) {phone[2:7]}-{phone[7:11]}"
    elif len(phone) == 10:
        return f"({phone[:2]}) {phone[2:6]}-{phone[6:10]}"
    return phone


def calculate_percentage_change(current: float, previous: float) -> float:
    """Calcula variação percentual"""
    if previous == 0:
        return 0 if current == 0 else 100
    return ((current - previous) / previous) * 100


def format_percentage(value: float) -> str:
    """Formata percentual"""
    return f"{value:.2f}%"


def get_current_month() -> str:
    """Retorna mês atual no formato YYYY-MM"""
    from datetime import datetime
    return datetime.now().strftime('%Y-%m')


def get_previous_month() -> str:
    """Retorna mês anterior no formato YYYY-MM"""
    from datetime import datetime, timedelta
    last_month = datetime.now() - timedelta(days=30)
    return last_month.strftime('%Y-%m')


def validate_date_range(start_date: str, end_date: str) -> tuple:
    """Valida range de datas"""
    from datetime import datetime
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        if start > end:
            return False, "Data inicial não pode ser maior que data final"
        
        return True, None
    except ValueError:
        return False, "Formato de data inválido (use YYYY-MM-DD)"


def format_currency(value):
    """Formata valor como moeda brasileira"""
    if value is None:
        return "R$ 0,00"
    return f"R$ {float(value):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def format_date(value, format_str='%d/%m/%Y'):
    """Formata data"""
    if value is None:
        return ""
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d')
        except ValueError:
            return value
    if isinstance(value, (datetime, date)):
        return value.strftime(format_str)
    return str(value)


def format_datetime(value, format_str='%d/%m/%Y %H:%M'):
    """Formata data e hora"""
    if value is None:
        return ""
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            return value
    if isinstance(value, datetime):
        return value.strftime(format_str)
    return str(value)


def json_serial(obj):
    """Serializa objetos para JSON (datetime, date, Decimal)"""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if hasattr(obj, '__dict__'):
        return obj.__dict__
    raise TypeError(f"Tipo {type(obj)} não é serializável")


def api_response(data=None, message: str = None, error: str = None, code: int = 200):
    """
    Retorna resposta JSON padronizada para API
    
    Args:
        data: Dados a serem retornados
        message: Mensagem de sucesso
        error: Mensagem de erro
        code: Código HTTP
    
    Returns:
        Tupla (response, status_code)
    """
    response = {}
    
    if error:
        response['success'] = False
        response['error'] = error
        response['code'] = code
    else:
        response['success'] = True
        if message:
            response['message'] = message
        if data is not None:
            response['data'] = data
    
    return jsonify(response), code


def validate_required_fields(data: dict, required_fields: list):
    """
    Valida se campos obrigatórios estão presentes
    
    Args:
        data: Dicionário com dados
        required_fields: Lista de campos obrigatórios
    
    Returns:
        Tupla (is_valid, missing_fields)
    """
    missing = [field for field in required_fields if field not in data or not data[field]]
    return (len(missing) == 0, missing)


def get_pagination_params():
    """Extrai parâmetros de paginação da requisição"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)  # Limite máximo
    return page, per_page


def calculate_pagination_offset(page: int, per_page: int):
    """Calcula offset para paginação SQL"""
    return (page - 1) * per_page


def validate_cpf(cpf: str) -> bool:
    """Valida CPF brasileiro"""
    if not cpf:
        return True  # CPF é opcional
    
    # Remove formatação
    cpf = re.sub(r'[^0-9]', '', cpf)
    
    # Verifica se tem 11 dígitos
    if len(cpf) != 11:
        return False
    
    # Verifica se todos os dígitos são iguais
    if cpf == cpf[0] * 11:
        return False
    
    # Valida primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digito1 = 11 - (soma % 11)
    if digito1 > 9:
        digito1 = 0
    
    if int(cpf[9]) != digito1:
        return False
    
    # Valida segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digito2 = 11 - (soma % 11)
    if digito2 > 9:
        digito2 = 0
    
    if int(cpf[10]) != digito2:
        return False
    
    return True


def validate_sale_payment_method(method: str) -> Tuple[bool, Optional[str]]:
    """Valida forma de pagamento"""
    valid_methods = ['dinheiro', 'debito', 'credito', 'pix', 'vale']
    
    if method not in valid_methods:
        return False, f"Forma de pagamento inválida. Use: {', '.join(valid_methods)}"
    
    return True, None


def validate_sale_items(items: list) -> Tuple[bool, Optional[str]]:
    """Valida itens de uma venda"""
    if not items or len(items) == 0:
        return False, "A venda deve ter pelo menos 1 item"
    
    for item in items:
        if not item.get('id_produto'):
            return False, "ID do produto é obrigatório"
        
        if not item.get('quantidade') or float(item['quantidade']) <= 0:
            return False, "Quantidade deve ser maior que zero"
        
        if not item.get('preco_unitario') or float(item['preco_unitario']) < 0:
            return False, "Preço unitário inválido"
    
    return True, None


def log_audit(id_usuario: int, tabela: str, id_registro: int = None,
              acao: str = 'INSERT', dados_anteriores: dict = None,
              dados_novos: dict = None, ip: str = None, user_agent: str = None):
    """Registra ação na tabela de auditoria"""
    try:
        query = """
            INSERT INTO auditoria 
            (id_usuario, tabela_afetada, id_registro, acao, 
             dados_anteriores, dados_novos, endereco_ip, user_agent)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        # Converter dicts para JSON
        dados_anteriores_json = json.dumps(dados_anteriores, ensure_ascii=False) if dados_anteriores else None
        dados_novos_json = json.dumps(dados_novos, ensure_ascii=False) if dados_novos else None
        
        execute_query(
            query,
            (id_usuario, tabela, id_registro, acao,
             dados_anteriores_json, dados_novos_json, ip, user_agent),
            fetch_all=False
        )
        
        logger.info(f"Auditoria registrada: {acao} em {tabela} por usuário {id_usuario}")
        return True
    except Exception as e:
        logger.error(f"Erro ao registrar auditoria: {e}")
        return False


def get_client_ip() -> str:
    """Obtém IP do cliente"""
    try:
        if request.environ.get('HTTP_X_FORWARDED_FOR'):
            return request.environ['HTTP_X_FORWARDED_FOR'].split(',')[0]
        else:
            return request.environ.get('REMOTE_ADDR', 'unknown')
    except:
        return 'unknown'


def get_user_agent() -> str:
    """Obtém User-Agent do cliente"""
    try:
        return request.headers.get('User-Agent', 'unknown')[:255]
    except:
        return 'unknown'

