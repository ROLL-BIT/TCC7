import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

# ===== CONFIG =====
SAMPLE_RATE = 16000
DURATION = 5  # segundos
MODEL_SIZE = "small"  # tiny | base | small
LANGUAGE = "pt"

print("Carregando modelo...")
model = WhisperModel(
    MODEL_SIZE,
    device="cpu",
    compute_type="int8"  # MUITO mais rápido em CPU
)

input("Pressione ENTER para gravar...")

print("🎙️ Gravando...")
audio = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32"
)
sd.wait()

print("🧠 Transcrevendo...")

audio = np.squeeze(audio)

segments, info = model.transcribe(
    audio,
    language=LANGUAGE,
    beam_size=5
)

print("\n📝 Texto reconhecido:")
for segment in segments:
    print(segment.text)
