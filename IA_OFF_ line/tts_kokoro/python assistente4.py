import ollama
import numpy as np
import sounddevice as sd
from kokoro import KPipeline

# =============================
# Ajuste fino para TTS rápido
# =============================
def preparar_tts(texto):
    texto = texto.strip()

    if not texto.endswith((".", "!", "?")):
        texto += "."

    texto = texto.replace(",", ", ")
    texto = texto.replace(".", ". ")

    return texto


# =============================
# Inicialização
# =============================
print("🤖 Assistente iniciado (modo ULTRA RÁPIDO)")
print("Digite 'sair' para encerrar.\n")

pipeline = KPipeline(lang_code="p")  # pt-br
voice = "pf_dora"

sample_rate = 22050        # equilíbrio perfeito
MIN_TAMANHO_FALA = 80      # menos chamadas ao Kokoro = mais rápido

# =============================
# Loop principal
# =============================
while True:
    user_input = input("Você: ")

    if user_input.lower() in ["sair", "exit", "quit"]:
        print("Encerrando assistente. 👋")
        break

    response = ollama.chat(
        model="qwen2.5:0.5b",
        stream=True,
        messages=[
            {
                "role": "system",
                "content": (
                    "Responda em português, de forma clara, direta "
                    "e natural. No máximo 2 frases."
                )
            },
            {"role": "user", "content": user_input}
        ]
    )

    print("\nAssistente:", end=" ", flush=True)

    buffer_texto = ""
    audio_chunks = []

    for chunk in response:
        if "message" in chunk:
            token = chunk["message"]["content"]
            buffer_texto += token
            print(token, end="", flush=True)

            # ⚡ dispara TTS apenas quando compensa
            if (
                len(buffer_texto) >= MIN_TAMANHO_FALA
                and token.endswith((".", "!", "?"))
            ):
                fala = preparar_tts(buffer_texto)

                for tts in pipeline(fala, voice=voice):
                    if hasattr(tts, "output") and hasattr(tts.output, "audio"):
                        audio_chunks.append(
                            tts.output.audio.cpu().numpy()
                        )

                buffer_texto = ""

    print("\n")

    # fala o que sobrar
    if buffer_texto.strip():
        fala = preparar_tts(buffer_texto)
        for tts in pipeline(fala, voice=voice):
            if hasattr(tts, "output") and hasattr(tts.output, "audio"):
                audio_chunks.append(
                    tts.output.audio.cpu().numpy()
                )

    # =============================
    # PLAYBACK INSTANTÂNEO
    # =============================
    if audio_chunks:
        audio_final = np.concatenate(audio_chunks).astype(np.float32)
        sd.play(audio_final, sample_rate, blocking=False)
    else:
        print("⚠️ Kokoro não gerou áudio.")
