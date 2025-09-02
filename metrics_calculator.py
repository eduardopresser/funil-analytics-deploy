from typing import Dict, List, Any
from datetime import date
import logging
from database import Database

logger = logging.getLogger(__name__)

class MetricsCalculator:
    def __init__(self, db: Database):
        self.db = db
    
    def calculate_funnel_metrics(self, user_id: str, funnel_config: Dict, start_date: date = None, end_date: date = None) -> Dict[str, Any]:
        """
        Calcula todas as métricas do funil baseado na configuração
        """
        try:
            # Buscar transações do período
            transactions = self.db.get_transactions(user_id, start_date, end_date)
            
            # Filtrar apenas transações aprovadas para métricas
            approved_transactions = [t for t in transactions if t['status'] == 'approved']
            
            # Extrair IDs dos produtos do funil
            frontend_id = funnel_config.get('frontend_product_id')
            orderbumps = funnel_config.get('orderbumps', [])
            upsells = funnel_config.get('upsells', [])
            
            # Calcular métricas principais
            metrics = {}
            
            # 1. VENDAS DO FRONTEND (INGRESSOS)
            frontend_sales = self._count_sales(approved_transactions, frontend_id)
            metrics['frontend_sales'] = frontend_sales
            
            # 2. COMISSÃO TOTAL (NET VALUE de todos os produtos do funil)
            all_funnel_products = [frontend_id] + orderbumps + upsells
            total_commission = self._sum_net_value(approved_transactions, all_funnel_products)
            metrics['total_commission'] = total_commission
            
            # 3. TICKET MÉDIO (Comissão total / Vendas frontend)
            metrics['average_order_value'] = total_commission / frontend_sales if frontend_sales > 0 else 0
            
            # 4. MÉTRICAS POR ORDERBUMP
            orderbump_metrics = []
            for ob_id in orderbumps:
                ob_sales = self._count_sales(approved_transactions, ob_id)
                ob_conversion = (ob_sales / frontend_sales * 100) if frontend_sales > 0 else 0
                ob_revenue = self._sum_net_value(approved_transactions, [ob_id])
                ob_contribution = ob_revenue / frontend_sales if frontend_sales > 0 else 0
                
                orderbump_metrics.append({
                    'product_id': ob_id,
                    'product_name': self._get_product_name(approved_transactions, ob_id),
                    'sales': ob_sales,
                    'conversion_rate': ob_conversion,
                    'total_revenue': ob_revenue,
                    'revenue_contribution': ob_contribution
                })
            
            metrics['orderbumps'] = orderbump_metrics
            
            # 5. MÉTRICAS POR UPSELL
            upsell_metrics = []
            for up_id in upsells:
                up_sales = self._count_sales(approved_transactions, up_id)
                up_conversion = (up_sales / frontend_sales * 100) if frontend_sales > 0 else 0
                up_revenue = self._sum_net_value(approved_transactions, [up_id])
                up_contribution = up_revenue / frontend_sales if frontend_sales > 0 else 0
                
                upsell_metrics.append({
                    'product_id': up_id,
                    'product_name': self._get_product_name(approved_transactions, up_id),
                    'sales': up_sales,
                    'conversion_rate': up_conversion,
                    'total_revenue': up_revenue,
                    'revenue_contribution': up_contribution
                })
            
            metrics['upsells'] = upsell_metrics
            
            # 6. TAXA DE REEMBOLSO
            total_transactions = len([t for t in transactions if t['product_id'] == frontend_id])
            canceled_transactions = len([t for t in transactions if t['product_id'] == frontend_id and t['status'] == 'canceled'])
            metrics['refund_rate'] = (canceled_transactions / total_transactions * 100) if total_transactions > 0 else 0
            metrics['canceled_sales'] = canceled_transactions
            metrics['total_transactions'] = total_transactions
            
            # 7. DADOS PARA TABELA DE UTMs
            utm_stats = self.db.get_utm_stats(user_id, frontend_id, start_date, end_date)
            metrics['utm_stats'] = utm_stats
            
            return metrics
            
        except Exception as e:
            logger.error(f"Erro ao calcular métricas: {str(e)}")
            return {}
    
    def _count_sales(self, transactions: List[Dict], product_id: str) -> int:
        """Conta vendas de um produto específico"""
        return len([t for t in transactions if t['product_id'] == product_id])
    
    def _sum_net_value(self, transactions: List[Dict], product_ids: List[str]) -> float:
        """Soma valor líquido de uma lista de produtos"""
        total = 0
        for transaction in transactions:
            if transaction['product_id'] in product_ids:
                total += float(transaction.get('net_value', 0))
        return total
    
    def _get_product_name(self, transactions: List[Dict], product_id: str) -> str:
        """Retorna nome do produto baseado nas transações"""
        for transaction in transactions:
            if transaction['product_id'] == product_id:
                return transaction.get('product_name', f'Produto {product_id}')
        return f'Produto {product_id}'

    def get_sales_by_date(self, user_id: str, funnel_config: Dict, start_date: date = None, end_date: date = None) -> List[Dict]:
        """Retorna vendas do frontend agrupadas por data"""
        try:
            transactions = self.db.get_transactions(user_id, start_date, end_date)
            
            # Filtrar apenas vendas aprovadas do frontend
            frontend_id = funnel_config.get('frontend_product_id')
            frontend_sales = [t for t in transactions if t['product_id'] == frontend_id and t['status'] == 'approved']
            
            # Agrupar por data
            sales_by_date = {}
            for transaction in frontend_sales:
                # Extrair apenas a data (sem hora)
                date_str = transaction['created_at'][:10] if transaction['created_at'] else 'Unknown'
                
                if date_str not in sales_by_date:
                    sales_by_date[date_str] = 0
                sales_by_date[date_str] += 1
            
            # Converter para lista ordenada
            sales_data = []
            for date_str, count in sorted(sales_by_date.items()):
                sales_data.append({
                    'date': date_str,
                    'sales': count
                })
            
            return sales_data
        except Exception as e:
            logger.error(f"Erro ao calcular vendas por data: {str(e)}")
            return []
        """Compara métricas entre dois períodos"""
        try:
            current_metrics = self.calculate_funnel_metrics(user_id, funnel_config, current_start, current_end)
            previous_metrics = self.calculate_funnel_metrics(user_id, funnel_config, previous_start, previous_end)
            
            comparison = {}
            comparison['current'] = current_metrics
            comparison['previous'] = previous_metrics
            
            # Calcular variações percentuais
            comparison['changes'] = {}
            for key in ['frontend_sales', 'total_commission', 'average_order_value', 'refund_rate']:
                current_val = current_metrics.get(key, 0)
                previous_val = previous_metrics.get(key, 0)
                
                if previous_val > 0:
                    change = ((current_val - previous_val) / previous_val) * 100
                else:
                    change = 100 if current_val > 0 else 0
                
                comparison['changes'][key] = change
            
            return comparison
        except Exception as e:
            logger.error(f"Erro ao comparar períodos: {str(e)}")
            return {}

# Funções helper para usar no Streamlit
async def save_transaction(transaction_data: Dict[str, Any]) -> bool:
    """Salva transação usando a instância global do banco"""
    global db_instance
    if db_instance:
        return db_instance.save_transaction(transaction_data)
    return False

def init_metrics_calculator(db: Database) -> MetricsCalculator:
    """Inicializa calculadora de métricas"""
    return MetricsCalculator(db)