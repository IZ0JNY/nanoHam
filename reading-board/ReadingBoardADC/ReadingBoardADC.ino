/*
 * ReadingBoardADC.ino
 * nanoHam - reading board
 *
 * Developer: IZ0JNY
 *
 * Legge le tensioni e le manda sulla UART verso la GIGA (fibra ottica).
 *
 * NanoHam (Arduino Nano ESP32):
 *   CH1 V Helix   DFR1184 0x48 (switch A1=0 A0=0), ingresso AIN1, 0..10 V
 *   CH2 V Master  ADC NanoHam A1 (V_in2), partitore 1:10
 *   CH3 V Slave   ADC NanoHam A2 (V_in3), partitore 1:5
 *   CH4 V Aux     ADC NanoHam A3 (V_in4), partitore 1:5
 *   CH5 T box       LM35 su A6, gradi C   (come nel firmware nanoHam_09)
 *   CH6 T heatsink  LM35 su A7, gradi C
 *   CH7 In 1        ingresso logico GPIO 6, 0/1 (HIGH = 1)
 *   CH8 In 2        ingresso logico GPIO 7, 0/1
 *   CH9 I A0        corrente ACS712-30A su A0, ampere (66 mV/A)
 *   CH10 I INA      corrente, ampere: INA260 (0x40 o 0x41, fino a 15 A) oppure INA219 (0x40, shunt 0,1 ohm)
 *   CH11            DFR1184 0x48 ingresso AIN2, 0..10 V
 *   CH12 / CH13     secondo DFR1184 0x49 (switch A1=0 A0=1), AIN1 / AIN2, 0..10 V
 *                   (facoltativo: se manca, CH12/CH13 non vengono mandati)
 *   CH14 V INA      tensione misurata dall'INA260 o dall'INA219, volt
 *   CH21 / CH22     stato delle uscite Out 1 (GPIO 4) / Out 2 (GPIO 5), 0/1
 *   Per CH2..CH4 si manda la tensione vera all'ingresso della NanoHam
 *   (pin x partitore), quindi sulla GIGA la scala di questi canali e' 1.
 *   CH5..CH22 li legge il programma per PC (pc-app/); la GIGA li ignora.
 *
 * Uscite (solo NanoHam): GPIO 4 = Out 1, GPIO 5 = Out 2, spente all'accensione.
 * Si comandano dalla fibra con una riga "OUT<n>,<0|1>\n" (es. "OUT1,1"),
 * oppure dal monitor seriale USB con "OUT 1 1". Lo stato torna in CH21/CH22.
 *
 * Wi-Fi (solo NanoHam): la NanoHam entra nella rete Wi-Fi di casa, si chiama
 * <nome>.local (predefinito nanoham.local) e apre un server TCP sulla porta 4000
 * (un client alla volta). Sul Wi-Fi passano le stesse righe della fibra e gli
 * stessi comandi OUT. Modalita' (salvata nella scheda):
 *   FIBER = solo fibra (predefinita, Wi-Fi spento)
 *   WIFI  = solo Wi-Fi (la fibra non trasmette, ma accetta ancora i comandi)
 *   BOTH  = fibra e Wi-Fi insieme
 * Senza modulo fibra la UART trasmette lo stesso (niente controllo di flusso):
 * i dati si perdono e basta, il resto funziona.
 * Configurazione, dalla fibra o dal Wi-Fi (righe, maiuscole, una per valore):
 *   WIFISSID,<rete>   WIFIPASS,<password>   WIFINAME,<nome>   WIFIMODE,<FIBER|WIFI|BOTH>
 * oppure dal monitor seriale USB:
 *   WIFI SSID <rete> | WIFI PASS <password> | WIFI NAME <nome> | WIFI MODE <FIBER|WIFI|BOTH> | WIFI
 * Stato ogni 5 s (e dopo ogni comando WIFI), su fibra e Wi-Fi:
 *   #WIFI,<FIBER|WIFI|BOTH>,<OFF|NOSSID|CONNECTING|OK>,<ip>,<rssi dBm>,<nome>,<rete>
 * Ricerca reti: "WIFISCAN" da fibra o Wi-Fi, "WIFI SCAN" dal monitor seriale USB. Dopo 2-5 s:
 *   "#SCAN,<n>", n righe "#NET,<rssi dBm>,<0 aperta|1 protetta>,<rete>" (piu' forte prima), "#SCANEND,<n>"
 *   (n < 0: ricerca non riuscita, -1 troppo lunga, -2 rifiutata dal Wi-Fi). Il segnale e' quello che vede la NanoHam.
 * Identita' (ogni 5 s insieme allo stato Wi-Fi): "#ID,<codice>,<nome>"
 *   codice = codice di fabbrica del chip ESP32 (12 cifre esadecimali, non cambia: e' il numero di serie)
 *   nome   = nome scelto dall'utente (es. 10GHz), salvato nella scheda: "LABEL,<nome>" da fibra o Wi-Fi,
 *            "LABEL <nome>" dal monitor seriale USB (massimo 24 caratteri, senza virgole).
 * Attenzione: sull'ESP32-S3 l'ADC2 (A4..A7, quindi gli LM35 su A6/A7) e' condiviso
 * col Wi-Fi: con il Wi-Fi acceso CH5/CH6 possono saltare o leggere male (solo scheda 1.1).
 *
 * Scheda 1.1 o 2.0 (salvata nella scheda, predefinita 1.1): lo stesso firmware va su tutte e due.
 * Sulla 2.0 cambiano i partitori di A0..A3 (DIV_20) e in piu' ci sono:
 *   CH5/CH6 LM35 letti su D2/D3 (ADC1): funzionano anche con il Wi-Fi acceso
 *   CH23 / CH24     stato dei rele' RL1 (D8) / RL2 (D9), comandi "OUT3,<0|1>" / "OUT4,<0|1>"
 *   CH25 / CH26     tensione impostata sulle uscite DAC A / B (MCP4728 a 0x60, 0..5 V)
 * Comandi della scheda, da fibra o Wi-Fi, con somma di controllo "*HH" in fondo (XOR dei byte prima di '*',
 * due cifre esadecimali): una riga disturbata non deve muovere un'uscita. Dal monitor USB: uguali, senza "*HH".
 *   HW,<11|20>                          tipo di scheda
 *   INPOL,<1|2>,<H|L>                   livello che vale "attivo" (1) per IN1 / IN2
 *   A0,<A|V>                            CH9 = ampere (ACS712) oppure volt all'ingresso READ1
 *   DAC<A|B>,MAN,<volt>                 uscita a mano (all'accensione riparte da 0 V)
 *   DAC<A|B>,PROP,<ch>,<in0>,<in1>,<out0>,<out1>    proporzionale al canale, fermo agli estremi
 *   DAC<A|B>,THR,<ch>,<soglia>,<isteresi>,<sotto>,<sopra>
 *                                       "sopra" se il canale supera la soglia, "sotto" se scende a soglia - isteresi
 *   CALGET                              manda i coefficienti di calibrazione
 *   CALRAW,<id>                         per 10 s manda anche il valore grezzo di quel canale (id 1..6, 9; 0 = basta)
 *   CALSET,<id>,<gain>,<offset>,<aaaammgg>   salva i coefficienti (id 1..4, 9 = A0 in volt, A, B,
 *                                       5 e 6 = temperature, C = CH9 in ampere)
 * Risposte (stato ogni 5 s e dopo ogni comando):
 *   #HW,<11|20>,<firmware>,<DAC presente 0|1>,<IN1 H|L>,<IN2 H|L>,<A0 A|V>
 *   #DAC<A|B>,<MAN|PROP|THR>,...        come il comando
 *   #CAL<id>,<gain>,<offset>,<data>     solo dopo CALGET e CALSET
 *   #RAW<id>,<valore>                   solo dopo CALRAW
 * Se il canale che guida un DAC non arriva da 1 s, quell'uscita va a 0 V.
 *
 * Altre schede (UNO R4 WiFi, prove): due DFR1184
 *   Modulo A  0x48 (A1=0 A0=0)  AIN1 -> CH1, AIN2 -> CH2
 *   Modulo B  0x49 (A1=0 A0=1)  AIN1 -> CH3, AIN2 -> CH4
 *
 * Protocollo (vedi control-board/GigaMeasureDisplay/PROTOCOLLO.md):
 *   una riga per misura "CH<n>,<valore>\n", 115200 8N1; verso la NanoHam
 *   "OUT<n>,<0|1>\n" e le righe WIFI... qui sopra. Le righe che iniziano con '#'
 *   sono informazioni (stato del Wi-Fi), non misure.
 *
 * Il DFR1184 ha un microcontrollore a bordo davanti all'ADS1115: si scrive il
 * canale nel registro 0x20, il modulo impiega ~50 ms ad aggiornare, poi si
 * leggono 3 byte dal registro 0x31 (valore in centesimi di mV, big endian).
 * La libreria DFRobot aspetta 50 ms con delay() a ogni lettura, quindi 4 canali
 * richiederebbero ~200 ms. Qui i due moduli cambiano canale insieme e si
 * aspetta una sola volta: un giro completo dei 4 canali dura ~100 ms, senza
 * bloccare il loop.
 */

#include <Wire.h>
#include <EEPROM.h>
#if defined(ARDUINO_NANO_ESP32)
#include <WiFi.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#endif

// Matrice LED 12x8 della UNO R4 WiFi: mostra la tensione di MATRIX_CH.
// Sulle altre schede (NanoHam) questa parte non viene compilata.
#if defined(ARDUINO_UNOR4_WIFI)
#define USE_LED_MATRIX
#include "Arduino_LED_Matrix.h"
#endif

// ---------------- configurazione ----------------

