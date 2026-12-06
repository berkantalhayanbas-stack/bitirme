# Yaşlanma modeli: literatür araştırması ve karar (8 Kasım 2026)

## 1. Millner (2010) — projedeki makale 1
Zhurkov çatlak ilerleme teorisine dayalı yarı-ampirik model. Hasar parametresi L: 0 (yeni) → 0,2 (%80 kapasite, ömür sonu).

- N = ∫|I|dt / Qnom / 2 (eşdeğer tam çevrim)
- SOCavg = çevrim aralığında ortalama SOC
- SOCdev = 2·√(3·∫(SOC − SOCavg)² dt / ∫dt) (tam 0–100–0 çevrimde 1,0)
- Life1 = Kco·N·exp((SOCdev − 1)/Kex · Tnabs/Ta) + 0,2·tcycle/tlife
- Life2 = Life1·exp(Ksoc·(SOCavg − 0,5)/0,25)·(1 − L)
- Life(m) = Life2·exp(Tfact·(T − Tnom)·Tnabs/Ta); L = Σ Life(m)
- Katsayılar (A123 ANR26650M1A, **LFP**): Kco = 3,66e-5, Kex = 0,717, Ksoc = 0,916, Tfact = ln2/10 = 0,0693 (10 °C'de iki kat)
- C-rate etkisi modelde yok (öz ısınma sıcaklıkla temsil ediliyor). Geçerlilik: < ±5C, −20…+45 °C.

**Sorun:** Katsayılar LFP içindir; projedeki hücre NMC811 tabanlı (LG M50T veya M50LT, kesinleşmedi). Doğrudan kullanılamaz.

## 2. Hücreye özgü açık veri: Kirkaldy vd. (2024)
"Lithium-ion battery degradation: comprehensive cycle ageing data and analysis for commercial 21700 cells", J. Power Sources 603, 234185. Açık erişim (CC BY). Veri: Zenodo doi:10.5281/zenodo.10637534. Kod: github.com/ImperialCollegeLondon/batteryDAT. PDF projeye yüklendi (makale 6).
- Hücre: LG M50T (NMC811 / C-SiOx), 40 hücre, 15 koşul, ~33 000 eşdeğer tam çevrim
- Sıcaklık: 10 / 25 / 40 °C; SoC aralıkları: 0–30, 70–85, 85–100, 0–100 (CC) ve 0–100 (WLTP sürüş çevrimi)
- Şarj 0,3C CC-CV, deşarj 1C; her yaşlanma seti ≈ 78 EFC; RPT8 ≈ 620 EFC (tüm deneylerde)
- Grafiklerdeki "charge throughput" şarj + deşarj toplamı: ~0,76 kAh ≈ 78 EFC
- BoL: C/10 kapasite 4,857 Ah, C/2 4,780 Ah; R0.1s ≈ 26,42 mΩ, R10s ≈ 32,96 mΩ (%52 SoC); elektrot kapasiteleri PE 5,634 Ah, NE 5,272 Ah (grafit 4,471, Si 0,800)

### Şekillerden okunan yaklaşık değerler (Fig. 7 ve 8; sayısallaştırma, ±0,02 belirsizlik)
**0–100 % CC, kapasite kaybı (C.F.) – throughput:**
| Throughput | ≈ EFC | 10 °C | 25 °C | 40 °C |
|---|---|---|---|---|
| 2 kAh | 205 | ~0,12 | ~0,10 | ~0,10 |
| 6 kAh | 615 | ~0,20–0,25 | ~0,15 | ~0,16–0,17 |
| 9,5 kAh | 975 | — | ~0,18–0,19 | ~0,21–0,22 |
25 °C eğrisi kuvvet yasasına uyuyor: C.F. ≈ 0,0122·EFC^0,395 (belirgin içbükey, başta hızlı).

**85–100 %:** 25 °C'de ~0,15 (7,5 kAh); 10 °C belirgin kötü (~0,25–0,28 @ 6 kAh, Li kaplama şüphesi); 40 °C 25 °C'ye yakın veya biraz iyi.
**0–100 % sürüş çevrimi:** 25/40 °C'de CC'ye benzer; 10 °C'de ~6 kAh'den sonra hızlanan kayıp (~0,4).
**RPT8 (~620 EFC) sıralama (Fig. 8 ECDF):** 70–85 (~0,05–0,07) < 85–100 (~0,10–0,15) ≈ 0–100 CC (~0,13–0,15) ≈ 0–100 DC < 0–30 (~0,15–0,3, en geniş dağılım, 10 °C en kötü).

### Kritik çıkarımlar
1. **Sıcaklık etkisi Arrhenius değil, U şeklinde:** Bu hücrede çevrim yaşlanması 25 °C civarında en düşük; 10 °C belirgin kötü (×1,4–1,6), 40 °C hafif kötü (×1,0–1,2). Millner'in "10 °C'de iki kat" varsayımı bu hücreye uymuyor. (Ancak takvim yaşlanması yüksek sıcaklıkta yine Arrhenius ile artar; testler 40 °C'yi aşmıyor.)
2. **SOC etkisi de U şeklinde:** Düşük SOC (Si hasarı) ve çok yüksek SOC kötü, 70–85 en iyi. Millner'in monoton Ksoc terimi yetmez.
3. **Aynı EFC'de küçük DoD + yüksek SOC, tam DoD'ye yakın hasar verebiliyor** (85–100 ≈ 0–100): DoD ve ortalama SOC etkileri birbirini dengeliyor (Millner de bunu not ediyor).
4. Kayıp throughput'a göre içbükey (√-benzeri); Millner'in neredeyse doğrusal yapısı yerine kuvvet yasası (Schmalstieg tipi) birikim gerekli.

## 3. Hücre kimliği sorusu (M50T mi M50LT mi?)
- **M50T:** NMC811 + grafit-SiOx anot (Kirkaldy verisiyle birebir uyumlu).
- **M50LT:** SAE 2025-24-0149 çalışmasına göre (SEM-EDX) **negatif elektrot yalnız grafit, Si yok**; nominal ~4,80 Ah (satıcı: tipik 5060 mAh, min 4890 mAh, 3,69 V). Forumlara göre çevrim ömrü M50T'den belirgin iyi.
- Sonuç: M50LT ise Kirkaldy verisi en yakın açık NMC811 21700 verisi olarak kullanılır, ama düşük SOC'deki Si hasarı terimi bu hücre için muhtemelen abartılı olur; tezde "muhafazakâr (kötümser) kalibrasyon" olarak belirtilir. Hücre etiketi kontrol edilecek.

## 4. Yapısal destek veren diğer modeller
- Xu vd. (2018), IEEE Trans. Smart Grid: rainflow çevrim sayımı + DoD stres fonksiyonu + Arrhenius sıcaklık stresi + doğrusal olmayan SEI terimi.
- Schmalstieg vd. (2014), "holistic aging model" (NMC 18650): takvim ∝ t^0,75 (gerilim + Arrhenius), çevrim ∝ √Q (DoD + ortalama gerilim).
- Kiefer vd. (2026, Fraunhofer ISE): NMC'de DoD en baskın faktör; yüksek SOC önemli; test aralığında C-rate etkisi küçük.

## 5. Karar ve model yapısı (taslak)
Millner'in stres fikrini (DoD üstel, ortalama SOC, sıcaklık) koru; üç değişiklikle hücreye uyarla:
- Çevrim kaybı: Q_loss,cyc = a·(Σ S_i·ΔEFC_i)^z (rainflow ile her çevrim için DoD_i, ortalama SOC_i, T_i)
- S = exp((DoD − 1)/Kex) · g(SOC_ort) · f(T); g: U şeklinde (yüksek SOC Millner terimi + düşük SOC terimi), f: U şeklinde (soğuk: kaplama, sıcak: Arrhenius)
- Takvim kaybı: Q_loss,cal = b·exp(−Ea/R·(1/T − 1/Tref))·h(SOC)·t^0,75 (Schmalstieg tipi; Millner'in 10 yıl/%80 çapası)
- Kalibrasyon: Kirkaldy Zenodo özet verisi (tercih) veya şekillerden sayısallaştırma (geçici). Doğrulama: sürüş çevrimi deneyleri kalibrasyondan dışarıda bırakılıp tahmin edilir.
- Tezdeki özgün katkı: "LFP için önerilmiş Zhurkov tabanlı stres modelinin açık veriyle NMC811 21700 hücreye yeniden parametrelendirilmesi; sıcaklık ve SOC'nin U şeklindeki etkisinin modele katılması ve bağımsız sürüş çevrimi verisiyle doğrulama".

Ek: R0 (22 → ~26 mΩ) ve kapasite (5,0 → ~4,86 Ah) Kirkaldy BoL değerleriyle güncellenebilir (kaynaklı parametre tablosu görevi).
