# Claude Code devir notu — EV BMS bitirme projesi (20 Kasım 2026)

> Bu dosyayı Claude Code oturumuna ver. Firmware işleri burada, donanım/sunucu proje sohbetinde yürütülüyor.
> Tez İngilizce: koddaki yorumlar, log başlıkları, grafikler İngilizce. Tüm figürler `sonuclar/` klasörüne.

## 1. Proje özeti
EV bataryası (LG INR21700 M50T) için stres tabanlı yaşlanma/ömür modeli içeren gömülü BMS.
Doğrulama zinciri: MIL (Simulink) → SIL (C, PC) → PIL (STM32) → HIL (Arduino + CAN + LED/röle) → uzaktan izleme (web).

```
Arduino Uno + MCP2515 (araç/hücre emülatörü: pedal, LM35, arıza butonları, LCD)
   ⇅ CAN 500 kbit/s
STM32 NUCLEO-G431RB + TJA1050 (BMS: ikiz + yaşlanma + SOC/SOH + karar)
   ├─ far PWM → ULN2003 → LED'ler,  kontaktör → röle
   └─ UART 115200 → (şimdilik PC gateway.py | sonra ESP Wi-Fi) → HTTPS → hizlipdf.net/bitirmeprj (PHP + MySQL + dashboard)
```

