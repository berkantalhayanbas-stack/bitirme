# Kaldığımız yer (15 Kasım 2026, akşam)

## Mevcut durum
- **İki düğüm CAN'da haberleşiyor:** STM32 (FDCAN1, PA11/PA12, TJA1050) ↔ Arduino Uno + MCP2515 (8 MHz kristal, 500 kbit/s). Bağlantılar: TJA1050 VCC 5V; MCP2515 J4 → D10 CS, D12 SO, D11 SI, D13 SCK, D2 INT; MCP2515 J3 H/L ↔ TJA1050 CANH/CANL; iki uçta 120 Ω (MCP2515 J1 takılı, TJA1050'de "121"); Nucleo–Arduino ortak GND.
- Firmware işleri Claude Code oturumunda: son durum commit `407cb4d`. Bu sohbet donanımı ve kayıtları yürütüyor.
- PIL PASS (bms_step ort. 54 µs, maks. 59 µs, -O0, ~%0,06 CPU) → kartın büyük kapasitesi boşta.

## 15 Kasım akşam durumu
- Yazılım adımları 1, 2, 4, 5, 6, 7, 9 tamam (sonuclar.md 15 Kasım; bulgular 23–26). Kalan kod: 3 (Arduino emülatörü), 8 (19 hücre + dengeleme).
- Pinler (Claude Code, c348fc5): kısa far PA8 = D7 → ULN IN1 → soket A; uzun far PA9 = D8 → ULN IN2 → soket B; kontaktör PB5 = D4 → röle modülü IN (doğrudan, ULN'siz).
- ULN2003 kartı + LED testi çalıştı. Sadeleştirme kararı: her far grubunda 1–2 LED (her LED'e ayrı 220 Ω). İleride çoğaltılabilir.
- BMS_OUTPUTS gerçek LED + röleyle PASS (sonuclar.md). Sıradaki: Arduino tarafı (pedal A0, butonlar D3/A2/A3) ve kod adımı 3 (emülatör), sonra 8 (19 hücre).

## Donanım kararları (15 Kasım)
- **Sıcaklık sensörü: LM35 → A1 (TEST EDİLDİ, çalışıyor, 15 Kasım).** DHT11 "sensör hatası" verdi, LM35 ile değiştirildi (daha hızlı tepki, analog, Arduino'yu kilitlemez). Bacaklar (düz yüz önde): sol 5V, orta A1, sağ GND. T = ADC·500/1024, 8 örnek ortalama. A1–GND 100 kΩ pull-down; T < 2 °C → kopuk → −40 °C → STM LIMP-HOME. T_surf_gönderilen = T_ikiz + (T_lm35 − T_ref). Demo sıcak gün senaryosunda.
- **LCD 16x2, I2C modülü lehimli (TEST EDİLDİ, HelloWorld çalışıyor, 15 Kasım):** GND, VCC 5V, SDA A4, SCL A5. 2–4 Hz, sadece değişen alanlar.
- **CAN sonlandırma doğrulandı:** CANH–CANL = 61,5 Ω (beklenen 60 Ω; ilk ölçüm ~120 Ω idi, MCP2515 J1 düzeltildi).
- **MOSFET yok, röle var:** Röle = **ana kontaktör** (SAFE-STOP'ta açılır, "batarya" LED'i söner). IN → STM (öneri PB5/D4); 5 V modül 3,3 V ile tetiklenmezse tek transistör eklenecek. COM–NO: 5V → 330 Ω → LED → GND.
- **Far:** STM PWM 1 kHz (öneri PA8/D7, TIM1_CH1) → 330 Ω → LED, doğrudan (~5 mA). Duty = I_allow/I_nom, alt sınır %25.
- **Far (güncel):** 10–15 LED tek pinden sürülemez (~120 mA). Transistör yok → kitteki **ULN2003AN** (Darlington dizisi, kanal başı 500 mA, 3,3 V girişle çalışır). PA8 → IN1 (pin 1); OUT1 (pin 16) → LED katotları; her LED'e ayrı 220 Ω (beyaz) / 330 Ω (kırmızı), anotlar 5V'tan; pin 8 GND (ortak), pin 9 COM → 5V. İsteğe bağlı iki grup: kısa far (PA8) + uzun far (2. PWM); I_allow/I_nom < %70 → uzun far kapalı.
- **Arduino pin planı:** D2 INT, D10–D13 SPI, A0 pedal, A1 LM35, D3 + A2 + A3 arıza butonları (INPUT_PULLUP), A4/A5 LCD.
- **Lojik analizör yok → STM32 kendi lojik analizörü** (aşağıda paket 1). Analog CANH/CANL için okul osiloskobu isteğe bağlı.

## STM32G431 kapasite genişletme paketleri (sırayla; kod Claude Code'da)
Her paket ayrı APP_MODE / derleme bayrağı; mevcut PIL testi bozulmayacak. Her biri tezde ölçülebilir bir bulgu verecek.
1. **(P5) -O0 / -O2 zamanlama ve CPU bütçesi:** bms_step ort./maks. µs, %CPU tablosu (DWT).
2. **(P1) Kendi lojik analizörü:** TIM tetikli DMA ile GPIOA->IDR, PA11, 4 MHz (8 örnek/bit), 16384 örnek, SOF tetikli; UART ile PC'ye; Python CAN çözücü (bit stuffing, SOF/ID/DLC/veri/CRC/ACK) + PNG figür, bit süresi ölçümü (beklenen 2,00 µs). Sınırlama: dijital RX'i gösterir, analog CANH/CANL'yi değil.
3. **(P4) Fonksiyonel güvenlik:** IWDG ~100 ms; açılışta CRC birimiyle flash imaj kontrolü; RCC_CSR'den reset nedeni → SAFE-STOP + UART "WDG reset". Demo: butonla sonsuz döngü → reset → SAFE-STOP.
4. **(P3) CORDIC hızlandırıcı:** yaşlanma modelindeki expf/logf için CORDIC sürümü; yazılımla karşılaştırma (cycle + sayısal hata).
5. **(P2) 19 hücre ayrı ayrı + pasif dengeleme:** hücre başına küçük parametre sapması; 19 hücre için süre/%CPU.
6. **(İsteğe bağlı) 2RC EKF ile SOC tahmini** — önce mevcut kodda EKF olup olmadığı kontrol edilecek.

## Kalan işler (genel sıra)
1. 10 dakika kayıpsız CAN testi: Arduino 10 Hz sayaçlı çerçeve; STM her 10 s'de alınan/kayıp/TEC/REC/bus-off yazar. Ölçüt: 6000 çerçeve, kayıp 0, TEC = REC = 0. Önce güç kapalıyken CANH–CANL ≈ 60 Ω ölçülecek.
2. LCD I2C adres tarama ve bağlantı.
3. STM32 paketleri (yukarıdaki sıra).
4. Arduino emülatörü: ikizin C portu 10 Hz, A0 pedal, DHT11, butonlar, LCD.
5. Röle (kontaktör) + far LED'i.
6. Canlı izleme paneli (UART → Python), 2–3 dk demo videosu, tez yazımı.

## Bekleyen (kullanıcıda)
- Temin edilecek: potansiyometre, butonlar, dirençler (330 Ω, 10 kΩ), LED'ler.
- hafta4_firmware.zip → MATLAB'da `test_sil` (henüz çalıştırılmadı).

## Durum özeti
Faz 0 ve 1.–3. hafta tamam. 4. hafta: PIL ve iki düğümlü CAN tamam, 10 dk kayıp testi kaldı. Sonra STM32 genişletme paketleri ve 5. hafta HIL.
