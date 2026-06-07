import asyncio
import websockets
import pyaudio
import json

API_KEY = "729ca09eac621fa3abdb02b188e3c1ce07e1c160"

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 4096

audio = pyaudio.PyAudio()

async def run():
    url = "wss://api.deepgram.com/v1/listen?model=nova-2&language=pt-BR&smart_format=true&encoding=linear16&sample_rate=16000&endpointing=500"
    
    headers = {
        "Authorization": f"Token {API_KEY}"
    }
    
    print(">>> Conectando ao servidor Deepgram...")
    
    async with websockets.connect(url, additional_headers=headers) as ws:
        print(">>> SISTEMA EAI_ESTOQUE PRONTO. Fale perto do microfone principal.")
        
        # input=True diz ao PyAudio para pegar o microfone padrão do Windows
        stream = audio.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)

        async def sender(ws, stream):
            try:
                while True:
                    data = await asyncio.to_thread(stream.read, CHUNK, exception_on_overflow=False)
                    await ws.send(data)
                    await asyncio.sleep(0.001)
            except Exception as e:
                print("Erro no envio:", e)

        async def receiver(ws):
            try:
                while True:
                    resposta = await ws.recv()
                    res = json.loads(resposta)
                    
                    alternativas = res.get("channel", {}).get("alternatives", [])
                    if alternativas:
                        transcript = alternativas[0].get("transcript", "")
                        # Se tiver qualquer texto, ele imprime!
                        if transcript:
                            print(f"🎙️ Comando: {transcript}")
                            
            except Exception as e:
                print("Erro no recebimento:", e)

        await asyncio.gather(sender(ws, stream), receiver(ws))

if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\nSistema encerrado.")
