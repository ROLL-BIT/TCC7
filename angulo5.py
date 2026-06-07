import cv2
import numpy as np
import pickle
import os
import math
import time
import socket
import json
import threading
import base64
import urllib.request

# --- CONFIGURAÇÃO DA REDE (UDP) ---
UDP_IP = "127.0.0.1" 
sock_envio = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# --- CONFIGURAÇÕES BÁSICAS ---
YUNET_MODEL = "face_detection_yunet_2023mar.onnx"
SFACE_MODEL = "face_recognition_sface_2021dec.onnx"
DB_PATH = "faces_leves.pkl"

THRESH_RECOG = 0.36 
DISTANCIA_MAX_MEMORIA = 80 
LARGURA_REAL_FACE = 15.0  
DIST_FOCAL_PIXELS = 766   

print("[INFO] A carregar modelos YuNet e SFace...")
detector = cv2.FaceDetectorYN.create(YUNET_MODEL, "", (320, 320), score_threshold=0.6)
recognizer = cv2.FaceRecognizerSF.create(SFACE_MODEL, "")

# --- CARREGAMENTO DA BASE DE DADOS ---
try:
    with open(DB_PATH, "rb") as f:
        data = pickle.load(f)
    embeddings_db, nomes_db = data["embeddings"], data["names"]
    print(f"[INFO] Ficheiro carregado: {len(nomes_db)} biometrias encontradas.")
except Exception as e:
    print(f"[AVISO] Ficheiro de base de dados vazio ou inexistente. A criar um novo.")
    embeddings_db, nomes_db = [], []

def salvar_banco():
    with open(DB_PATH, "wb") as f:
        pickle.dump({"embeddings": embeddings_db, "names": nomes_db}, f)

# --- THREAD DE APRENDIZAGEM E ESQUECIMENTO (ESCUTA A PORTA 5012) ---
rosto_para_aprender = None

def escutar_pedidos_de_treino():
    global rosto_para_aprender
    sock_treino = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_treino.bind((UDP_IP, 5012))
    print("[VISÃO] Pronta para aprender ou esquecer na porta 5012...")
    while True:
        try:
            dados, _ = sock_treino.recvfrom(1024)
            msg = json.loads(dados.decode('utf-8'))
            comando = msg.get("comando")
            nome_alvo = msg.get("nome")
            
            if comando == "aprender":
                rosto_para_aprender = nome_alvo
                print(f"\n[VISÃO] ORDEM DA VITÓRIA: A capturar o rosto de {rosto_para_aprender}")
                
            elif comando == "esquecer":
                print(f"\n[VISÃO] ORDEM DA VITÓRIA: A apagar registo de {nome_alvo}")
                apagou = False
                for i in range(len(nomes_db) - 1, -1, -1):
                    if nomes_db[i].lower() == nome_alvo.lower():
                        nomes_db.pop(i)
                        embeddings_db.pop(i)
                        apagou = True
                
                if apagou:
                    salvar_banco()
                    print(f"[VISÃO] SUCESSO! A biometria de {nome_alvo} foi apagada.")
        except Exception:
            pass

threading.Thread(target=escutar_pedidos_de_treino, daemon=True).start()

memoria_rostos_anteriores = []

print("\n===========================================================")
print(f"[INFO] Módulo de Visão Ativo na Nuvem.")
print(f"[INFO] A descarregar frames de: http://127.0.0.1:5000/video_feed")
print("===========================================================\n")

while True:
    try:
        # Descarrega o fotograma via HTTP (Seguro, sem limite de 65KB)
        req = urllib.request.urlopen("http://127.0.0.1:5000/video_feed", timeout=1.0)
        dados_img = req.read().decode('utf-8')
        
        # Verifica se existe informação válida
        if not dados_img or len(dados_img) < 100:
            time.sleep(0.1)
            continue
            
        # Descodifica a imagem para o formato OpenCV
        encoded_data = dados_img.split(',')[1]
        nparr = np.frombuffer(base64.b64decode(encoded_data), np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
    except Exception as e:
        time.sleep(0.1)
        continue

    # A partir daqui, a IA processa o rosto normalmente
    h, w, _ = frame.shape
    detector.setInputSize((w, h))

    faces = detector.detect(frame)
    rostos_frescos = []

    if faces[1] is not None:
        
        if rosto_para_aprender is not None:
            face_detectada = faces[1][0] 
            print(f"[VISÃO] A extrair biometria de {rosto_para_aprender}...")
            aligned = recognizer.alignCrop(frame, face_detectada)
            embedding_novo = recognizer.feature(aligned)
            
            embeddings_db.append(embedding_novo)
            nomes_db.append(rosto_para_aprender)
            salvar_banco()
            
            print(f"[VISÃO] SUCESSO! Rosto de {rosto_para_aprender} guardado.")
            rosto_para_aprender = None 

        for face in faces[1]:
            x = int(face[0])
            y = int(face[1])
            w_box = int(face[2])
            h_box = int(face[3])
            
            cx = x + (w_box // 2)
            cy = y + (h_box // 2)
            
            if w_box > 0:
                distancia = (LARGURA_REAL_FACE * DIST_FOCAL_PIXELS) / w_box
            else:
                distancia = 0.0
            
            aligned = recognizer.alignCrop(frame, face)
            embedding_atual = recognizer.feature(aligned)
            
            nome_detectado = "Desconhecido"
            melhor_score = 0
            
            if len(embeddings_db) > 0:
                for i, db_emb in enumerate(embeddings_db):
                    score = recognizer.match(embedding_atual, db_emb, cv2.FaceRecognizerSF_FR_COSINE)
                    if score > melhor_score:
                        melhor_score = score
                        if score > THRESH_RECOG:
                            nome_detectado = nomes_db[i]

            if nome_detectado == "Desconhecido":
                for mem_cx, mem_cy, mem_nome in memoria_rostos_anteriores:
                    dist_pixels = math.hypot(cx - mem_cx, cy - mem_cy)
                    if dist_pixels < DISTANCIA_MAX_MEMORIA and mem_nome != "Desconhecido":
                        nome_detectado = mem_nome
                        break
            
            rostos_frescos.append((cx, cy, nome_detectado))

            # --- ENVIO UDP PARA OS OUTROS MICROSSERVIÇOS ---
            dados_exportacao = {
                "nome": nome_detectado,
                "centro_x": cx,
                "centro_y": cy,
                "distancia_cm": round(distancia, 1),
                "reconhecido": True if nome_detectado != "Desconhecido" else False
            }
            mensagem = json.dumps(dados_exportacao).encode('utf-8')
            
            sock_envio.sendto(mensagem, (UDP_IP, 5005)) # Vai para a Interface Web (Olhos)
            sock_envio.sendto(mensagem, (UDP_IP, 5008)) # Vai para a base de dados SQLite           
            sock_envio.sendto(mensagem, (UDP_IP, 5009)) # Vai para o Gravador

    memoria_rostos_anteriores = rostos_frescos
