#!/usr/bin/env python3
"""
Script para testar o envio de webhooks simulados para a aplicação
Útil para testar a aplicação sem depender de transações reais
"""

import requests
import json
import time
from datetime import datetime, timedelta
import random

# Configuração
API_BASE_URL = "http://localhost:8000"
USER_ID = "test_user_123"

def generate_test_webhook(status="approved", product_id="1755722740", is_order_bump=False):
    """Gera webhook de teste baseado na estrutura real da Guru"""
    
    transaction_id = f"test_{int(time.time())}_{random.randint(1000, 9999)}"
    
    # Data base (últimos 30 dias)
    base_date = datetime.now() - timedelta(days=random.randint(0, 30))
    
    webhook_data = {
        "id": transaction_id,
        "status": status,
        "webhook_type": "transaction",
        "type": "producer",
        "is_order_bump": 1 if is_order_bump else 0,
        "is_reissue": 0,
        "dates": {
            "created_at": base_date.isoformat() + "Z",
            "ordered_at": base_date.isoformat() + "Z",
            "confirmed_at": (base_date + timedelta(minutes=2)).isoformat() + "Z" if status == "approved" else None,
            "canceled_at": (base_date + timedelta(hours=1)).isoformat() + "Z" if status == "canceled" else None,
            "expires_at": None,
            "unavailable_until": None,
            "updated_at": datetime.now().isoformat() + "Z",
            "warranty_until": None
        },
        "product": {
            "id": product_id,
            "marketplace_id": product_id,
            "marketplace_name": "pagarme2",
            "name": get_product_name(product_id),
            "internal_id": f"internal_{product_id}",
            "image_url": "https://example.com/image.png",
            "offer": {
                "id": "offer_123",
                "name": "Oferta Teste"
            },
            "producer": {
                "marketplace_id": "1733249618",
                "name": "Empresa Teste Ltda",
                "contact_email": ""
            },
            "qty": 1,
            "total_value": 42 if product_id == "1755722740" else 97,
            "type": "product",
            "unit_value": 42 if product_id == "1755722740" else 97
        },
        "payment": {
            "gross": 42 if product_id == "1755722740" else 97,
            "net": 39.48 if product_id == "1755722740" else 91.53,
            "affiliate_value": 2.1,
            "currency": "BRL",
            "method": random.choice(["pix", "credit_card", "boleto"]),
            "installments": {
                "value": 42 if product_id == "1755722740" else 97,
                "qty": 1,
                "interest": 0
            },
            "marketplace_id": f"payment_{transaction_id}",
            "marketplace_name": "pagarme2",
            "marketplace_value": 0.42,
            "tax": {"value": 0, "rate": 0},
            "total": 42 if product_id == "1755722740" else 97,
            "discount_value": 0,
            "coupon": None,
            "refund_reason": "",
            "refuse_reason": ""
        },
        "contact": {
            "id": f"contact_{random.randint(10000, 99999)}",
            "name": random.choice(["João Silva", "Maria Santos", "Pedro Costa", "Ana Oliveira"]),
            "email": f"cliente{random.randint(100, 999)}@teste.com",
            "doc": f"{random.randint(10000000000, 99999999999)}",
            "phone_number": f"{random.randint(10000000, 99999999)}",
            "phone_local_code": "55",
            "company_name": "",
            "address": "Rua Teste",
            "address_number": str(random.randint(1, 999)),
            "address_comp": "",
            "address_district": "Centro",
            "address_city": "São Paulo",
            "address_state": "SP",
            "address_state_full_name": "São Paulo",
            "address_country": "BR",
            "address_zip_code": "01000000",
            "lead": []
        },
        "source": {
            "source": f"source_{random.randint(1000, 9999)}",
            "checkout_source": None,
            "utm_source": random.choice(["facebook", "google", "instagram", "youtube", None]),
            "utm_campaign": random.choice(["campanha_a", "campanha_b", "black_friday", None]),
            "utm_medium": random.choice(["cpc", "social", "email", None]),
            "utm_content": None,
            "utm_term": None,
            "pptc": []
        },
        "infrastructure": {
            "ip": "192.168.1.1",
            "city": "sao paulo",
            "region": "sp", 
            "country": "BR",
            "host": "clkdmg.site",
            "user_agent": "Mozilla/5.0 Test",
            "city_lat_long": "-23.555771,-46.639557",
            "ga_id": "",
            "facebook_browser_id": ""
        },
        "affiliations": [],
        "contracts": [],
        "ecommerces": [],
        "invoice": [],
        "items": [],
        "last_transaction": [],
        "subscription": [],
        "extras": {
            "accepted_terms_url": 0,
            "accepted_privacy_policy_url": 0
        },
        "self_attribution": None,
        "shipment": {
            "carrier": "",
            "service": "",
            "tracking": "",
            "value": 0,
            "status": "",
            "delivery_time": ""
        },
        "shipping": {
            "name": " - ",
            "value": 0
        }
    }
    
    return webhook_data