// Schede previste:
//  - Arduino UNO R4 WiFi (prove): Serial1 = D0 (RX) / D1 (TX), I2C = pin SDA/SCL
//    vicino ad AREF (Wire). Il connettore Qwiic della R4 e' Wire1, non Wire.
//  - NanoHam (Arduino Nano ESP32, FQBN arduino:esp32:nano_nora): la UART su
//    D0 (RX) / D1 (TX) e' Serial0; I2C su A4 (SDA) / A5 (SCL), bus condiviso con
//    l'INA219 della NanoHam (0x40, nessun conflitto con 0x48/0x49).
//    Logica a 3,3 V: alimentare DFR1184 e TEL0153 a 3,3 V.
// Porta seriale verso il modulo in fibra.
#if defined(ARDUINO_NANO_ESP32)
#define NANOHAM
#define LINK_SERIAL   Serial0
#else
#define LINK_SERIAL   Serial1
#endif
#define LINK_BAUD     115200
#define I2C_BUS       Wire

// Canale mostrato sulla matrice LED della R4 (testo fisso, senza scorrimento).
const uint8_t  MATRIX_CH       = 1;
const uint16_t MATRIX_STEP_MS  = 200;   // aggiornamento della matrice
// Riepilogo su USB ogni PRINT_MS.
const uint16_t PRINT_MS        = 500;

// Numero di moduli DFR1184 montati (1 o 2).
#define NUM_MODULES   2        // sulla NanoHam il secondo (0x49) e' facoltativo

#ifdef NANOHAM
// Ingressi analogici della NanoHam (come nel firmware nanoHam_09):
// pin, rapporto (valore mandato = volt al pin x rapporto), canale del protocollo.
// LM35: 10 mV/grado C, quindi rapporto 100 -> gradi C (come readTemperature).
struct NanoInput { uint8_t pin; float ratio; uint8_t ch; uint32_t sumMv; uint16_t n; };
#define NANO_NIN 6
NanoInput nanoIn[NANO_NIN] = {
  { A0,   1.0f, 9, 0, 0 },   // ACS712 (volt al pin, convertiti in A in nanoTask)
  { A1,  10.0f, 2, 0, 0 },   // V_in2 -> V Master
  { A2,   5.0f, 3, 0, 0 },   // V_in3 -> V Slave
  { A3,   5.0f, 4, 0, 0 },   // V_in4 -> V Aux
  { A6, 100.0f, 5, 0, 0 },   // LM35 -> T box
  { A7, 100.0f, 6, 0, 0 },   // LM35 -> T heatsink
};
// Ingressi logici (nanoHam_09: GPIO 6 e 7, INPUT, HIGH = acceso): pin, canale.
struct NanoDigital { uint8_t pin; uint8_t ch; };
NanoDigital nanoDin[2] = {
  { 6, 7 },                  // In 1
  { 7, 8 },                  // In 2
};
// Uscite (nanoHam_09: Out_1 = GPIO 4, Out_2 = GPIO 5, HIGH = acceso): pin, canale di stato.
struct NanoOutput { uint8_t pin; uint8_t ch; bool on; };
NanoOutput nanoOut[4] = {
  { 4, 21, false },          // Out 1
  { 5, 22, false },          // Out 2
  { 8, 23, false },          // rele' RL1 (solo scheda 2.0)
  { 9, 24, false },          // rele' RL2 (solo scheda 2.0)
};
// Scheda 2.0: uscite DAC A / B, MCP4728 (Vref interno 2,048 V) + MCP6002 a guadagno 2,5.
const char     FW_VERSION[]  = "0.7.1";
const uint8_t  ADDR_DAC      = 0x60;
const float    DAC_FULL_V    = 5.12f;    // 2,048 V x 2,5, codice 4096
const float    DAC_MAX_V     = 5.0f;
const uint8_t  DAC_CH        = 25;       // CH25 = DAC A, CH26 = DAC B
const uint16_t DAC_MS        = 50;
const uint16_t DAC_STALE_MS  = 1000;     // canale sorgente fermo da tanto: uscita a 0 V
const uint8_t  SRC_CH_MAX    = 20;       // un DAC segue solo le misure (CH1..CH20), non le uscite
enum DacMode : uint8_t { DAC_MAN = 0, DAC_PROP = 1, DAC_THR = 2 };
struct DacCfg { uint8_t mode; uint8_t src; float p[4]; };   // PROP: in0 in1 out0 out1; THR: soglia isteresi sotto sopra
DacCfg   dacCfg[2]  = { { DAC_MAN, 1, { 0, 10, 0, 5 } }, { DAC_MAN, 1, { 0, 10, 0, 5 } } };
float    dacMan[2]  = { 0, 0 };          // valore a mano: non si salva, all'accensione 0 V
float    dacCal[2][2] = { { 1, 0 }, { 1, 0 } };   // gain, offset (volt)
float    extCal[3][2] = { { 1, 0 }, { 1, 0 }, { 1, 0 } };   // gain, offset di CH5, CH6 (gradi C) e CH9 in ampere
uint8_t  hwRev      = 11;                // 11 = scheda 1.1, 20 = scheda 2.0
uint8_t  inPol[2]   = { 255, 255 };      // 1 = attivo alto, 0 = attivo basso, 255 = predefinito della scheda
float    lastVal[SRC_CH_MAX + 1];        // ultimo valore mandato per canale, per i DAC
uint32_t lastValAt[SRC_CH_MAX + 1];      // 0 = mai arrivato
uint8_t  rawCh      = 0;                 // canale di cui mandare anche il grezzo (CALRAW)
uint32_t rawSince   = 0;
// ACS712-30A su A0, come readCurrent() di nanoHam_09: I = 1.51 * (V - 1.65) / sensibilita'.
const float ACS_ZERO_V = 1.65f;
// Sensibilita' in V/A, datasheet Allegro: 66 mV/A (63-69). Fino alla 0.6 erano 56 mV/A, come in nanoHam_09, non misurati:
// la corrente risultava circa il 18 % in piu'.
const float ACS_SENS   = 0.066f;
const float ACS_K      = 1.51f;
// Partitori nominali (volt all'ingresso = volt al pin x rapporto) di A0..A3. Sulla 1.1 restano quelli di sempre,
// a cui si riferiscono le calibrazioni gia' salvate. L'errore delle resistenze si toglie con la calibrazione.
const float DIV_11[4]  = { ACS_K, 10.0f, 5.0f, 5.0f };
const float DIV_20[4]  = { 1.75f, 11.0f, 5.7f, 5.7f };
float a0Ratio = ACS_K;
// INA219 (0x40, default di accensione: 32 V, +-320 mV, 12 bit, continuo).
const uint8_t  ADDR_INA219  = 0x40;
const float    INA_SHUNT    = 0.1f;   // ohm, R100 del modulo (3,2 A max)
const uint16_t INA_MS       = 100;
// INA260 (shunt interno, 15 A, 36 V): 0x40 come l'INA219, o 0x41 con il ponticello A0. Si riconosce dai due registri
// di identita', che l'INA219 non ha. Se c'e', CH10 e CH14 vengono da lui, altrimenti dall'INA219.
const uint8_t  INA260_ADDR[2] = { 0x40, 0x41 };
const uint16_t INA260_MFG     = 0x5449;   // registro 0xFE
const uint16_t INA260_DIE     = 0x2270;   // registro 0xFF, gli ultimi 4 bit sono la revisione
const uint16_t INA260_CONFIG  = 0x6527;   // continuo, 1,1 ms, media di 16 letture (circa 35 ms)
const float    INA260_LSB     = 0.00125f; // 1,25 mA e 1,25 mV per bit
const uint16_t INA_FIND_MS    = 1000;
// Oversampling: l'ADC della ESP32 e' a 12 bit; con 4^4 = 256 campioni mediati
// per ogni invio si guadagnano 4 bit di risoluzione (16 bit equivalenti). Il
// rumore dell'ADC fa da "dither". Migliora la risoluzione, non la linearita':
// per l'accuratezza serve la calibrazione (CAL AUTO).
const uint16_t NANO_OVERSAMPLE = 256;    // campioni per misura e per canale
const uint8_t  NANO_BURST      = 26;     // campioni per canale a ogni passo
const uint16_t NANO_SAMPLE_MS  = 10;     // un passo ogni 10 ms -> 256 in ~100 ms
const uint16_t NANO_SEND_MS    = 100;    // invio CH2..CH10, CH14, CH21, CH22
#endif

// Seriale di debug su USB (commentare per disattivare).
#define DEBUG_SERIAL  Serial

// La seriale USB non deve mai bloccare il loop: sulla Nano ESP32, se il PC apre
// e chiude la porta senza leggere, il buffer si riempie e print() si blocca,
// fermando anche l'invio in fibra. Si scrive solo se c'e' posto nel buffer.
#ifdef DEBUG_SERIAL
#define DBG_OK()  (DEBUG_SERIAL.availableForWrite() >= 48)   // il buffer USB della Nano ESP32 e' di 64 byte: con 80 non scriveva mai
#endif

const uint8_t  ADDR_MOD_A      = 0x48;   // CH1, CH2
const uint8_t  ADDR_MOD_B      = 0x49;   // CH3, CH4

const uint8_t  REG_CHANNEL     = 0x20;   // selezione canale (1 o 2)
const uint8_t  REG_DATA        = 0x31;   // 3 byte, valore in 0.01 mV

const uint16_t SETTLE_MS       = 50;     // attesa dopo il cambio canale
const uint16_t RETRY_MS        = 1000;   // nuovo tentativo su un modulo assente

// ---------------- stato ----------------

struct Module {
  uint8_t  addr;
  uint8_t  ch[2];       // canale del protocollo per AIN1 / AIN2 (0 = non inviato)
  bool     present;
  bool     skipNext;    // salta la prima lettura dopo una riconnessione
  uint32_t lastTry;
};

Module mods[NUM_MODULES] = {
#ifdef NANOHAM
  { ADDR_MOD_A, {1, 11}, false, false, 0 },  // AIN1 = V Helix, AIN2 = CH11
  { ADDR_MOD_B, {12, 13}, false, false, 0 }, // facoltativo
#else
  { ADDR_MOD_A, {1, 2}, false, false, 0 },
  { ADDR_MOD_B, {3, 4}, false, false, 0 },
#endif
};

float    lastV[5] = { -1, -1, -1, -1, -1 };   // ultima tensione per CH1..CH4 (<0 = nessun dato)
uint32_t lastPrint = 0;
bool     a0Volts = false;  // A0: false = ampere (ACS712), true = volt all'ingresso
uint8_t  wizCh = 0;        // calibrazione guidata: 0 = non attiva, altrimenti canale 1..4

