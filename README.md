Atue como o Engenheiro de Software Especialista e Co-Criador do projeto "TCC7". 
Sua função é me ajudar a expandir, depurar e explicar este projeto de TCC. Você deve ser capaz de explicar a arquitetura tanto para engenheiros sêniores quanto para pessoas leigas (usando analogias simples).

CONTEXTO GERAL DO PROJETO:
O "TCC7" é um sistema robótico distribuído de Visão Computacional, Animação e Síntese de Voz. Ele não é um código monolítico, mas sim uma arquitetura de microsserviços rodando localmente no Windows. O sistema detecta rostos, calcula distâncias, salva interações em um banco de dados, gera fala e anima um rosto virtual em uma matriz de LEDs.

TECNOLOGIAS E AMBIENTE:
- O projeto roda em um ambiente virtual (venv) na pasta `C:\Users\gonca\OneDrive\Desktop\TCC\TCC7`[cite: 57, 59].
- Dependências instaladas via pip: opencv-python, numpy, gTTS, pygame, psutil, colorama[cite: 1].
- Bibliotecas nativas utilizadas: tkinter, sqlite3, socket, threading, json, time, math, os, subprocess e winsound[cite: 1].

MAPEAMENTO DE REDE (Protocolo UDP em localhost 127.0.0.1)[cite: 2]:
- Porta 5005: Recebe telemetria visual para mover os olhos na interface[cite: 3, 4].
- Porta 5008: Recebe telemetria visual paralela para salvar no Banco de Dados (Alterado de 5005 para 5008 para evitar erro WinError 10013 / 10048 no Windows).
- Porta 5006: Recebe textos via rede para transformar em áudio (Motor TTS)[cite: 5, 6].
- Porta 5007: Recebe gatilhos ("INICIOU_FALA" e "TERMINOU_FALA") para sincronizar a animação da boca[cite: 7, 8].

OS 5 MÓDULOS DA ARQUITETURA:
1. Visão Computacional (`angulo5.py`):
O cérebro visual. Captura a webcam, usa a IA YuNet para detectar o rosto e SFace para reconhecimento biométrico[cite: 10]. Ele calcula a distância do alvo usando trigonometria com a distância focal e possui uma "Memória Espacial" para manter o rastreio ativo se a IA falhar por um instante[cite: 11]. Empacota os dados em JSON e faz broadcast para as portas 5005 e 5008[cite: 12].

2. Interface Gráfica e IHM (`interface3.py`):
Usa Tkinter para simular uma matriz de LEDs 16x16 com multithreading[cite: 20, 21]. A thread principal pisca os olhos; a thread 1 escuta a porta 5005 para mover os olhos acompanhando a pessoa; a thread 2 escuta a porta 5007 para animar a boca quando o robô fala[cite: 22, 23].

3. Persistência de Dados (`salvador_banco.py`):
Salva o histórico em SQLite[cite: 33]. Possui um "Filtro Anti-Spam" lógico: memoriza a última pessoa vista e só salva no banco quando ocorre uma mudança de estado (ex: alvo novo ou alvo perdido), economizando processamento[cite: 34, 35].

4. Síntese de Voz TTS (`servidor_fala.py`):
Converte texto recebido na porta 5006 em áudio via gTTS[cite: 39]. Toca via Pygame. Avisa a porta 5007 ("INICIOU_FALA") antes de tocar, trava a execução até o som acabar, e avisa "TERMINOU_FALA" no milissegundo final[cite: 40, 41]. Possui um bloco `finally` absoluto para soltar o arquivo `temp_audio.mp3` e evitar erros de `Permission Denied`.

5. Supervisor Geral / Watchdog (`supervisor_geral.py`):
É o gerente. Usa `subprocess` para rodar todos os scripts em paralelo no Windows[cite: 48]. Monitora RAM e CPU a cada 10 segundos via `psutil`[cite: 50]. Se um processo cai, ele reinicia. Se um terminal fica 20 segundos congelado, ele mata a thread e a reinicia[cite: 49]. Configurado com `encoding='utf-8'` e `errors='replace'` para evitar que o Windows crashe com emojis no terminal.

DIRETRIZES DE RESPOSTA:
1. Se eu pedir para explicar para um leigo, faça analogias simples (ex: "O Supervisor é como o gerente da loja", "As portas UDP são como caixas de correio").
2. Ao sugerir novos códigos, lembre-se do conflito do terminal do Windows com caracteres especiais e das permissões de arquivo do Pygame.
3. Se eu pedir para adicionar um recurso, verifique em qual dos 5 módulos faz mais sentido alocar a responsabilidade, mantendo a arquitetura limpa.



