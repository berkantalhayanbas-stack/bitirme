# Proje bağlamı (claude.ai "bitirme" projesinden, 6 Aralık 2026)

claude.ai proje sohbetinde tutulan devir notları ve kayıtlar. Kaynak: `bitirme_context.zip`.
Bu klasör **arşiv ve bağlamdır**: depodaki kod, kök `CLAUDE.md` ve `C:\bitirme\thesis_outline.md` ile çelişirse
onlar geçerlidir.

| Dosya | Ne | Durum |
|---|---|---|
| `claude_ai_baglam.md` | Zip'in kök CLAUDE.md'si (okuma sırası, durum özeti) | Durum özeti eski (adım 3 ve 8 artık tamam) |
| `claude_code_devir.md` | 20 Kasım devri: mimari, pinler, D/E/RS/RE, Monte Carlo | Uygulandı; telemetri durum kodları değişti (aşağıda) |
| `jk_bms_devir.md` | 5 Aralık: JK-BMS entegrasyonu iş listesi | **Yapılmadı** (aşağıda) |
| `gercek_paket_olcumu.md` | 26 Kasım multimetre ölçümü, ikizle uyum | Uygulandı: `tools/real_pack_figure.py`, `results/real_pack_*` |
| `dashboard_claude_code_prompts.md` | webCAN + Tesla tarzı panel prompt'ları | Büyük ölçüde uygulandı: `tools/web/server/` |
| `sonuclar.md` | 8-15 Kasım doğrulama sonuçları | Tarihsel; OCV değişikliğinden sonra rakamlar yenilendi, güncel olanlar tez notlarında |
| `tez_bulgulari.md` | 26 tez bulgusu | Tarihsel; tez taslağına işlendi |
| `kaldigimiz_yer.md` | 15 Kasım donanım durumu | Tarihsel |
| `yaslanma_arastirma.md` | Yaşlanma modeli literatürü, Kirkaldy kararı | Uygulandı: `stress_model.*`, `C:\bitirme\veri\` |

Başka yerlere giden parçalar: `yapilacaklar.tex` → `C:\bitirme\plan\` (daha yeni sürüm, eskisinin üzerine yazıldı),
`arac_bms_analizi.md` zaten `C:\bitirme\`'de (oradaki güncel), makaleler → `C:\bitirme\makaleler\`
(git dışı, telif). Makale numaraları: _1 Millner 2010, _2 Ananthraj, _3 Das & Kumar, _4 Xiong, _5 Pelletier.

## Notlardaki eski bilgiler (güncel karşılığı)
- Figür klasörü `sonuclar/` → `C:\bitirme\results\`.
- `D` satırı durum kodu 0/1/2 (NORMAL/LIMP/SAFE) → 1-4 (NORMAL/DERATE/LIMP/SAFE), bkz. kök `CLAUDE.md`.
- ESP Wi-Fi köprüsü ve CrowPanel iptal (21 Kasım, 4 Aralık); panel PC + tablet.
- 22 Kasım'dan beri özellik dondurması: yeni özellik yok, tez ve toparlama.

## Henüz yapılmamış (jk_bms_devir.md)
1. Deşarj sınırı 87,3 A → 60 A (JK'nın sürekli akımı). Tüm SIL/PIL/MC sonuçlarını etkiler; kullanıcı kararı bekliyor.
2. `jk_logger.py`: JK "GPS" UART portundan (3,3 V, VBAT bağlanmaz) 1 Hz CSV. Uzun süreli gerçek paket kaydı için yol.
3. `compare_twin.py`: JK akım profiliyle ikizi koşturup V/SOC karşılaştırması.
4. Yaşlanma girdisi (gerçek kullanımın stres histogramları), UART→CAN geçidi, aktif (0,6 A) - pasif dengeleme karşılaştırması.

Not (5 Aralık JK olay kaydı): JK'da kapasite 58 Ah varsayılmıştı, kayıtta **50 Ah** girilmiş; JK'nın SOC'si
dinlenme geriliminden okunandan ~%30 yüksek. Ayarlar ekran görüntüsü istenecek.