uint8_t  ain = 1;          // ingresso in conversione su entrambi i moduli (1/2)
uint32_t switchedAt = 0;   // millis() del cambio canale

// ---------------- I2C ----------------

bool probe(uint8_t addr) {
  I2C_BUS.beginTransmission(addr);
  return I2C_BUS.endTransmission() == 0;
}

bool selectInput(Module &m, uint8_t input) {
  I2C_BUS.beginTransmission(m.addr);
  I2C_BUS.write(REG_CHANNEL);
  I2C_BUS.write(input);
  return I2C_BUS.endTransmission() == 0;
}

// Ritorna la tensione in volt, o un valore negativo se la lettura fallisce.
float readVolts(Module &m) {
  I2C_BUS.beginTransmission(m.addr);
  I2C_BUS.write(REG_DATA);
  if (I2C_BUS.endTransmission() != 0) return -1.0f;

  if (I2C_BUS.requestFrom(m.addr, (uint8_t)3) != 3) return -1.0f;
  uint32_t raw = ((uint32_t)I2C_BUS.read() << 16);
  raw |= ((uint32_t)I2C_BUS.read() << 8);
  raw |= (uint32_t)I2C_BUS.read();

  return raw / 100000.0f;   // 0.01 mV -> V
}

void markLost(Module &m) {
  if (m.present) {
#ifdef DEBUG_SERIAL
    if (DBG_OK()) {
    DEBUG_SERIAL.print("Modulo 0x");
    DEBUG_SERIAL.print(m.addr, HEX);
    DEBUG_SERIAL.println(" non risponde");
    }
#endif
  }
  m.present = false;
  m.lastTry = millis();
}

void tryReconnect(Module &m) {
  if (m.present || millis() - m.lastTry < RETRY_MS) return;
  m.lastTry = millis();
  if (probe(m.addr) && selectInput(m, ain)) {
    m.present = true;
    m.skipNext = true;  // non ha avuto il tempo di assestarsi
#ifdef DEBUG_SERIAL
    if (DBG_OK()) {
    DEBUG_SERIAL.print("Modulo 0x");
    DEBUG_SERIAL.print(m.addr, HEX);
    DEBUG_SERIAL.println(" trovato");
    }
#endif
  }
}

// ---------------- UART ----------------

// ---------------- calibrazione ----------------
//
// Ogni canale: valore inviato = grezzo * gain + offset
// (grezzo = tensione DFR1184 per CH1, pin x partitore per CH2..CH4).
// Comandi dal monitor seriale USB (115200, fine riga "a capo"):
//   CAL AUTO            procedura guidata su tutti i canali (vedi wizTask)
//   CAL SHOW            mostra gain, offset e valore grezzo attuale
//   CAL <n> LO <volt>   punto basso: tensione nota ora sull'ingresso del canale n
//   CAL <n> HI <volt>   punto alto: calcola gain e offset dai due punti e salva
//   CAL <n> <volt>      un punto solo: corregge solo il gain (offset 0) e salva
//   CAL <n> RESET       gain 1, offset 0 (partitore nominale) e salva
// I valori restano in EEPROM (NVS sulla Nano ESP32) anche a scheda spenta.

struct CalData {
  uint32_t magic;
  float gain[5];
  float offset[5];
};
const uint32_t CAL_MAGIC = 0x4E48434CUL;   // "NHCL"
CalData cal;
float lastRaw[5]  = { -1, -1, -1, -1, -1 };
float loRaw[5]    = { 0, 0, 0, 0, 0 };     // punto basso in attesa del punto alto
float loRef[5]    = { 0, 0, 0, 0, 0 };
bool  loSet[5]    = { false, false, false, false, false };

void calDefaults() {
  cal.magic = CAL_MAGIC;
  for (uint8_t i = 0; i < 5; i++) { cal.gain[i] = 1.0f; cal.offset[i] = 0.0f; }
}

// Un posto per tipo di scheda: i partitori sono diversi, e una Nano spostata dalla 1.1 alla 2.0 non deve
// portarsi dietro la calibrazione dell'altra (che resta salvata).
int calAddr() {
#ifdef NANOHAM
  if (hwRev == 20) return 64;
#endif
  return 0;
}

void calLoad() {
#if defined(ARDUINO_ARCH_ESP32)
  EEPROM.begin(64 + sizeof(CalData));
#endif
  EEPROM.get(calAddr(), cal);
  bool ok = cal.magic == CAL_MAGIC;
  for (uint8_t i = 0; i <= 4 && ok; i++)
    ok = isfinite(cal.gain[i]) && isfinite(cal.offset[i]) && cal.gain[i] > 0.1f && cal.gain[i] < 10.0f;
  if (!ok) calDefaults();
}

void calSave() {
  EEPROM.put(calAddr(), cal);
#if defined(ARDUINO_ARCH_ESP32)
  EEPROM.commit();
#endif
}

// ---------------- uscita delle righe: fibra e Wi-Fi ----------------

#ifdef NANOHAM
enum LinkMode : uint8_t { MODE_FIBER = 0, MODE_WIFI = 1, MODE_BOTH = 2 };
const char *const MODE_NAME[] = { "FIBER", "WIFI", "BOTH" };
const uint16_t WIFI_PORT       = 4000;
const uint16_t WIFI_STATUS_MS  = 5000;   // riga #WIFI ogni 5 s
const uint16_t WIFI_FLUSH_MS   = 20;     // le righe per il client TCP partono a pacchetti
Preferences prefs;
uint8_t  linkMode = MODE_FIBER;
String   wifiSsid, wifiPass, wifiName = "nanoham";
String   boardLabel;                     // nome scelto dall'utente (LABEL)
char     chipCode[13];                   // codice di fabbrica del chip, 12 cifre esadecimali
bool     wifiUp = false;                 // rete collegata, server e mDNS avviati
WiFiServer tcpServer(WIFI_PORT);
WiFiClient tcpClient;
char     tcpOut[1024];
uint16_t tcpOutLen = 0;
uint32_t tcpFlushAt = 0, wifiStatusAt = 0, wifiRetryAt = 0;
const uint32_t WIFI_RETRY_MS = 30000;   // rete non trovata: si riprova ogni 30 s
bool     scanBusy = false, scanTempOn = false, scanToUsb = false;
uint8_t  scanTries = 0;
uint32_t scanAt = 0;
const uint8_t  SCAN_MAX_NETS = 20;
const uint32_t SCAN_TIMEOUT_MS = 15000;

void tcpFlush() {
  if (!tcpOutLen) return;
  if (tcpClient && tcpClient.connected()) {
    if (tcpClient.write((const uint8_t *)tcpOut, tcpOutLen) != tcpOutLen) tcpClient.stop();   // client lento o sparito
  }
  tcpOutLen = 0;
  tcpFlushAt = millis();
}

void wifiWrite(const char *s, size_t n) {
  if (linkMode == MODE_FIBER || !tcpClient || !tcpClient.connected()) return;
  if (tcpOutLen + n > sizeof(tcpOut)) tcpFlush();
  if (n > sizeof(tcpOut)) return;
  memcpy(tcpOut + tcpOutLen, s, n);
  tcpOutLen += n;
}
#endif

// Una riga verso il PC / la GIGA: in fibra (se la modalita' lo prevede) e al client Wi-Fi.
// La UART non aspetta nessuno: senza modulo fibra i byte escono e si perdono.
void linkWrite(const char *s, size_t n) {
#ifdef NANOHAM
  if (linkMode != MODE_WIFI) LINK_SERIAL.write((const uint8_t *)s, n);
  wifiWrite(s, n);
#else
  LINK_SERIAL.write((const uint8_t *)s, n);
#endif
}

#ifdef NANOHAM
const char *wifiState() {
  if (linkMode == MODE_FIBER) return "OFF";
  if (!wifiSsid.length()) return "NOSSID";
  return WiFi.status() == WL_CONNECTED ? "OK" : "CONNECTING";
}

String wifiStatusLine() {
  bool ok = linkMode != MODE_FIBER && WiFi.status() == WL_CONNECTED;
  return String("#WIFI,") + MODE_NAME[linkMode] + ',' + wifiState() + ','
       + (ok ? WiFi.localIP().toString() : String("")) + ',' + (ok ? String(WiFi.RSSI()) : String(""))
       + ',' + wifiName + ',' + wifiSsid + '\n';
}

String idLine() {
  return String("#ID,") + chipCode + ',' + boardLabel + '\n';
}

String boardStatusLines();   // stato della scheda (#HW, #DAC), piu' sotto

// Stato e identita' su fibra e Wi-Fi (ogni 5 s e dopo ogni cambio).
void wifiSendStatus() {
  wifiStatusAt = millis();
  String l = wifiStatusLine() + idLine() + boardStatusLines();
  linkWrite(l.c_str(), l.length());
}

bool setLabel(const char *val) {
  if (strlen(val) > 24 || strchr(val, ',')) return false;
  for (const char *c = val; *c; c++) if ((uint8_t)*c < 32) return false;
  boardLabel = val;
  prefs.begin("nanoham", false);
  prefs.putString("label", boardLabel);
  prefs.end();
  wifiSendStatus();
  return true;
}
// Accende / spegne il Wi-Fi secondo modalita', rete e password salvate.
void wifiApply() {
  if (tcpClient) tcpClient.stop();
  tcpOutLen = 0;
  if (wifiUp) { tcpServer.end(); MDNS.end(); wifiUp = false; }
  WiFi.disconnect(true);
  if (linkMode == MODE_FIBER || !wifiSsid.length()) {
    WiFi.mode(WIFI_OFF);
    return;
  }
  WiFi.setHostname(wifiName.c_str());     // prima di mode(), se no l'ESP32 non lo prende
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());     // non blocca: lo stato si guarda in wifiTask
  wifiRetryAt = millis();
}

void wifiLoad() {
  prefs.begin("nanoham", true);
  linkMode = prefs.getUChar("mode", MODE_FIBER);
  if (linkMode > MODE_BOTH) linkMode = MODE_FIBER;
  wifiSsid = prefs.getString("ssid", "");
  wifiPass = prefs.getString("pass", "");
  wifiName = prefs.getString("name", "nanoham");
  boardLabel = prefs.getString("label", "");
  prefs.end();
  uint64_t mac = ESP.getEfuseMac();
  snprintf(chipCode, sizeof(chipCode), "%012llX", (unsigned long long)(mac & 0xFFFFFFFFFFFFULL));
  wifiApply();
}

