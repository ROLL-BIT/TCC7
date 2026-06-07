# ==============================================================================
# IMPORTAÇÕES
# ==============================================================================
import sys
import codecs

# Força o terminal do Windows a aceitar acentos (UTF-8)
sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())

import os
import pyaudio
import struct
import wave
import time
import numpy as np
import io
import socket
import json
import threading
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# ==============================================================================
# CONFIGURAÇÕES DE REDE (UDP) E VARIÁVEIS GLOBAIS
# ==============================================================================
UDP_IP = "127.0.0.1"
UDP_PORT_VOZ = 5006         
UDP_PORT_VISAO = 5009       
UDP_PORT_STATUS_FALA = 5010 
UDP_PORT_CEREBRO = 5011     

pessoa_na_camera = "Desconhecido"
robo_falando = False

sock_envio = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ==============================================================================
# THREADS DE ESCUTA DE REDE (VISÃO E BOCA)
# ==============================================================================
def udp_thread_visao():
    global pessoa_na_camera
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT_VISAO))
    print(f"[REDE] Ouvindo a camera na porta {UDP_PORT_VISAO}...")
    while True:
        try:
            dados, _ = sock.recvfrom(1024)
            mensagem = json.loads(dados.decode('utf-8'))
            if "nome" in mensagem:
                pessoa_na_camera = mensagem["nome"]
        except Exception:
            pass

def udp_thread_status_fala():
    global robo_falando
    sock_fala = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_fala.bind((UDP_IP, UDP_PORT_STATUS_FALA))
    print(f"[REDE] Ouvindo status da voz na porta {UDP_PORT_STATUS_FALA}...")
    while True:
        try:
            dados, _ = sock_fala.recvfrom(1024)
            status = dados.decode('utf-8')
            if "INICIOU_FALA" in status:
                robo_falando = True
                print("\n[AUDIO] Robo falando. Modo Interrupcao ATIVADO.")
            elif "TERMINOU_FALA" in status:
                robo_falando = False
                print("\n[AUDIO] Robo em silencio. Microfone normal REATIVADO.")
        except Exception:
            pass

threading.Thread(target=udp_thread_visao, daemon=True).start()
threading.Thread(target=udp_thread_status_fala, daemon=True).start()

# ==============================================================================
# CONFIGURAÇÕES DA API GROQ E MICROFONE
# ==============================================================================
client = Groq()

RATE = 16000     
CHUNK = 512      
SILENCE_TIMEOUT = 0.8  

pa = pyaudio.PyAudio()
audio_stream = pa.open(
    rate=RATE,
    channels=1,
    format=pyaudio.paInt16,
    input=True,
    frames_per_buffer=CHUNK
)

# ==============================================================================
# CALIBRAÇÃO DE RUÍDO AMBIENTE E LIMITES DE INTERRUPÇÃO
# ==============================================================================
print("\n[SISTEMA] A calcular ruido de fundo (Fique em silencio por 2s)...")
frames_ruido = []
for _ in range(int(RATE / CHUNK * 2)):
    pcm = audio_stream.read(CHUNK, exception_on_overflow=False)
    pcm_values = struct.unpack_from("h" * CHUNK, pcm)
    frames_ruido.append(max(pcm_values))

# Limite normal
THRESHOLD = int(np.mean(frames_ruido) * 1.5)

# Limite de Interrupção Ajustado (2.5x o ruído normal - mais fácil de interromper)
THRESHOLD_GRITO = int(THRESHOLD * 2.5) 

print(f"[SISTEMA] Limite de conversa normal: {THRESHOLD}")
print(f"[SISTEMA] Limite de interrupcao (Voz Firme): {THRESHOLD_GRITO}")

def transcrever_e_enviar(frames, alvo_atual):
    start_time = time.time()
    
    wav_io = io.BytesIO()
    with wave.open(wav_io, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(pa.get_sample_size(pyaudio.paInt16))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))
    
    wav_io.name = "temp_audio.wav"
    wav_io.seek(0)
    
    try:
        transcription = client.audio.transcriptions.create(
            file=(wav_io.name, wav_io.read()),
            model="whisper-large-v3-turbo",
            language="pt",
            response_format="json",
            temperature=0.0,
        )
        
        texto = transcription.text.strip()
        elapsed = time.time() - start_time
        
        if texto:
            print(f"\n[VOCE ({elapsed:.1f}s)]: {texto}")
            pacote = json.dumps({"texto": texto, "nome": alvo_atual})
            sock_envio.sendto(pacote.encode('utf-8'), (UDP_IP, UDP_PORT_CEREBRO))
            
    except Exception as e:
        print(f"\n[ERRO] Falha ao transcrever: {e}")

# ==============================================================================
# LOOP PRINCIPAL
# ==============================================================================
print("\n=======================================================")
print("[MIC] MODO PROATIVO: Aguardando alguem aparecer e falar...")
print("=======================================================\n")

try:
    while True:
        pcm = audio_stream.read(CHUNK, exception_on_overflow=False)
        pcm_values = struct.unpack_from("h" * CHUNK, pcm)
        volume_atual = max(pcm_values)

        # ==========================================================
        # GATILHO 1: INTERRUPÇÃO (Robô se cala e limpa o ouvido)
        # ==========================================================
        if robo_falando and volume_atual > THRESHOLD_GRITO:
            print("\n[!] INTERRUPCAO: O robo foi mandado calar a boca! Descartando fala...")
            sock_envio.sendto("PARAR_FALA".encode('utf-8'), (UDP_IP, UDP_PORT_VOZ))
            
            # Pausa rápida para a voz do robô desligar fisicamente
            time.sleep(0.5) 
            
            # Lê o microfone no vazio por 1 segundo e joga fora (Limpa o eco da sua voz/ambiente)
            for _ in range(int(RATE / CHUNK * 1)):
                audio_stream.read(CHUNK, exception_on_overflow=False)
                
            print("[INFO] Ouvido limpo. Pronto para o proximo comando.")
            continue

        # ==========================================================
        # GATILHO 2: FALA NORMAL 
        # ==========================================================
        elif volume_atual > THRESHOLD and not robo_falando:
            alvo_atual = pessoa_na_camera
            frames = [pcm]
            silent_frames = 0
            
            print(f"\r[!] {alvo_atual} comecou a falar! A ouvir...  ", end="", flush=True)

            while True:
                pcm = audio_stream.read(CHUNK, exception_on_overflow=False)
                pcm_values = struct.unpack_from("h" * CHUNK, pcm)
                frames.append(pcm)

                if max(pcm_values) < THRESHOLD:
                    silent_frames += 1
                    if silent_frames > (SILENCE_TIMEOUT * RATE / CHUNK):
                        threading.Thread(target=transcrever_e_enviar, args=(frames, alvo_atual)).start()
                        break
                else:
                    silent_frames = 0

except KeyboardInterrupt:
    print("\n[INFO] A encerrar o sistema de audio...")
finally:
    audio_stream.close()
    pa.terminate()
