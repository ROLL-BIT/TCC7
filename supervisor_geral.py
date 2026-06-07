import subprocess
import threading
import time
import winsound
import psutil
from colorama import init, Fore, Style

init()
TIMEOUT = 20

# --- CONFIGURAÇÃO DE PROCESSOS ---
PROCESSOS_SILENCIOSOS = [
    "salvador_banco", 
    "angulo5", 
    "ponte_interface",  # Substituído de "interface"
    "servidor_fala", 
    "gravador_inteligente", 
    "cerebro_ia"  
]

CORES = {
    "angulo5": Fore.BLUE,
    "ponte_interface": Fore.YELLOW, # Substituído de "interface"
    "salvador_banco": Fore.GREEN,
    "servidor_fala": Fore.CYAN,
    "gravador_inteligente": Fore.MAGENTA,
    "cerebro_ia": Fore.LIGHTGREEN_EX  
}

processos = {}
ultimo_print = {}

def som_caiu():
    winsound.Beep(800, 200)
    winsound.Beep(600, 300)
    winsound.Beep(400, 400)

def som_travou():
    winsound.Beep(900, 150)
    winsound.Beep(900, 150)
    winsound.Beep(500, 300)

def som_inicio():
    winsound.Beep(700, 150)
    winsound.Beep(900, 150)

def iniciar(nome, arquivo):
    print(Fore.WHITE + Style.BRIGHT + f">>> Iniciando Módulo: {nome} ({arquivo})..." + Style.RESET_ALL)
    p = subprocess.Popen(
        ["python", "-u", arquivo],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace'
    )
    processos[nome] = p
    ultimo_print[nome] = time.time()
    t = threading.Thread(target=ler_saida, args=(nome,))
    t.daemon = True
    t.start()

def ler_saida(nome):
    p = processos[nome]
    for linha in p.stdout:
        ultimo_print[nome] = time.time()
        cor = CORES.get(nome, Fore.WHITE)
        print(cor + f"[{nome}] " + linha.strip() + Style.RESET_ALL)

def monitorar():
    tempo_ultimo_status = time.time()
    while True:
        agora = time.time()
        mostrar_recursos = (agora - tempo_ultimo_status) >= 10 
        
        if mostrar_recursos:
            print(Fore.YELLOW + "\n--- CONSUMO DE HARDWARE (CPU / RAM) ---" + Style.RESET_ALL)

        for nome, p in list(processos.items()):
            if p.poll() is not None:
                print(Fore.RED + Style.BRIGHT + f"[{nome}] CAIU! Reiniciando o módulo..." + Style.RESET_ALL)
                som_caiu()
                arquivo_alvo = f"{nome}.py"
                iniciar(nome, arquivo_alvo)
                continue

            if nome not in PROCESSOS_SILENCIOSOS and (agora - ultimo_print[nome] > TIMEOUT):
                print(Fore.RED + Style.BRIGHT + f"[{nome}] TRAVOU por {TIMEOUT}s. Forçando reinício..." + Style.RESET_ALL)
                som_travou()
                p.kill()
                arquivo_alvo = f"{nome}.py"
                iniciar(nome, arquivo_alvo)
                continue

            if mostrar_recursos:
                try:
                    proc = psutil.Process(p.pid)
                    mem_mb = proc.memory_info().rss / (1024 * 1024)
                    cpu_perc = proc.cpu_percent(interval=None) 
                    cor_status = Fore.WHITE
                    if cpu_perc > 50.0 or mem_mb > 300.0:
                        cor_status = Fore.RED 
                    print(cor_status + f" -> {nome.upper().ljust(21)} | CPU: {cpu_perc:>4.1f}% | RAM: {mem_mb:>5.1f} MB" + Style.RESET_ALL)
                except psutil.NoSuchProcess:
                    pass
        
        if mostrar_recursos:
            print(Fore.YELLOW + "---------------------------------------\n" + Style.RESET_ALL)
            tempo_ultimo_status = agora
        time.sleep(2) 

print(Fore.GREEN + Style.BRIGHT + "=======================================")
print("  SUPERVISOR DO SISTEMA INICIADO")
print("=======================================" + Style.RESET_ALL)
som_inicio()

iniciar("angulo5", "angulo5.py")       
iniciar("ponte_interface", "ponte_interface.py") # <-- Módulo atualizado
iniciar("salvador_banco", "salvador_banco.py") 
iniciar("servidor_fala", "servidor_fala.py")   
iniciar("gravador_inteligente", "gravador_inteligente.py")
iniciar("cerebro_ia", "cerebro_ia.py") 

monitorar()
