import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
from typing import Dict
from database import Database, init_database
from metrics_calculator import MetricsCalculator
import uuid

# Configuração da página
st.set_page_config(
    page_title="Funil Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS customizado
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #666;
    }
</style>
""", unsafe_allow_html=True)

def get_product_info(db: Database, user_id: str, product_id: str) -> Dict:
    """Busca informações completas do produto (nome e preço médio)"""
    try:
        result = db.supabase.table('transactions').select(
            'product_name, product_price'
        ).eq('user_id', user_id).eq('product_id', product_id).not_.is_('product_price', 'null').execute()
        
        if result.data:
            # Pegar nome do primeiro resultado
            product_name = result.data[0]['product_name']
            
            # Calcular preço médio
            prices = [float(item['product_price']) for item in result.data if item['product_price']]
            average_price = sum(prices) / len(prices) if prices else 0
            
            return {
                'name': product_name,
                'price': average_price
            }
        return {'name': 'Frontend', 'price': 0}
    except Exception as e:
        return {'name': 'Frontend', 'price': 0}

def get_product_price(db: Database, user_id: str, product_id: str) -> float:
    """Busca preço médio do produto"""
    try:
        result = db.supabase.table('transactions').select(
            'product_price'
        ).eq('user_id', user_id).eq('product_id', product_id).not_.is_('product_price', 'null').execute()
        
        if result.data:
            prices = [float(item['product_price']) for item in result.data if item['product_price']]
            if prices:
                return sum(prices) / len(prices)  # Preço médio
        return 0
    except Exception as e:
        return 0

def init_session_state():
    """Inicializa estado da sessão"""
    if 'user_id' not in st.session_state:
        st.session_state.user_id = str(uuid.uuid4())
    if 'db_connected' not in st.session_state:
        st.session_state.db_connected = False
    if 'db_instance' not in st.session_state:
        st.session_state.db_instance = None
    if 'selected_funnel' not in st.session_state:
        st.session_state.selected_funnel = None

def setup_database_connection():
    """Configuração da conexão com Supabase"""
    st.sidebar.header("🔗 Configuração do Banco")
    
    if st.session_state.db_connected:
        st.sidebar.success("✅ Conectado ao Supabase")
        
        if st.sidebar.button("Desconectar"):
            st.session_state.db_connected = False
            st.session_state.db_instance = None
            st.rerun()
        
        return True
    
    supabase_url = st.sidebar.text_input(
        "URL do Supabase",
        placeholder="https://seu-projeto.supabase.co",
        help="URL do seu projeto Supabase"
    )
    
    supabase_key = st.sidebar.text_input(
        "Chave Anon do Supabase", 
        type="password",
        placeholder="eyJ...",
        help="Chave pública (anon) do seu projeto Supabase"
    )
    
    if st.sidebar.button("Conectar ao Banco"):
        if supabase_url and supabase_key:
            try:
                db = Database(supabase_url, supabase_key)
                # Testar conexão criando as tabelas
                db.setup_tables()
                
                st.session_state.db_instance = db
                st.session_state.db_connected = True
                st.sidebar.success("Conectado com sucesso!")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"Erro na conexão: {str(e)}")
        else:
            st.sidebar.error("Preencha ambos os campos")
    
    return False

def show_webhook_setup():
    """Exibe configuração dos webhooks"""
    st.header("🔗 Configuração dos Webhooks")
    
    # Seletor de plataforma
    platform = st.selectbox(
        "Selecione sua plataforma de pagamento:",
        ["Guru Digital Manager", "Hotmart"]
    )
    
    # Gerar URL do endpoint
    base_url = st.text_input(
        "URL base da aplicação (onde está rodando)",
        value="http://localhost:8000",
        help="Mude para sua URL de produção quando fizer deploy"
    )
    
    platform_endpoint = "guru" if platform == "Guru Digital Manager" else "hotmart"
    webhook_url = f"{base_url}/webhook/{platform_endpoint}/{st.session_state.user_id}"
    
    st.code(webhook_url, language="text")
    
    # Instruções
    st.info(f"""
    **Como configurar na {platform}:**
    
    1. Acesse as configurações de webhook na sua conta
    2. Cole a URL acima no campo de endpoint
    3. Configure para enviar nos eventos: Venda Aprovada, Cancelamento
    4. Salve a configuração
    
    ⚠️ **Importante:** Mantenha a aplicação rodando para receber os webhooks!
    """)

def setup_funnel_configuration():
    """Configuração do funil com suporte a múltiplos funis"""
    st.header("⚙️ Configuração dos Funis")
    
    db = st.session_state.db_instance
    user_id = st.session_state.user_id
    
    # Debug: mostrar user_id atual
    st.info(f"🆔 User ID atual: {user_id}")
    
    # Botão para usar user_id de teste
    if st.button("🧪 Usar dados de teste (user_id: test_user_123)"):
        st.session_state.user_id = "test_user_123"
        st.rerun()
    
    user_id = st.session_state.user_id
    
    # Buscar funis existentes
    existing_funnels = db.get_funnel_configs(user_id)
    
    # Mostrar funis existentes
    if existing_funnels:
        st.subheader("📋 Funis Configurados")
        
        for funnel in existing_funnels:
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.write(f"**{funnel['funnel_name']}** - Frontend: {funnel.get('frontend_product_id', 'N/A')}")
            with col2:
                if st.button(f"✏️ Editar", key=f"edit_{funnel['id']}"):
                    st.session_state.editing_funnel_id = funnel['id']
                    st.rerun()
            with col3:
                if st.button(f"🗑️ Excluir", key=f"delete_{funnel['id']}"):
                    if db.delete_funnel_config(funnel['id']):
                        st.success("Funil excluído!")
                        st.rerun()
    
    st.divider()
    
    # Verificar se está em modo de edição
    editing_funnel = None
    if hasattr(st.session_state, 'editing_funnel_id') and st.session_state.editing_funnel_id:
        editing_funnel = db.get_funnel_config_by_id(st.session_state.editing_funnel_id)
    
    # Buscar produtos disponíveis
    products = db.get_products_by_user(user_id)
    
    if not products:
        st.warning("Nenhum produto encontrado. Configure os webhooks e aguarde algumas transações chegarem.")
        return None
    
    # Criar DataFrame para exibição com preços
    df_products = pd.DataFrame(products)
    if 'product_price' in df_products.columns:
        df_products['product_display'] = df_products.apply(
            lambda row: f"{row['product_name']} (R$ {float(row['product_price'] or 0):.2f})" 
            if row['product_price'] is not None 
            else f"{row['product_name']} (Preço não disponível)", axis=1
        )
    st.write("**Produtos detectados:**")
    st.dataframe(df_products[['product_id', 'product_name', 'product_type', 'product_price']])
    
    # Configuração do funil
    if editing_funnel:
        st.subheader("✏️ Editar Funil Existente")
        # Pré-popular campos com dados do funil sendo editado
        default_name = editing_funnel.get('funnel_name', '')
        default_frontend = editing_funnel.get('frontend_product_id')
        default_orderbumps = editing_funnel.get('orderbumps', [])
        default_upsells = editing_funnel.get('upsells', [])
        
        # Botão para cancelar edição
        if st.button("❌ Cancelar Edição"):
            st.session_state.editing_funnel_id = None
            st.rerun()
    else:
        st.subheader("➕ Criar Novo Funil")
        default_name = "Meu Funil Principal"
        default_frontend = None
        default_orderbumps = []
        default_upsells = []
    
    # Nome do funil
    funnel_name = st.text_input(
        "Nome do funil:",
        value=default_name
    )
    
    # Produto frontend
    frontend_options = {}
    for p in products:
        if p.get('product_price') is not None:
            price_text = f" (R$ {float(p['product_price']):.2f})"
        else:
            price_text = " (Preço não disponível)"
        display_name = f"{p['product_name']}{price_text}"
        frontend_options[display_name] = p['product_id']
    
    # Encontrar índice do produto pré-selecionado para edição
    frontend_index = 0
    if editing_funnel and default_frontend:
        for i, (display_name, product_id) in enumerate(frontend_options.items()):
            if product_id == default_frontend:
                frontend_index = i
                break
    
    frontend_selected = st.selectbox(
        "Selecione o produto FRONTEND (ingresso principal):",
        options=list(frontend_options.keys()),
        index=frontend_index
    )
    frontend_id = frontend_options[frontend_selected] if frontend_selected else None
    
    # Order bumps
    st.subheader("Order Bumps")
    orderbump_ids = []
    remaining_products = [p for p in products if p['product_id'] != frontend_id]
    
    if remaining_products:
        orderbump_options = {}
        for p in remaining_products:
            if p.get('product_price') is not None:
                price_text = f" (R$ {float(p['product_price']):.2f})"
            else:
                price_text = " (Preço não disponível)"
            display_name = f"{p['product_name']}{price_text}"
            orderbump_options[display_name] = p['product_id']
        
        # Pré-selecionar order bumps se editando
        default_orderbump_names = []
        if editing_funnel and default_orderbumps:
            for product_id in default_orderbumps:
                for display_name, p_id in orderbump_options.items():
                    if p_id == product_id:
                        default_orderbump_names.append(display_name)
                        break
        
        selected_orderbumps = st.multiselect(
            "Selecione os ORDER BUMPS:",
            options=list(orderbump_options.keys()),
            default=default_orderbump_names
        )
        orderbump_ids = [orderbump_options[ob] for ob in selected_orderbumps]
    
    # Upsells
    st.subheader("Upsells")
    upsell_ids = []
    remaining_for_upsells = [p for p in remaining_products if p['product_id'] not in orderbump_ids]
    
    if remaining_for_upsells:
        upsell_options = {}
        for p in remaining_for_upsells:
            if p.get('product_price') is not None:
                price_text = f" (R$ {float(p['product_price']):.2f})"
            else:
                price_text = " (Preço não disponível)"
            display_name = f"{p['product_name']}{price_text}"
            upsell_options[display_name] = p['product_id']
        
        # Pré-selecionar upsells se editando
        default_upsell_names = []
        if editing_funnel and default_upsells:
            for product_id in default_upsells:
                for display_name, p_id in upsell_options.items():
                    if p_id == product_id:
                        default_upsell_names.append(display_name)
                        break
        
        selected_upsells = st.multiselect(
            "Selecione os UPSELLS:",
            options=list(upsell_options.keys()),
            default=default_upsell_names
        )
        upsell_ids = [upsell_options[up] for up in selected_upsells]
    
    # Salvar configuração
    button_text = "💾 Atualizar Funil" if editing_funnel else "💾 Salvar Novo Funil"
    
    if st.button(button_text):
        config_data = {
            'user_id': user_id,
            'funnel_name': funnel_name,
            'frontend_product_id': frontend_id,
            'orderbumps': orderbump_ids,
            'upsells': upsell_ids
        }
        
        if editing_funnel:
            # Modo edição - atualizar funil existente
            config_data['id'] = st.session_state.editing_funnel_id
            if db.update_funnel_config(st.session_state.editing_funnel_id, config_data):
                st.success("Funil atualizado com sucesso!")
                st.session_state.editing_funnel_id = None  # Sair do modo edição
                st.rerun()
            else:
                st.error("Erro ao atualizar funil")
        else:
            # Modo criação - criar novo funil
            if db.save_funnel_config(config_data):
                st.success("Configuração salva com sucesso!")
                st.rerun()
            else:
                st.error("Erro ao salvar configuração")

def show_dashboard():
    """Exibe o dashboard principal"""
    # Header com botão de refresh
    col_title, col_refresh = st.columns([3, 1])
    
    with col_title:
        st.header("📊 Dashboard do Funil")
    
    with col_refresh:
        if st.button("🔄 Atualizar Dados", key="refresh_dashboard"):
            st.rerun()
    
    db = st.session_state.db_instance
    user_id = st.session_state.user_id
    
    # Mostrar timestamp da última atualização
    current_time = datetime.now().strftime("%H:%M:%S")
    st.caption(f"Última atualização: {current_time}")
    
    # Buscar funis disponíveis
    available_funnels = db.get_funnel_configs(user_id)
    
    if not available_funnels:
        st.warning("Configure pelo menos um funil primeiro na aba 'Configurar Funil'")
        return
    
    # Seletor de funil
    funnel_options = {f"{f['funnel_name']} (ID: {f['id'][:8]}...)": f['id'] for f in available_funnels}
    selected_funnel_display = st.selectbox(
        "📋 Selecione o funil para análise:",
        options=list(funnel_options.keys())
    )
    
    if not selected_funnel_display:
        return
    
    selected_funnel_id = funnel_options[selected_funnel_display]
    funnel_config = db.get_funnel_config_by_id(selected_funnel_id)
    
    if not funnel_config:
        st.error("Configuração do funil não encontrada")
        return
    
    # Seletor de período
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Data inicial", value=date.today() - timedelta(days=30))
    with col2:
        end_date = st.date_input("Data final", value=date.today())
    
    # Calcular métricas
    calculator = MetricsCalculator(db)
    metrics = calculator.calculate_funnel_metrics(user_id, funnel_config, start_date, end_date)
    
    if not metrics:
        st.warning("Nenhum dado encontrado para o período selecionado")
        return
    
    # MÉTRICAS PRINCIPAIS
    st.subheader("📈 Métricas Principais")
    
    # Buscar nome e preço do produto frontend
    frontend_product_info = get_product_info(db, user_id, funnel_config.get('frontend_product_id'))
    frontend_display_name = frontend_product_info['name'] if frontend_product_info else "Frontend"
    frontend_price = frontend_product_info['price'] if frontend_product_info else 0
    
    if frontend_price > 0:
        frontend_label = f"🎫 Vendas {frontend_display_name} (R$ {frontend_price:.2f})"
    else:
        frontend_label = f"🎫 Vendas {frontend_display_name}"
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "💰 Comissão Total",
            f"R$ {metrics.get('total_commission', 0):,.2f}"
        )
    
    with col2:
        st.metric(
            frontend_label,
            f"{metrics.get('frontend_sales', 0):,}"
        )
    
    with col3:
        st.metric(
            "🛒 AOV",
            f"R$ {metrics.get('average_order_value', 0):,.2f}"
        )
    
    with col4:
        st.metric(
            "↩️ Taxa Reembolso",
            f"{metrics.get('refund_rate', 0):.2f}%"
        )
    
    # MÉTRICAS DE ORDER BUMPS
    if metrics.get('orderbumps'):
        st.subheader("🎯 Performance dos Order Bumps")
        
        for i, ob in enumerate(metrics['orderbumps']):
            col1, col2, col3, col4 = st.columns(4)
            
            # Buscar preço do produto
            product_price = get_product_price(db, user_id, ob['product_id'])
            price_text = f" (R$ {product_price:.2f})" if product_price else ""
            
            with col1:
                st.write(f"**{ob['product_name']}{price_text}**")
            with col2:
                st.metric("Vendas", f"{ob['sales']:,}")
            with col3:
                st.metric("Conversão", f"{ob['conversion_rate']:.2f}%")
            with col4:
                st.metric("Contribuição AOV", f"R$ {ob['revenue_contribution']:.2f}")
    
    # MÉTRICAS DE UPSELLS
    if metrics.get('upsells'):
        st.subheader("🚀 Performance dos Upsells")
        
        for i, up in enumerate(metrics['upsells']):
            col1, col2, col3, col4 = st.columns(4)
            
            # Buscar preço do produto
            product_price = get_product_price(db, user_id, up['product_id'])
            price_text = f" (R$ {product_price:.2f})" if product_price else ""
            
            with col1:
                st.write(f"**{up['product_name']}{price_text}**")
            with col2:
                st.metric("Vendas", f"{up['sales']:,}")
            with col3:
                st.metric("Conversão", f"{up['conversion_rate']:.2f}%")
            with col4:
                st.metric("Contribuição AOV", f"R$ {up['revenue_contribution']:.2f}")
    
    # TABELA DE UTMs (apenas vendas, sem receita)
    if metrics.get('utm_stats'):
        st.subheader("📍 Vendas do Front End por UTM")
        
        df_utm = pd.DataFrame(metrics['utm_stats'])
        df_utm = df_utm.sort_values('count', ascending=False)
        
        st.dataframe(
            df_utm[['utm_source', 'utm_campaign', 'utm_medium', 'count']],
            column_config={
                'utm_source': 'UTM Source',
                'utm_campaign': 'UTM Campaign', 
                'utm_medium': 'UTM Medium',
                'count': 'Vendas'
            }
        )
    
    # GRÁFICO DE VENDAS POR PERÍODO
    st.subheader("📅 Vendas do Front End por Período")
    
    sales_by_date = calculator.get_sales_by_date(user_id, funnel_config, start_date, end_date)
    
    if sales_by_date:
        df_sales = pd.DataFrame(sales_by_date)
        
        fig = px.line(
            df_sales, 
            x='date', 
            y='sales',
            title="Evolução Diária das Vendas do Front End",
            labels={'date': 'Data', 'sales': 'Número de Vendas'},
            markers=True
        )
        
        fig.update_layout(
            xaxis_title="Data",
            yaxis_title="Vendas",
            showlegend=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Nenhum dado de vendas por período encontrado.")

def show_webhook_logs():
    """Exibe logs dos webhooks recebidos"""
    # Header com botão de refresh
    col_title, col_refresh = st.columns([3, 1])
    
    with col_title:
        st.header("📝 Logs de Webhooks")
    
    with col_refresh:
        if st.button("🔄 Atualizar Logs", key="refresh_logs"):
            st.rerun()
    
    db = st.session_state.db_instance
    user_id = st.session_state.user_id
    
    # Mostrar timestamp da última atualização
    current_time = datetime.now().strftime("%H:%M:%S")
    st.caption(f"Última atualização: {current_time}")
    
    # Filtros
    col1, col2, col3 = st.columns([2, 2, 1])
    
    with col1:
        status_filter = st.selectbox(
            "Filtrar por status:",
            options=['all', 'success', 'error'],
            format_func=lambda x: {'all': 'Todos', 'success': 'Sucesso', 'error': 'Erro'}[x]
        )
    
    with col2:
        limit = st.selectbox(
            "Quantidade de registros:",
            options=[50, 100, 200],
            index=1
        )
    
    with col3:
        st.write("")  # Espaçamento
        st.write("")  # Espaçamento
    
    # Buscar logs
    logs = db.get_webhook_logs(user_id, limit=limit, status_filter=status_filter)
    
    if not logs:
        st.info("Nenhum log encontrado. Webhooks aparecerão aqui quando forem recebidos.")
        return
    
    # Métricas resumo
    col1, col2, col3, col4 = st.columns(4)
    
    total_logs = len(logs)
    success_logs = len([log for log in logs if log['status'] == 'success'])
    error_logs = len([log for log in logs if log['status'] == 'error'])
    success_rate = (success_logs / total_logs * 100) if total_logs > 0 else 0
    
    with col1:
        st.metric("Total de Webhooks", total_logs)
    with col2:
        st.metric("Sucessos", success_logs)
    with col3:
        st.metric("Erros", error_logs)
    with col4:
        st.metric("Taxa de Sucesso", f"{success_rate:.1f}%")
    
    st.divider()
    
    # Tabela de logs
    st.subheader("📋 Histórico de Webhooks")
    
    for log in logs:
        # Container para cada log
        with st.container():
            col1, col2, col3, col4, col5 = st.columns([2, 2, 1.5, 1, 1])
            
            # Timestamp formatado
            timestamp = pd.to_datetime(log['timestamp']).strftime("%d/%m %H:%M:%S")
            
            # Status com ícone
            status_icon = "✅" if log['status'] == 'success' else "❌"
            status_text = f"{status_icon} {log['status'].title()}"
            
            # Informações básicas
            with col1:
                st.write(f"**{timestamp}**")
                st.caption(f"ID: {log['transaction_id'] or 'N/A'}")
            
            with col2:
                product_name = log['product_name'] or 'Produto não identificado'
                st.write(f"**{product_name}**")
                st.caption(f"Plataforma: {log['platform'].title()}")
            
            with col3:
                st.write(status_text)
                if log['processing_time_ms']:
                    st.caption(f"Tempo: {log['processing_time_ms']}ms")
            
            with col4:
                # Botão Ver JSON
                if st.button("👁️ Ver JSON", key=f"json_{log['id']}"):
                    st.session_state[f"show_json_{log['id']}"] = True
            
            with col5:
                # Botão Retry (só para erros)
                if log['status'] == 'error' and log.get('retry_count', 0) < 3:
                    if st.button("🔄 Retry", key=f"retry_{log['id']}"):
                        if retry_webhook_processing(db, log['id'], user_id):
                            st.success("Webhook reprocessado com sucesso!")
                            st.rerun()
                        else:
                            st.error("Falha no reprocessamento")
                elif log['status'] == 'error':
                    st.caption("Max retries")
            
            # Mostrar erro se houver
            if log['status'] == 'error' and log.get('error_message'):
                st.error(f"Erro: {log['error_message']}")
            
            # Mostrar JSON se solicitado
            if st.session_state.get(f"show_json_{log['id']}", False):
                with st.expander(f"JSON Completo - {log['transaction_id']}", expanded=True):
                    col_json, col_close = st.columns([5, 1])
                    
                    with col_json:
                        if log.get('raw_webhook_data'):
                            st.json(log['raw_webhook_data'])
                        else:
                            st.info("Dados do webhook não disponíveis")
                    
                    with col_close:
                        if st.button("❌ Fechar", key=f"close_json_{log['id']}"):
                            st.session_state[f"show_json_{log['id']}"] = False
                            st.rerun()
            
            # Contador de retries
            if log.get('retry_count', 0) > 0:
                st.caption(f"🔄 Tentativas de reprocessamento: {log['retry_count']}")
            
            st.divider()

def retry_webhook_processing(db: Database, log_id: str, user_id: str) -> bool:
    """Interface para retry de webhook"""
    try:
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(db.retry_webhook_processing(log_id, user_id))
        loop.close()
        return result
    except Exception as e:
        st.error(f"Erro no reprocessamento: {str(e)}")
        return False

def main():
    """Função principal da aplicação"""
    init_session_state()
    
    st.title("📊 Funil Analytics - Dashboard de Vendas")
    st.markdown("---")
    
    # Setup da conexão com banco
    if not setup_database_connection():
        st.warning("Configure a conexão com o Supabase na barra lateral para continuar")
        return
    
    # Tabs principais
    tab1, tab2, tab3, tab4 = st.tabs(["🔗 Webhooks", "⚙️ Configurar Funil", "📊 Dashboard", "📝 Logs"])
    
    with tab1:
        show_webhook_setup()
    
    with tab2:
        if st.session_state.db_connected:
            setup_funnel_configuration()
        else:
            st.warning("Conecte ao banco de dados primeiro")
    
    with tab3:
        if st.session_state.db_connected:
            show_dashboard()
        else:
            st.warning("Conecte ao banco de dados primeiro")
    
    with tab4:
        if st.session_state.db_connected:
            show_webhook_logs()
        else:
            st.warning("Conecte ao banco de dados primeiro")

if __name__ == "__main__":
    main()