import os
from supabase import create_client, Client
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, date

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, supabase_url: str, supabase_key: str):
        self.supabase: Client = create_client(supabase_url, supabase_key)
    
    def setup_tables(self):
        """Cria as tabelas necessárias se não existirem"""
        try:
            # Como o Supabase não tem RPC exec_sql por padrão, 
            # as tabelas devem ser criadas manualmente no painel
            # Por enquanto, vamos apenas testar a conexão
            
            # Teste simples da conexão
            result = self.supabase.table('transactions').select('*').limit(1).execute()
            logger.info("Conexão com Supabase estabelecida")
            return True
            
        except Exception as e:
            logger.error(f"Erro na conexão: {str(e)}")
            # Pode ser que a tabela não exista ainda, isso é ok
            return True

    def save_transaction(self, transaction_data: Dict[str, Any]) -> bool:
        """Salva transação no banco de dados"""
        try:
            # Converter datas para string antes de enviar
            processed_data = self._prepare_data_for_db(transaction_data)
            
            result = self.supabase.table('transactions').insert(processed_data).execute()
            logger.info(f"Transação salva: {transaction_data['transaction_id']}")
            return True
        except Exception as e:
            logger.error(f"Erro ao salvar transação: {str(e)}")
            return False
    
    def _prepare_data_for_db(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepara dados para inserção no banco, convertendo datas e objetos complexos"""
        processed = data.copy()
        
        # Campos de data que precisam ser convertidos para string ISO
        date_fields = [
            'created_at', 'confirmed_at', 'canceled_at', 'ordered_at',
            'expires_at', 'unavailable_until', 'updated_at', 'warranty_until'
        ]
        
        for field in date_fields:
            if field in processed and processed[field] is not None:
                if hasattr(processed[field], 'isoformat'):
                    # Se é datetime, converter para string ISO
                    processed[field] = processed[field].isoformat()
        
        # Campos JSONB que podem precisar de serialização
        jsonb_fields = ['payment_method_details', 'affiliations', 'utm_pptc', 'raw_webhook_data']
        
        for field in jsonb_fields:
            if field in processed and processed[field] is not None:
                # Se não é string, garante que é JSON serializável
                if not isinstance(processed[field], str):
                    import json
                    try:
                        # Testa se é serializável
                        json.dumps(processed[field])
                    except TypeError:
                        # Se não for, converte para string
                        processed[field] = str(processed[field])
        
        return processed

    def get_products_by_user(self, user_id: str) -> List[Dict]:
        """Retorna lista de produtos únicos do usuário com preços"""
        try:
            result = self.supabase.table('transactions').select(
                'product_id, product_name, product_type, product_price'
            ).eq('user_id', user_id).execute()
            
            # Remover duplicatas e pegar preço mais recente
            products = {}
            for item in result.data:
                product_id = item['product_id']
                if product_id not in products:
                    products[product_id] = item
            
            return list(products.values())
        except Exception as e:
            logger.error(f"Erro ao buscar produtos: {str(e)}")
            return []

    def save_funnel_config(self, config_data: Dict[str, Any]) -> bool:
        """Salva configuração do funil (múltiplas configurações por usuário)"""
        try:
            # Adicionar timestamp de updated_at
            config_data['updated_at'] = 'NOW()'
            
            result = self.supabase.table('funnel_config').insert(config_data).execute()
            
            logger.info(f"Configuração do funil salva: {config_data['funnel_name']}")
            return True
        except Exception as e:
            logger.error(f"Erro ao salvar configuração: {str(e)}")
            return False

    def update_funnel_config(self, config_id: str, config_data: Dict[str, Any]) -> bool:
        """Atualiza configuração existente do funil"""
        try:
            # Remover campos que não devem ser atualizados
            update_data = config_data.copy()
            if 'id' in update_data:
                del update_data['id']
            
            # Adicionar timestamp de updated_at
            update_data['updated_at'] = 'NOW()'
            
            result = self.supabase.table('funnel_config').update(
                update_data
            ).eq('id', config_id).execute()
            
            logger.info(f"Configuração do funil atualizada: {config_data.get('funnel_name')}")
            return True
        except Exception as e:
            logger.error(f"Erro ao atualizar configuração: {str(e)}")
            return False

    def get_funnel_configs(self, user_id: str) -> List[Dict]:
        """Retorna todas as configurações de funil do usuário"""
        try:
            result = self.supabase.table('funnel_config').select('*').eq(
                'user_id', user_id
            ).order('updated_at', desc=True).execute()
            
            return result.data
        except Exception as e:
            logger.error(f"Erro ao buscar configurações: {str(e)}")
            return []

    def get_funnel_config_by_id(self, config_id: str) -> Optional[Dict]:
        """Retorna configuração específica do funil"""
        try:
            result = self.supabase.table('funnel_config').select('*').eq(
                'id', config_id
            ).execute()
            
            if result.data:
                return result.data[0]
            return None
        except Exception as e:
            logger.error(f"Erro ao buscar configuração: {str(e)}")
            return None

    def delete_funnel_config(self, config_id: str) -> bool:
        """Deleta configuração do funil"""
        try:
            result = self.supabase.table('funnel_config').delete().eq(
                'id', config_id
            ).execute()
            logger.info(f"Configuração deletada: {config_id}")
            return True
        except Exception as e:
            logger.error(f"Erro ao deletar configuração: {str(e)}")
            return False

    async def save_webhook_log(self, log_data: Dict[str, Any]) -> bool:
        """Salva log do processamento de webhook e faz limpeza se necessário"""
        try:
            # Preparar dados para inserção
            processed_log = self._prepare_data_for_db(log_data)
            
            result = self.supabase.table('webhook_logs').insert(processed_log).execute()
            logger.debug(f"Log de webhook salvo: {log_data.get('transaction_id')}")
            
            # Fazer limpeza automática se necessário (após salvar com sucesso)
            await self._cleanup_old_logs(log_data.get('user_id'))
            
            return True
        except Exception as e:
            logger.error(f"Erro ao salvar log de webhook: {str(e)}")
            return False

    async def _cleanup_old_logs(self, user_id: str):
        """Limpa logs antigos se houver mais de 1000 para o usuário"""
        try:
            if not user_id:
                return
            
            # Contar logs atuais do usuário
            count_result = self.supabase.table('webhook_logs').select(
                'id', count='exact'
            ).eq('user_id', user_id).execute()
            
            current_count = count_result.count if count_result.count else 0
            
            # Só fazer limpeza se houver mais de 1000 logs
            if current_count <= 1000:
                return
            
            logger.info(f"Iniciando limpeza de logs para user {user_id}: {current_count} logs encontrados")
            
            # Calcular quantos logs deletar (manter 800, deletar o excesso)
            logs_to_keep = 800
            logs_to_delete = current_count - logs_to_keep
            
            if logs_to_delete <= 0:
                return
            
            # SEGURANÇA: Limitar deleção a no máximo 500 logs por vez
            if logs_to_delete > 500:
                logs_to_delete = 500
                logger.warning(f"Limitando deleção a 500 logs por vez (tinha {current_count})")
            
            # Buscar IDs dos logs mais antigos para deletar
            # Usando subquery segura para garantir que só deleta os corretos
            oldest_logs = self.supabase.table('webhook_logs').select(
                'id'
            ).eq('user_id', user_id).order(
                'timestamp', desc=False  # Mais antigos primeiro
            ).limit(logs_to_delete).execute()
            
            if not oldest_logs.data:
                logger.warning("Nenhum log encontrado para deleção")
                return
            
            # Extrair IDs para deletar
            ids_to_delete = [log['id'] for log in oldest_logs.data]
            
            # VERIFICAÇÃO FINAL: Confirmar que não vamos deletar mais do que planejado
            if len(ids_to_delete) != logs_to_delete:
                logger.error(f"Inconsistência na deleção: esperado {logs_to_delete}, encontrado {len(ids_to_delete)}")
                return
            
            # Executar deleção segura por ID
            delete_result = self.supabase.table('webhook_logs').delete().in_(
                'id', ids_to_delete
            ).execute()
            
            # Verificar se a deleção foi bem-sucedida
            deleted_count = len(delete_result.data) if delete_result.data else 0
            
            logger.info(f"Limpeza concluída para user {user_id}: {deleted_count} logs antigos removidos")
            
            # Verificação pós-deleção (opcional, para debug)
            new_count_result = self.supabase.table('webhook_logs').select(
                'id', count='exact'
            ).eq('user_id', user_id).execute()
            
            new_count = new_count_result.count if new_count_result.count else 0
            logger.info(f"Contagem após limpeza: {new_count} logs restantes")
            
        except Exception as e:
            logger.error(f"Erro na limpeza automática de logs: {str(e)}")
            # Não falhamos o processo por causa da limpeza

    def get_webhook_logs(self, user_id: str, limit: int = 100, status_filter: str = None) -> List[Dict]:
        """Busca logs de webhook do usuário"""
        try:
            query = self.supabase.table('webhook_logs').select('*').eq('user_id', user_id)
            
            if status_filter and status_filter != 'all':
                query = query.eq('status', status_filter)
            
            result = query.order('timestamp', desc=True).limit(limit).execute()
            return result.data
        except Exception as e:
            logger.error(f"Erro ao buscar logs de webhook: {str(e)}")
            return []

    async def retry_webhook_processing(self, log_id: str, user_id: str) -> bool:
        """Tenta reprocessar um webhook que falhou"""
        try:
            # Buscar log original
            log_result = self.supabase.table('webhook_logs').select('*').eq(
                'id', log_id
            ).eq('user_id', user_id).execute()
            
            if not log_result.data:
                logger.error(f"Log não encontrado para retry: {log_id}")
                return False
            
            log_data = log_result.data[0]
            
            # Verificar se pode fazer retry (máximo 3 tentativas)
            if log_data.get('retry_count', 0) >= 3:
                logger.warning(f"Máximo de tentativas excedido para: {log_id}")
                return False
            
            # Tentar reprocessar webhook
            raw_webhook = log_data.get('raw_webhook_data')
            if not raw_webhook:
                logger.error(f"Dados do webhook não encontrados para retry: {log_id}")
                return False
            
            # Importar função de processamento
            from webhook_processor import process_guru_webhook
            
            # Reprocessar dados
            platform = log_data.get('platform', 'guru')
            if platform == 'guru':
                processed_data = process_guru_webhook(raw_webhook, user_id)
                result = self.save_transaction(processed_data)
                
                # Atualizar contador de retry
                new_retry_count = log_data.get('retry_count', 0) + 1
                
                if result:
                    # Sucesso no retry - atualizar log original
                    update_data = {
                        'status': 'success',
                        'retry_count': new_retry_count,
                        'error_message': None
                    }
                    self.supabase.table('webhook_logs').update(update_data).eq(
                        'id', log_id
                    ).execute()
                    
                    logger.info(f"Retry bem-sucedido para log: {log_id}")
                    return True
                else:
                    # Falha no retry - atualizar contador
                    update_data = {
                        'retry_count': new_retry_count,
                        'error_message': 'Falha no retry - erro ao salvar transação'
                    }
                    self.supabase.table('webhook_logs').update(update_data).eq(
                        'id', log_id
                    ).execute()
                    
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"Erro no retry do webhook: {str(e)}")
            return False

    def get_transactions(self, user_id: str, start_date: date = None, end_date: date = None) -> List[Dict]:
        """Retorna transações do usuário com filtro de data opcional"""
        try:
            query = self.supabase.table('transactions').select('*').eq('user_id', user_id)
            
            if start_date:
                query = query.gte('created_at', start_date.isoformat())
            if end_date:
                query = query.lte('created_at', end_date.isoformat())
            
            result = query.execute()
            return result.data
        except Exception as e:
            logger.error(f"Erro ao buscar transações: {str(e)}")
            return []

    def get_utm_stats(self, user_id: str, frontend_product_id: str, start_date: date = None, end_date: date = None) -> List[Dict]:
        """Retorna estatísticas por UTM para o produto frontend"""
        try:
            query = self.supabase.table('transactions').select('*').eq(
                'user_id', user_id
            ).eq('product_id', frontend_product_id).eq('status', 'approved')
            
            if start_date:
                query = query.gte('created_at', start_date.isoformat())
            if end_date:
                query = query.lte('created_at', end_date.isoformat())
            
            result = query.execute()
            
            # Agrupar por UTM e contar
            utm_stats = {}
            for transaction in result.data:
                utm_key = f"{transaction.get('utm_source', 'Sem UTM')} | {transaction.get('utm_campaign', 'Sem campanha')}"
                
                if utm_key not in utm_stats:
                    utm_stats[utm_key] = {
                        'utm_source': transaction.get('utm_source'),
                        'utm_campaign': transaction.get('utm_campaign'),
                        'utm_medium': transaction.get('utm_medium'),
                        'count': 0,
                        'revenue': 0
                    }
                
                utm_stats[utm_key]['count'] += 1
                utm_stats[utm_key]['revenue'] += float(transaction.get('net_value', 0))
            
            return list(utm_stats.values())
        except Exception as e:
            logger.error(f"Erro ao buscar stats de UTM: {str(e)}")
            return []

# Instância global do banco (será inicializada no Streamlit)
db_instance = None

def init_database(supabase_url: str, supabase_key: str):
    """Inicializa conexão com o banco"""
    global db_instance
    db_instance = Database(supabase_url, supabase_key)
    return db_instance

def get_database_connection():
    """Retorna instância do banco"""
    return db_instance

async def save_transaction(transaction_data: Dict[str, Any]) -> bool:
    """Função helper para salvar transação"""
    if db_instance:
        return db_instance.save_transaction(transaction_data)
    else:
        logger.error("Banco de dados não inicializado")
        return False