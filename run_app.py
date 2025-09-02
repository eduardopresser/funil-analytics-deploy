#!/usr/bin/env python3
"""
Script para executar tanto o FastAPI (backend) quanto o Streamlit (frontend)
simultaneamente usando multiprocessing
"""

import subprocess
import multiprocessing
import time
import sys
import os

def run_fastapi():
    """Executa o servidor FastAPI"""
    print("🚀 Iniciando FastAPI na porta 8000...")
    subprocess.run([
        sys.executable, "-m", "uvicorn", 
        "main:app", 
        "--host", "0.0.0.0", 
        "--port", "8000",
        "--reload"
    ])

def run_streamlit():
    """Executa o Streamlit"""
    print("🎨 Iniciando Streamlit na porta 8501...")
    # Aguardar FastAPI inicializar
    time.sleep(3)
    subprocess.run([
        sys.executable, "-m", "streamlit", 
        "run", "streamlit_app.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0"
    ])

def main():
    """Função principal que inicia ambos os serviços"""
    print("🔥 Iniciando Funil Analytics...")
    print("=" * 50)
    
    # Verificar se os arquivos existem
    required_files = ['main.py', 'streamlit_app.py', 'database.py', 'webhook_processor.py', 'metrics_calculator.py']
    for file in required_files:
        if not os.path.exists(file):
            print(f"❌ Arquivo não encontrado: {file}")
            return
    
    try:
        # Criar processos para FastAPI e Streamlit
        fastapi_process = multiprocessing.Process(target=run_fastapi)
        streamlit_process = multiprocessing.Process(target=run_streamlit)
        
        # Iniciar processos
        fastapi_process.start()
        streamlit_process.start()
        
        print("\n✅ Aplicação iniciada com sucesso!")
        print("📡 FastAPI: http://localhost:8000")
        print("🖥️  Streamlit: http://localhost:8501")
        print("\n⚠️  Para parar a aplicação, pressione Ctrl+C\n")
        
        # Aguardar processos
        fastapi_process.join()
        streamlit_process.join()
        
    except KeyboardInterrupt:
        print("\n🛑 Parando aplicação...")
        fastapi_process.terminate()
        streamlit_process.terminate()
        print("✅ Aplicação finalizada")

if __name__ == "__main__":
    main()