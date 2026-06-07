import pyaudio
import json
import sys
import os
from vosk import Model, KaldiRecognizer, SetLogLevel

# Desativa logs excessivos do Vosk no terminal
SetLogLevel(-1)

# Verifica se a pasta do modelo existe
if not os.path.exists("modelo_pt"):
    print("ERRO: A pasta 'modelo_pt' não foi encontrada!")
    print("Por favor, baixe o modelo e extraia na mesma pasta deste script.")
    sys.exit(1)

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 4096

def escolher_microfone(audio):
    print("\n--- SELECIONE SEU MICROFONE (VOSK) ---")
    dispositivos_validos = []
    
    for i in range(audio.get_device_count()):
        info = audio.get_device_info_by_index(i)
        if info.get('maxInputChannels') > 0:
            print(f"[{i}] {info.get('name')}")
            dispositivos_validos.append(i)
            
    while True:
        try:
            escolha = int(input("\nDigite o número do microfone que deseja usar: "))
            if escolha in dispositivos_validos:
                return escolha
            print("Número inválido. Tente novamente.")
        except ValueError:
            print("Por favor, digite apenas o número.")

def main():
    print("Carregando o modelo Vosk... (Isso leva uns segundos)")
    model = Model("modelo_pt")
    rec = KaldiRecognizer(model, RATE)
    
    audio = pyaudio.PyAudio()
    mic_index = escolher_microfone(audio)
    
    # Abre o microfone escolhido explicitamente
    stream = audio.open(
        format=FORMAT, 
        channels=CHANNELS, 
        rate=RATE, 
        input=True, 
        input_device_index=mic_index,
        frames_per_buffer=CHUNK
    )
    stream.start_stream()

    print("\n>>> SISTEMA EAI_ESTOQUE (VOSK OFFLINE) PRONTO. Pode falar!")

    try:
        while True:
            data = stream.read(CHUNK, exception_on_overflow=False)
            
            # O Vosk analisa o áudio localmente
            if rec.AcceptWaveform(data):
                resultado = json.loads(rec.Result())
                texto = resultado.get("text", "")
                if texto:
                    print(" " * 80, end="\r") # Limpa a linha
                    print(f"✅ Comando Registrado: {texto}")
            else:
                parcial = json.loads(rec.PartialResult())
                texto_parcial = parcial.get("partial", "")
                if texto_parcial:
                    print(f"Ouvindo: {texto_parcial}" + " " * 10, end="\r")

    except KeyboardInterrupt:
        print("\nEncerrando o sistema...")
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()

if __name__ == "__main__":
    main()
