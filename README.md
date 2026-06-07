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
