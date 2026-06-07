import ollama
import numpy as np
import soundfile as sf
from kokoro import KPipeline
import os
import sounddevice as sd

# =============================
# Função para melhorar o texto do TTS
# =============================
def melhorar_texto_tts(texto):
    texto = texto.strip()

    # garante pontuação final
    if not texto.endswith((".", "!", "?")):
        texto += "."

    # pausas naturais
    texto = texto.replace(",", ", ")
    texto = texto.replace(".", ". ")

    # leve emoção (sem exagero)
    texto = texto.replace("sim", "sim!")
    texto = texto.replace("claro", "claro!")
    texto = texto.replace("ok", "ok!")

    return texto


# =============================
# Inicialização
# =============================
print("🤖 Assistente iniciado (Qwen + Kokoro | rápido e natural)")
print("Digite 'sair' para encerrar.\n")

pipeline = KPipeline(lang_code="p")  # português
voice = "pf_dora"        # voz mais estável
sample_rate = 22050      # MELHOR naturalidade
TAMANHO_MIN_FALA = 60    # evita frases muito curtas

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
                    "Responda em português, de forma natural, clara "
                    "e objetiva. No máximo 2 frases."
                )
            },
            {"role": "user", "content": user_input}
        ]
    )

    print("\nAssistente:", end=" ", flush=True)

    resposta_buffer = ""
    audio_chunks = []

    for chunk in response:
        if "message" in chunk:
            token = chunk["message"]["content"]
            resposta_buffer += token
            print(token, end="", flush=True)

            # 🔊 fala apenas quando tiver uma frase razoável
            if (
                len(resposta_buffer) >= TAMANHO_MIN_FALA
                and token.endswith((".", "!", "?"))
            ):
                fala = melhorar_texto_tts(resposta_buffer)

                for tts_chunk in pipeline(fala, voice=voice):
                    if hasattr(tts_chunk, "output") and hasattr(tts_chunk.output, "audio"):
                        audio_chunks.append(
                            tts_chunk.output.audio.cpu().numpy()
                        )

                resposta_buffer = ""

    print("\n")

    # -----------------------------
    # Fala o resto (se sobrar)
    # -----------------------------
    if resposta_buffer.strip():
        fala = melhorar_texto_tts(resposta_buffer)
        for tts_chunk in pipeline(fala, voice=voice):
            if hasattr(tts_chunk, "output") and hasattr(tts_chunk.output, "audio"):
                audio_chunks.append(
                    tts_chunk.output.audio.cpu().numpy()
                )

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
