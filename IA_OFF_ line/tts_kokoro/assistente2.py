import sounddevice as sd
import numpy as np
import queue
import sys
import requests
import torch
from faster_whisper import WhisperModel
from kokoro import KPipeline
from scipy.io.wavfile import write
import tempfile
import os

# ============ CONFIG ============
WHISPER_MODEL = "small"
LANGUAGE = "pt"
SAMPLE_RATE = 16000

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:0.5b"

KOKORO_LANG = "p"
VOICE = "pf_dora"
# ================================

print("🔄 Carregando Whisper...")
whisper = WhisperModel(
    WHISPER_MODEL,
    device="cpu",
    compute_type="int8"
)

print("🔄 Carregando Kokoro...")
tts = KPipeline(lang_code=KOKORO_LANG)

audio_queue = queue.Queue()

def callback(indata, frames, time, status):
    if status:
        print(status, file=sys.stderr)
    audio_queue.put(indata.copy())

def perguntar_qwen(texto):
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": texto,
        "stream": False
    }
    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()
    return r.json()["response"]

def falar(texto):
    audio_chunks = []

    for result in tts(texto, voice=VOICE):
        if result.output and result.output.audio is not None:
            audio_chunks.append(
                result.output.audio.cpu().numpy()
            )

    if not audio_chunks:
        print("⚠️ Kokoro não gerou áudio")
        return

    audio = np.concatenate(audio_chunks)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
        write(f.name, 24000, audio.astype(np.float32))
        os.system(f'start "" "{f.name}"')

print("🎤 Assistente Vitória ouvindo...")

with sd.InputStream(
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32",
    callback=callback
):
    while True:
        audio = audio_queue.get()
        audio = np.squeeze(audio)

        segments, _ = whisper.transcribe(
            audio,
            language=LANGUAGE,
            vad_filter=True
        )

        for segment in segments:
            texto = segment.text.strip()
            if not texto:
                continue

            print("🗣️ Você:", texto)

            resposta = perguntar_qwen(texto)
            print("🤖 Vitória:", resposta)

            falar(resposta)