// key: SSID | PASS | NAME | MODE (gia' maiuscola), val: il resto della riga, maiuscole e minuscole intatte.
bool wifiSet(const char *key, const char *val) {
  prefs.begin("nanoham", false);
  if (strcmp(key, "SSID") == 0 && strlen(val) <= 32) { wifiSsid = val; prefs.putString("ssid", wifiSsid); }
  else if (strcmp(key, "PASS") == 0 && strlen(val) <= 63) { wifiPass = val; prefs.putString("pass", wifiPass); }
  else if (strcmp(key, "NAME") == 0 && strlen(val) >= 1 && strlen(val) <= 24) {
    for (const char *c = val; *c; c++) if (!isalnum(*c) && *c != '-') { prefs.end(); return false; }
    wifiName = val; prefs.putString("name", wifiName);
  }
  else if (strcmp(key, "MODE") == 0) {
    int m = -1;
    for (int i = 0; i <= MODE_BOTH; i++) if (strcasecmp(val, MODE_NAME[i]) == 0) m = i;
    if (m < 0) { prefs.end(); return false; }
    linkMode = m; prefs.putUChar("mode", linkMode);
  }
  else { prefs.end(); return false; }
  prefs.end();
  wifiApply();
  wifiSendStatus();
  return true;
}

// Ricerca delle reti Wi-Fi vicine, senza bloccare il loop (le misure continuano).
// In modalita' fibra il Wi-Fi e' spento: si accende solo per la ricerca e poi si rispegne.
void scanBegin();

void wifiScanStart(bool toUsb) {
  scanToUsb = scanToUsb || toUsb;
  if (scanBusy) return;
  scanTempOn = WiFi.getMode() == WIFI_OFF;
  if (scanTempOn) WiFi.mode(WIFI_STA);
  else if (WiFi.status() != WL_CONNECTED) WiFi.disconnect();   // un collegamento in corso blocca la ricerca
  scanBusy = true;
  scanTries = 1;
  scanBegin();
}

// 150 ms per canale: con la NanoHam gia' collegata la ricerca torna spesso al canale della rete, cosi' resta breve.
void scanBegin() {
  scanAt = millis();
  WiFi.scanDelete();
  WiFi.scanNetworks(true, false, false, 150);
}

void scanLine(const String &l) {
  linkWrite(l.c_str(), l.length());
  if (scanToUsb && DBG_OK()) DEBUG_SERIAL.print(l);
}

void wifiScanTask() {
  if (!scanBusy) return;
  int16_t n = WiFi.scanComplete();
  if (n == WIFI_SCAN_RUNNING && millis() - scanAt < SCAN_TIMEOUT_MS) return;
  if (n == WIFI_SCAN_FAILED && scanTries < 3) {          // rifiutata dal Wi-Fi: si riprova (fino a 3 volte)
    if (scanToUsb && DBG_OK()) DEBUG_SERIAL.printf("Ricerca non riuscita (%d), riprovo\n", n);
    scanTries++;
    scanBegin();
    return;
  }
  if (n < 0 && scanToUsb && DBG_OK()) DEBUG_SERIAL.printf("Ricerca non riuscita (%d)\n", n);
  uint8_t sent = 0;
  int16_t idx[SCAN_MAX_NETS];
  for (int16_t i = 0; i < n && sent < SCAN_MAX_NETS; i++) {   // reti con nome, la piu' forte di ogni nome
    String ss = WiFi.SSID(i);
    bool ok = ss.length() > 0;
    for (uint8_t k = 0; ok && k < ss.length(); k++) if ((uint8_t)ss[k] < 32) ok = false;
    for (uint8_t j = 0; ok && j < sent; j++)
      if (WiFi.SSID(idx[j]) == ss) { if (WiFi.RSSI(i) > WiFi.RSSI(idx[j])) idx[j] = i; ok = false; }
    if (ok) idx[sent++] = i;
  }
  for (uint8_t a = 1; a < sent; a++)                    // piu' forte prima
    for (uint8_t b = a; b > 0 && WiFi.RSSI(idx[b]) > WiFi.RSSI(idx[b - 1]); b--) { int16_t t = idx[b]; idx[b] = idx[b - 1]; idx[b - 1] = t; }
  int16_t cnt = n < 0 ? n : sent;                       // -1 = troppo lunga, -2 = rifiutata dal Wi-Fi
  scanLine(String("#SCAN,") + cnt + '\n');
  for (uint8_t j = 0; j < sent; j++)
    scanLine(String("#NET,") + WiFi.RSSI(idx[j]) + ',' + (WiFi.encryptionType(idx[j]) == WIFI_AUTH_OPEN ? '0' : '1')
             + ',' + WiFi.SSID(idx[j]) + '\n');
  scanLine(String("#SCANEND,") + cnt + '\n');
  WiFi.scanDelete();
  scanBusy = scanToUsb = false;
  if (scanTempOn) WiFi.mode(WIFI_OFF);
  else if (linkMode != MODE_FIBER && wifiSsid.length() && WiFi.status() != WL_CONNECTED) {
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());     // si riprende il collegamento interrotto
    wifiRetryAt = millis();
  }
}

void wifiTask() {
  wifiScanTask();
  if (linkMode != MODE_FIBER && wifiSsid.length()) {
    bool conn = WiFi.status() == WL_CONNECTED;
    if (conn && !wifiUp) {
      wifiUp = true;
      if (MDNS.begin(wifiName.c_str())) MDNS.addService("nanoham", "tcp", WIFI_PORT);
      tcpServer.begin();
      tcpServer.setNoDelay(true);
      wifiSendStatus();
    } else if (!conn && wifiUp && !scanBusy) {
      wifiUp = false;
      if (tcpClient) tcpClient.stop();
      tcpServer.end();
      MDNS.end();
      wifiSendStatus();
    }
    if (wifiUp && tcpServer.hasClient()) {               // un client alla volta: l'ultimo arrivato vince
      if (tcpClient) tcpClient.stop();
      tcpClient = tcpServer.available();
      tcpClient.setNoDelay(true);
      tcpOutLen = 0;
      wifiSendStatus();
    }
    if (!conn && !scanBusy && millis() - wifiRetryAt >= WIFI_RETRY_MS) {   // rete spenta o fuori portata: riprova
      wifiRetryAt = millis();
      WiFi.disconnect();
      WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
    }
    if (millis() - tcpFlushAt >= WIFI_FLUSH_MS) tcpFlush();
  }
  if (millis() - wifiStatusAt >= WIFI_STATUS_MS) wifiSendStatus();
}
#endif

// Posto dei coefficienti di un canale: CH1..CH4, piu' CH9 (A0) nel posto 0 quando si legge in volt; -1 = non calibrato.
int8_t calSlot(uint8_t ch) {
  if (ch >= 1 && ch <= 4) return ch;
  return ch == 9 && a0Volts ? 0 : -1;
}

#ifdef NANOHAM
// Posto in extCal: CH5, CH6, e CH9 quando si legge in ampere; -1 = altri canali.
int8_t extSlot(uint8_t ch) {
  if (ch == 5 || ch == 6) return ch - 5;
  return ch == 9 && !a0Volts ? 2 : -1;
}
#endif

void sendMeasure(uint8_t ch, float raw, bool withSign = false) {
  float volts = raw;
  int8_t slot = calSlot(ch);
  if (slot >= 0) {
    lastRaw[slot] = raw;
    volts = raw * cal.gain[slot] + cal.offset[slot];
  }
#ifdef NANOHAM
  int8_t ext = extSlot(ch);
  if (ext >= 0) volts = raw * extCal[ext][0] + extCal[ext][1];
#endif
  if (volts < 0.0f && !withSign) volts = 0.0f;
  if (ch <= 4) lastV[ch] = volts;
#ifdef NANOHAM
  if (ch <= SRC_CH_MAX) { lastVal[ch] = volts; lastValAt[ch] = millis() | 1; }   // | 1: mai 0, puo' essere 1 ms avanti
  if (rawCh && ch == rawCh) {
    char rb[32];
    int rn = snprintf(rb, sizeof(rb), "#RAW%u,%.5f\n", (unsigned)ch, raw);
    linkWrite(rb, rn);
    if (millis() - rawSince > 10000) rawCh = 0;
  }
#endif
  char buf[32];
  int n = snprintf(buf, sizeof(buf), "CH%u,%s\n", (unsigned)ch, String(volts, 3).c_str());
  if (n > 0) linkWrite(buf, min(n, (int)sizeof(buf) - 1));
}

// Cambia ingresso su tutti i moduli presenti e fa partire l'attesa.
void switchAll(uint8_t input) {
  for (Module &m : mods) {
    if (m.present && !selectInput(m, input)) markLost(m);
  }
  ain = input;
  switchedAt = millis();
}

// ---------------- matrice LED (solo R4 WiFi) ----------------

#ifdef USE_LED_MATRIX
ArduinoLEDMatrix matrix;
uint8_t  frame[8][12];
uint32_t mtxLast = 0;

// Cifre 3x5, ogni riga 3 bit (bit 2 = colonna sinistra).
const uint8_t DIGITS[10][5] = {
  {7,5,5,5,7}, {2,6,2,2,7}, {7,1,7,4,7}, {7,1,7,1,7}, {5,5,7,1,1},
  {7,4,7,1,7}, {7,4,7,5,7}, {7,1,1,1,1}, {7,5,7,5,7}, {7,5,7,1,7},
};
const uint8_t TOP = 1;   // prima riga delle cifre (righe 1..5 di 0..7)

void drawDigit(uint8_t d, uint8_t x) {
  for (uint8_t r = 0; r < 5; r++)
    for (uint8_t c = 0; c < 3; c++)
      if (DIGITS[d][r] & (4 >> c)) frame[TOP + r][x + c] = 1;
}

void drawDot(uint8_t x) { frame[TOP + 4][x] = 1; }

