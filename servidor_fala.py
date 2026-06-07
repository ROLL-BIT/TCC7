# ==============================================================================
# IMPORTAÇÕES E CORREÇÃO DE ACENTUAÇÃO
# ==============================================================================
import sys
import codecs

# Força o terminal do Windows a aceitar acentos (UTF-8) corretamente
sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())

import socket
import pyttsx3
import pygame
import select
import os
from colorama import init, Fore, Style

init()

# ==============================================================================
# CONFIGURAÇÕES DE REDE E PYGAME
# ==============================================================================
UDP_IP = "127.0.0.1"
PORTA_ESCUTA = 5006  # Onde escuta textos do cérebro ou comando "PARAR_FALA"
PORTA_BOCA = 5007    # Onde avisa a interface gráfica
PORTA_MUTE = 5010    # Onde avisa o microfone para ficar surdo/ouvir

sock_escuta = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_escuta.bind((UDP_IP, PORTA_ESCUTA))
sock_aviso = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Inicializa o Mixer do Pygame para tocar o áudio de forma não bloqueante
pygame.mixer.init()

# ==============================================================================
# CONFIGURAÇÃO DO MOTOR DE VOZ OFFLINE (GERADOR)
# ==============================================================================
engine = pyttsx3.init()
engine.setProperty('rate', 170) 

voices = engine.getProperty('voices')
for voice in voices:
    if "brazil" in voice.name.lower() or "portuguese" in voice.name.lower():
        engine.setProperty('voice', voice.id)
        break

def avisar_status(mensagem):
    sock_aviso.sendto(mensagem.encode('utf-8'), (UDP_IP, PORTA_BOCA))
    sock_aviso.sendto(mensagem.encode('utf-8'), (UDP_IP, PORTA_MUTE))

# ==============================================================================
# LOOP PRINCIPAL (GERADOR + TOCADOR COM INTERRUPÇÃO ABSOLUTA)
# ==============================================================================
print(Fore.CYAN + "=======================================================")
print("[SERVIDOR DE VOZ] Iniciado. (Pygame + Pyttsx3 Interruptível)")
print("=======================================================" + Style.RESET_ALL)

ARQUIVO_TEMP = "temp_voz.wav"

while True:
    try:
        # Aguarda pacotes do cérebro
        dados, _ = sock_escuta.recvfrom(4096)
        pacote = dados.decode('utf-8')
        
        # Ignora comandos de parada perdidos quando ele já está em silêncio
        if pacote == "PARAR_FALA":
            continue
            
        texto = pacote
        if texto:
            print(Fore.CYAN + f"\n[FALANDO]: {texto}" + Style.RESET_ALL)
            
            # 1. Gera o arquivo de áudio ultra-rápido (Sem tocar)
            if os.path.exists(ARQUIVO_TEMP):
                try: os.remove(ARQUIVO_TEMP)
                except: pass
                
            engine.save_to_file(texto, ARQUIVO_TEMP)
            engine.runAndWait()
            
            # 2. Carrega no Pygame e dá o play
            som = pygame.mixer.Sound(ARQUIVO_TEMP)
            canal = pygame.mixer.find_channel()
            
            avisar_status("INICIOU_FALA")
            canal.play(som)
            
            # 3. Fica vigiando o som enquanto toca e checando se alguém mandou ele calar a boca
            while canal.get_busy():
                # O "select" olha para a porta UDP sem travar o loop (timeout de 0.05s)
                pronto_para_ler, _, _ = select.select([sock_escuta], [], [], 0.05)
                
                if pronto_para_ler:
                    dados_emergencia, _ = sock_escuta.recvfrom(4096)
                    comando = dados_emergencia.decode('utf-8')
                    
                    if comando == "PARAR_FALA":
                        print(Fore.YELLOW + "[!] INTERROMPIDO! Calando a boca e limpando a fila." + Style.RESET_ALL)
                        canal.stop() # Corta o áudio NA HORA
                        
                        # [NOVO]: Dá "descarga" na rede para jogar fora outras frases que o cérebro já tinha mandado
                        while True:
                            tem_lixo, _, _ = select.select([sock_escuta], [], [], 0.0)
                            if tem_lixo:
                                sock_escuta.recvfrom(4096)
                            else:
                                break
                        break # Sai do loop do while, finalizando a fala imediatamente
            
            # 4. Assim que acabar (naturalmente ou cortado), avisa a arquitetura
            avisar_status("TERMINOU_FALA")
            
    except Exception as e:
        print(Fore.RED + f"[ERRO NO SERVIDOR DE VOZ]: {e}" + Style.RESET_ALL)
