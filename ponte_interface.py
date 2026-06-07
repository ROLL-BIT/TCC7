import sys
import codecs
import socket
import json
import time
import random
import threading
import logging # <-- NOVA IMPORTAÇÃO
from flask import Flask, render_template_string
from flask_socketio import SocketIO

# Força o terminal a aceitar acentos
sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())

# ==============================================================================
# SILENCIADOR DE LOGS (Evita o spam de "GET /video_feed 200")
# ==============================================================================
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR) # Agora o Flask só vai imprimir se for um ERRO real

# ==============================================================================
# VARIÁVEIS GLOBAIS DA MATRIZ E VÍDEO
# ==============================================================================
SIZE = 16
offset_x = 0
offset_y = 0
is_talking = False
pessoa_frente_camera = "Desconhecido"
matriz_virtual = [[0 for _ in range(SIZE)] for _ in range(SIZE)]
ultimo_frame = "" 

app = Flask(__name__)
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins="*")

HTML_PAGE = """
<!DOCTYPE html>
<html lang="pt-PT">
<head>
    <meta charset="UTF-8">
    <title>PI - Interface Web (Nuvem)</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <style>
        body, html { width: 100%; height: 100%; margin: 0; background-color: #111; color: #fff; font-family: Arial, sans-serif; text-align: center; overflow: hidden; }
        
        #telaEspera { display: flex; justify-content: center; align-items: center; height: 100vh; width: 100vw; position: absolute; top: 0; left: 0; background-color: #000; z-index: 10; }
        #btnDespertar { width: 160px; height: 160px; border-radius: 50%; background-color: #000; color: #fff; border: 4px solid #fff; font-size: 20px; font-weight: bold; cursor: pointer; box-shadow: 0 0 15px rgba(255, 255, 255, 0.2); transition: all 0.3s ease; text-transform: uppercase; letter-spacing: 2px; }
        #btnDespertar:hover { box-shadow: 0 0 35px rgba(255, 255, 255, 0.8); transform: scale(1.05); background-color: #1a1a1a; }
        
        #areaSistema { display: none; margin-top: 20px; }
        
        .matriz-container { background: #000; padding: 10px; border-radius: 10px; border: 2px solid #222; display: inline-block; margin-top: 20px; }
        .grid { display: grid; grid-template-columns: repeat(16, 20px); grid-template-rows: repeat(16, 20px); gap: 2px; }
        .led { width: 20px; height: 20px; background-color: black; border: 1px solid #111; border-radius: 3px; }
        .led.active { background-color: lime; box-shadow: 0 0 8px lime; border: 1px solid lime; }
        
        #videoElement { display: none; } /* Câmara Invisível */
        
        #statusVisao { font-size: 16px; font-weight: bold; margin-top: 15px; color: #00ffcc; text-transform: uppercase; letter-spacing: 1px;}
        #statusVoz { font-size: 22px; font-weight: bold; margin-top: 20px; color: #888; transition: color 0.3s;}
        .ouvindo { color: #ff0055 !important; text-shadow: 0 0 10px rgba(255, 0, 85, 0.5); }
    </style>
</head>
<body>
    <div id="telaEspera"><button id="btnDespertar" onclick="despertarSistema()">Iniciar</button></div>
    
    <div id="areaSistema">
        <h2>Interface PI</h2>
        
        <div class="matriz-container">
            <div class="grid" id="matriz"></div>
        </div>
        <div id="statusVisao">[VISÃO] ALVO: NENHUM</div>

        <div id="statusVoz">[MIC] A aguardar fala...</div>
    </div>
    
    <audio id="audioRobo" autoplay></audio>
    <video id="videoElement" autoplay playsinline></video>

    <script>
        const socket = io();
        const telaEspera = document.getElementById('telaEspera');
        const areaSistema = document.getElementById('areaSistema');
        const statusVoz = document.getElementById('statusVoz');
        const statusVisao = document.getElementById('statusVisao');
        const audioRobo = document.getElementById('audioRobo');
        const video = document.getElementById('videoElement');
        
        const matrizDiv = document.getElementById('matriz');
        const pixels = [];
        for(let i=0; i<256; i++) {
            let led = document.createElement('div'); led.className = 'led';
            matrizDiv.appendChild(led); pixels.push(led);
        }

        socket.on('update_matrix', function(data) {
            for(let i=0; i<256; i++) {
                if(data.matriz[Math.floor(i/16)][i%16] === 1) pixels[i].classList.add('active');
                else pixels[i].classList.remove('active');
            }
        });

        socket.on('update_visao_nome', function(data) {
            statusVisao.innerText = "[VISÃO] ALVO: " + data.nome;
            statusVisao.style.color = data.nome !== "Desconhecido" ? "#00ffcc" : "#ff8800";
        });

        let isRecording = false; 
        let silenceStart = Date.now();
        const SILENCE_TIMEOUT = 1200; 
        const VOLUME_THRESHOLD = 15;  

        function despertarSistema() {
            telaEspera.style.display = 'none';
            areaSistema.style.display = 'block';

            const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const analyser = audioCtx.createAnalyser();
            const dataArray = new Uint8Array(analyser.frequencyBinCount);

            navigator.mediaDevices.getUserMedia({ video: true, audio: true }).then(function(stream) {
                
                video.srcObject = stream;
                
                const source = audioCtx.createMediaStreamSource(stream);
                source.connect(analyser);
                let mediaRecorder = new MediaRecorder(stream);
                let audioChunks = [];
                
                mediaRecorder.ondataavailable = e => { audioChunks.push(e.data); };
                mediaRecorder.onstop = () => {
                    socket.emit('audio_recebido', new Blob(audioChunks, { type: 'audio/webm' })); 
                    audioChunks = [];
                    statusVoz.innerText = "A processar...";
                };

                function checkVolume() {
                    analyser.getByteFrequencyData(dataArray);
                    let sum = 0; for(let i=0; i<dataArray.length; i++) sum += dataArray[i];
                    let avg = sum / dataArray.length;

                    if (!audioRobo.paused && !audioRobo.ended) { silenceStart = Date.now(); } 
                    else {
                        if (avg > VOLUME_THRESHOLD) {
                            silenceStart = Date.now(); 
                            if (!isRecording) { isRecording = true; mediaRecorder.start(); statusVoz.innerText = "Voz detetada! A ouvir..."; statusVoz.className = "ouvindo"; }
                        } else if (isRecording && (Date.now() - silenceStart > SILENCE_TIMEOUT)) {
                            isRecording = false; mediaRecorder.stop();
                        }
                    }
                    requestAnimationFrame(checkVolume);
                }
                checkVolume(); 
                
                setInterval(() => {
                    const canvas = document.createElement('canvas');
                    canvas.width = 320; canvas.height = 240;
                    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
                    const imageData = canvas.toDataURL('image/jpeg', 0.4);
                    socket.emit('frame_video', imageData);
                }, 300); 
                
            }).catch(err => { statusVoz.innerText = "Erro: Câmara/Mic bloqueados."; });
        }

        socket.on('tocar_audio', function(data) {
            audioRobo.src = "data:audio/wav;base64," + data.audio_base64;
            audioRobo.onended = function() { statusVoz.innerText = "[MIC] A aguardar fala..."; statusVoz.className = ""; socket.emit('fala_terminou'); };
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/video_feed')
def video_feed():
    global ultimo_frame
    return ultimo_frame

@socketio.on('frame_video')
def guardar_video(image_data):
    global ultimo_frame
    ultimo_frame = image_data

@socketio.on('audio_recebido')
def repassar_audio(audio_blob):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.sendto(audio_blob, ("127.0.0.1", 5013))
    except: pass

@socketio.on('fala_terminou')
def parar_boca():
    global is_talking
    is_talking = False

def udp_escuta_visao():
    global offset_x, offset_y, pessoa_frente_camera
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 5005))
    while True:
        try:
            dados, _ = sock.recvfrom(1024)
            msg = json.loads(dados.decode('utf-8'))
            if "centro_x" in msg:
                offset_x = max(-4, min(4, int((msg["centro_x"] - 320) / 75))) 
                offset_y = max(-3, min(4, int((msg["centro_y"] - 240) / 55)))
                if msg.get("nome", "") != pessoa_frente_camera:
                    pessoa_frente_camera = msg.get("nome", "Desconhecido")
                    socketio.emit('update_visao_nome', {'nome': pessoa_frente_camera})
        except: pass

def udp_escuta_status_boca():
    global is_talking
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 5007))
    while True:
        try:
            dados, _ = sock.recvfrom(1024)
            if "INICIOU_FALA" in dados.decode('utf-8'): is_talking = True
        except: pass

def udp_escuta_audio_cerebro():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 5014))
    while True:
        try:
            dados, _ = sock.recvfrom(1024 * 1024)
            pacote = json.loads(dados.decode('utf-8'))
            socketio.emit('tocar_audio', {'audio_base64': pacote["audio_base64"]})
        except: pass

def set_led(x, y, state=True):
    if 0 <= x < SIZE and 0 <= y < SIZE: matriz_virtual[y][x] = 1 if state else 0

def clear():
    for y in range(SIZE):
        for x in range(SIZE):
            if y == 15 and x in [0, 15]: continue
            if y == 0 and x in [0, 1, 14, 15]: continue
            set_led(x, y, False)

def draw_face():
    clear()
    for x in range(4,6):
        for y in range(3,5): set_led(x+offset_x, y+offset_y)
    for x in range(10,12):
        for y in range(3,5): set_led(x+offset_x, y+offset_y)
    for x in range(5,11): set_led(x+offset_x, 9+offset_y)
    socketio.emit('update_matrix', {'matriz': matriz_virtual})

def animate_mouth():
    clear()
    for x in range(4,6):
        for y in range(3,5): set_led(x+offset_x, y+offset_y)
    for x in range(10,12):
        for y in range(3,5): set_led(x+offset_x, y+offset_y)
    mouth = random.randint(0,2)
    if mouth == 0:
        for x in range(5,11): set_led(x+offset_x, 9+offset_y)
    elif mouth == 1:
        for x in range(5,11): set_led(x+offset_x, 9+offset_y); set_led(x+offset_x, 10+offset_y)
    else:
        for x in range(6,10): set_led(x+offset_x, 8+offset_y); set_led(x+offset_x, 9+offset_y); set_led(x+offset_x, 10+offset_y)
    socketio.emit('update_matrix', {'matriz': matriz_virtual})

def thread_animacao_rosto():
    while True:
        if is_talking:
            animate_mouth()
            time.sleep(0.15)
        else:
            draw_face()
            time.sleep(random.uniform(2.0, 6.0))
            if not is_talking: clear(); socketio.emit('update_matrix', {'matriz': matriz_virtual}); time.sleep(0.2); draw_face()

if __name__ == '__main__':
    threading.Thread(target=thread_animacao_rosto, daemon=True).start()
    threading.Thread(target=udp_escuta_visao, daemon=True).start()
    threading.Thread(target=udp_escuta_status_boca, daemon=True).start()
    threading.Thread(target=udp_escuta_audio_cerebro, daemon=True).start()
    
    print("\n===========================================================")
    print("[WEB] Interface PI Ativa (Modo Silencioso)!")
    print("[WEB] Apenas a Matriz aparecerá no navegador.")
    print("===========================================================\n")
    
    socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
