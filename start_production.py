#!/usr/bin/env python3
"""
Script de produção para executar FastAPI e Streamlit no Railway
"""

import subprocess
import multiprocessing
import time
import sys
import os

def run_fastapi():
    """Executa o servidor FastAPI para produção"""
    port = os.environ.get("PORT", "8000")
    subprocess.run([
        sys.executable, "-m", "uvicorn", 
        "main:app", 
        "--host", "0.0.0.0", 
        "--port", str(port),
        "--workers", "1"
    ])

def run_streamlit():
    """Executa o Streamlit para produção"""
    # Aguardar FastAPI inicializar
    time.sleep(3)
    
    # Porta do Streamlit será PORT + 1
    fastapi_port = int(os.environ.get("PORT", "8000"))
    streamlit_port = fastapi_port + 1
    
    subprocess.run([
        sys.executable, "-m", "streamlit", 
        "run", "streamlit_app.py",
        "--server.port", str(streamlit_port),
        "--server.address", "0.0.0.0",
        "--server.headless", "true",
        "--server.enableCORS", "false",
        "--server.enableXsrfProtection", "false"
    ])

def main():
    """Função principal para produção"""
    print("🚀 Iniciando Funil Analytics em produção...")
    
    try:
        # Criar processos para FastAPI e Streamlit
        fastapi_process = multiprocessing.Process(target=run_fastapi)
        streamlit_process = multiprocessing.Process(target=run_streamlit)
        
        # Iniciar processos
        fastapi_process.start()
        streamlit_process.start()
        
        print("✅ Aplicação em produção iniciada!")
        
        # Aguardar processos
        fastapi_process.join()
        streamlit_process.join()
        
    except Exception as e:
        print(f"Erro na inicialização: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()