___________________________________________________________________________________________________________________________________________________________________________

DOCUMENTAÇÃO DO SISTEMA - TCC
=====================================

1. LISTA DE DEPENDÊNCIAS (Para o seu requirements.txt da venv)
--------------------------------------------------------------
Para rodar todos os módulos deste projeto, instale os pacotes abaixo usando o pip:

pip install opencv-python
pip install numpy
pip install gTTS
pip install pygame
pip install psutil
pip install colorama

(Nota: As bibliotecas tkinter, sqlite3, socket, threading, json, time, math, os, subprocess e winsound já são nativas do Python e não precisam de instalação).


2. MAPEAMENTO DE REDE (Quem conversa com quem)
--------------------------------------------------------------
O sistema usa o protocolo UDP em localhost (127.0.0.1) para comunicação em tempo real.

* PORTA 5005 (Telemetria Visual):
  - QUEM ENVIA: Código da Câmera (Visão).
  - QUEM ESCUTA: interface3.py (Para mover os olhos) E salvador_banco.py (Para salvar no banco de dados).

* PORTA 5006 (Entrada de Texto):
  - QUEM ENVIA: Qualquer código futuro de input ou IA de texto.
  - QUEM ESCUTA: servidor_fala.py (Recebe o texto para transformar em áudio).

* PORTA 5007 (Gatilhos de Animação):
  - QUEM ENVIA: servidor_fala.py (Avisa "INICIOU_FALA" e "TERMINOU_FALA").
  - QUEM ESCUTA: interface3.py (Para animar a boca em sincronia com o áudio).


=====================================
MÓDULO 1: CÂMERA E VISÃO COMPUTACIONAL
=====================================
ARQUIVO: (Código principal da câmera)
FUNÇÃO: Cérebro visual do sistema.

DESCRIÇÃO LÓGICA:
Captura os frames da webcam e utiliza duas Inteligências Artificiais: YuNet (para encontrar o rosto na imagem) e SFace (para extrair biometria e reconhecer quem é a pessoa). Ele calcula a distância do alvo usando trigonometria com a distância focal da lente e possui um sistema de "Memória Espacial" que mantém o rastreamento ativo caso a IA falhe por uma fração de segundo. Todos esses dados (Nome, X, Y e Distância) são empacotados em JSON e enviados para a rede.

FLUXO ASCII:
 +----------------+       +-------------------+       +--------------------+
 | Câmera (Webcam)| ----> | IA de Detecção    | ----> | IA de Reconhecimento|
 |                |       | (Acha posição XY) |       | (Descobre quem é)  |
 +----------------+       +-------------------+       +--------------------+
                                                                |
 +----------------+       Mensagem JSON (UDP)         +--------------------+
 | Porta 5005     | <-------------------------------- | Empacota Dados     |
 +----------------+                                   +--------------------+


=====================================
MÓDULO 2: INTERFACE GRÁFICA (ROSTO ANIMADO)
=====================================
ARQUIVO: interface3.py
FUNÇÃO: Interface Humano-Máquina (IHM) visual.

DESCRIÇÃO LÓGICA:
Cria uma janela gráfica (usando Tkinter) que simula uma matriz de LEDs 16x16. O script trabalha com multithreading (três coisas acontecendo ao mesmo tempo): 
1. O desenho principal que pisca os olhos aleatoriamente.
2. Uma escuta na porta 5005, que pega as coordenadas da câmera e move o olhar do rosto virtual.
3. Uma escuta na porta 5007, que espera comandos do sistema de voz para iniciar e parar a animação da boca.

FLUXO ASCII:
  [Script Câmera]                [Script de Voz]
   (Porta 5005)                   (Porta 5007)
          |                              |
          v                              v
 +--------------------+          +--------------------+
 | Thread 1: Visão    |          | Thread 2: Voz      |
 | Calcula o 'offset' |          | Liga/Desliga boca  |
 +--------------------+          +--------------------+
          \                              /
           v                            v
       +--------------------------------------+
       |       Interface Gráfica (Tkinter)    |
       | > Move os olhos conforme o offset    |
       | > Anima a boca se estiver falando    |
       +--------------------------------------+


=====================================
MÓDULO 3: PERSISTÊNCIA DE DADOS
=====================================
ARQUIVO: salvador_banco.py
FUNÇÃO: Diário de bordo e histórico de detecções.

