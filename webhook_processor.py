from datetime import datetime
from typing import Dict, Any
import logging
import json

logger = logging.getLogger(__name__)

def process_guru_webhook(webhook_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """
    Processa webhook da Guru Digital Manager e extrai TODOS os dados relevantes
    """
    try:
        # Dados básicos da transação
        transaction_id = webhook_data.get('id')
        status = webhook_data.get('status', 'unknown')
        webhook_type = webhook_data.get('webhook_type', 'transaction')
        transaction_type = webhook_data.get('type', 'producer')
        
        # Dados do produto
        product_data = webhook_data.get('product', {})
        product_id = product_data.get('marketplace_id')
        product_name = product_data.get('name')
        product_price = product_data.get('unit_value', 0)  # Preço unitário
        product_total_value = product_data.get('total_value', 0)
        product_qty = product_data.get('qty', 1)
        product_image_url = product_data.get('image_url')
        product_internal_id = product_data.get('internal_id')
        product_marketplace_name = product_data.get('marketplace_name')
        
        # Dados da oferta
        offer_data = product_data.get('offer', {})
        offer_id = offer_data.get('id')
        offer_name = offer_data.get('name')
        
        # Dados do produtor
        producer_data = product_data.get('producer', {})
        producer_marketplace_id = producer_data.get('marketplace_id')
        producer_name = producer_data.get('name')
        producer_contact_email = producer_data.get('contact_email')
        
        # Verificar se é order bump
        is_order_bump = webhook_data.get('is_order_bump', 0) == 1
        is_reissue = webhook_data.get('is_reissue', 0) == 1
        
        # Dados de pagamento
        payment_data = webhook_data.get('payment', {})
        gross_value = payment_data.get('gross', 0)
        net_value = payment_data.get('net', 0)
        affiliate_value = payment_data.get('affiliate_value', 0)
        payment_method = payment_data.get('method', '')
        payment_marketplace_id = payment_data.get('marketplace_id')
        payment_marketplace_name = payment_data.get('marketplace_name')
        payment_currency = payment_data.get('currency', 'BRL')
        payment_discount_value = payment_data.get('discount_value', 0)
        payment_tax_value = payment_data.get('tax', {}).get('value', 0)
        payment_tax_rate = payment_data.get('tax', {}).get('rate', 0)
        payment_can_try_again = payment_data.get('can_try_again', 1) == 1
        payment_coupon = payment_data.get('coupon')
        payment_refund_reason = payment_data.get('refund_reason', '')
        payment_refuse_reason = payment_data.get('refuse_reason', '')
        
        # Dados de parcelamento
        installments_data = payment_data.get('installments', {})
        installments_qty = installments_data.get('qty', 1)
        installments_value = installments_data.get('value', gross_value)
        installments_interest = installments_data.get('interest', 0)
        
        # Dados do adquirente
        acquirer_data = payment_data.get('acquirer', {})
        acquirer_code = acquirer_data.get('code')
        acquirer_message = acquirer_data.get('message')
        acquirer_name = acquirer_data.get('name')
        acquirer_nsu = acquirer_data.get('nsu')
        acquirer_tid = acquirer_data.get('tid')
        
        # Detalhes específicos do método de pagamento
        payment_method_details = {}
        if 'pix' in payment_data:
            payment_method_details['pix'] = payment_data['pix']
        elif 'credit_card' in payment_data:
            payment_method_details['credit_card'] = payment_data['credit_card']
        elif 'boleto' in payment_data:
            payment_method_details['boleto'] = payment_data['boleto']
        
        # Dados do cliente
        contact_data = webhook_data.get('contact', {})
        customer_email = contact_data.get('email')
        customer_name = contact_data.get('name')
        customer_doc = contact_data.get('doc')
        customer_company_name = contact_data.get('company_name')
        customer_phone_number = contact_data.get('phone_number')
        customer_phone_local_code = contact_data.get('phone_local_code')
        customer_address = contact_data.get('address')
        customer_address_number = contact_data.get('address_number')
        customer_address_comp = contact_data.get('address_comp')
        customer_address_district = contact_data.get('address_district')
        customer_city = contact_data.get('address_city')
        customer_address_state = contact_data.get('address_state')
        customer_address_state_full_name = contact_data.get('address_state_full_name')
        customer_country = contact_data.get('address_country')
        customer_address_zip_code = contact_data.get('address_zip_code')
        
        # UTMs
        source_data = webhook_data.get('source', {})
        utm_source = source_data.get('utm_source')
        utm_campaign = source_data.get('utm_campaign')
        utm_medium = source_data.get('utm_medium')
        utm_content = source_data.get('utm_content')
        utm_term = source_data.get('utm_term')
        utm_checkout_source = source_data.get('checkout_source')
        utm_source_original = source_data.get('source')
        utm_pptc = source_data.get('pptc', [])
        
        # Datas importantes
        dates_data = webhook_data.get('dates', {})
        created_at = parse_date(dates_data.get('created_at'))
        confirmed_at = parse_date(dates_data.get('confirmed_at'))
        canceled_at = parse_date(dates_data.get('canceled_at'))
        ordered_at = parse_date(dates_data.get('ordered_at'))
        expires_at = parse_date(dates_data.get('expires_at'))
        unavailable_until = parse_date(dates_data.get('unavailable_until'))
        updated_at = parse_date(dates_data.get('updated_at'))
        warranty_until = parse_date(dates_data.get('warranty_until'))
        
        # Dados de infraestrutura
        infra_data = webhook_data.get('infrastructure', {})
        customer_ip = infra_data.get('ip')
        customer_user_agent = infra_data.get('user_agent')
        customer_city_lat_long = infra_data.get('city_lat_long')
        infrastructure_host = infra_data.get('host')
        infrastructure_region = infra_data.get('region')
        infrastructure_ga_id = infra_data.get('ga_id')
        infrastructure_facebook_browser_id = infra_data.get('facebook_browser_id')
        
        # Dados de envio
        shipping_data = webhook_data.get('shipping', {})
        shipment_data = webhook_data.get('shipment', {})
        shipping_carrier = shipment_data.get('carrier')
        shipping_service = shipment_data.get('service')
        shipping_tracking = shipment_data.get('tracking')
        shipping_value = shipment_data.get('value', 0)
        shipping_status = shipment_data.get('status')
        shipping_delivery_time = shipment_data.get('delivery_time')
        shipping_name = shipping_data.get('name')
        
        # Dados do sistema
        api_token = webhook_data.get('api_token')
        checkout_url = webhook_data.get('checkout_url')
        
        # Afiliações
        affiliations = webhook_data.get('affiliations', [])
        
        # Determinar tipo do produto
        product_type = determine_product_type(is_order_bump, product_name)
        
        # Estrutura completa dos dados processados
        processed_data = {
            # Dados básicos
            'transaction_id': transaction_id,
            'user_id': user_id,
            'status': status,
            'webhook_type': webhook_type,
            'transaction_type': transaction_type,
            'is_order_bump': is_order_bump,
            'is_reissue': is_reissue,
            'api_token': api_token,
            'checkout_url': checkout_url,
            
            # Datas
            'created_at': created_at,
            'confirmed_at': confirmed_at,
            'canceled_at': canceled_at,
            'ordered_at': ordered_at,
            'expires_at': expires_at,
            'unavailable_until': unavailable_until,
            'updated_at': updated_at,
            'warranty_until': warranty_until,
            
            # Produto
            'product_id': product_id,
            'product_name': product_name,
            'product_price': product_price,
            'product_total_value': product_total_value,
            'product_qty': product_qty,
            'product_image_url': product_image_url,
            'product_internal_id': product_internal_id,
            'product_marketplace_name': product_marketplace_name,
            'product_type': product_type,
            
            # Oferta
            'offer_id': offer_id,
            'offer_name': offer_name,
            
            # Produtor
            'producer_marketplace_id': producer_marketplace_id,
            'producer_name': producer_name,
            'producer_contact_email': producer_contact_email,
            
            # Pagamento
            'gross_value': gross_value,
            'net_value': net_value,
            'affiliate_value': affiliate_value,
            'payment_method': payment_method,
            'payment_marketplace_id': payment_marketplace_id,
            'payment_marketplace_name': payment_marketplace_name,
            'payment_currency': payment_currency,
            'payment_discount_value': payment_discount_value,
            'payment_tax_value': payment_tax_value,
            'payment_tax_rate': payment_tax_rate,
            'payment_can_try_again': payment_can_try_again,
            'payment_coupon': payment_coupon,
            'payment_refund_reason': payment_refund_reason,
            'payment_refuse_reason': payment_refuse_reason,
            'payment_method_details': payment_method_details,
            
            # Parcelamento
            'installments_qty': installments_qty,
            'installments_value': installments_value,
            'installments_interest': installments_interest,
            
            # Adquirente
            'acquirer_code': acquirer_code,
            'acquirer_message': acquirer_message,
            'acquirer_name': acquirer_name,
            'acquirer_nsu': acquirer_nsu,
            'acquirer_tid': acquirer_tid,
            
            # Cliente
            'customer_email': customer_email,
            'customer_name': customer_name,
            'customer_doc': customer_doc,
            'customer_company_name': customer_company_name,
            'customer_phone_number': customer_phone_number,
            'customer_phone_local_code': customer_phone_local_code,
            'customer_address': customer_address,
            'customer_address_number': customer_address_number,
            'customer_address_comp': customer_address_comp,
            'customer_address_district': customer_address_district,
            'customer_city': customer_city,
            'customer_address_state': customer_address_state,
            'customer_address_state_full_name': customer_address_state_full_name,
            'customer_country': customer_country,
            'customer_address_zip_code': customer_address_zip_code,
            
            # Infraestrutura/Tracking
            'customer_ip': customer_ip,
            'customer_user_agent': customer_user_agent,
            'customer_city_lat_long': customer_city_lat_long,
            'infrastructure_host': infrastructure_host,
            'infrastructure_region': infrastructure_region,
            'infrastructure_ga_id': infrastructure_ga_id,
            'infrastructure_facebook_browser_id': infrastructure_facebook_browser_id,
            
            # UTMs
            'utm_source': utm_source,
            'utm_campaign': utm_campaign,
            'utm_medium': utm_medium,
            'utm_content': utm_content,
            'utm_term': utm_term,
            'utm_checkout_source': utm_checkout_source,
            'utm_source_original': utm_source_original,
            'utm_pptc': utm_pptc,
            
            # Envio
            'shipping_carrier': shipping_carrier,
            'shipping_service': shipping_service,
            'shipping_tracking': shipping_tracking,
            'shipping_value': shipping_value,
            'shipping_status': shipping_status,
            'shipping_delivery_time': shipping_delivery_time,
            'shipping_name': shipping_name,
            
            # Dados estruturados
            'affiliations': affiliations,
            
            # Backup completo (JSONB)
            'raw_webhook_data': webhook_data,
            
            # Platform
            'platform': 'guru'
        }
        
        logger.info(f"Webhook processado: {transaction_id} - Status: {status} - Produto: {product_name}")
        return processed_data
        
    except Exception as e:
        logger.error(f"Erro ao processar webhook da Guru: {str(e)}")
        raise

def process_hotmart_webhook(webhook_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """
    Processa webhook da Hotmart (estrutura a ser implementada quando necessário)
    """
    # TODO: Implementar quando tiver exemplo de webhook da Hotmart
    logger.info("Processamento de webhook da Hotmart ainda não implementado")
    
    # Estrutura básica para não quebrar
    return {
        'transaction_id': webhook_data.get('transaction', 'unknown'),
        'user_id': user_id,
        'status': 'pending',
        'platform': 'hotmart',
        'raw_webhook_data': webhook_data
    }

def parse_date(date_string: str) -> datetime:
    """
    Converte string de data ISO para datetime
    """
    if not date_string:
        return None
    
    try:
        # Remove 'Z' e converte para datetime
        if date_string.endswith('Z'):
            date_string = date_string[:-1]
        
        # Tentar múltiplos formatos
        formats = [
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%d %H:%M:%S'
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_string, fmt)
            except ValueError:
                continue
        
        # Se nenhum formato funcionou, tentar isoformat
        return datetime.fromisoformat(date_string)
        
    except Exception as e:
        logger.warning(f"Erro ao converter data {date_string}: {str(e)}")
        return None

def determine_product_type(is_order_bump: bool, product_name: str) -> str:
    """
    Determina o tipo do produto baseado nos dados
    """
    if is_order_bump:
        return 'order_bump'
    
    # Lógica para identificar upsells baseado no nome
    product_lower = product_name.lower() if product_name else ''
    
    if any(keyword in product_lower for keyword in ['upsell', 'upgrade', 'premium', 'vip']):
        return 'upsell'
    
    if any(keyword in product_lower for keyword in ['estendido', 'gravação', 'recording', 'replay']):
        return 'upsell'  # Gravação é considerada upsell
    
    return 'frontend'

def validate_webhook_data(webhook_data: Dict[str, Any]) -> bool:
    """
    Valida se o webhook contém os dados mínimos necessários
    """
    required_fields = ['id', 'status', 'product', 'payment']
    
    for field in required_fields:
        if field not in webhook_data:
            logger.error(f"Campo obrigatório ausente: {field}")
            return False
    
    return True