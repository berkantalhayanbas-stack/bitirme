# Claude Code devir notu — JK-BMS entegrasyonu (5 Aralık 2026)

> claude_code_devir.md'nin eki. Kurallar aynı: İngilizce yorum/figür, her özellik ayrı derleme bayrağı, PIL/HIL testleri bozulmayacak, sonuçlar `sonuclar/`.

## 1. Donanım
- Paketin gerçek BMS'i: **Jikong JK-BD6A20S6P** (etiket 41101-K).
- Özellikler: NMC/LFP, 8–20S (Li-ion 7–20S), 20–100 V, **aktif dengeleme 0,6 A**, **sürekli 60 A / anlık 100 A**, Bluetooth.
- Portlar: "GPS" (UART TTL 3,3 V, JST SH 1,25 mm, 4 pin: GND RX TX VBAT), 温度 (NTC), 加热 (ısıtma), 并联接口 (paralel), balans B1–B24.
- CAN standart sürümde **yok** (satıcı: "RS485/CAN customize").
- Paket: 19S12P LG M50T (bkz. gercek_paket_olcumu.md).

## 2. Rol ayrımı
- JK = donanım koruma katmanı (OV/UV/OC, MOSFET keser) + gerçek veri kaynağı. Kararları değiştirilemez, sadece okunur / uygulamadan ayarlanır.
- STM32 = üst katman (ikiz, yaşlanma, SOC/SOH, akım kısma) + UART→CAN gateway.
- Kendi pasif dengeleme ve koruma algoritmalarımız simülasyon/HIL'de kalır, pakette çalışmaz.

## 3. Yapılacaklar (sırayla) + kabul ölçütleri

### 3.1 Parametre güncellemesi (bms_config.h + ikiz)
- Deşarj sınırı: 87,3 A → **60 A** (BMS darboğazı). Eski değer yorum olarak kalsın.
- Senaryolar 60 A'yı aşıyorsa güncelle; etkilenen testleri yeniden koştur, PASS durumunu raporla.
- **Ölçüt:** tüm mevcut SIL/PIL testleri PASS.

### 3.2 PC logger — `pc/jk_logger.py`
- USB-TTL (3,3 V) ↔ JK GPS portu. **VBAT pinini bağlama** (paket gerilimi olabilir). Sadece GND/RX/TX çaprazlı.
- Protokol: JK-B serisi UART ("4E 57" başlıklı çerçeve, 115200). Referans: github.com/syssi/esphome-jk-bms (`jk_bms` UART bileşeni). Bu model orada "untested"; çerçeve formatını ilk ham dökümle doğrula.
- Önce `--raw` modu: hex dump dosyaya. Sonra çözücü: 19 hücre V, akım, MOS/NTC sıcaklıkları, SOC, kalan Ah, çevrim sayısı, alarm bitleri, dengeleme durumu.
- Çıktı: `log_jk_<tarih>.csv`, 1 Hz.
- **Ölçüt:** dinlenmede hücre gerilimleri multimetre ölçümüyle ±20 mV uyumlu (3,76–3,78 V); hücre toplamı ≈ paket gerilimi.

### 3.3 İkiz doğrulama — `pc/compare_twin.py`
- JK logundaki akım profilini ikize ver, V_cell_min/max, V_pack, SOC çıktısını logla karşılaştır.
- Figürler: zaman serisi + hata histogramı; RMSE tablosu.
- **Tez bulgusu:** "Digital twin validated against real pack BMS data."

### 3.4 Yaşlanma girdisi
- Log → stres histogramları (C-rate, T, SOC, DoD) → aging_model girdisi. Gerçek kullanımla yıllık kapasite kaybı tahmini.

### 3.5 STM32 UART→CAN gateway (APP_MODE_JK_GW)
- Boş bir USART seç (dolu pinler: PA8, PA9, PA11, PA12, PB5, USART2 VCP). Kesme/DMA ile alım, çerçeve çözücü PC'deki ile aynı mantık (C'ye port).
- CAN mesajları: hücre gerilimleri (19 hücre, multiplex), pack V/I/SOC, sıcaklıklar, alarm/dengeleme bitleri. Mevcut ID'lerle çakışmasın; `can_db.dbc` dosyası oluştur.
- JK verisi gelmezse (>1 s) → SENSOR_OPEN olayı + LIMP-HOME.
- **Ölçüt:** 10 dk, JK çerçeve kaybı 0, CAN kayıp 0, uçtan uca gecikme ölçümü tablosu.

### 3.6 Telemetri
- Mevcut `D/E/RS/RE` formatı değişmez. JK verisi için şimdilik yeni önek ekleme (sunucu tanımaz); gerekirse `J,` öneki önerisini ayrıca not et.

### 3.7 Dengeleme karşılaştırması (P2'ye ek)
- İkize aktif dengeleme modeli (0,6 A enerji transferi) ekle; pasif (10/5 mV histerezis) ile aynı başlangıçta karşılaştır (gerçek: 20 mV fark).
- Metrikler: dengelenme süresi, kayıp enerji.
- **Tez bulgusu:** active vs passive balancing.

## 4. Güvenlik notları
- JK GND = paket eksi tarafı. STM/PC ile ortak GND toprak döngüsü yapabilir: laptop bataryadan çalışsın veya USB izolatör kullan.
- BMS uygulama ayarları (kullanıcı yapacak, kodda varsayım olarak kullan): 19S, NMC, OVP 4,20 V, UVP 2,8 V, kapasite 58 Ah, şarj OCP ~40 A, dengeleme tetik 0,01 V.
- Balans kablosu sırası JK kılavuzuna göre doğrulanmadan takılmaz.