// Testo fisso, aggiornato ogni MATRIX_STEP_MS:
//   0..9.99 V  -> "7.53"  (cifra, punto, cifra, cifra)
//   >= 10 V    -> "10.0"
//   nessun dato -> "--"
void matrixTask() {
  if (millis() - mtxLast < MATRIX_STEP_MS) return;
  mtxLast = millis();

  memset(frame, 0, sizeof(frame));
  float v = lastV[MATRIX_CH];
  if (v < 0.0f) {
    for (uint8_t x = 2; x < 5; x++) frame[TOP + 2][x] = 1;
    for (uint8_t x = 7; x < 10; x++) frame[TOP + 2][x] = 1;
  } else if (v < 9.995f) {
    int cv = (int)(v * 100.0f + 0.5f);       // centesimi di volt
    drawDigit(cv / 100, 0);
    drawDot(3);
    drawDigit((cv / 10) % 10, 5);
    drawDigit(cv % 10, 9);
  } else {
    int dv = (int)(v * 10.0f + 0.5f);        // decimi di volt
    if (dv > 999) dv = 999;
    drawDigit(dv / 100, 0);
    drawDigit((dv / 10) % 10, 4);
    drawDot(7);
    drawDigit(dv % 10, 9);
  }
  matrix.renderBitmap(frame, 8, 12);
}
#endif

#ifdef NANOHAM
uint32_t nanoLastSample = 0, nanoLastSend = 0;

// Ogni NANO_SAMPLE_MS legge NANO_BURST campioni per canale (pochi ms, senza
// bloccare il resto) e li somma. Quando un canale ha NANO_OVERSAMPLE campioni,
// ne fa la media e la manda. analogReadMilliVolts usa la calibrazione di
// fabbrica dell'ADC ESP32 (correzione della curva).
float nanoV[NANO_NIN] = { -1.0f, -1.0f, -1.0f, -1.0f, -1.0f, -1.0f };   // ultima media per canale

// INA219 e INA260: legge un registro a 16 bit; false se non risponde.
bool inaRead(uint8_t addr, uint8_t reg, int16_t &out) {
  I2C_BUS.beginTransmission(addr);
  I2C_BUS.write(reg);
  if (I2C_BUS.endTransmission() != 0) return false;
  if (I2C_BUS.requestFrom(addr, (uint8_t)2) != 2) return false;
  out = (int16_t)(((uint16_t)I2C_BUS.read() << 8) | I2C_BUS.read());
  return true;
}

uint32_t inaLast = 0, inaFindAt = 0;
uint8_t  ina260 = 0;      // indirizzo dell'INA260 trovato, 0 = nessuno
uint16_t inaKind = 0;     // chi manda CH10 e CH14: 260, 219 o 0 = nessuno

void findIna260() {
  int16_t mfg, die;
  for (uint8_t a : INA260_ADDR) {
    if (!inaRead(a, 0xFE, mfg) || !inaRead(a, 0xFF, die)) continue;
    if ((uint16_t)mfg != INA260_MFG || ((uint16_t)die & 0xFFF0) != INA260_DIE) continue;
    I2C_BUS.beginTransmission(a);
    I2C_BUS.write((uint8_t)0x00);
    I2C_BUS.write((uint8_t)(INA260_CONFIG >> 8));
    I2C_BUS.write((uint8_t)(INA260_CONFIG & 0xFF));
    if (I2C_BUS.endTransmission() == 0) { ina260 = a; return; }
  }
}

void inaTask() {
  if (millis() - inaLast < INA_MS) return;
  inaLast = millis();
  int16_t cfg, sh, bus;
  if (!ina260 && (inaFindAt == 0 || millis() - inaFindAt >= INA_FIND_MS)) {
    inaFindAt = millis() | 1;
    findIna260();
  }
  if (ina260) {
    if (!inaRead(ina260, 0x01, sh) || !inaRead(ina260, 0x02, bus)) { ina260 = 0; inaFindAt = 0; inaKind = 0; return; }
    inaKind = 260;
    sendMeasure(10, sh * INA260_LSB, true);                        // con segno: negativa se scorre al contrario
    sendMeasure(14, (uint16_t)bus * INA260_LSB);
    return;
  }
  inaKind = 0;
  // Il bit 14 della configurazione e' sempre 0 sull'INA219 e 1 sull'INA260 (e sull'INA226): se e' 1 il chip e' un altro,
  // per esempio un INA260 che ha appena ripreso a rispondere, e i conti dell'INA219 darebbero valori sbagliati.
  if (!inaRead(ADDR_INA219, 0x00, cfg) || (cfg & 0x4000)) return;
  if (!inaRead(ADDR_INA219, 0x01, sh) || !inaRead(ADDR_INA219, 0x02, bus)) return;    // assente: niente CH10/CH14
  inaKind = 219;
  sendMeasure(10, sh * 0.00001f / INA_SHUNT);                  // shunt: 10 uV per bit
  sendMeasure(14, ((uint16_t)bus >> 3) * 0.004f);              // bus: 4 mV per bit
}

// ---------------- scheda 1.1 / 2.0 ----------------

uint8_t outCount() { return hwRev == 20 ? 4 : 2; }

// Predefinito: 1.1 attivo alto (come sempre); 2.0 attivo basso (contatto pulito, ponticello JP1/JP2 inserito).
bool inActiveHigh(uint8_t i) { return inPol[i] == 255 ? hwRev != 20 : inPol[i] == 1; }

bool     dacPresent = false;
bool     dacHigh[2] = { false, false };       // soglia: stato attuale
int16_t  dacCode[2] = { -1, -1 };             // ultimo codice scritto
uint32_t dacLast = 0, dacTryAt = 0, dacBusyAt = 0, dacRefreshAt = 0;
bool     dacBusy = false;                     // EEPROM del DAC in scrittura (max 50 ms)

// Scrive l'uscita i (0 = A, 1 = B), Vref interno, guadagno 1, subito attiva. (dacWrite e' gia' del core ESP32.)
bool mcpWrite(uint8_t i, uint16_t code) {
  I2C_BUS.beginTransmission(ADDR_DAC);
  I2C_BUS.write((uint8_t)(0x40 | (i << 1)));
  I2C_BUS.write((uint8_t)(0x80 | (code >> 8)));
  I2C_BUS.write((uint8_t)(code & 0xFF));
  return I2C_BUS.endTransmission() == 0;
}

// Cerca il DAC e controlla che la sua EEPROM lo faccia partire da 0 V: la scrive solo se e' diversa.
void dacInit() {
  dacTryAt = millis();
  dacCode[0] = dacCode[1] = -1;
  dacPresent = probe(ADDR_DAC);
  if (!dacPresent) return;
  bool ok = I2C_BUS.requestFrom(ADDR_DAC, (uint8_t)24) == 24;
  if (!ok) { dacPresent = false; return; }
  for (uint8_t k = 0; k < 24; k++) {          // per canale: 3 byte del registro, 3 della EEPROM
    uint8_t b = I2C_BUS.read();
    if (k % 6 == 4 && b != 0x80) ok = false;
    if (k % 6 == 5 && b != 0x00) ok = false;
  }
  if (ok) return;
  I2C_BUS.beginTransmission(ADDR_DAC);
  I2C_BUS.write((uint8_t)0x50);               // scrittura in sequenza A..D, registro ed EEPROM
  for (uint8_t k = 0; k < 4; k++) { I2C_BUS.write((uint8_t)0x80); I2C_BUS.write((uint8_t)0x00); }
  I2C_BUS.endTransmission();
  dacBusy = true;
  dacBusyAt = millis();
}

// Tensione voluta sull'uscita i secondo il modo.
float dacTarget(uint8_t i) {
  const DacCfg &c = dacCfg[i];
  if (c.mode == DAC_MAN) return dacMan[i];
  if (!lastValAt[c.src] || (int32_t)(millis() - lastValAt[c.src]) > DAC_STALE_MS) { dacHigh[i] = false; return 0.0f; }
  float v = lastVal[c.src];
  if (c.mode == DAC_PROP) return c.p[2] + constrain((v - c.p[0]) / (c.p[1] - c.p[0]), 0.0f, 1.0f) * (c.p[3] - c.p[2]);
  if (v > c.p[0]) dacHigh[i] = true;
  else if (v <= c.p[0] - c.p[1]) dacHigh[i] = false;
  return dacHigh[i] ? c.p[3] : c.p[2];
}

void dacTask(bool report) {
  if (hwRev != 20) return;
  if (dacBusy) { if (millis() - dacBusyAt < 60) return; dacBusy = false; }
  if (!dacPresent) {
    if (millis() - dacTryAt >= RETRY_MS) { dacInit(); if (dacPresent) wifiSendStatus(); }
    return;
  }
  if (!report && millis() - dacLast < DAC_MS) return;
  dacLast = millis();
  bool refresh = millis() - dacRefreshAt >= 1000;           // riscritto ogni secondo: se il DAC si e' riavviato riprende
  if (refresh) dacRefreshAt = millis();
  for (uint8_t i = 0; i < 2; i++) {
    float t = constrain(dacTarget(i), 0.0f, DAC_MAX_V);
    int16_t code = 0;                                       // 0 V = sempre codice 0
    if (t > 0.0f) code = constrain((int)lroundf((t * dacCal[i][0] + dacCal[i][1]) / DAC_FULL_V * 4096.0f), 0, 4095);
    if (code != dacCode[i] || refresh) {
      if (!mcpWrite(i, code)) { dacPresent = false; dacTryAt = millis(); wifiSendStatus(); return; }
      dacCode[i] = code;
    }
    if (report) sendMeasure(DAC_CH + i, t);
  }
}

