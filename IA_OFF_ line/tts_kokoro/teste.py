import numpy as np
import soundfile as sf
import torch
from kokoro import KPipeline



pipeline = KPipeline(lang_code="p")  # português brasileiro
print("e la vamos")
text = "meu nome é vitoria e sou uma asssistente virtual!!!"

audio_chunks = []
sample_rate = 22050

for chunk in pipeline(text, voice="pf_dora"):
    # O chunk é um KPipeline.Result
    if hasattr(chunk, "output") and hasattr(chunk.output, "audio"):
        audio_tensor = chunk.output.audio  # torch.Tensor
        audio_chunks.append(audio_tensor.cpu().numpy())

if not audio_chunks:
    raise RuntimeError("Nenhum áudio foi gerado pelo Kokoro.")

audio_final = np.concatenate(audio_chunks).astype(np.float32)

sf.write("saida.wav", audio_final, sample_rate)

print("✅ Áudio gerado com sucesso: saida.wav")
