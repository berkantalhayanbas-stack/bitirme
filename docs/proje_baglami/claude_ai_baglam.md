# Bitirme projesi — Claude Code bağlamı (6 Aralık 2026)

claude.ai "bitirme" projesinin tüm bağlamı. Repo köküne kopyala; Claude Code bu dosyayı otomatik okur.

## Proje
EV bataryası (LG INR21700 M50T, 19S12P) için stres tabanlı yaşlanma/ömür modeli içeren gömülü BMS + CAN.
Zincir: MIL (Simulink) → SIL (C, PC) → PIL (STM32 NUCLEO-G431RB) → HIL (Arduino Uno + MCP2515 + LED/röle) → web (hizlipdf.net/bitirmeprj, PHP+MySQL).
Gerçek paket BMS'i: Jikong JK-BD6A20S6P (UART, CAN yok, 60 A sürekli).

## Kurallar
- Tez İngilizce: kod yorumları, log başlıkları, figürler İngilizce. Tüm figürler `sonuclar/`.
- Her yeni özellik ayrı derleme bayrağı / APP_MODE; mevcut SIL/PIL/HIL testleri bozulmaz.
- Her iş ölçülebilir sonuç (tablo/figür) üretir; önemli bulgu → `docs/tez_bulgulari.md`.
- Bütçe kısıtlı: yeni donanım önermeden önce eldeki parçalarla dene.
- Gizli bilgiler (FTP/DB şifresi, API_KEY) commit edilmez.
- Toolchain: STM32CubeIDE 2.2.0 (CubeMX/HAL'siz, kayıt seviyesinde), MATLAB R2025b (Stateflow/Embedded Coder/Stats-ML yok), Python.

## Okuma sırası (docs/)
1. `claude_code_devir.md` — ana devir: mimari, pinler, UART protokolü (D/E/RS/RE), Monte Carlo modu, sunucu
2. `jk_bms_devir.md` — EN GÜNCEL iş listesi (5 Ara): JK-BMS logger, ikiz doğrulama, UART→CAN gateway, 60 A sınırı
3. `gercek_paket_olcumu.md` — gerçek paket ölçümleri, başlangıç SOC, adım 8 (19 hücre + dengeleme) kabul ölçütleri
4. `dashboard_claude_code_prompts.md` — webCAN + Tesla tarzı dashboard için 4 hazır prompt
5. `sonuclar.md` — tüm doğrulama sonuçları/tabloları (10 Kasım ve sonrası geçerli)
6. `tez_bulgulari.md` — 26 tez bulgusu
7. `kaldigimiz_yer.md` — 15 Kasım donanım durumu, bağlantılar
8. `arac_bms_analizi.md` — araç BMS klasörü analizi, analog devre düzeltmeleri, AFE seçimi
9. `yaslanma_arastirma.md` — yaşlanma modeli literatürü ve kalibrasyon kararı
10. `yapilacaklar.tex` — 6 haftalık plan, KPI, BOM

`makaleler/` — literatürdeki 5 PDF (Millner 2010 = _1, Ananthraj = _2, Das & Kumar = _3, Xiong = _4, Pelletier = _5).

## Durum özeti
- Tamam: yazılım adımları 1, 2, 4, 5, 6, 7, 9; SIL/PIL PASS (59 µs/adım); CAN 10 dk 0 kayıp; BMS_OUTPUTS PASS.
- Kalan: adım 3 (Arduino emülatörü), adım 8 (19 hücre + dengeleme), JK-BMS entegrasyonu (jk_bms_devir.md §3), dashboard, ESP köprü, demo videosu, tez.