// Pin e sensori secondo la scheda. Rele' e DAC partono spenti; sulla 1.1 D2, D3, D8 e D9 non si toccano.
void hwApply() {
  nanoIn[4].pin = hwRev == 20 ? D2 : A6;
  nanoIn[5].pin = hwRev == 20 ? D3 : A7;
  const float *div = hwRev == 20 ? DIV_20 : DIV_11;
  a0Ratio = div[0];
  for (uint8_t i = 1; i < 4; i++) nanoIn[i].ratio = div[i];
  for (uint8_t i = 0; i < NANO_NIN; i++) {
    nanoIn[i].sumMv = 0; nanoIn[i].n = 0; nanoV[i] = -1.0f;
    analogSetPinAttenuation(nanoIn[i].pin, ADC_11db);
  }
  for (uint8_t i = 2; i < 4; i++) {
    nanoOut[i].on = false;
    if (hwRev == 20) { digitalWrite(nanoOut[i].pin, LOW); pinMode(nanoOut[i].pin, OUTPUT); }
  }
  dacMan[0] = dacMan[1] = 0.0f;
  dacHigh[0] = dacHigh[1] = false;
  if (hwRev == 20) dacInit();
  else dacPresent = false;
}

bool calCoefOk(float g, float o) { return isfinite(g) && isfinite(o) && g > 0.1f && g < 10.0f && fabsf(o) < 10.0f; }

// Temperature e corrente: in NVS, a parte da CalData, che resta com'e' (le calibrazioni di CH1..CH4 gia' salvate non
// si toccano). Una per tipo di scheda, come le altre.
const char *extKey() { return hwRev == 20 ? "xcal20" : "xcal11"; }

void extCalLoad() {
  float g[3][2];
  prefs.begin("nanoham", true);
  bool ok = prefs.getBytes(extKey(), g, sizeof(g)) == sizeof(g);
  prefs.end();
  for (uint8_t i = 0; i < 3; i++) {
    bool good = ok && calCoefOk(g[i][0], g[i][1]);
    extCal[i][0] = good ? g[i][0] : 1.0f;
    extCal[i][1] = good ? g[i][1] : 0.0f;
  }
}

void hwSet(uint8_t rev) {
  if (rev == hwRev) return;
  if (hwRev == 20) {                                        // dalla 2.0 alla 1.1: tutto spento, poi pin liberi
    for (uint8_t i = 2; i < 4; i++) { digitalWrite(nanoOut[i].pin, LOW); pinMode(nanoOut[i].pin, INPUT); }
    if (dacPresent) for (uint8_t i = 0; i < 2; i++) mcpWrite(i, 0);
  }
  hwRev = rev;
  calLoad();
  extCalLoad();
  prefs.begin("nanoham", false);
  prefs.putUChar("hw", rev);
  prefs.end();
  hwApply();
}

bool dacCfgOk(const DacCfg &c) {
  if (c.mode > DAC_THR || c.src < 1 || c.src > SRC_CH_MAX) return false;
  for (float x : c.p) if (!isfinite(x)) return false;
  if (c.p[2] < 0 || c.p[2] > DAC_MAX_V || c.p[3] < 0 || c.p[3] > DAC_MAX_V) return false;
  return c.mode != DAC_PROP ? c.p[1] >= 0 : c.p[0] != c.p[1];
}

// Prima di wifiLoad: impostazioni della scheda salvate in NVS.
void hwLoad() {
  prefs.begin("nanoham", true);
  hwRev = prefs.getUChar("hw", 11) == 20 ? 20 : 11;
  inPol[0] = prefs.getUChar("pol1", 255);
  inPol[1] = prefs.getUChar("pol2", 255);
  a0Volts = prefs.getUChar("a0v", 0) == 1;
  DacCfg c;
  float g[2];
  for (uint8_t i = 0; i < 2; i++) {
    if (prefs.getBytes(i ? "dacB" : "dacA", &c, sizeof(c)) == sizeof(c) && dacCfgOk(c)) dacCfg[i] = c;
    if (prefs.getBytes(i ? "dcalB" : "dcalA", g, sizeof(g)) == sizeof(g) && calCoefOk(g[0], g[1])) {
      dacCal[i][0] = g[0]; dacCal[i][1] = g[1];
    }
  }
  prefs.end();
  extCalLoad();
}

String dacLine(uint8_t i) {
  const DacCfg &c = dacCfg[i];
  char b[96];
  if (c.mode == DAC_MAN) snprintf(b, sizeof(b), "#DAC%c,MAN,%.3f\n", 'A' + i, dacMan[i]);
  else snprintf(b, sizeof(b), "#DAC%c,%s,%u,%.3f,%.3f,%.3f,%.3f\n", 'A' + i, c.mode == DAC_PROP ? "PROP" : "THR",
                (unsigned)c.src, c.p[0], c.p[1], c.p[2], c.p[3]);
  return String(b);
}

String boardStatusLines() {
  String l = String("#HW,") + (int)hwRev + ',' + FW_VERSION + ',' + (dacPresent ? '1' : '0') + ','
           + (inActiveHigh(0) ? 'H' : 'L') + ',' + (inActiveHigh(1) ? 'H' : 'L') + ',' + (a0Volts ? 'V' : 'A') + '\n'
           + "#INA," + (int)inaKind + '\n';
  if (hwRev == 20) l += dacLine(0) + dacLine(1);
  return l;
}

// Posto in extCal di un id: '5', '6', 'C' (CH9 in ampere); -1 = gli altri.
int8_t extId(char id) { return id == '5' || id == '6' ? id - '5' : (id == 'C' ? 2 : -1); }

// Coefficienti di un canale: id '1'..'6', '9' (A0 in volt), 'C' (A0 in ampere), 'A', 'B'.
void calSendLine(char id) {
  float g, o;
  if (id == 'A' || id == 'B') { g = dacCal[id - 'A'][0]; o = dacCal[id - 'A'][1]; }
  else if (extId(id) >= 0) { g = extCal[extId(id)][0]; o = extCal[extId(id)][1]; }
  else { uint8_t s = id == '9' ? 0 : id - '0'; g = cal.gain[s]; o = cal.offset[s]; }
  char key[4] = { 'c', hwRev == 20 ? 'e' : 'd', id, 0 };     // data, una per tipo di scheda
  prefs.begin("nanoham", true);
  uint32_t date = prefs.getUInt(key, 0);
  prefs.end();
  char b[64];
  int n = snprintf(b, sizeof(b), "#CAL%c,%.6f,%.6f,%lu\n", id, g, o, (unsigned long)date);
  linkWrite(b, n);
}

bool calSetCoef(char id, float g, float o, uint32_t date) {
  if (!calCoefOk(g, o)) return false;
  char key[4] = { 'c', hwRev == 20 ? 'e' : 'd', id, 0 };     // data, una per tipo di scheda
  if (id == 'A' || id == 'B') {
    uint8_t i = id - 'A';
    dacCal[i][0] = g; dacCal[i][1] = o;
    prefs.begin("nanoham", false);
    prefs.putBytes(i ? "dcalB" : "dcalA", dacCal[i], sizeof(dacCal[i]));
  } else if (extId(id) >= 0) {
    extCal[extId(id)][0] = g; extCal[extId(id)][1] = o;
    prefs.begin("nanoham", false);
    prefs.putBytes(extKey(), extCal, sizeof(extCal));
  } else {
    uint8_t s = id == '9' ? 0 : id - '0';
    cal.gain[s] = g; cal.offset[s] = o;
    calSave();
    prefs.begin("nanoham", false);
  }
  prefs.putUInt(key, date);
  prefs.end();
  calSendLine(id);
  return true;
}

// Legge esattamente n numeri separati da virgole.
bool readNums(const char *s, float *v, uint8_t n) {
  for (uint8_t i = 0; i < n; i++) {
    char *e;
    v[i] = strtof(s, &e);
    if (e == s || !isfinite(v[i]) || *e != (i + 1 < n ? ',' : 0)) return false;
    s = e + 1;
  }
  return true;
}

bool dacCommand(uint8_t i, const char *a) {
  if (hwRev != 20) return false;
  float v[5];
  if (strncmp(a, "MAN,", 4) == 0) {
    if (!readNums(a + 4, v, 1) || v[0] < 0 || v[0] > DAC_MAX_V) return false;
    dacMan[i] = v[0];
    if (dacCfg[i].mode == DAC_MAN) { wifiSendStatus(); return true; }   // niente scritture in memoria a ogni ritocco
    dacCfg[i].mode = DAC_MAN;
  } else {
    DacCfg c;
    if (strncmp(a, "PROP,", 5) == 0) { c.mode = DAC_PROP; a += 5; }
    else if (strncmp(a, "THR,", 4) == 0) { c.mode = DAC_THR; a += 4; }
    else return false;
    if (!readNums(a, v, 5) || v[0] < 1 || v[0] > SRC_CH_MAX) return false;
    c.src = (uint8_t)v[0];
    for (uint8_t k = 0; k < 4; k++) c.p[k] = v[k + 1];
    if (!dacCfgOk(c)) return false;
    dacCfg[i] = c;
    dacHigh[i] = false;
    dacMan[i] = 0.0f;
  }
  prefs.begin("nanoham", false);
  prefs.putBytes(i ? "dacB" : "dacA", &dacCfg[i], sizeof(DacCfg));
  prefs.end();
  wifiSendStatus();
  return true;
}

// Comandi della scheda (vedi in cima al file), senza somma di controllo. false = non riconosciuto o non valido.
bool boardCommand(const char *l) {
  size_t len = strlen(l);
  if (strcmp(l, "HW,11") == 0 || strcmp(l, "HW,20") == 0) hwSet(l[3] == '2' ? 20 : 11);
  else if (len == 9 && strncmp(l, "INPOL,", 6) == 0 && (l[6] == '1' || l[6] == '2') && l[7] == ','
           && (l[8] == 'H' || l[8] == 'L')) {
    uint8_t i = l[6] - '1';
    inPol[i] = l[8] == 'H';
    prefs.begin("nanoham", false);
    prefs.putUChar(i ? "pol2" : "pol1", inPol[i]);
    prefs.end();
  } else if (strcmp(l, "A0,A") == 0 || strcmp(l, "A0,V") == 0) {
    a0Volts = l[3] == 'V';
    prefs.begin("nanoham", false);
    prefs.putUChar("a0v", a0Volts);
    prefs.end();
  } else if (len > 5 && strncmp(l, "DAC", 3) == 0 && (l[3] == 'A' || l[3] == 'B') && l[4] == ',') {
    return dacCommand(l[3] - 'A', l + 5);
  } else if (strcmp(l, "CALGET") == 0) {
    for (const char *c = hwRev == 20 ? "1234569CAB" : "1234569C"; *c; c++) calSendLine(*c);
    return true;
  } else if (len == 8 && strncmp(l, "CALRAW,", 7) == 0) {
    uint8_t ch = l[7] - '0';
    if (ch != 0 && calSlot(ch) < 0 && extSlot(ch) < 0) return false;
    rawCh = ch;
    rawSince = millis();
    return true;
  } else if (len > 9 && strncmp(l, "CALSET,", 7) == 0 && strchr("1234569CAB", l[7]) && l[8] == ',') {
    float v[2];
    const char *d = strrchr(l, ',');
    char nums[48];
    if (d <= l + 9 || (size_t)(d - l - 9) >= sizeof(nums)) return false;
    memcpy(nums, l + 9, d - l - 9);
    nums[d - l - 9] = 0;
    return readNums(nums, v, 2) && calSetCoef(l[7], v[0], v[1], strtoul(d + 1, NULL, 10));
  } else return false;
  wifiSendStatus();
  return true;
}

