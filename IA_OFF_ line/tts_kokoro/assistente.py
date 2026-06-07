import ollama
import numpy as np
import soundfile as sf
from kokoro import KPipeline

# =============================
# Inicialização
# =============================
print("🤖 Assistente iniciado (Qwen + Kokoro)")
print("Digite 'sair' para encerrar.\n")

pipeline = KPipeline(lang_code="p")  # pt-br
voice = "pf_dora"
sample_rate = 22050

# =============================
# Loop principal
# =============================
while True:
    user_input = input("Você: ")

    if user_input.lower() in ["sair", "exit", "quit"]:
        print("Encerrando assistente. 👋")
        break

    # -----------------------------
    # QWEN (Ollama)
    # -----------------------------
    response = ollama.chat(
        model="qwen2.5:0.5b",
        messages=[
            {"role": "system", "content": "Responda em português de forma clara e curta."},
            {"role": "user", "content": user_input}
        ]
    )

    resposta = response["message"]["content"]
    print("\nAssistente:", resposta, "\n")

    # -----------------------------
    # KOKORO (TTS)
    # -----------------------------
    audio_chunks = []

    for chunk in pipeline(resposta, voice=voice):
        if hasattr(chunk, "output") and hasattr(chunk.output, "audio"):
            audio_chunks.append(chunk.output.audio.cpu().numpy())

    if audio_chunks:
        audio_final = np.concatenate(audio_chunks).astype(np.float32)
        sf.write("resposta.wav", audio_final, sample_rate)

        # toca o áudio no Windows
        import os
        os.system("start resposta.wav")
    else:
        print("⚠️ Não foi possível gerar áudio.")
