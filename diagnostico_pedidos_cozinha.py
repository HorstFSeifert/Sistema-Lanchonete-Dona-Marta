"""
Script de diagnóstico para verificar por que pedidos não aparecem na cozinha
"""

from config import DatabasePool, test_connection
from models import BaseModel, SaleModel
import sys

def diagnostico_pedidos_cozinha():
    """Diagnóstico completo do problema"""
    print("=" * 70)
    print("🔍 DIAGNÓSTICO: PEDIDOS NÃO APARECEM NA COZINHA")
    print("=" * 70)
    
    # 1. Testar conexão
    print("\n1️⃣ Testando conexão...")
    if not test_connection():
        print("❌ ERRO: Não foi possível conectar ao banco!")
        return False
    print("✅ Conexão OK")
    
    # 2. Verificar últimas vendas
    print("\n2️⃣ Verificando últimas vendas...")
    try:
        query = """
            SELECT 
                v.id_venda,
                v.numero_venda,
                v.status_venda,
                v.data_hora_venda,
                COUNT(iv.id_item_venda) as total_itens
            FROM vendas v
            LEFT JOIN itens_venda iv ON v.id_venda = iv.id_venda
            GROUP BY v.id_venda, v.numero_venda, v.status_venda, v.data_hora_venda
            ORDER BY v.data_hora_venda DESC
            LIMIT 10
        """
        vendas = BaseModel.execute_query(query, fetch_all=True)
        if vendas:
            print(f"✅ Encontradas {len(vendas)} venda(s) recente(s):")
            for v in vendas:
                print(f"   - Venda {v['numero_venda']}: Status={v['status_venda']}, Itens={v['total_itens']}, Data={v['data_hora_venda']}")
        else:
            print("⚠️  Nenhuma venda encontrada")
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False
    
    # 3. Verificar vendas ABERTAS com itens
    print("\n3️⃣ Verificando vendas ABERTAS com itens...")
    try:
        query = """
            SELECT 
                v.id_venda,
                v.numero_venda,
                v.status_venda,
                COUNT(iv.id_item_venda) as total_itens,
                COUNT(CASE WHEN iv.status_preparo = 'pendente' OR iv.status_preparo IS NULL THEN 1 END) as itens_pendentes
            FROM vendas v
            LEFT JOIN itens_venda iv ON v.id_venda = iv.id_venda
            WHERE v.status_venda = 'aberta'
            GROUP BY v.id_venda, v.numero_venda, v.status_venda
            HAVING total_itens > 0
        """
        vendas_abertas = BaseModel.execute_query(query, fetch_all=True)
        if vendas_abertas:
            print(f"✅ Encontradas {len(vendas_abertas)} venda(s) ABERTA(S) com itens:")
            for v in vendas_abertas:
                print(f"   - Venda {v['numero_venda']}: {v['total_itens']} itens, {v['itens_pendentes']} pendentes")
        else:
            print("⚠️  NENHUMA venda ABERTA com itens encontrada!")
            print("   💡 Isso explica por que não aparecem pedidos na cozinha!")
            print("   💡 As vendas provavelmente estão sendo FINALIZADAS imediatamente")
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False
    
    # 4. Verificar status dos itens das últimas vendas
    print("\n4️⃣ Verificando status dos itens das últimas vendas...")
    try:
        query = """
            SELECT 
                iv.id_item_venda,
                iv.id_venda,
                v.numero_venda,
                v.status_venda,
                iv.status_preparo,
                iv.nome_produto_snapshot
            FROM itens_venda iv
            INNER JOIN vendas v ON iv.id_venda = v.id_venda
            ORDER BY iv.id_item_venda DESC
            LIMIT 10
        """
        itens = BaseModel.execute_query(query, fetch_all=True)
        if itens:
            print(f"✅ Últimos {len(itens)} itens:")
            for item in itens:
                status = item.get('status_preparo') or 'NULL'
                print(f"   - Item {item['id_item_venda']}: {item['nome_produto_snapshot']} | Status={status} | Venda={item['status_venda']} ({item['numero_venda']})")
        else:
            print("⚠️  Nenhum item encontrado")
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False
    
    # 5. Testar query da cozinha
    print("\n5️⃣ Testando query get_kitchen_pending_orders()...")
    try:
        orders = SaleModel.get_kitchen_pending_orders()
        if orders:
            print(f"✅ Query retornou {len(orders)} pedido(s):")
            for order in orders:
                print(f"   - Pedido {order.get('numero_venda')}: {order.get('itens_pendentes')} pendentes")
        else:
            print("⚠️  Query NÃO retornou pedidos")
            print("   💡 Isso confirma o problema!")
    except Exception as e:
        print(f"❌ Erro na query: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 6. Verificar se há itens com status NULL
    print("\n6️⃣ Verificando itens com status_preparo NULL...")
    try:
        query = """
            SELECT COUNT(*) as total
            FROM itens_venda
            WHERE status_preparo IS NULL
        """
        result = BaseModel.execute_query(query, fetch_one=True)
        if result and result.get('total', 0) > 0:
            print(f"⚠️  Encontrados {result['total']} itens com status_preparo=NULL")
            print("   💡 Esses itens precisam ser atualizados para 'pendente'")
        else:
            print("✅ Nenhum item com status NULL encontrado")
    except Exception as e:
        print(f"❌ Erro: {e}")
    
    # 7. Diagnóstico final
    print("\n" + "=" * 70)
    print("📋 DIAGNÓSTICO FINAL")
    print("=" * 70)
    print("\n💡 POSSÍVEIS CAUSAS:")
    print("   1. Vendas estão sendo FINALIZADAS imediatamente")
    print("      → A cozinha só mostra vendas com status='aberta'")
    print("   2. Itens não estão sendo criados com status_preparo='pendente'")
    print("   3. Itens têm status_preparo=NULL (não tratado)")
    print("\n🔧 SOLUÇÕES:")
    print("   1. Verifique se ao adicionar produto, a venda fica 'aberta'")
    print("   2. Verifique se ao finalizar pagamento, a venda muda para 'finalizada'")
    print("   3. Para testar: Adicione produto mas NÃO finalize a venda")
    print("   4. Verifique logs do servidor Flask para erros")
    print("\n" + "=" * 70)
    
    return True

if __name__ == "__main__":
    try:
        diagnostico_pedidos_cozinha()
    except Exception as e:
        print(f"\n❌ ERRO FATAL: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