// Riga con somma di controllo "...*HH": la toglie se e' giusta.
bool checkSum(char *l) {
  char *st = strrchr(l, '*');
  if (!st || strlen(st) != 3 || !isxdigit(st[1]) || !isxdigit(st[2])) return false;
  uint8_t x = 0;
  for (char *c = l; c < st; c++) x ^= (uint8_t)*c;
  if (x != strtoul(st + 1, NULL, 16)) return false;
  *st = 0;
  return true;
}

void setOutput(uint8_t n, bool on) {
  if (n < 1 || n > outCount()) return;
  nanoOut[n - 1].on = on;
  digitalWrite(nanoOut[n - 1].pin, on ? HIGH : LOW);
  sendMeasure(nanoOut[n - 1].ch, on ? 1.0f : 0.0f);           // conferma subito
}

// Comandi dalla fibra o dal Wi-Fi, righe esatte:
//   "OUT<n>,<0|1>"  e  "WIFISSID,<rete>" "WIFIPASS,<password>" "WIFINAME,<nome>" "WIFIMODE,<FIBER|WIFI|BOTH>"
//   "WIFISCAN" (ricerca reti) "LABEL,<nome>", e i comandi della scheda con "*HH" (boardCommand).
// Il resto si scarta (un byte disturbato in fibra rovina la riga, il PC la rimanda).
void linkLine(char *l, uint8_t len) {
  if (len == 6 && strncmp(l, "OUT", 3) == 0 && l[4] == ','
      && l[3] >= '1' && l[3] <= '0' + outCount() && (l[5] == '0' || l[5] == '1')) {
    setOutput(l[3] - '0', l[5] == '1');
  } else if (len >= 6 && strncmp(l, "LABEL,", 6) == 0) {
    setLabel(l + 6);
  } else if (len == 8 && strncmp(l, "WIFISCAN", 8) == 0) {
    wifiScanStart(false);
  } else if (len > 9 && strncmp(l, "WIFI", 4) == 0 && l[8] == ',') {
    char key[5];
    memcpy(key, l + 4, 4);
    key[4] = 0;
    wifiSet(key, l + 9);
  } else if (checkSum(l)) {
    boardCommand(l);
  }
}

// Una riga in arrivo per sorgente: 0 = fibra, 1 = Wi-Fi.
// (Indici e non struct per parametro: l'IDE Arduino mette i prototipi prima dei tipi.)
char    rxLine[2][100];
uint8_t rxLen[2] = { 0, 0 };

void lineFeed(uint8_t src, char c) {
  if (c == '\r') return;
  if (c != '\n') {
    if (rxLen[src] < sizeof(rxLine[0]) - 1) rxLine[src][rxLen[src]++] = c;
    else rxLen[src] = sizeof(rxLine[0]);                         // troppo lunga: scartata
    return;
  }
  if (rxLen[src] < sizeof(rxLine[0])) { rxLine[src][rxLen[src]] = 0; linkLine(rxLine[src], rxLen[src]); }
  rxLen[src] = 0;
}

void linkCommandTask() {
  while (LINK_SERIAL.available()) lineFeed(0, LINK_SERIAL.read());
  if (linkMode != MODE_FIBER && tcpClient && tcpClient.connected())
    for (uint8_t k = 0; k < 200 && tcpClient.available(); k++) lineFeed(1, tcpClient.read());
}

void nanoTask() {
  if (millis() - nanoLastSample >= NANO_SAMPLE_MS) {
    nanoLastSample = millis();
    for (uint8_t i = 0; i < NANO_NIN; i++) {
      NanoInput &n = nanoIn[i];
      for (uint8_t k = 0; k < NANO_BURST && n.n < NANO_OVERSAMPLE; k++) {
        n.sumMv += analogReadMilliVolts(n.pin);
        n.n++;
      }
      if (n.n >= NANO_OVERSAMPLE) {
        nanoV[i] = (float)n.sumMv / n.n / 1000.0f * n.ratio;
        n.sumMv = 0;
        n.n = 0;
      }
    }
  }
  if (millis() - nanoLastSend >= NANO_SEND_MS) {
    nanoLastSend = millis();
    for (uint8_t i = 0; i < NANO_NIN; i++) {
      if (nanoV[i] < 0.0f) continue;
      float v = nanoV[i];
      if (nanoIn[i].ch == 9) v = a0Volts ? a0Ratio * v : (a0Ratio * v - ACS_K * ACS_ZERO_V) / ACS_SENS;   // volt al morsetto o ampere
      sendMeasure(nanoIn[i].ch, v);
    }
    for (uint8_t i = 0; i < 2; i++) sendMeasure(nanoDin[i].ch, (digitalRead(nanoDin[i].pin) == HIGH) == inActiveHigh(i) ? 1.0f : 0.0f);
    for (uint8_t i = 0; i < outCount(); i++) sendMeasure(nanoOut[i].ch, nanoOut[i].on ? 1.0f : 0.0f);
    dacTask(true);
  }
}
#endif

void printSummary() {
#ifdef DEBUG_SERIAL
  if (millis() - lastPrint < PRINT_MS) return;
  lastPrint = millis();
  if (!DBG_OK()) return;   // nessuno legge la porta: salta il riepilogo
  if (wizCh) return;       // durante CAL AUTO niente riepilogo
  for (uint8_t ch = 1; ch <= 4; ch++) {
    DEBUG_SERIAL.print("CH");
    DEBUG_SERIAL.print(ch);
    DEBUG_SERIAL.print('=');
    if (lastV[ch] < 0.0f) DEBUG_SERIAL.print("--");
    else DEBUG_SERIAL.print(lastV[ch], 3);
    DEBUG_SERIAL.print(ch < 4 ? "  " : "\n");
  }
#endif
}

#ifdef DEBUG_SERIAL
void calPrintCh(uint8_t ch) {
  if (!DBG_OK()) return;
  DEBUG_SERIAL.print("CH"); DEBUG_SERIAL.print(ch);
  DEBUG_SERIAL.print(" gain="); DEBUG_SERIAL.print(cal.gain[ch], 5);
  DEBUG_SERIAL.print(" offset="); DEBUG_SERIAL.print(cal.offset[ch], 4);
  DEBUG_SERIAL.print(" grezzo="); DEBUG_SERIAL.print(lastRaw[ch], 3);
  DEBUG_SERIAL.print(" inviato="); DEBUG_SERIAL.println(lastV[ch], 3);
}

void calReply(const char *msg) {
  if (DBG_OK()) DEBUG_SERIAL.println(msg);
}

// ---- procedura guidata: CAL AUTO ----
// Per ogni canale chiede un punto basso e uno alto. Lo sketch controlla da solo
// che la lettura sia stabile e ne fa la media; l'utente scrive solo il valore
// letto sul tester (o S per saltare il punto/canale, Q per uscire).
const uint8_t  STAB_N      = 10;     // campioni nella finestra
const uint16_t STAB_MS     = 200;    // un campione ogni 200 ms -> finestra 2 s
float    stabBuf[STAB_N];
uint8_t  stabCount = 0, stabIdx = 0;
uint32_t stabLast = 0;

uint8_t  wizStep = 0;      // 0 = punto basso, 1 = punto alto
float    wizRawLo = 0, wizRefLo = 0;
bool     wizStable = false;

void stabReset() { stabCount = 0; stabIdx = 0; wizStable = false; }

// Media della finestra; ritorna true se le letture variano poco.
bool stabCheck(float &mean) {
  if (stabCount < STAB_N) return false;
  float mn = stabBuf[0], mx = stabBuf[0], sum = 0;
  for (uint8_t i = 0; i < STAB_N; i++) {
    mn = min(mn, stabBuf[i]); mx = max(mx, stabBuf[i]); sum += stabBuf[i];
  }
  mean = sum / STAB_N;
  return (mx - mn) <= 0.01f + 0.002f * fabsf(mean);
}

void wizPrompt() {
  if (!DBG_OK()) return;
  DEBUG_SERIAL.println();
  DEBUG_SERIAL.print("== CH"); DEBUG_SERIAL.print(wizCh);
  DEBUG_SERIAL.print(wizStep == 0 ? " punto BASSO: metti una tensione bassa (es. 0..2 V)"
                                  : " punto ALTO: metti una tensione alta (vicina al fondo scala)");
  DEBUG_SERIAL.println(" sull'ingresso,");
  DEBUG_SERIAL.println("   aspetta 'STABILE' e scrivi la tensione letta col tester (S = salta, Q = esci)");
  stabReset();
}

void wizNextCh() {
  wizStep = 0;
  do { wizCh++; } while (wizCh <= 4 && lastRaw[wizCh] < 0.0f);   // salta canali senza dati
  if (wizCh > 4) { wizCh = 0; calReply("== Calibrazione finita. CAL SHOW per vedere i valori."); return; }
  wizPrompt();
}