def get_product_name(product_id):
    """Retorna nome do produto baseado no ID"""
    products = {
        "1755722740": "Desafio Corpo Potente 2.0",
        "1755722777": "Desafio Corpo Potente 2.0 - Estendido",
        "1755722750": "Order Bump - Nutrição Especial",
        "1755722760": "Upsell - Treinos Avançados"
    }
    return products.get(product_id, f"Produto {product_id}")

def send_test_webhook(webhook_data):
    """Envia webhook de teste para a API"""
    url = f"{API_BASE_URL}/webhook/guru/{USER_ID}"
    
    try:
        response = requests.post(url, json=webhook_data)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Erro ao enviar webhook: {e}")
        return False

def generate_test_scenario():
    """Gera cenário de teste com múltiplos produtos"""
    print("🧪 Gerando cenário de teste...")
    
    # Frontend sales (aprovadas)
    for i in range(10):
        webhook = generate_test_webhook(
            status="approved",
            product_id="1755722740",  # Frontend
            is_order_bump=False
        )
        success = send_test_webhook(webhook)
        print(f"Frontend sale {i+1}: {'✅' if success else '❌'}")
        time.sleep(0.5)
    
    # Order bump sales
    for i in range(6):
        webhook = generate_test_webhook(
            status="approved", 
            product_id="1755722750",  # Order bump
            is_order_bump=True
        )
        success = send_test_webhook(webhook)
        print(f"Order bump {i+1}: {'✅' if success else '❌'}")
        time.sleep(0.5)
    
    # Upsell sales (gravação)
    for i in range(3):
        webhook = generate_test_webhook(
            status="approved",
            product_id="1755722777",  # Upsell/Gravação
            is_order_bump=False
        )
        success = send_test_webhook(webhook)
        print(f"Upsell {i+1}: {'✅' if success else '❌'}")
        time.sleep(0.5)
    
    # Algumas vendas canceladas
    for i in range(2):
        webhook = generate_test_webhook(
            status="canceled",
            product_id="1755722740",  # Frontend cancelado
            is_order_bump=False
        )
        success = send_test_webhook(webhook)
        print(f"Cancelamento {i+1}: {'✅' if success else '❌'}")
        time.sleep(0.5)
    
    print("\n✅ Cenário de teste gerado!")
    print(f"📊 Acesse http://localhost:8501 para ver o dashboard")
    print(f"🔧 User ID de teste: {USER_ID}")

if __name__ == "__main__":
    print("🧪 Teste de Webhooks - Funil Analytics")
    print("=" * 50)
    
    # Verificar se API está rodando
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            print("✅ API está rodando")
            generate_test_scenario()
        else:
            print("❌ API não está respondendo")
    except Exception as e:
        print(f"❌ Erro ao conectar com API: {e}")
        print("💡 Certifique-se de que a aplicação está rodando com: python run_app.py")