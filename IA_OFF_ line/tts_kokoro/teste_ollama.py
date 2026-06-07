import ollama

response = ollama.chat(
    model="qwen2.5:0.5b",
    messages=[
        {"role": "user", "content": "Explique o que é um robô em uma frase curta."}
    ]
)

print(response["message"]["content"])