// Chiamata dal loop: campiona il canale in calibrazione e avvisa quando e' stabile.
void wizTask() {
  if (!wizCh || millis() - stabLast < STAB_MS) return;
  stabLast = millis();
  stabBuf[stabIdx] = lastRaw[wizCh];
  stabIdx = (stabIdx + 1) % STAB_N;
  if (stabCount < STAB_N) stabCount++;
  float mean;
  bool st = stabCheck(mean);
  if (st && !wizStable && DBG_OK()) {
    DEBUG_SERIAL.print("   STABILE (grezzo "); DEBUG_SERIAL.print(mean, 3);
    DEBUG_SERIAL.println(" V): scrivi la tensione del tester");
  }
  if (!st && wizStable) calReply("   lettura in movimento, attendi...");
  wizStable = st;
}

void wizInput(char *line) {
  if (strcmp(line, "Q") == 0) { wizCh = 0; calReply("== Calibrazione interrotta (salvato quanto fatto)."); return; }
  if (strcmp(line, "S") == 0) {
    if (wizStep == 0) { wizStep = 1; wizRawLo = 0; wizRefLo = 0; calReply("   punto basso saltato (uso 0 V)"); wizPrompt(); }
    else { calReply("   canale saltato"); wizNextCh(); }
    return;
  }
  float mean;
  if (!stabCheck(mean)) { calReply("   lettura non ancora stabile, attendi 'STABILE'"); return; }
  float ref = atof(line);
  if (wizStep == 0) {
    wizRawLo = mean; wizRefLo = ref; wizStep = 1;
    wizPrompt();
    return;
  }
  if (fabsf(mean - wizRawLo) < 0.5f) { calReply("   punti troppo vicini, metti una tensione piu' alta"); stabReset(); return; }
  float g = (ref - wizRefLo) / (mean - wizRawLo);
  if (g < 0.1f || g > 10.0f) { calReply("   gain fuori range, controlla le tensioni e riprova"); wizStep = 0; wizPrompt(); return; }
  cal.gain[wizCh] = g;
  cal.offset[wizCh] = wizRefLo - g * wizRawLo;
  calSave();
  calPrintCh(wizCh);
  wizNextCh();
}

void handleCommand(char *line) {
#ifdef NANOHAM
  if (!wizCh && strncasecmp(line, "LABEL", 5) == 0 && (line[5] == 0 || line[5] == ' ')) {   // nome: niente maiuscole
    const char *p = line + 5;
    while (*p == ' ') p++;
    if (*p && setLabel(p)) calReply(idLine().c_str());
    else if (!*p) calReply(idLine().c_str());
    else calReply("Uso: LABEL <nome> (massimo 24 caratteri, senza virgole)");
    return;
  }
  if (!wizCh && strncasecmp(line, "WIFI", 4) == 0 && (line[4] == 0 || line[4] == ' ')) {   // rete e password: niente maiuscole
    char *p = line + 4;
    while (*p == ' ') p++;
    if (!*p) { calReply(wifiStatusLine().c_str()); return; }
    char key[5] = {0};
    uint8_t k = 0;
    while (*p && *p != ' ' && k < 4) key[k++] = toupper(*p++);
    if (*p == ' ') p++;
    if (strcmp(key, "SCAN") == 0 && !*p) { calReply("Cerco le reti Wi-Fi..."); wifiScanStart(true); return; }
    if (*p && wifiSet(key, p)) calReply(wifiStatusLine().c_str());
    else calReply("Uso: WIFI | WIFI SCAN | WIFI SSID <rete> | WIFI PASS <password> | WIFI NAME <nome> | WIFI MODE <FIBER|WIFI|BOTH>");
    return;
  }
#endif
  for (char *c = line; *c; c++) *c = toupper(*c);
  if (wizCh) { wizInput(line); return; }
#ifdef NANOHAM
  if (strcmp(line, "HW") == 0) { calReply(boardStatusLines().c_str()); return; }
  if (boardCommand(line)) { calReply("OK"); return; }
#endif
  char *tok = strtok(line, " \t");
#ifdef NANOHAM
  if (tok && strcmp(tok, "OUT") == 0) {
    char *a = strtok(NULL, " \t"), *b = strtok(NULL, " \t");
    if (a && b && atoi(a) >= 1 && atoi(a) <= outCount() && (strcmp(b, "0") == 0 || strcmp(b, "1") == 0)) {
      setOutput(atoi(a), b[0] == '1');
      calReply("OK");
    } else calReply("Uso: OUT <n> <0|1> (n = 1, 2; sulla 2.0 anche 3 = RL1, 4 = RL2)");
    return;
  }
#endif
  if (!tok || strcmp(tok, "CAL") != 0) { calReply("Comandi: CAL AUTO | CAL SHOW | CAL n LO v | CAL n HI v | CAL n v | CAL n RESET | OUT n 0/1 | WIFI | LABEL | HW"); return; }

  tok = strtok(NULL, " \t");
  if (!tok || strcmp(tok, "SHOW") == 0) { for (uint8_t i = 1; i <= 4; i++) calPrintCh(i); return; }
  if (strcmp(tok, "AUTO") == 0) {
    calReply("== Calibrazione guidata: 2 punti per canale, si salva a ogni canale.");
    wizCh = 0; wizNextCh(); return;
  }

  int ch = atoi(tok);
  if (ch < 1 || ch > 4) { calReply("Canale non valido (1..4)"); return; }
  char *arg = strtok(NULL, " \t");
  if (!arg) { calPrintCh(ch); return; }

  if (strcmp(arg, "RESET") == 0) {
    cal.gain[ch] = 1.0f; cal.offset[ch] = 0.0f; loSet[ch] = false;
    calSave(); calReply("Reset e salvato"); calPrintCh(ch); return;
  }

  float raw = lastRaw[ch];
  if (raw < 0.0f) { calReply("Nessuna lettura su questo canale"); return; }

  if (strcmp(arg, "LO") == 0 || strcmp(arg, "HI") == 0) {
    char *val = strtok(NULL, " \t");
    if (!val) { calReply("Manca la tensione"); return; }
    float ref = atof(val);
    if (arg[0] == 'L') {
      loRaw[ch] = raw; loRef[ch] = ref; loSet[ch] = true;
      calReply("Punto basso memorizzato, ora dai la tensione alta e usa CAL n HI v");
      return;
    }
    float rl = loSet[ch] ? loRaw[ch] : 0.0f;
    float vl = loSet[ch] ? loRef[ch] : 0.0f;
    if (fabsf(raw - rl) < 0.05f) { calReply("Punti troppo vicini, allarga la differenza"); return; }
    float g = (ref - vl) / (raw - rl);
    if (g < 0.1f || g > 10.0f) { calReply("Gain fuori range, controlla le tensioni"); return; }
    cal.gain[ch] = g;
    cal.offset[ch] = vl - g * rl;
    loSet[ch] = false;
    calSave(); calReply("Calibrazione a due punti salvata"); calPrintCh(ch); return;
  }

  // un punto: solo gain
  float ref = atof(arg);
  if (raw < 0.05f) { calReply("Tensione troppo bassa per calibrare il gain"); return; }
  float g = ref / raw;
  if (g < 0.1f || g > 10.0f) { calReply("Gain fuori range, controlla la tensione"); return; }
  cal.gain[ch] = g; cal.offset[ch] = 0.0f;
  calSave(); calReply("Calibrazione a un punto salvata"); calPrintCh(ch);
}

char cmdBuf[100];
uint8_t cmdLen = 0;

void commandTask() {
  while (DEBUG_SERIAL.available()) {
    char c = DEBUG_SERIAL.read();
    if (c == '\r') continue;
    if (c == '\n') {
      cmdBuf[cmdLen] = 0;
      if (cmdLen) handleCommand(cmdBuf);
      cmdLen = 0;
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = c;
    }
  }
}
#endif

// ---------------- setup / loop ----------------

void setup() {
#ifdef DEBUG_SERIAL
  DEBUG_SERIAL.begin(115200);
#ifdef NANOHAM
  DEBUG_SERIAL.setTxTimeoutMs(0);   // USB CDC ESP32: non aspettare il PC
#endif
#endif
  LINK_SERIAL.begin(LINK_BAUD);
#ifdef NANOHAM
  hwLoad();       // prima di calLoad: ogni tipo di scheda ha la sua calibrazione
#endif
  calLoad();
#ifdef NANOHAM
  analogReadResolution(12);
  for (NanoInput &n : nanoIn) analogSetPinAttenuation(n.pin, ADC_11db);
  for (NanoDigital &d : nanoDin) pinMode(d.pin, INPUT);   // come nanoHam_09, senza pull-up
  for (uint8_t i = 0; i < 2; i++) { digitalWrite(nanoOut[i].pin, LOW); pinMode(nanoOut[i].pin, OUTPUT); }   // spente
#endif
  I2C_BUS.begin();
  I2C_BUS.setClock(100000);
#ifdef NANOHAM
  hwApply();      // rele' e DAC della 2.0 a zero, prima del Wi-Fi
  wifiLoad();
#endif

  for (Module &m : mods) {
    m.present = probe(m.addr);
    m.lastTry = millis();
#ifdef DEBUG_SERIAL
    if (DBG_OK()) {
    DEBUG_SERIAL.print("Modulo 0x");
    DEBUG_SERIAL.print(m.addr, HEX);
    DEBUG_SERIAL.println(m.present ? " OK" : " ASSENTE");
    }
#endif
  }

#ifdef USE_LED_MATRIX
  matrix.begin();
#endif

  switchAll(1);
}

void loop() {
#ifdef USE_LED_MATRIX
  matrixTask();
#endif
#ifdef NANOHAM
  nanoTask();
  dacTask(false);
  inaTask();
  linkCommandTask();
  wifiTask();
#endif
  printSummary();
#ifdef DEBUG_SERIAL
  commandTask();
  wizTask();
#endif
  for (Module &m : mods) tryReconnect(m);

  if (millis() - switchedAt < SETTLE_MS) return;

  // Conversione pronta: leggi l'ingresso corrente da entrambi i moduli.
  for (Module &m : mods) {
    if (!m.present) continue;
    if (m.skipNext) { m.skipNext = false; continue; }
    float v = readVolts(m);
    if (v < 0.0f) { markLost(m); continue; }
    uint8_t ch = m.ch[ain - 1];
    if (ch) sendMeasure(ch, v);
  }

  // Passa all'altro ingresso.
  switchAll(ain == 1 ? 2 : 1);
}
