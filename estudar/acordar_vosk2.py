import pyaudio
import json
import os
import sys
from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)

if not os.path.exists("modelo_pt"):
    print("ERRO: Pasta 'modelo_pt' não encontrada.")
    sys.exit(1)

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 4096
MICROFONE_FIXO = 1

def main():
    print("Carregando o modelo Vosk... (Aguarde)")
    model = Model("modelo_pt")
    
    # ---------------------------------------------------------
    # O TRUQUE MÁGICO: Vocabulário restrito!
    # O Vosk só vai tentar reconhecer as palavras que estão aqui.
    # O "[unk]" serve para ele classificar ruídos desconhecidos.
    # ---------------------------------------------------------
    palavras_permitidas = '["adicionar", "remover", "consultar", "saldo", "estoque", "produto", "teclado", "mouse", "monitor", "um", "dois", "tres", "quatro", "cinco", "[unk]"]'
    
    # Passamos o vocabulário direto na criação do reconhecedor
    rec = KaldiRecognizer(model, RATE, palavras_permitidas)
    
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=FORMAT, 
        channels=CHANNELS, 
        rate=RATE, 
        input=True, 
        input_device_index=MICROFONE_FIXO,
        frames_per_buffer=CHUNK
    )
    stream.start_stream()

    print("\n>>> SISTEMA EAI_ESTOQUE (MODO SNIPER) ATIVO E OUVINDO!")

    try:
        while True:
            data = stream.read(CHUNK, exception_on_overflow=False)
            
            if rec.AcceptWaveform(data):
                resultado = json.loads(rec.Result())
                texto = resultado.get("text", "")
                
                # O Vosk retorna espaço em branco se ouviu algo fora do vocabulário
                if texto and texto != "[unk]":
                    print(" " * 80, end="\r") 
                    print(f"✅ Comando de Estoque: {texto}")
            else:
                parcial = json.loads(rec.PartialResult())
                texto_parcial = parcial.get("partial", "")
                if texto_parcial and texto_parcial != "[unk]":
                    print(f"Focando: {texto_parcial}" + " " * 10, end="\r")

    except KeyboardInterrupt:
        print("\nEncerrando o Eai_estoque...")
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()

if __name__ == "__main__":
    main()
