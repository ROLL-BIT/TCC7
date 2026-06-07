#include <MD_MAX72xx.h>
#include <driver/pcnt.h> // Biblioteca de Hardware para os Encoders

// --- CONFIGURAÇÃO DA MATRIZ ---
#define HARDWARE_TYPE MD_MAX72XX::GENERIC_HW
#define MAX_DEVICES 4
#define DATA_PIN 27 
#define CLK_PIN 12  
#define CS_PIN 14   
MD_MAX72XX mx = MD_MAX72XX(HARDWARE_TYPE, DATA_PIN, CLK_PIN, CS_PIN, MAX_DEVICES);

// --- CONFIGURAÇÃO DOS MOTORES ---
#define IN1 32 
#define IN2 33 
#define IN3 25 
#define IN4 26 

// --- CONFIGURAÇÃO DOS ENCODERS ---
#define ENCODER1_GPIO 34
#define ENCODER2_GPIO 35
#define CM_POR_PULSO (15.0 / 180.0)

// --- VARIÁVEIS DO SISTEMA ---
byte buffer_recebido[37]; // Aumentado para 37 bytes (O último é o comando de zerar)
unsigned long tempo_ultima_msg = 0;
unsigned long tempo_telemetria = 0;
bool modo_erro = true; 

float vel_atual_L = 0, vel_atual_R = 0;
int vel_alvo_L = 0, vel_alvo_R = 0;
unsigned long tempo_rampa = 0;
const float PASSO_ACELERACAO = 15.0; 

// =========================================================================
// FUNÇÕES DOS ENCODERS (PCNT)
// =========================================================================
static void configurarPCNT(pcnt_unit_t unidade, int gpio) {
  pinMode(gpio, INPUT);
  pcnt_config_t config = {};
  config.pulse_gpio_num = gpio;
  config.ctrl_gpio_num = PCNT_PIN_NOT_USED;
  config.channel = PCNT_CHANNEL_0;
  config.unit = unidade;
  config.pos_mode = PCNT_COUNT_INC;
  config.neg_mode = PCNT_COUNT_DIS;
  config.lctrl_mode = PCNT_MODE_KEEP;
  config.hctrl_mode = PCNT_MODE_KEEP;
  config.counter_h_lim = 32767;
  config.counter_l_lim = -32768;
  pcnt_unit_config(&config);

  pcnt_set_filter_value(unidade, 500);  
  pcnt_filter_enable(unidade);
  pcnt_counter_pause(unidade);
  pcnt_counter_clear(unidade);
  pcnt_counter_resume(unidade);
}

void iniciarEncoders() {
  configurarPCNT(PCNT_UNIT_0, ENCODER1_GPIO);
  configurarPCNT(PCNT_UNIT_1, ENCODER2_GPIO);
}

void zerarEncoders() {
  pcnt_counter_pause(PCNT_UNIT_0); pcnt_counter_pause(PCNT_UNIT_1);
  pcnt_counter_clear(PCNT_UNIT_0); pcnt_counter_clear(PCNT_UNIT_1);
  pcnt_counter_resume(PCNT_UNIT_0); pcnt_counter_resume(PCNT_UNIT_1);
}

float getDistanciaEsq() {
  int16_t pulsos;
  pcnt_get_counter_value(PCNT_UNIT_0, &pulsos);
  return pulsos * CM_POR_PULSO;
}

float getDistanciaDir() {
  int16_t pulsos;
  pcnt_get_counter_value(PCNT_UNIT_1, &pulsos);
  return pulsos * CM_POR_PULSO;
}

// =========================================================================
// SETUP
// =========================================================================
void setup() {
  Serial.begin(115200); 
  
  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  
  iniciarEncoders();

  mx.begin();
  mx.control(MD_MAX72XX::INTENSITY, 2); 
  mx.clear();
  
  desenharIconeErro();
  atualizarMatriz();
}

// =========================================================================
// MATRIZ, ERRO E MOTORES
// =========================================================================
void setPixelBuffer(int x, int y, bool estado) {
  if(x < 0 || x > 15 || y < 0 || y > 15) return;
  if(y < 8) {
    if(estado) buffer_recebido[x] |= (1 << y); else buffer_recebido[x] &= ~(1 << y);
  } else {
    if(estado) buffer_recebido[x + 16] |= (1 << (y - 8)); else buffer_recebido[x + 16] &= ~(1 << (y - 8));
  }
}