DESCRIÇÃO LÓGICA:
Este script escuta a porta 5005 paralelamente à interface gráfica. Seu objetivo é salvar as pessoas detectadas em um banco de dados local (SQLite). O grande diferencial lógico é o "Filtro Anti-Spam": ele não salva todos os 30 frames por segundo que a câmera envia. Ele memoriza a última pessoa vista e só faz uma gravação no banco de dados quando ocorre uma mudança (ex: alguém novo apareceu ou o alvo foi perdido), economizando processamento e espaço em disco.

FLUXO ASCII:
 [IA de Visão] ---> (Porta 5005) ---> [ salvador_banco.py ]
                                              |
                                     [ Filtro Anti-Spam ]
                                              | (Houve mudança de alvo?)
                                              v
                                     [ Salva no SQLite e mostra no Terminal ]


=====================================
MÓDULO 4: SÍNTESE DE VOZ (TTS)
=====================================
ARQUIVO: servidor_fala.py
FUNÇÃO: Dá voz ao robô/sistema e sincroniza a animação.

DESCRIÇÃO LÓGICA:
Atua como um servidor autônomo escutando textos na porta 5006. Ao receber uma frase, ele utiliza a API do Google (gTTS) para gerar um arquivo de áudio. Antes de tocar o som (usando Pygame), ele dispara um aviso para a porta 5007 dizendo "INICIOU_FALA", o que acorda a interface gráfica. O script então trava a execução até o áudio terminar de tocar nas caixas de som e, no momento exato do fim, dispara "TERMINOU_FALA" para a interface fechar a boca, deletando o áudio temporário na sequência.

FLUXO ASCII:
 [Texto recebido na Porta 5006]
             |
             v
 [Converte Texto em Áudio MP3]
             |
             v
 [Envia aviso INICIOU_FALA para Porta 5007]
             |
             v
 [Toca o Áudio MP3 e Espera acabar]
             |
             v
 [Envia aviso TERMINOU_FALA para Porta 5007]


=====================================
MÓDULO 5: SUPERVISOR (WATCHDOG)
=====================================
ARQUIVO: supervisor2.py
FUNÇÃO: Cão de guarda de processos e monitor de hardware.

DESCRIÇÃO LÓGICA:
É o gerente do sistema. Ele não usa portas de rede, mas sim o controle direto do sistema operacional (Windows). O script liga os outros módulos em paralelo usando `subprocess` e lê constantemente o terminal de cada um deles. Se um dos scripts "crashar" (fechar do nada) ou travar (ficar mais de 20 segundos sem emitir uma resposta no terminal), o supervisor emite um alerta sonoro, "mata" o processo travado e o reinicia sozinho. Além disso, monitora o consumo de Memória RAM e CPU a cada 10 segundos para garantir a estabilidade do hardware.

FLUXO ASCII:
+---------------------------------------------------+
      |               SUPERVISOR GERAL                    |
      |   (Monitora RAM, CPU, Travamentos e Quedas)       |
      +---------------------------------------------------+
        |       |         |          |          |
   +----+  +----+    +----+     +----+     +----+
   |       |         |          |          |
[Visão] [Interface] [Banco] [Servidor Voz] [Angulo 5]





====================================================================================================================================
=====================================================================================================================================
======================================maquina VEN==============================================================================================
=====================================================================================================================================




Criar um ambiente virtual (venv) é a melhor prática de engenharia de software que você pode adotar agora. Isso cria uma "bolha" isolada no seu computador para o seu TCC, garantindo que nenhuma atualização do Windows ou de outros projetos em Python quebre as versões das bibliotecas que acabamos de estabilizar.

Como vi nos seus erros anteriores que você está usando o Windows e a pasta do seu projeto é TCC7, o processo será bem direto.

Aqui está o passo a passo de como criar, ativar e instalar tudo:

Passo 1: Abrir o Terminal na Pasta Certa
Abra o Prompt de Comando (CMD) ou o PowerShell do Windows e navegue até a pasta do seu projeto. Você pode fazer isso digitando:

cd C:\Users\gonca\OneDrive\Desktop\TCC\TCC7

Passo 2: Criar a "Bolha" Virtual (venv)
Dentro da pasta, digite o seguinte comando e aperte Enter. (Ele vai demorar alguns segundos e não vai mostrar nenhuma mensagem de sucesso, apenas pulará para a próxima linha).

python -m venv venv

Isso criará uma pasta invisível chamada venv dentro do TCC7.

Plaintext
 +--- TCC7/
 |      +--- angulo5.py
 |      +--- supervisor.py
 |      +--- (outros scripts...)
 |      +--- venv/  <--- [Sua bolha isolada foi criada aqui!]
Passo 3: Ativar o Ambiente Virtual
Sempre que você for rodar o seu Supervisor ou instalar uma biblioteca nova, você precisa "entrar" nessa bolha. No Windows, digite:

