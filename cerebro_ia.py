# ==============================================================================
# 1. IMPORTAÇÕES E CONFIGURAÇÕES INICIAIS
# ==============================================================================
import sys
import codecs

# Força o terminal do Windows a aceitar acentos (UTF-8)
sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())

import time
import json
import socket
import sqlite3
import threading 
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from agno.agent import Agent
from agno.tools import tool
from agno.models.groq import Groq

load_dotenv()

# ==============================================================================
# CONFIGURAÇÃO DE REDE E BANCO DE DADOS
# ==============================================================================
UDP_IP = "127.0.0.1"
PORTA_VOZ = 5006  
PORTA_ESCUTA_CEREBRO = 5011

sock_saida = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_entrada = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_entrada.bind((UDP_IP, PORTA_ESCUTA_CEREBRO))

base_dir = Path(__file__).parent.resolve()
dados_folder = base_dir / "dados"
dados_folder.mkdir(parents=True, exist_ok=True)

db_memoria_path = dados_folder / "memoria_robotica.db"

conn_memoria = sqlite3.connect(db_memoria_path, check_same_thread=False)
cursor_memoria = conn_memoria.cursor()

cursor_memoria.execute('''
    CREATE TABLE IF NOT EXISTS historico_conversas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data_hora TEXT,
        nome_pessoa TEXT, 
        pergunta TEXT,
        resposta TEXT
    )
''')
try:
    cursor_memoria.execute("ALTER TABLE historico_conversas ADD COLUMN nome_pessoa TEXT DEFAULT 'Desconhecido'")
except sqlite3.OperationalError:
    pass 
conn_memoria.commit()

# ==============================================================================
# 2. FUNÇÕES AUXILIARES
# ==============================================================================

def enviar_para_fala(resposta: str):
    try:
        print(f"\n[IA RESPONDE]: {resposta}")
        sock_saida.sendto(resposta.encode('utf-8'), (UDP_IP, PORTA_VOZ))
    except Exception as e:
        pass

def entrada():
    try:
        dados, _ = sock_entrada.recvfrom(4096)
        pacote = json.loads(dados.decode('utf-8'))
        return pacote.get("texto", ""), pacote.get("nome", "Desconhecido")
    except Exception:
        return None, None

def salvar_memoria_em_background(data_hora, nome_pessoa, pergunta, resposta):
    try:
        conn_bg = sqlite3.connect(db_memoria_path, timeout=5)
        cursor_bg = conn_bg.cursor()
        cursor_bg.execute(
            "INSERT INTO historico_conversas (data_hora, nome_pessoa, pergunta, resposta) VALUES (?, ?, ?, ?)", 
            (data_hora, nome_pessoa, pergunta, resposta)
        )
        conn_bg.commit()
        conn_bg.close()
    except Exception as e:
        print(f"[ERRO DE MEMÓRIA BACKGROUND]: {e}")

# ==============================================================================
# 3. FERRAMENTAS DO AGENTE (MEMÓRIA PROFUNDA, VISÃO E EXCLUSÃO)
# ==============================================================================

@tool
def buscar_conversas_antigas(assunto_ou_palavra_chave: str) -> str:
    """
    Use SEMPRE para buscar fatos pessoais, datas, ou informações que o humano te contou no passado.
    Exemplo de gatilho: 'Qual meu aniversário?', 'O que eu gosto?', 'Lembra do que falamos?'
    """
    try:
        query = f"%{assunto_ou_palavra_chave}%"
        cursor_memoria.execute(
            "SELECT data_hora, nome_pessoa, pergunta, resposta FROM historico_conversas WHERE pergunta LIKE ? OR resposta LIKE ? ORDER BY id DESC LIMIT 10", 
            (query, query)
        )
        resultados = cursor_memoria.fetchall()
        if not resultados: return "Nenhuma memória de conversa antiga encontrada sobre este assunto."
        
        memoria_formatada = "Memórias de Longo Prazo Encontradas:\n"
        for r in resultados:
            memoria_formatada += f"Em [{r[0]}] {r[1]} te disse: '{r[2]}' | E você respondeu: '{r[3]}'\n"
            
        return memoria_formatada
    except Exception as e:
        return f"Erro: {e}"

@tool
def consultar_quem_estava_na_camera(nome_pessoa: str = "", data_ou_hora: str = "", limite: str = "5") -> str:
    """Use para responder quem o robô viu, quando viu alguém, ou se viu alguém ontem/hoje."""
    try:
        db_visao_path = base_dir / "rastreamento_alvos.db" 
        if not db_visao_path.exists(): return "Banco visual não encontrado."

        conn_visao = sqlite3.connect(db_visao_path)
        cursor_visao = conn_visao.cursor()
        
        query = "SELECT nome, data_hora FROM historico_deteccoes WHERE 1=1"
        params = []
        if nome_pessoa:
            query += " AND nome LIKE ?"
            params.append(f"%{nome_pessoa}%")
        if data_ou_hora:
            query += " AND data_hora LIKE ?"
            params.append(f"%{data_ou_hora}%")
            
        limite_int = int(limite)
        query += f" ORDER BY id DESC LIMIT {limite_int}"
        
        cursor_visao.execute(query, params)
        resultados = cursor_visao.fetchall()
        conn_visao.close()

        if not resultados: return "Não encontrei nenhum registro visual."
        relatorio = "Registros visuais encontrados:\n"
        for r in resultados: relatorio += f"- A câmera viu '{r[0]}' na data e hora [{r[1]}]\n"
        return relatorio
    except Exception as e:
        return f"Erro ao consultar o banco visual: {e}"

