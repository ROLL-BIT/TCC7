import cv2
import numpy as np
import pickle
import os

# --- CONFIGURAÇÃO DOS MODELOS YUNET + SFACE ---
YUNET_MODEL = "face_detection_yunet_2023mar.onnx"
SFACE_MODEL = "face_recognition_sface_2021dec.onnx"

detector = cv2.FaceDetectorYN.create(YUNET_MODEL, "", (320, 320))
recognizer = cv2.FaceRecognizerSF.create(SFACE_MODEL, "")

DB_PATH = "faces_leves.pkl"

def carregar_banco():
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "rb") as f:
            return pickle.load(f)
    return {"embeddings": [], "names": []}

def salvar_banco(db):
    with open(DB_PATH, "wb") as f:
        pickle.dump(db, f)

# 1. Carrega o banco existente ou cria um novo
banco = carregar_banco()

# 2. Pede o nome via terminal
nome = input("Digite o nome da pessoa para cadastrar: ")
print("\n> Abrindo camera... Olhe para a lente e aperte a tecla 'C' para capturar.")
print("> Aperte 'ESC' para cancelar.")

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret: 
        break

    h, w, _ = frame.shape
    detector.setInputSize((w, h))

    # Detecta o rosto na tela para o usuário saber que está focado
    faces = detector.detect(frame)
    
    if faces[1] is not None:
        for face in faces[1]:
            x, y, w_box, h_box = face[:4].astype(int)
            cv2.rectangle(frame, (x, y), (x+w_box, y+h_box), (0, 255, 0), 2)
            cv2.putText(frame, "Rosto Focado - Aperte 'C'", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

    cv2.imshow("Cadastro de Rosto", frame)

    key = cv2.waitKey(1) & 0xFF
    
    # Se apertou 'C' e tem um rosto na tela
    if key == ord('c') and faces[1] is not None:
        face_detectada = faces[1][0]
        
        # Extrai a assinatura matemática (Embedding)
        aligned = recognizer.alignCrop(frame, face_detectada)
        embedding = recognizer.feature(aligned)
        
        # Salva no dicionário
        banco["embeddings"].append(embedding)
        banco["names"].append(nome)
        
        salvar_banco(banco)
        print(f"\n[SUCESSO] Rosto de '{nome}' salvo no banco de dados!")
        break
        
    elif key == 27: # ESC
        print("\nCancelado.")
        break

cap.release()
cv2.destroyAllWindows()