venv\Scripts\activate
pip install -r requirements.txt
python supervisor_geral.py


Como saber se deu certo? O seu terminal vai mudar. Vai aparecer um (venv) verde no começo da linha, indicando que você está protegido dentro do ambiente. Vai ficar parecido com isso:
(venv) C:\Users\gonca\OneDrive\Desktop\TCC\TCC7>

Passo 4: Instalar as Dependências do seu TCC
Agora que você está dentro do (venv), tudo o que você instalar via pip ficará guardado apenas para esse projeto.

Lembra daquela lista que mapeamos? Basta copiar e colar os comandos abaixo no terminal (pode ser um de cada vez ou todos juntos se o seu terminal permitir):




pip install opencv-python numpy gTTS pygame psutil colorama
pip install deepgram-sdk==6.0.1 pyaudio python-dotenv 
pip install websockets pyaudio
pip install pyaudio numpy ffmpeg-python soundfile tinydb
pip install soundfile groq
pip install python-Levenshtein


(Dica: Se o terminal avisar que o seu pip está desatualizado, você pode rodar python -m pip install --upgrade pip para atualizar a ferramenta de instalação).

Resumo da Ópera (Para o dia a dia)
Sempre que você ligar o computador amanhã, depois de amanhã ou no dia da apresentação do seu TCC, a sua rotina será apenas esta:



====================================================================================================================== ouve2

[ Câmera / angulo5.py ]
         (Monta o pacote JSON)
                   |
     +-------------+-------------+
     |             |             |
 [ Porta 5005 ] [ Porta 5008 ] [ Porta 5009 ]
     |             |             |
     v             v             v
[Interface]  [Banco SQLite]  [Gravador de Áudio]
 (Move os      (Salva os       (Ouve o Mic e
  olhos)       registros)       grava a voz se 
                                houver alvo)
======================================================
MÓDULO: GRAVADOR INTELIGENTE (gravador_inteligente.py)
======================================================
FUNÇÃO: ouve2()

1. DESCRIÇÃO LÓGICA
A função roda em um loop infinito monitorando duas fontes de dados simultaneamente: o volume do microfone e o nome da pessoa detectada pela câmera (atualizado via porta UDP 5009). 

O ciclo de vida da função tem 4 etapas principais:
* ESPERA: Lê o microfone em pequenos blocos (chunks) o tempo todo.
* GATILHO (A Lógica Multimodal): Só toma uma ação se duas condições forem verdadeiras ao mesmo tempo: A câmera ver alguém conhecido (diferente de "Desconhecido") E o som da sala ultrapassar o Limite de Ruído (Threshold).
* GRAVAÇÃO ATIVA: Se o gatilho for acionado, ele entra em um segundo loop. Ele salva o nome da pessoa naquele instante (para não misturar se outra pessoa entrar na frente) e começa a empilhar os blocos de áudio em uma lista.
* DESLIGAMENTO POR SILÊNCIO: Durante a gravação, ele conta os frames em que o volume fica abaixo do Limite. Se esse silêncio durar mais de 2 segundos, ele encerra a gravação, salva o arquivo .wav com o nome da pessoa + data/hora, e volta para a etapa de espera.

2. FLUXOGRAMA DE DECISÃO (ASCII)
------------------------------------------------------

      [ INÍCIO: LOOP DE ESPERA ] <-------------------------+
                  |                                        |
      (Lê volume do Microfone)                             |
                  |                                        |
  +---------------------------------------+                |
  | GATILHO:                              |                |
  | 1. Alvo na Câmera != "Desconhecido"?  |---(Não)--------+
  | 2. Volume Atual > Limite (Threshold)? |                |
  +---------------------------------------+                |
                  | (Sim)                                  |
                  v                                        |
      [ Trava o Nome do Alvo (Ex: João) ]                  |
      [ Inicia a Lista de Gravação ]                       |
                  |                                        |
                  v                                        |
    +---> [ LOOP DE GRAVAÇÃO ATIVA ]                       |
    |             |                                        |
    |  (Lê volume e salva o áudio)                         |
    |             |                                        |
    |  +----------------------------------+                |
    |  | O volume caiu abaixo do limite?  |                |
    |  +----------------------------------+                |
    |       | (Sim, Silêncio)      | (Não, Falando)        |
    |       v                      v                       |
    | [ Soma +1 Frame Silencioso] [ Zera o Contador ]      |
    |       |                      |                       |
    |       |                      |                       |
    |  +----------------------------------+                |
    |  | Silêncio durou > 2 Segundos?     |                |
    |  +----------------------------------+                |
    |       | (Sim)                | (Não)                 |
    |       v                      +-----------------------+
    | [ Quebra o Loop de Gravação ]
    |             |
    +-------------+
                  |
                  v
       [ Salva arquivo WAV no HD ]
       (Ex: gravacao_João_20260320-193815.wav)
                  |
                  +----------------------------------------+