void desenharIconeErro() {
  for(int i=0; i<32; i++) buffer_recebido[i] = 0;
  for(int i=0; i<16; i++) { setPixelBuffer(i, i, true); setPixelBuffer(i, 15 - i, true); }
  for(int i=0; i<16; i++) { setPixelBuffer(i, 0, true); setPixelBuffer(i, 15, true); setPixelBuffer(0, i, true); setPixelBuffer(15, i, true); }
}

void atualizarMatriz() {
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::OFF); 
  for(int c = 0; c < 8; c++) {
    int col_fisica = 7 - c; 
    mx.setColumn(1, col_fisica, buffer_recebido[c]);      
    mx.setColumn(3, col_fisica, buffer_recebido[c + 8]);  
    mx.setColumn(0, col_fisica, buffer_recebido[c + 16]); 
    mx.setColumn(2, col_fisica, buffer_recebido[c + 24]); 
  }
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::ON); 
}

void processarMotores() {
  if (millis() - tempo_rampa > 10) { 
    tempo_rampa = millis();
    if (vel_atual_L < vel_alvo_L) { vel_atual_L += PASSO_ACELERACAO; if (vel_atual_L > vel_alvo_L) vel_atual_L = vel_alvo_L; } 
    else if (vel_atual_L > vel_alvo_L) { vel_atual_L -= PASSO_ACELERACAO; if (vel_atual_L < vel_alvo_L) vel_atual_L = vel_alvo_L; }
    if (vel_atual_R < vel_alvo_R) { vel_atual_R += PASSO_ACELERACAO; if (vel_atual_R > vel_alvo_R) vel_atual_R = vel_alvo_R; } 
    else if (vel_atual_R > vel_alvo_R) { vel_atual_R -= PASSO_ACELERACAO; if (vel_atual_R < vel_alvo_R) vel_atual_R = vel_alvo_R; }

    if (vel_atual_L > 0) { analogWrite(IN3, (int)vel_atual_L); analogWrite(IN4, 0); } 
    else if (vel_atual_L < 0) { analogWrite(IN3, 0); analogWrite(IN4, (int)-vel_atual_L); } 
    else { analogWrite(IN3, 0); analogWrite(IN4, 0); }

    if (vel_atual_R > 0) { analogWrite(IN1, (int)vel_atual_R); analogWrite(IN2, 0); } 
    else if (vel_atual_R < 0) { analogWrite(IN1, 0); analogWrite(IN2, (int)-vel_atual_R); } 
    else { analogWrite(IN1, 0); analogWrite(IN2, 0); }
  }
}

// =========================================================================
// LOOP PRINCIPAL
// =========================================================================
void loop() {
  processarMotores(); 

  // --- ESCUTA O PYTHON (Controle) ---
  if (Serial.available() >= 37) {
    Serial.readBytes(buffer_recebido, 37);
    tempo_ultima_msg = millis(); 
    modo_erro = false;
    
    int dir_L = buffer_recebido[32]; int vel_L = buffer_recebido[33];
    int dir_R = buffer_recebido[34]; int vel_R = buffer_recebido[35];
    int comando_reset = buffer_recebido[36];

    if (dir_L == 1) vel_alvo_L = vel_L; else if (dir_L == 0) vel_alvo_L = -vel_L; else vel_alvo_L = 0;
    if (dir_R == 1) vel_alvo_R = vel_R; else if (dir_R == 0) vel_alvo_R = -vel_R; else vel_alvo_R = 0;

    // Se o Python mandou o sinal de Reset, zera os encoders
    if (comando_reset == 1) {
      zerarEncoders();
    }

    atualizarMatriz();
  }

  // --- FALA COM O PYTHON (Telemetria) ---
  if (millis() - tempo_telemetria > 100) {
    tempo_telemetria = millis();
    Serial.print("ENC:");
    Serial.print(getDistanciaEsq());
    Serial.print(",");
    Serial.println(getDistanciaDir());
  }

  // --- CÃO DE GUARDA ---
  if (!modo_erro && (millis() - tempo_ultima_msg > 2000)) {
    modo_erro = true;
    vel_alvo_L = 0; vel_alvo_R = 0; 
    desenharIconeErro();
    atualizarMatriz();
  }
}