## 2. Mevcut durum
- Son firmware commit'leri: `407cb4d`, pinler `c348fc5`.
- PIL PASS: bms_step ort. 54 µs, maks. 59 µs (-O0), ~%0,06 CPU.
- İki düğüm CAN'da haberleşiyor; CANH–CANL = 61,5 Ω.
- BMS_OUTPUTS gerçek LED + röleyle PASS.
- Yazılım adımları 1, 2, 4, 5, 6, 7, 9 tamam. Kalan: **3** (Arduino emülatörü), **8** (19 hücre + dengeleme).
- Toolchain: STM32CubeIDE 2.2.0 (CubeMX'siz), MATLAB R2025b (Embedded Coder yok), Python PC'de.

## 3. Pinler
**STM32**
- FDCAN1: PA11 RX / PA12 TX → TJA1050 (VCC 5 V)
- Kısa far: PA8 (D7, TIM1_CH1, PWM 1 kHz) → ULN IN1
- Uzun far: PA9 (D8) → ULN IN2 (I_allow/I_nom < %70 → kapalı)
- Kontaktör: PB5 (D4) → röle IN (SAFE-STOP'ta açılır)
- Far duty = I_allow/I_nom, alt sınır %25
- UART2 (ST-Link VCP) → PC

**Arduino**
- MCP2515 (8 MHz kristal): D10 CS, D11 SI, D12 SO, D13 SCK, D2 INT
- A0 pedal (pot), A1 LM35 (100 kΩ pull-down; T < 2 °C → kopuk → −40 °C gönder → STM LIMP-HOME)
- D3, A2, A3 arıza butonları (INPUT_PULLUP)
- A4/A5 LCD 16x2 I2C (2–4 Hz, yalnızca değişen alanlar)
- LM35: T = ADC·500/1024, 8 örnek ortalama; T_surf_gönderilen = T_ikiz + (T_lm35 − T_ref)

## 4. Yapılacaklar (sırayla) + kabul ölçütleri

### 4.1 10 dakika kayıpsız CAN testi
Arduino 10 Hz sayaçlı çerçeve; STM her 10 s'de alınan/kayıp/TEC/REC/bus-off yazar.
**Ölçüt:** 6000 çerçeve, kayıp 0, TEC = REC = 0.

### 4.2 Kod adımı 3 — Arduino emülatörü
İkizin C portu 10 Hz; A0 pedal → akım talebi; LM35; butonlar → arıza enjeksiyonu; LCD.

### 4.3 STM32 genişletme paketleri (her biri ayrı APP_MODE / derleme bayrağı; PIL testi bozulmayacak)
1. **P5** -O0/-O2 zamanlama + %CPU tablosu (DWT).
2. **P1** Kendi lojik analizörü: TIM tetikli DMA ile GPIOA->IDR, PA11, 4 MHz, 16384 örnek, SOF tetikli → UART → Python CAN çözücü (bit stuffing, SOF/ID/DLC/veri/CRC/ACK) + PNG; beklenen bit süresi 2,00 µs.
3. **P4** Fonksiyonel güvenlik: IWDG ~100 ms; açılışta flash CRC; RCC_CSR reset nedeni → SAFE-STOP + UART "WDG reset". Demo: butonla sonsuz döngü.
4. **P3** CORDIC ile expf/logf; yazılımla cycle + sayısal hata karşılaştırması.
5. **P2** (= kod adımı 8) 19 hücre ayrı ayrı + pasif dengeleme; hücre başına parametre sapması; süre/%CPU.
6. (İsteğe bağlı) 2RC EKF ile SOC — önce mevcut kodda var mı kontrol et.

### 4.4 YENİ — UART telemetri protokolü (sunucu tarafı hazır, buna uymalı)
115200 baud, satır sonu `\n`, ondalık ayırıcı nokta:
```
D,<t_ms>,<run>,<soc>,<soh>,<T>,<I_allow>,<state>,<tec>,<rec>    # 10 Hz telemetri; state 0 NORMAL, 1 LIMP-HOME, 2 SAFE-STOP; run=0 canlı mod
E,<t_ms>,<run>,<code>,<detail>                                   # olay: FAULT_OT, SENSOR_OPEN, WDG_RESET, CONTACTOR_OPEN ...
RS,<run>,<name>                                                  # senaryo başladı
RE,<run>,<PASS|FAIL>,<summary>                                   # senaryo bitti; summary virgüllü olabilir
```
PC/ESP → STM komutları: `RUN <id>`, `ALL`, `STOP` (UART RX, satır tabanlı, kesmeyle).
Diğer debug çıktıları bu önekleri kullanmamalı (gateway tanımadığı satırı sayıp atar).

### 4.5 YENİ — Kart üstü Monte Carlo / toplu senaryo modu (APP_MODE_MC)
- Simülasyon hızlandırılmış koşar (gerçek zaman beklemez). Bütçe: 1 koşu = 6000 adım ≈ 0,32 s (-O0).
- RNG: `xorshift32`, sabit seed (seed = base_seed + run_id) → tekrarlanabilir.
- Koşu başına rastgele: T_amb, C-rate, pedal profili, arıza zamanı/türü, hücre sapması (kapasite ±%2, R0 ±%5).
- Koşu başına yalnızca özet gönder:
  `RE,<id>,<PASS|FAIL>,<react_ms>,<min_soc>,<max_T>,<dsoh>`
  PASS ölçütü: arıza varsa SAFE-STOP/LIMP tepkisi tanımlı süre içinde; arıza yoksa yanlış alarm yok.
- Her 100. koşu için tam iz (`D` satırları, 1 Hz'e seyreltilmiş) gönderilebilir.
- **Doğrulama:** aynı C kodu + aynı seed PC'de (SIL) koşturulur; STM–PC sonuç farkı ve koşu süresi tabloya → tez bulgusu "On-target Monte Carlo validation".

### 4.6 Sonra
- ESP (Wi-Fi telematik köprü): STM TX → ESP RX (3,3 V), ortak GND; ESP satırları toplayıp `api.php`'ye POST eder (gateway.py ile aynı JSON). ESP-01 ise ayrı 3,3 V regülatör (AMS1117) şart.
- Demo videosu (2–3 dk), tez yazımı.

## 5. Sunucu tarafı (hazır, proje sohbetinde yazıldı — `bitirmeprj.zip`)
- Paylaşımlı hosting (PHP + MySQL, FTP). Sürekli çalışan süreç yok.
- `schema.sql` (runs, telemetry, events), `config.php` (DB + API_KEY), `api.php` (POST, `X-API-Key` header), `data.php` (`?q=live|runs|run`), `index.html` (Chart.js dashboard), `.htaccess`.
- `pc/gateway.py`: `python gateway.py COM5`; 1 s'de bir toplu POST; internet yoksa `spool.jsonl`'e kuyruklar; her oturumu `log_*.csv`'ye yazar.
- POST JSON şeması:
```json
{"rows":[{"t":0,"run":1,"soc":80,"soh":95,"T":25,"I":50,"st":0,"tec":0,"rec":0}],
 "events":[{"t":0,"run":1,"code":"FAULT_OT","detail":"..."}],
 "runs":[{"op":"start","id":1,"name":"hot_day"},{"op":"end","id":1,"result":"PASS","summary":"..."}]}
```
- Gizli bilgiler (FTP/DB şifresi, API_KEY) repoya commit edilmeyecek.

## 6. Kurallar
- Her yeni özellik ayrı derleme bayrağı; mevcut PIL/HIL testleri bozulmasın.
- Her paket ölçülebilir bir sonuç üretsin (tablo/figür, İngilizce) → `sonuclar/`.
- Önemli bulgular tez için not edilsin.
- Kullanıcı bütçesi kısıtlı: yeni donanım gerektiren çözüm önermeden önce mevcut parçalarla yolu dene.
