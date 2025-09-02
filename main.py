from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import uvicorn
import os
from datetime import datetime
from webhook_processor import process_guru_webhook, process_hotmart_webhook
from database import save_transaction, get_database_connection, init_database
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Funil Analytics API", version="1.0.0")

# Tentar inicializar banco com variáveis de ambiente
try:
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_KEY')
    
    if supabase_url and supabase_key:
        init_database(supabase_url, supabase_key)
        logger.info("Banco de dados inicializado via variáveis de ambiente")
    else:
        logger.warning("Variáveis de ambiente SUPABASE_URL/SUPABASE_KEY não encontradas")
        logger.warning("Configure-as ou use o Streamlit para conectar ao banco")
except Exception as e:
    logger.warning(f"Não foi possível inicializar banco automaticamente: {e}")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class WebhookResponse(BaseModel):
    status: str
    message: str
    transaction_id: str = None

@app.get("/")
async def root():
    return {
        "message": "Funil Analytics API", 
        "version": "1.0.0",
        "endpoints": {
            "guru_webhook": "/webhook/guru/{user_id}",
            "hotmart_webhook": "/webhook/hotmart/{user_id}",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/webhook/guru/{user_id}")
async def receive_guru_webhook(user_id: str, request: Request):
    try:
        # Receber dados do webhook
        webhook_data = await request.json()
        logger.info(f"Webhook recebido da Guru para usuário {user_id}")
        
        # Processar dados do webhook
        processed_data = process_guru_webhook(webhook_data, user_id)
        
        # Salvar no banco de dados
        result = await save_transaction(processed_data)
        
        if result:
            return WebhookResponse(
                status="success",
                message="Transação processada com sucesso",
                transaction_id=processed_data['transaction_id']
            )
        else:
            raise HTTPException(status_code=500, detail="Erro ao salvar transação")
            
    except Exception as e:
        logger.error(f"Erro ao processar webhook da Guru: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Erro no processamento: {str(e)}")

@app.post("/webhook/hotmart/{user_id}")
async def receive_hotmart_webhook(user_id: str, request: Request):
    try:
        # Receber dados do webhook
        webhook_data = await request.json()
        logger.info(f"Webhook recebido da Hotmart para usuário {user_id}")
        
        # Processar dados do webhook (implementar depois)
        processed_data = process_hotmart_webhook(webhook_data, user_id)
        
        # Salvar no banco de dados
        result = await save_transaction(processed_data)
        
        if result:
            return WebhookResponse(
                status="success", 
                message="Transação processada com sucesso",
                transaction_id=processed_data['transaction_id']
            )
        else:
            raise HTTPException(status_code=500, detail="Erro ao salvar transação")
            
    except Exception as e:
        logger.error(f"Erro ao processar webhook da Hotmart: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Erro no processamento: {str(e)}")

@app.get("/test/webhook/guru/{user_id}")
async def test_guru_webhook(user_id: str):
    """Endpoint para testar processamento com dados fictícios"""
    test_data = {
        "id": "test_transaction_123",
        "status": "approved",
        "product": {
            "marketplace_id": "1755722740",
            "name": "Produto Teste"
        },
        "payment": {
            "gross": 100,
            "net": 95,
            "method": "credit_card"
        },
        "contact": {
            "email": "teste@teste.com",
            "name": "Cliente Teste"
        },
        "dates": {
            "created_at": datetime.now().isoformat(),
            "confirmed_at": datetime.now().isoformat()
        },
        "source": {
            "utm_source": "facebook",
            "utm_campaign": "teste_campaign"
        }
    }
    
    try:
        processed_data = process_guru_webhook(test_data, user_id)
        result = await save_transaction(processed_data)
        
        return {
            "status": "success",
            "message": "Teste realizado com sucesso", 
            "data": processed_data
        }
    except Exception as e:
        logger.error(f"Erro no teste: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Erro no teste: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)