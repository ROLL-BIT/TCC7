import ollama
import numpy as np
import soundfile as sf
from kokoro import KPipeline
import os
import sounddevice as sd

# =============================
# Inicialização
# =============================
print("🤖 Assistente iniciado (Qwen + Kokoro | modo rápido)")
print("Digite 'sair' para encerrar.\n")

pipeline = KPipeline(lang_code="p")  # português
voice = "pf_dora"
sample_rate = 16000  # MAIS LEVE PARA PC FRACO

# =============================
# Loop principal
# =============================
while True:
    user_input = input("Você: ")

    if user_input.lower() in ["sair", "exit", "quit"]:
        print("Encerrando assistente. 👋")
        break

    # -----------------------------
    # QWEN (Ollama com STREAMING)
    # -----------------------------
    response = ollama.chat(
        model="qwen2.5:0.5b",
        stream=True,
        messages=[
            {
                "role": "system",
                "content": (
                    "Responda em português, de forma direta, curta "
                    "e objetiva. No máximo 2 frases."
                )
            },
            {"role": "user", "content": user_input}
        ]
    )

    print("\nAssistente:", end=" ", flush=True)

    resposta_parcial = ""
    audio_chunks = []

    for chunk in response:
        if "message" in chunk:
            token = chunk["message"]["content"]
            resposta_parcial += token
            print(token, end="", flush=True)

            # 🔥 Fala assim que fechar uma frase
            if token.endswith((".", "!", "?")):
                for tts_chunk in pipeline(resposta_parcial, voice=voice):
                    if hasattr(tts_chunk, "output") and hasattr(tts_chunk.output, "audio"):
                        audio_chunks.append(
                            tts_chunk.output.audio.cpu().numpy()
                        )
                resposta_parcial = ""

    print("\n")

    # -----------------------------
    # Finaliza áudio
    # -----------------------------
    if audio_chunks:
        audio_final = np.concatenate(audio_chunks).astype(np.float32)
        #sf.write("resposta.wav", audio_final, sample_rate)
        #os.system("start resposta.wav")
        sd.play(audio_final, sample_rate)
        sd.wait()
    else:
        print("⚠️ Não foi possível gerar áudio.")
