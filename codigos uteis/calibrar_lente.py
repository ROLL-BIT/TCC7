import cv2
import numpy as np

# --- CONFIGURAÇÕES ---
YUNET_MODEL = "face_detection_yunet_2023mar.onnx"
LARGURA_REAL_FACE = 15.0 # Largura média de um rosto em cm
DISTANCIA_TESTE_CM = 50.0 # Distância que você vai ficar da câmera

detector = cv2.FaceDetectorYN.create(YUNET_MODEL, "", (320, 320), score_threshold=0.6)
cap = cv2.VideoCapture(0)

print("===========================================")
print("   MODO DE CALIBRAÇÃO DA LENTE")
print("===========================================")
print(f"1. Pegue uma fita métrica.")
print(f"2. Fique a exatos {DISTANCIA_TESTE_CM} cm da câmera.")
print(f"3. Olhe para a tela e aperte a tecla 'C'.")

while True:
    ret, frame = cap.read()
    if not ret: break

    h, w, _ = frame.shape
    detector.setInputSize((w, h))

    faces = detector.detect(frame)

    if faces[1] is not None:
        face = faces[1][0]
        x, y, w_box, h_box = face[:4].astype(int)
        
        cv2.rectangle(frame, (x, y), (x + w_box, y + h_box), (0, 255, 0), 2)
        cv2.putText(frame, f"Largura: {w_box} px", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, "Aperte 'C' quando estiver a 50cm", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    cv2.imshow("Calibrador", frame)
    key = cv2.waitKey(1) & 0xFF

    if key == ord('c') and faces[1] is not None:
        # A MATEMÁTICA DA CALIBRAÇÃO
        largura_pixels = int(faces[1][0][2])
        focal_length = (DISTANCIA_TESTE_CM * largura_pixels) / LARGURA_REAL_FACE
        
        print("\n===========================================")
        print(f" [SUCESSO] Calibração Concluída!")
        print(f" -> Largura do rosto lida: {largura_pixels} pixels")
        print(f" -> VALOR PARA COPIAR PARA O SEU CÓDIGO:")
        print(f"    DIST_FOCAL_PIXELS = {int(focal_length)}")
        print("===========================================\n")
        break
        
    elif key == 27:
        break

cap.release()
cv2.destroyAllWindows()
