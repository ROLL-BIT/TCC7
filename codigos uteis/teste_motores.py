import tkinter as tk
import serial
import serial.tools.list_ports
import time
import threading

# --- CONFIGURAÇÃO DA SERIAL ---
esp32 = None
BAUD_RATE = 115200

print("[SISTEMA] Buscando ESP32...")
portas = [p.device for p in serial.tools.list_ports.comports() if "COM" in p.device or "USB" in p.device]
for porta in portas:
    try:
        esp32 = serial.Serial(porta, BAUD_RATE, timeout=0.1)
        time.sleep(1.5)
        print(f"[SISTEMA] Conectado com sucesso na porta {porta}!")
        break
    except Exception:
        pass

if not esp32:
    print("[AVISO] ESP32 não encontrado. Interface offline.")

# --- VARIÁVEIS DE ESTADO ---
dir_L = 2; vel_L = 0  
dir_R = 2; vel_R = 0  
comando_zerar = 0

# --- FUNÇÕES DE MOVIMENTO E COMANDO ---
def mover_frente(event=None):    atualizar_estado(1, 255, 1, 255); lbl_status.config(text="▲ MOVER FRENTE ▲", fg="lime")
def mover_tras(event=None):      atualizar_estado(0, 255, 0, 255); lbl_status.config(text="▼ MOVER TRÁS ▼", fg="cyan")
def mover_esquerda(event=None):  atualizar_estado(0, 255, 1, 255); lbl_status.config(text="◄ VIRAR ESQUERDA", fg="yellow")
def mover_direita(event=None):   atualizar_estado(1, 255, 0, 255); lbl_status.config(text="VIRAR DIREITA ►", fg="yellow")
def parar(event=None):           atualizar_estado(2, 0, 2, 0);     lbl_status.config(text="■ PARADO ■", fg="red")

def atualizar_estado(dL, vL, dR, vR):
    global dir_L, vel_L, dir_R, vel_R
    dir_L, vel_L, dir_R, vel_R = dL, vL, dR, vR

def acionar_reset_odometro():
    global comando_zerar
    comando_zerar = 1
    lbl_odometro.config(text="Odômetro: ZERANDO...", fg="yellow")

# --- MOTOR DE ENVIO (PYTHON -> ESP32) ---
def enviar_dados_continuamente():
    global comando_zerar
    buffer = bytearray(37) # Agora são 37 bytes!
    
    buffer[32] = dir_L
    buffer[33] = vel_L
    buffer[34] = dir_R
    buffer[35] = vel_R
    buffer[36] = comando_zerar 
    
    if esp32:
        try:
            esp32.write(buffer)
            comando_zerar = 0 # Desliga o sinal de reset no mesmo milissegundo em que foi enviado
        except Exception:
            pass
            
    root.after(100, enviar_dados_continuamente)

# --- MOTOR DE ESCUTA (ESP32 -> PYTHON) ---
def escutar_telemetria():
    while True:
        if esp32:
            try:
                if esp32.in_waiting > 0:
                    linha = esp32.readline().decode('utf-8', errors='ignore').strip()
                    if linha.startswith("ENC:"):
                        valores = linha[4:].split(',')
                        if len(valores) == 2:
                            dist_esq = float(valores[0])
                            dist_dir = float(valores[1])
                            # Atualiza a interface gráfica com os dados reais dos motores
                            lbl_odometro.config(text=f"Esq: {dist_esq:.1f} cm  |  Dir: {dist_dir:.1f} cm", fg="#00FFFF")
            except Exception:
                pass
        time.sleep(0.01)

# --- INTERFACE TKINTER ---
root = tk.Tk()
root.title("Painel de Pilotagem do Robô")
root.geometry("450x450")
root.configure(bg="#222222")

lbl_titulo = tk.Label(root, text="CONTROLO DE TRAÇÃO", font=("Arial", 16, "bold"), bg="#222222", fg="white")
lbl_titulo.pack(pady=10)

lbl_status = tk.Label(root, text="■ PARADO ■", font=("Arial", 14, "bold"), bg="#222222", fg="red")
lbl_status.pack(pady=5)

# Frame do Odômetro (Novo)
frame_telemetria = tk.Frame(root, bg="#111111", bd=2, relief=tk.SUNKEN)
frame_telemetria.pack(fill=tk.X, padx=20, pady=10)

lbl_odometro = tk.Label(frame_telemetria, text="Esq: 0.0 cm  |  Dir: 0.0 cm", font=("Consolas", 14, "bold"), bg="#111111", fg="#00FFFF")
lbl_odometro.pack(pady=5)

btn_zerar = tk.Button(frame_telemetria, text="Zerar Odômetro", bg="#555555", fg="white", command=acionar_reset_odometro)
btn_zerar.pack(pady=5)

frame_botoes = tk.Frame(root, bg="#222222")
frame_botoes.pack(pady=10)

btn_frente = tk.Button(frame_botoes, text="▲\nFrente", width=8, height=3, bg="#444444", fg="white", font=("Arial", 10, "bold"))
btn_frente.grid(row=0, column=1, padx=5, pady=5)

btn_esq = tk.Button(frame_botoes, text="◄\nEsq", width=8, height=3, bg="#444444", fg="white", font=("Arial", 10, "bold"))
btn_esq.grid(row=1, column=0, padx=5, pady=5)

btn_parar = tk.Button(frame_botoes, text="■\nSTOP", width=8, height=3, bg="#880000", fg="white", font=("Arial", 10, "bold"), command=parar)
btn_parar.grid(row=1, column=1, padx=5, pady=5)

btn_dir = tk.Button(frame_botoes, text="►\nDir", width=8, height=3, bg="#444444", fg="white", font=("Arial", 10, "bold"))
btn_dir.grid(row=1, column=2, padx=5, pady=5)

btn_tras = tk.Button(frame_botoes, text="▼\nTrás", width=8, height=3, bg="#444444", fg="white", font=("Arial", 10, "bold"))
btn_tras.grid(row=2, column=1, padx=5, pady=5)

btn_frente.bind("<ButtonPress-1>", mover_frente); btn_frente.bind("<ButtonRelease-1>", parar)
btn_tras.bind("<ButtonPress-1>", mover_tras);     btn_tras.bind("<ButtonRelease-1>", parar)
btn_esq.bind("<ButtonPress-1>", mover_esquerda);  btn_esq.bind("<ButtonRelease-1>", parar)
btn_dir.bind("<ButtonPress-1>", mover_direita);   btn_dir.bind("<ButtonRelease-1>", parar)

root.bind("<KeyPress-Up>", mover_frente); root.bind("<KeyRelease-Up>", parar)
root.bind("<KeyPress-Down>", mover_tras); root.bind("<KeyRelease-Down>", parar)
root.bind("<KeyPress-Left>", mover_esquerda); root.bind("<KeyRelease-Left>", parar)
root.bind("<KeyPress-Right>", mover_direita); root.bind("<KeyRelease-Right>", parar)

# Inicia as rotinas paralelas (Envio e Escuta)
threading.Thread(target=escutar_telemetria, daemon=True).start()
enviar_dados_continuamente()

root.focus_force()
root.mainloop()