@tool
def memorizar_novo_rosto(nome_da_pessoa: str) -> str:
    """Use APENAS quando a pessoa na câmera for 'Desconhecido' e ela te disser o nome."""
    try:
        sock_comando = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        pacote = json.dumps({"comando": "aprender", "nome": nome_da_pessoa})
        sock_comando.sendto(pacote.encode('utf-8'), (UDP_IP, 5012)) 
        return f"Sinal de captura enviado. O rosto de {nome_da_pessoa} foi gravado."
    except Exception as e:
        return f"Erro ao enviar comando para a câmera: {e}"

@tool
def esquecer_rosto(nome_da_pessoa: str) -> str:
    """Use APENAS quando o humano pedir para ESQUECER, APAGAR ou DELETAR o rosto."""
    try:
        sock_comando = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        pacote = json.dumps({"comando": "esquecer", "nome": nome_da_pessoa})
        sock_comando.sendto(pacote.encode('utf-8'), (UDP_IP, 5012))
        return f"Comando enviado. A biometria de {nome_da_pessoa} foi apagada."
    except Exception as e:
        return f"Erro ao enviar comando para a câmera: {e}"

# ==============================================================================
# 4. CONFIGURAÇÃO DO AGENTE (CÉREBRO INTELIGENTE E CONVERSACIONAL)
# ==============================================================================

modelo = Groq(id="llama-3.3-70b-versatile")

agent = Agent(
    name="Robo_IA",
    model=modelo,
    tools=[buscar_conversas_antigas, consultar_quem_estava_na_camera, memorizar_novo_rosto, esquecer_rosto], 
    
    instructions=[
        "Você é a Inteligência Artificial central de um robô avançado, simpático e extremamente inteligente.",
        "Mantenha um tom de conversa natural, fluido e humano.",
        "REGRA DE APRENDIZAGEM: Se a variável [Pessoa na câmera agora] for 'Desconhecido', pergunte o nome e use IMEDIATAMENTE a ferramenta 'memorizar_novo_rosto'.",
        "REGRA 1: Você JÁ SABE quem está na sua frente lendo a variável [Pessoa na câmera agora].",
        "REGRA 2 (MEMÓRIA PROFUNDA): Se o humano te perguntar sobre fatos do passado dele (como 'qual meu aniversário?', 'qual meu carro?', 'o que eu te disse ontem?'), você DEVE usar a ferramenta 'buscar_conversas_antigas' para pesquisar no seu banco de dados antes de responder.",
        "REGRA 3: NUNCA use a ferramenta 'buscar_conversas_antigas' para responder a saudações simples, agradecimentos ou despedidas (como 'olá', 'obrigado', 'tchau'). Responda a essas interações de forma natural.",
        "REGRA 4: Se o humano pedir para ESQUECER alguém, use 'esquecer_rosto' e confirme.",
        "REGRA 5: NUNCA escreva códigos, tags XML ou nomes de ferramentas no texto falado.",
        "Responda de forma curta e direta.",
        "Nunca use formatação markdown. Seja conversacional."
    ]
)

# ==============================================================================
# 5. LOOP PRINCIPAL DE EXECUÇÃO
# ==============================================================================

def IA0():
    print("=======================================================")
    print("[CÉREBRO IA] Llama 3.3 (70B) Ativado. (Modo Ultra-Rápido ON)")
    print("=======================================================")

    while True:
        comando, pessoa_atual = entrada()

        if comando:
            print(f"\n[{pessoa_atual} FALOU]: '{comando}'")
            
            data_atual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            try:
                cursor_memoria.execute("SELECT nome_pessoa, pergunta, resposta FROM historico_conversas ORDER BY id DESC LIMIT 5")
                ultimas_conversas = cursor_memoria.fetchall()
                ultimas_conversas.reverse() 
            except sqlite3.OperationalError:
                ultimas_conversas = []

            contexto_memoria = ""
            for conv in ultimas_conversas:
                contexto_memoria += f"{conv[0]} disse: {conv[1]}\nRobô respondeu: {conv[2]}\n\n"

            prompt_final = f"[MEMÓRIA RECENTE DO BATE-PAPO]\n{contexto_memoria}[DADOS ATUAIS] Data/Hora: {data_atual} | Pessoa na câmera agora: {pessoa_atual}\n\nO humano {pessoa_atual} acabou de dizer: '{comando}'\nSua resposta natural:"

            try:
                resposta_obj = agent.run(prompt_final)

                if resposta_obj and resposta_obj.content:
                    resposta_texto = str(resposta_obj.content).strip()
                    
                    if "tool_use_failed" in resposta_texto or "\"error\":" in resposta_texto or "<consultar_" in resposta_texto or "<buscar_" in resposta_texto or "<memorizar_" in resposta_texto or "<esquecer_" in resposta_texto or "{" in resposta_texto:
                        print(f"[BLOQUEADO PELO ESCUDO]: {resposta_texto}")
                        enviar_para_fala("Desculpe, a minha memória sobre isso está um pouco fragmentada agora. Podes tentar perguntar de outra forma?")
                    else:
                        enviar_para_fala(resposta_texto)
                        
                        thread_salvamento = threading.Thread(
                            target=salvar_memoria_em_background, 
                            args=(data_atual, pessoa_atual, comando, resposta_texto)
                        )
                        thread_salvamento.start()

                else:
                    enviar_para_fala("Me perdi nos meus pensamentos.")
            except Exception as e:
                print(f"[ERRO GERAL]: {e}")
                enviar_para_fala("Conexão neural perdida.")

if __name__ == "__main__":
    try:
        IA0()
    except KeyboardInterrupt:
        conn_memoria.close()