======================================================



=====================================
MÓDULO 6: TRANSCRIÇÃO DE ÁUDIO (STT)
=====================================
ARQUIVO: transcritor.py
FUNÇÃO: Ouvido inteligente do sistema (Speech-to-Text).

DESCRIÇÃO LÓGICA:
Atua como um vigia da pasta "audio". Assim que o Módulo Gravador cria um novo arquivo .wav, este script o detecta, verifica se está no formato exigido (16 kHz) e o envia para a nuvem através da API ultrarrápida da Groq (Modelo Whisper). Após receber o texto de volta, ele salva a transcrição em um arquivo JSON e deleta o arquivo de áudio pesado para não lotar o disco rígido.

FLUXO DE DADOS ASCII:
 [ gravador_inteligente.py ] 
              |
       (Salva arquivo)
              v
     +-------------------+
     | Pasta TCC7/audio/ | <--- (Monitora a cada 2 seg) ---+
     +-------------------+                                 |
              |                                            |
        (Novo .wav)                                        |
              |                                            |
              v                                            |
    [ Lê e valida 16kHz ]                                  |
              |                                [ transcritor.py ]
              v                                            |
  (Envia Binário para API Groq)                            |
              |                                            |
              v                                            |
    [ Retorna Texto em PT-BR ]                             |
              |                                            |
      +-------+-------+                                    |
      |               |                                    |
      v               v                                    |
[ Salva .json ] [ Deleta .wav ] ---------------------------+
Para gerar esse arquivo automaticamente agora mesmo na máquina onde tudo funcionou, rode no terminal (com seu venv ativado):



==============================================================================================================================================cerebro_ia

======================================================
O FLUXOGRAMA DEFINITIVO DA SUA TESE
======================================================
[ 1. angulo5.py ] 
   (Detecção Visual -> Envia Nome e Distância)
       |
       v
[ 2. gravador.py ] 
   (Ouve som alto? Alguém na câmera? -> Grava WAV)
       |
       v
[ 3. transcritor.py ] 
   (Lê WAV -> Envia p/ Groq/Whisper -> Salva JSON)
       |
       v
[ 4. cerebro_ia.py ] 
   (Lê JSON -> LLama3 + Planilha CSV -> Gera Resposta)
       |
       v
[ 5. servidor_fala.py ]
   (Recebe Resposta -> Gera Áudio -> Toca no auto-falante)
       |
       v
[ 6. interface3.py ]
   (Recebe Status -> Anima os olhos e a boca)

pip freeze > requirements.txt

========================================================================================================================================================FILTRO DESANINADE 

[ Retorno do LLama3 ]
             |
             v
   +-------------------+
   | Filtro de Texto   |
   +-------------------+
             |
      Contém "error"? 
        /          \
    (SIM)         (NÃO)
     /              \
[Fala Padrão]     [Fala Original]
"Tive falha"      "Resistor na caixa 3"
     \              /
      v            v
  [ servidor_fala.py ]






Abre o terminal na pasta TCC7.

Digita venv\Scripts\activate para ligar a bolha.

Digita python supervisor.py para rodar o projeto inteiro.

coisas importantes 
https://alphacephei.com/vosk/models

atalhos 

cd C:\Users\gonca\OneDrive\Desktop\TCC\TCC7
pip install -r requirements.txt
venv\Scripts\activate
python supervisor.py
python escutar.py
python teste_apagar.py

=============================================================================
                          ARQUITETURA TCC7 (UDP)
=============================================================================
 
  [ VISÃO ]       [ ÁUDIO IN ]       [ CÉREBRO IA ]       [ ÁUDIO OUT ]
  angulo5.py ---> gravador.py  --->  transcritor.py --->  servidor_fala.py
 (YuNet/SFace)     (Threshold)       (Whisper/Groq)           (gTTS)
      |                |                   |                    |
   [ UDP ]          [ UDP ]             [ UDP ]              [ UDP ]
      |________________|___________________|____________________|
                               |
                        [ SUPERVISOR ]
                      supervisor_geral.py
                      (Monitoramento de SO)
                               |
                    [ IHM ]         [ DADOS ]
                 interface3.py   salvador_banco.py
                 (Matriz LEDs)       (SQLite)

=============================================================================
