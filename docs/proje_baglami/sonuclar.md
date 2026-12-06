# Doğrulama sonuçları (tez için kayıt)

> **Geçerli değerler:** "10 Kasım 2026" ve sonraki bölümler (kaynaklı parametreler, MATLAB R2025b ile doğrulandı). 8 Kasım bölümleri eski (tahmini) parametrelerle üretilmiştir ve yalnızca geliştirme geçmişi olarak tutulur.

## 8 Kasım 2026 — Faz 0 ve Hafta 1 [eski parametreler, geçmiş]

- Simulink ve Python ikizi: maks. fark SOC 5e-08 %, V_pack 5e-05 mV (eşdeğer).
- EKF: RMSE (60 s sonrası) %0,155; yakınsama 40,3 s; kayma kestirimi 1,04 A (gerçek 0,50).
- Senaryo T_core maks.: 31.38 / 45.27 / 46.14 / 33.85 / 31.96 / 27.85 °C (Python ile birebir).
- Kod üretimi düzeltmeleri: persistent değişkenler kendi isempty kontrolüyle; struct okunduktan sonra alan eklenmemesi.

## 8 Kasım 2026 — Yaşlanma modeli kalibrasyonu (veri/aging_calibration.py)

Veri: Kirkaldy vd. (2024) LG M50T özet verisi, 40 hücre, 5 deney (Zenodo'dan sadece Summary Data, 121 dosya).
Gerçek hücre sıcaklıkları: 10 °C ayar → ~16 °C, 25 → ~28, 40 → ~41 °C. Model ölçülen sıcaklıkla kalibre edildi.

Model: fade = a·(Σ S_i·ΔEFC_i)^z + α_cal(V, T)·t_gün^0,75
- Çevrim terimi: Millner stres yapısı + soğukta Li kaplama + düşük SOC'de Si hasarı; Kirkaldy verisiyle en küçük kareler.
- Takvim terimi: Schmalstieg vd. (2014), literatürden; test süresindeki takvim kaybı fit içinde düşüldü.
- 42,3 °C üstü: Millner kuralı (10 K'de 2 kat), etiketli ekstrapolasyon.

| Parametre | Değer | Yorum |
|---|---|---|
| a | 0.00353 | ölçek |
| z | 0.53 | ≈0,5: SEI difüzyon sınırlı |
| Kex | 0.43 | DoD etkisi Millner LFP'den (0,717) güçlü |
| Ksoc | 0.05 | yüksek SOC etkisi takvim terimine geçti |
| Klow | 56.5 | düşük SOC Si hasarı |
| kc | 0.30 1/K | soğukta Li kaplama |
| kSi | 0.022 1/K | Si hasarı sıcakla artar |

Kalibrasyon RMSE %2,52. Doğrulama (deney 4, sürüş çevrimi): 25 °C %0,80; 40 °C %1,69; 10 °C %4,68 (knee). Rainflow her sıcaklıkta tek çevrim varsayımından iyi. Yaşlanma kalibrasyonu hücre ECM parametrelerinden bağımsızdır.

## 10 Kasım 2026 — Kaynaklı parametreler (GEÇERLİ)

Değişiklikler (ayrıntı ve kaynaklar: plan/parametre_tablosu.tex):
- Q: 5,0 → 4,85 Ah (veri sayfası min.; Kirkaldy C/10 4,857 Ah)
- R0: 22 → 26,4 mΩ (Kirkaldy R0.1s, %52 SOC); R1: 10 → 9,3 mΩ (R10s − R0.1s = 6,54 mΩ kısıtından)
- Cc: 55 → 64 J/K (toplam 69 J/K = 69 g × ~1000 J/kgK)
- OCV: Chen vd. (2020) LG M50 elektrot OCP'lerinden 23 noktalı tablo (OCV(0) = 2,498 V, OCV(100) = 4,181 V). Eski tahmini tablo orta SOC'de 50–120 mV yüksekti.
- EKF OCV polinomu: 7. derece (5. derece Chen eğrisinde 23 mV maks. hata veriyordu)
- Akım sınırları: 87,3 A deşarj (1,5C), −40,7 A şarj (0,7C)
- EKF ayarı: başlangıç kovaryansında RC gerilimleri 0,5 → 0,01 V² (dinlenme sonrası RC gerilimleri ~0). Önceki "kayma kestirilemiyor" bulgusu bu ayar sorunundan kaynaklanıyordu.

### Çapraz doğrulama: Simulink ve Python dijital ikizi (MATLAB R2025b)
| Büyüklük | Maks. mutlak fark |
|---|---|
| SOC | 5,10e-08 % |
| V_pack | 5,18e-05 mV |
| T_core | 5,01e-08 °C |
| T_surf | 5,01e-08 °C |

### EKF (gerçek %80, başlangıç %50; σ_V 0,25 V, σ_I 0,5 A, +0,5 A kayma, CAN kuantalaması)
| Metrik | Simulink | Python | Hedef |
|---|---|---|---|
| SOC RMSE (tümü) | %0,221 | %0,250 | — |
| SOC RMSE (60 s sonrası) | **%0,210** | %0,227 | < %1,5 |
| Son \|hata\| > %2 anı | **0,2 s** | 0,3 s | < 60 s |
| Kestirilen akım kayması | **0,54 A** | 0,49 A | gerçek 0,50 A |
(Simulink/Python farkı gürültü tohumlarından.)

### Senaryo kütüphanesi (Simulink)
| Scenario | T_core max [°C] | T_surf max [°C] | V_cell min [V] | SOC start [%] | SOC end [%] | EKF RMSE [%] | Energy [kWh] |
|---|---|---|---|---|---|---|---|
| normal | 31.866 | 30.653 | 3.379 | 80 | 41.80 | 0.210 | 1.524 |
| hot_day | 45.574 | 44.586 | 3.425 | 80 | 41.80 | 0.212 | 1.542 |
| cooling_fault | 46.316 | 45.705 | 3.427 | 80 | 41.80 | 0.215 | 1.539 |
| aggressive | 34.465 | 32.816 | 3.303 | 80 | 31.53 | 0.242 | 1.894 |
| deep_discharge | 32.611 | 31.262 | **2.496** | 40 | 1.80 | 0.527 | 1.341 |
| long_charge | 28.061 | 27.550 | 3.518 | 20 | 71.55 | 0.267 | −2.164 |

T_core, V_cell min ve SOC son değerleri Python ön hesabıyla dört ondalığa kadar aynı. EKF tüm senaryolarda RMSE < %0,53 (hedef %1,5). Derin deşarjda en yüksek: polinomun uyumlanmadığı SOC < %5 bölgesine iniliyor.

### Yaşlanma değerlendirmesi (Simulink, aging_model.m)
| Scenario | EFC/day | Mean cycle stress | Cycle 1 yr [%] | Calendar 1 yr [%] | Total 1 yr [%] | Rel. | Years to EOL | km to EOL | V_park |
|---|---|---|---|---|---|---|---|---|---|
| normal | 0.414 | 0.190 | 2.11 | 3.77 | 5.87 | 1.00 | 6.04 | 63 238 | 4.017 |
| hot_day | 0.414 | 0.204 | 2.18 | 11.56 | 13.74 | 2.34 | 1.69 | 17 664 | 4.017 |
| cooling_fault | 0.414 | 0.197 | 2.15 | 8.05 | 10.20 | 1.74 | 2.59 | 27 107 | 4.017 |
| aggressive | 0.530 | 0.258 | 2.82 | 3.77 | 6.59 | 1.12 | 5.30 | 55 458 | 4.017 |
| deep_discharge | 0.414 | 1.388 | 6.05 | 2.10 | 8.16 | 1.39 | 4.51 | 47 250 | 3.633 |
| long_charge | 0.258 | 0.374 | 2.34 | 3.41 | 5.76 | 0.98 | 6.39 | — | 3.935 |

Python ön hesabıyla en fazla 0,05 puan fark (çapraz doğrulama).

### Yorumlar (tez için)
- Bu hücrede sıcaklığın zararı ağırlıklı olarak park halindeki takvim yaşlanmasından geliyor; çevrim yaşlanması 25–42 °C arasında neredeyse sabit.
- Derin deşarjda ortalama çevrim stresi normalin ~7,3 katı (düşük SOC Si hasarı).
- Gerçekçi kapasite ve OCV ile derin deşarj senaryosu hücre gerilimini 2,50 V'a (veri sayfası kesme) ve tasarım sınırının (2,8 V) altına indiriyor: 3. haftadaki alçak gerilim korumasının test senaryosu.
- Senaryolar sınır koşullardır (ör. tüm yıl 40 °C); mutlak yıl değerleri değil, göreli karşılaştırma esas alınmalı.

## 10 Kasım 2026 — 1. hafta ekleri: akım sınırlayıcı + zayıf hücre (test_week1_extras.m)

Model yeniden kuruldu (build_bms_model); run_and_compare sonuçları değişmedi (V_pack farkı 5,18e-05 mV; EKF %0,221 / %0,210, 0,2 s, 0,54 A). Grafikler: sonuclar/limiter_test.png, sonuclar/weak_cell_test.png.

### Test A — Current_Limiter (normal senaryo, 25 °C)
| I_allow_dis [A] | Max I [A] | T_core max [°C] | Time limited [%] | SOC end [%] |
|---|---|---|---|---|
| 87.3 | 87.30 | 31.87 | 0.0 | 41.80 |
| 45.0 | 45.00 | 28.03 | 35.9 | 53.83 |

Sonuç: PASS. Sınır kesin uygulanıyor; 45 A'da çekirdek sıcaklığı 3,8 °C düşüyor, karşılığında performans (ivme) kaybı var. 3. haftada karar mekanizması I_allow'u bu girişe bağlayacak.

### Test B — Zayıf hücre grubu (%90 kapasite, %120 direnç; deep_discharge)
| Durum | İlk V < 2,8 V anı [s] | V_cell min [V] | SOC end [%] |
|---|---|---|---|
| Özdeş hücreler | 2252 | 2.496 | 1.8 |
| Zayıf grup var | 2062 (190 s önce) | **2.044** | −2.4 (zayıf grup) |

Sonuç: PASS. Python ön hesabıyla birebir.

### Yorumlar (tez için)
- Paket gerilimi tek bir zayıf grubun aşırı deşarjını gizliyor: paket normal görünürken zayıf grup 2,04 V'a iniyor. Karar mekanizması paket gerilimini değil V_cell_min'i kullanmalı.
- Zayıf grup tasarım sınırına 190 s erken ulaşıyor; koruma zamanlaması zayıf gruba göre belirlenmeli.
- SOC < 0 değeri model sınırlamasıdır (OCV tablo kenarında sabitleniyor); gerçek hücrede gerilim daha hızlı çöker, yani bulgu muhafazakârdır.

## 11 Kasım 2026 — 2. hafta: çekirdek sıcaklığı gözlemcisi (test_thermal_observer.m)

Yöntem: 3 durumlu EKF, x = [T_core, T_surf, g = 1/R_u]. Ölçüm: CAN'dan yüzey sıcaklığı (0,1 °C). Isı girdisi: Bernardi, q = i·(OCV_poly(SOC_EKF) − V_meas/Ns); SOC EKF'si ile zincir. Ayar: P0 = [1, 0,1, (1/9)²], Q = [1e-4, 1e-4, 1e-9], R = 0,3² + 0,1²/12. Dosyalar: thermal_obs_step.m (durumsuz çekirdek, C'ye çevrilecek), thermal_observer.m (blok), twin/thermal_observer.py (Python referansı).

Model yeniden kuruldu; run_and_compare değişmedi (V_pack 5,18e-05 mV; EKF %0,221 / %0,210, 0,2 s, 0,54 A).

### T_core kestirim hatası, 60 s sonrası (Simulink)
| Method | normal max / RMSE [°C] | hot_day max / RMSE | cooling_fault max / RMSE |
|---|---|---|---|
| T_surf measured | 2.252 / 0.867 | 2.086 / 0.719 | 1.716 / 0.484 |
| Open-loop model | 0.109 / 0.045 | 0.088 / 0.038 | 6.095 / 3.409 |
| KF (R_u nominal) | 0.162 / 0.038 | 0.160 / 0.038 | 1.565 / 0.931 |
| **EKF (g estimated)** | 0.225 / 0.097 | 0.241 / 0.111 | **0.279 / 0.115** |

Python ön sonucu (farklı gürültü tohumları): EKF maks. 0,228 / 0,231 / 0,298 °C — aynı mertebe.

### Soğutma kestirimi (R_u nominal 9,0 K/W, alarm > 18 K/W)
| Scenario | True R_u | Estimate at end | Max after 60 s | Alarm |
|---|---|---|---|---|
| normal | 9.0 | 8.33 | 8.43 | none |
| hot_day | 9.0 | 8.05 | 8.16 | none |
| cooling_fault | 36.0 | 32.03 | 32.95 | 471 s |

Kabul 1 (cooling_fault maks. hata < 1 °C): PASS (0,279 °C). Kabul 2 (arıza algılandı, yanlış alarm yok): PASS. Grafik: sonuclar/thermal_observer_cooling_fault.png. Yorumlar: tez_bulgulari.md madde 4 ve 5.

## 11 Kasım 2026 — 2. hafta: sensör arıza kütüphanesi ve teşhis (test_sensor_faults.m)

Bloklar: Fault_Injector (fault_injector.m; Fault_mode 0–5, Fault_t), Sensor_Diag (sensor_diag.m; aralık −30…85 °C, değişim > 2 °C/örnek, 50 örnek donma; bayraklar kalıcı), EKF normalize inovasyon kapısı (10σ; 5 örnek üst üste red → kapı açılır), T geçersizse EKF R0(T) için gözlemcinin T_surf kestirimini kullanır (Unit Delay), gözlemci sadece modelle devam eder. Diag_on = 0 karşılaştırma için hepsini kapatır.

Model yeniden kuruldu; run_and_compare değişmedi (V_pack 5,18e-05 mV; EKF %0,221 / %0,210, 0,2 s, 0,54 A): arıza yokken kapı hiç devreye girmiyor.

### Arıza sonuçları (arıza t = 1200 s; hatalar arıza sonrası)
| Fault | Scenario | Diag | SOC err max [%] | SOC err end [%] | T_core err max [°C] | Detect [s] | V rejected | Bias end [A] |
|---|---|---|---|---|---|---|---|---|
| v_spike | normal | off | 0.275 | 0.233 | 0.223 | — | 0 | 0.738 |
| v_spike | normal | on | 0.222 | 0.104 | 0.222 | — | 44 | 0.539 |
| i_frozen | normal | off | 1.916 | 1.915 | 0.741 | — | 0 | −11.151 |
| i_frozen | normal | on | 1.634 | 1.568 | 0.742 | 5 | 1184 | −11.209 |
| t_open | cooling_fault | off | **35.371** | 15.436 | **90.778** | — | 0 | 20.813 |
| t_open | cooling_fault | on | 0.166 | 0.048 | 0.796 | 0 | 0 | 0.535 |
| t_frozen | cooling_fault | off | 0.262 | 0.179 | 3.600 | — | 0 | 0.761 |
| t_frozen | cooling_fault | on | 0.165 | 0.048 | 0.795 | 5 | 0 | 0.535 |
| i_offset | normal | off/on | 0.127 | 0.017 | 0.250 | — | 0 | 3.498 |

Yanlış alarm kontrolü (6 senaryo, arıza yok, teşhis açık): T invalid 0, I invalid 0, V rejected 0 — hepsinde.
Kabul 1–6: hepsi PASS (44/44 sıçrama reddedildi; kopuk NTC < 1 °C ve < %1; donmuş NTC < 1 °C; 3 A ofset EKF tarafından 3,50 A kestirildi; donmuş akım 5 s'de algılandı; yanlış alarm yok).
Python ön sonuçlarıyla aynı mertebe (kopuk NTC teşhissiz: Python %35,37 / 90,8 °C, Simulink %35,37 / 90,78 °C).
Grafik: sonuclar/sensor_fault_open_ntc.png. Yorumlar: tez_bulgulari.md madde 8–10.

### 3. hafta için notlar
- Donmuş akım sensörü teşhisle algılanıyor ama SOC kestirimi düzeltilemiyor (%1,6): akım bilinmeden SOC sayılamaz. Karar mekanizması I_valid = 0'da LIMP-HOME/SAFE-STOP'a geçmeli.
- Donmuş akımda EKF kayma kestirimi −11 A'ya gidiyor: |b̂_I| büyük çıkması kendi başına bir makullük işareti (ör. |b̂_I| > 2 A → akım sensörü şüpheli).

## 11 Kasım 2026 — Makine öğrenmesi: gerçek veriyle SOH tahmini (ml/, Python; Simulink testi bekliyor)

Problem: BMS'in araçta hücre kapasitesini (SOH) bilmesi. Veri: Kirkaldy vd. (2024), 40 hücre, 15 koşul (5 deney × 3 sıcaklık), 511 ölçüm; kapsam SOH ≥ 0,75 (488 satır), direnç ölçümlü 252 satır (direnç her ikinci RPT'de ölçülmüş).
Özellikler (BMS'in bilebilecekleri): efc, days, T, m (ort. SOC), dod, rr = R0.1s / R_BoL. Hedef: SOH (C/10).

### Adım 1 — veri
- 2 aykırı direnç ölçümü (rr > 2): 5A (rr 6,1) ve 1F. Tek bir aykırı nokta SOH–direnç korelasyonunu −0,84'ten −0,29'a düşürüyordu.
- Koşul içi korelasyon −0,81…−0,98 (4_10C hariç −0,43); koşullar arası eğim farklı (farklı yaşlanma mekanizmaları).

### Adım 3 — çapraz doğrulama, SOH RMSE [%] (maks. hata)
| Model | Features | Leave-one-cell-out | Leave-one-condition-out |
|---|---|---|---|
| Physics model (her katmanda yeniden kalibre) | usage | 3.03 (10.65) | 4.06 (12.19) |
| Linear | usage | 3.76 | 4.52 |
| Linear | R only | 3.80 | 4.02 |
| Linear | usage + R | 2.88 | 3.40 |
| Tree depth 3 | usage | 3.28 | 4.05 |
| Tree depth 3 | R only | 2.68 | 3.08 |
| **Tree depth 3** | **usage + R** | **2.57 (11.32)** | **2.93 (11.32)** |
| Gradient boosting (150 ağaç) | usage + R | 1.93 | 2.84 |
| Hybrid: physics + tree (artık) | usage + R | 2.38 | 3.60 |

Veri sızıntısı (aynı ağaç, derinliğe göre): rastgele 5-fold en iyi derinlik 8 (2,29), leave-one-cell-out 7 (2,32), leave-one-condition-out **3** (2,93; derinlik 8'de 3,53).
Fizik kısıtları (LOGO): derinlik 3/4/5 → kısıtsız 2,93/3,14/3,23; min 10 yaprak + monoton (efc, days, rr) 2,99/2,99/2,97.
En büyük hata: 4C, efc 323'te rr 1,43 / SOH 0,915 (trendin dışında, büyük olasılıkla ölçüm sorunu).

### Adım 4 — dağıtılan model
Karar ağacı, derinlik 3, 8 yaprak, min 10 ölçüm/yaprak, SOH efc/days/rr ile monoton azalan; tüm 252 satırla eğitildi. Özellik önemi: rr 0,97, days 0,02, m 0,01. Kurallardan biri: aynı yüksek dirençte düşük SOC kullanımı (m ≤ 0,325) → SOH 0,79, diğerleri 0,82 (Si anot hasarı izi).
Otomatik kod: ml/soh_tree.c/.h (STM32), simulink/soh_tree.m. C ile scikit-learn farkı 10 252 girdide < 4e-07.
Kısıtsız ağaç fiziksel olarak imkânsız kural öğrenmişti: "rr ≤ 0,9994 → SOH 0,965; 0,9994–1,0024 → 1,000" (tek nokta ezberi).

### Adım 5 — uçtan uca demo (Python, 05_yaslanmis_hucre.py)
Çevrimiçi direnç kestiricisi (twin/rint_estimator.py): |ΔI| ≥ 20 A / 0,1 s olaylarında ΔV/ΔI, T (gözlemci) ve SOC'ye normalize, en küçük kareler, λ = 0,999. Sürüş başına ~88 olay. Ağaç her hücre için o hücrenin koşulu dışarıda bırakılarak eğitildi. Yaşlanmış ikiz: Q × SOH, R0/R1/R2 × rr (kapasitanslar sabit).

| Cell (condition) | SOH true | SOH ML | rr true | rr est. (1 drive / 3 drives) | SOC RMSE new-cell BMS | ML-updated | Oracle |
|---|---|---|---|---|---|---|---|
| 3C (3_10C) | 95.0 | 93.9 | 1.055 | +2.9 % / −0.5 % | 0.53 | **0.27** | 0.23 |
| 2,2B (2,2_10C) | 90.0 | 91.2 | 1.031 | +3.0 % / −0.3 % | 0.86 | **0.28** | 0.23 |
| 5G (5_40C) | 85.0 | 79.9 | 1.223 | +2.5 % / −0.8 % | 1.79 | **0.73** | 0.24 |
| 1B (1_10C) | 79.9 | 79.0 | 1.245 | +2.1 % / −0.7 % | 1.77 | **0.26** | 0.25 |

Ara bulgu: EKF'de sadece R0 güncellenip R1/R2 eski bırakılırsa oracle bile %1,1 hata yapıyor; tüm dirençler ölçeklenince %0,24 (yeni hücreyle aynı). Varsayım: yaşlanmada R0, R1, R2 aynı oranda artar.
### Simulink (test_ml_soh.m, MATLAB R2025b, 11 Kasım)
Model yeniden kuruldu (Rint_Estimator, SOH_ML, yaşlanma girişleri); run_and_compare değişmedi (V_pack 5,18e-05 mV; EKF %0,221 / %0,210, 0,2 s, 0,54 A): yaşlanma girişleri 1 iken ikiz ve EKF birebir eski hali.
Dağıtılan ağaç (tüm veriyle eğitilmiş) kullanıldı; SOH çıktıları ağacın yaprak değerleriyle birebir (0,939 / 0,906 / 0,819 / 0,792).

| Cell | SOH true | SOH ML | rr true | rr est. | rr err 1 drive / 3 drives [%] | Events/drive | SOC RMSE new-cell | ML-updated | Oracle | End err ML |
|---|---|---|---|---|---|---|---|---|---|---|
| 3C | 95.01 | 93.91 | 1.0553 | 1.0528 | −0.84 / −0.23 | 84 | 0.567 | **0.273** | 0.249 | −0.004 |
| 2,2B | 90.02 | 90.61 | 1.0311 | 1.0296 | −1.15 / −0.15 | 84 | 0.869 | **0.272** | 0.250 | 0.317 |
| 5G | 84.99 | 81.94 | 1.2229 | 1.2150 | −1.27 / −0.64 | 85 | 1.824 | **0.441** | 0.239 | −0.288 |
| 1B | 79.94 | 79.23 | 1.2450 | 1.2387 | −1.30 / −0.51 | 85 | 1.801 | **0.222** | 0.248 | 0.104 |

Kabul 1 (3 sürüşte direnç hatası < %2), 2 (ML hiçbir hücrede yeni-hücre BMS'ten kötü değil), 3 (ortalama SOC RMSE yarıdan az: 0,30 vs 1,27): hepsi PASS.
Ortalama SOC RMSE: yeni-hücre BMS 1,27 → ML 0,30 (4,2 kat), oracle 0,25. Direnç kestirimi hafifçe düşük (−0,15…−0,64 %), Python ile aynı yön.
Not: "Events/drive" sadece son sürüşün olay sayısı (blok her simülasyonda sıfırlanır; birikim num/den ile taşınır). Python'daki 263 toplamdır.
Grafikler: ml_data_overview, ml_depth_sweep, ml_cv_leakage, ml_model_comparison, ml_aged_pack_soc (.png). Yorumlar: tez_bulgulari.md madde 11–14.

## 11 Kasım 2026 — 2. hafta: SOC kestirim yöntemleri karşılaştırması (twin/compare_estimators.py)

Aynı gürültülü CAN ölçümleri (σ_V 0,25 V, σ_I 0,5 A, +0,5 A kayma, 0,1 kuantalama), 6 senaryo. Python; 7. yöntem Simulink EKF bloğunun eşdeğeri (10 Kasım çapraz doğrulaması). Grafikler: sonuclar/estimator_comparison_normal.png, estimator_comparison_table.png; veri: results/estimator_comparison.csv.

### SOC RMSE, 60 s sonrası [%]
| Method | normal | hot_day | cooling_fault | aggressive | deep_discharge | long_charge |
|---|---|---|---|---|---|---|
| Coulomb counting (50% start) | 30.30 | 30.30 | 30.30 | 30.30 | 9.70 | 29.56 |
| Coulomb counting (OCV start) | 0.92 | 0.92 | 0.92 | 1.45 | 1.20 | 6.64 |
| OCV lookup | 16.29 | 13.36 | 13.71 | 18.83 | 9.31 | 12.47 |
| OCV lookup, IR-compensated | 6.60 | 6.72 | 6.75 | 8.08 | 4.64 | 6.00 |
| EKF, fixed R0 | 0.79 | 2.32 | 2.16 | 1.40 | 0.76 | 0.46 |
| EKF, R0(T) | 0.26 | 0.22 | 0.22 | 0.33 | 0.56 | 0.23 |
| **EKF, R0(T) + bias (proposed)** | **0.23** | **0.23** | **0.23** | **0.25** | **0.55** | **0.26** |

Maks. |hata| (60 s sonrası), önerilen EKF: 0,74 / 0,81 / 0,78 / 0,74 / 1,05 / 0,55. Sabit R0'lı EKF: 1,26 / 3,62 / 3,56 / 2,39 / 1,75 / 0,80.
Yakınsama (son |hata| > %2): EKF R0(T) ve önerilen tüm senaryolarda ≤ 0,3 s; sabit R0'lı EKF hot_day, cooling_fault ve aggressive'de hiç %2 içine girmiyor (2494 s); Coulomb ve OCV yöntemleri hiç girmiyor (OCV başlangıçlı Coulomb hariç, o başta zaten doğru).

### Kayma durumunun değeri (normal senaryo, büyük akım sensörü ofsetleri)
| Offset [A] | 3-state EKF RMSE / max [%] | 4-state EKF RMSE / max [%] | Bias estimate [A] |
|---|---|---|---|
| 0.5 | 0.262 / 0.79 | 0.227 / 0.74 | 0.49 |
| 2.0 | 0.429 / 0.70 | 0.121 / 0.26 | 1.91 |
| 3.0 | 0.613 / 0.94 | 0.242 / 0.64 | 2.85 |

### Yorumlar
- Sıcaklık düzeltmesi kritik: sabit R0'lı EKF 40 °C'de %2,3 RMSE / %3,6 maks. (hedef %1,5 aşılıyor); R0(T) ile %0,22.
- 0,5 A kaymada kayma durumu az katkı veriyor (gerilim düzeltmesi telafi ediyor); 2–3 A'da RMSE'yi 2,5–3,5 kat düşürüyor ve kaymayı %5 içinde kestiriyor (teşhis değeri: tez_bulgulari madde 10).
- Coulomb sayımı doğru başlangıçla iyi (%0,9) ama yanlış başlangıcı asla düzeltemiyor (%30) ve kayma ile sürekli kayıyor; OCV başlangıcı sadece dinlenmede geçerli (long_charge'da şarj akımı altında başlatılınca %6,6).
- OCV okuması yük altında kullanılamaz (%13–19), IR düzeltmesi bile yetmiyor (%5–8): RC dinamiği ve gürültü.

## 11 Kasım 2026 — 2. hafta: ön filtre çalışması (twin/prefilter_study.py, simulink/prefilter_design.m)

10 filtre (kayan ortalama 3/5/10, 1. derece IIR τ 0,2/0,5/2 s, 2. derece Butterworth 1/0,5/0,1 Hz), fs = 10 Hz, kalıcı rejimle başlatılmış. Grafik: sonuclar/prefilter_tradeoff.png; veri: results/prefilter_study.csv.

| Filter | Delay [ms] | Noise ratio | EKF RMSE normal / aggressive [%] | OT delay [s] / entries | UV delay [s] / entries |
|---|---|---|---|---|---|
| None | 0 | 1.000 | 0.227 / 0.253 | −422.3 / 159 | −11.1 / 55 |
| Moving average, 3 | 100 | 0.577 | 0.261 / 0.272 | −17.3 / 35 | −10.9 / 17 |
| Moving average, 10 | 450 | 0.316 | 0.269 / 0.278 | −7.4 / 7 | 0.0 / 10 |
| 1st-order IIR, τ 0.2 s | 154 | 0.495 | 0.261 / 0.272 | −17.7 / 31 | −0.5 / 13 |
| 1st-order IIR, τ 2 s | 1950 | 0.158 | 0.257 / 0.283 | −3.9 / 5 | 8.1 / 6 |
| Butterworth 2nd, 1 Hz | 218 | 0.463 | 0.269 / 0.277 | −17.2 / 19 | −0.4 / 9 |
| **Butterworth 2nd, 0.5 Hz** | **446** | **0.331** | 0.272 / 0.279 | **−4.2 / 4** | **−0.2 / 9** |
| Butterworth 2nd, 0.1 Hz | 2250 | 0.149 | 0.257 / 0.285 | −2.2 / 2 | 8.8 / 6 |

OT: T_surf > 45 °C (cooling_fault); UV: V_pack/19 < 2,8 V (deep_discharge). Delay: filtreli ölçümün eşiği ilk geçişi − gerçek sinyalinki (negatif = gürültü erken tetikliyor). Entries: alarm bölgesine kaç kez girildiği (titreşim).
Kararlar:
- EKF girdisi filtrelenmez: her filtre RMSE'yi kötüleştirdi (%0,227 → %0,26–0,27).
- Eşik korumaları için 2. derece Butterworth 0,5 Hz (b = [0,02008 0,04017 0,02008], a = [1 −1,56102 0,64135] @ 10 Hz; 100 Hz'de de ~450 ms gecikme). OT titreşimi 159 → 4.
- UV'de filtre sonrası kalan ~9 giriş gürültü değil, gerçek yük altı gerilim çukurları: filtre çözemez, 3. haftada histerezis + süre filtresi + yük kompanzasyonu gerekir.
- Kabul ölçütü revize edildi: "gecikme < 50 ms" bu uygulamada fiziksel olarak anlamsızdı (gecikmeyi örnekleme değil kesim frekansı belirler; 50 ms gecikmeli bir filtre gürültüyü ancak ~%30 azaltır). Yeni ölçüt: ısıl eşiklerde gecikme < 1 s ve titreşim ≥ %90 azalma (sağlandı: 0,45 s, %97).
MATLAB doğrulaması (prefilter_design.m, designfilt): fs = 10 Hz katsayıları scipy ile 8 ondalığa kadar aynı (b = [0,02008337 0,04016673 0,02008337], a = [1 −1,56101808 0,64135154]), DC grup gecikmesi 446 ms. STM32 için fs = 100 Hz: b = [0,00024136 0,00048272 0,00024136], a = [1 −1,95557824 0,95654368], gecikme 450 ms. Grafik: sonuclar/prefilter_design.png.

## 11 Kasım 2026 — 3. hafta: güvenli karar mekanizması (decision_logic.m, test_decision.m)

Mimari: 4 durum (NORMAL, DERATE, LIMP-HOME, SAFE-STOP), I_allow = rampa(min(I_veri_sayfası(T_surf)·(1−Ψ), I_SOP)), Ψ = max(sıcaklık 43→55 °C, soğutma alarmı 0,3). Hızlı gerilim payı sınırı (SOP, akımı keser) ve durum için yavaş kapasite tahmini (SOP_qs, %90/%100 bandı) ayrı. LIMP: sensör arızası, |b_I| > 5 A, T_core > 55 °C, SOC < %3 → taban %25 (SOP ve veri sayfasını aşmaz). SAFE (kilitli): T_core > 60 °C, V_min < 2,5 V 1 s, V_max > 4,25 V 1 s, CAN kesintisi. Kısıtlayıcı yöne anında, gevşetici yöne 10 s; düşüş anında, artış ≤ 10 A/s; açılışta 0'dan. Sayaçlar tamsayı örnek (10 × 0,1 kayan noktada 1,0 etmiyor). Simulink'te Decision → Unit Delay (0,1 s) → Current_Limiter (kapalı çevrim); Dec_on = 0 iken eski testler birebir (run_and_compare değişmedi).

Python birim testleri (twin/test_decision_unit.py): 12/12 PASS. MATLAB decision_logic ile Python 6250 örnekte birebir (durum 0, neden 0 uyuşmazlık, akım farkı 0,00).

### Kapalı çevrim (Simulink; Python ön sonucu parantez içinde)
| Scenario | Decision | T_core max | V_cell min | V_cell max | I_chg max | NORMAL/DERATE/LIMP [%] | Transitions | Ah |
|---|---|---|---|---|---|---|---|---|
| S1 normal | on | 31.87 | 3.379 | 4.067 | 30.0 | 100/0/0 | 0 | 22.23 |
| S2 40 °C + cooling fault + aggressive | off | **55.10** | 3.361 | 4.057 | 40.7 | 100/0/0 | 0 | 28.21 |
| S2 | on | **48.75** (48.75) | 3.514 | 4.057 | 40.7 | 16.6/83.4/0 | 1 | 23.51 |
| S3 deep discharge + weak group | off | 32.61 | **2.044** | 3.695 | 30.0 | 100/0/0 | 0 | 22.23 |
| S3 | on | 31.72 | **2.886** (2.887) | 3.695 | 30.0 | 65.4/34.6/0 | 3 | 19.18 |
| S4 full charge 0.7C + weak group | off | 30.06 | 4.106 | **4.364** | 40.7 | 100/0/0 | 0 | −20.35 |
| S4 | on | 26.21 | 4.017 | **4.186** | 40.7 | 0.2/99.8/0 | 1 | −9.02 |
| S5 charge at 10 °C | off | 16.32 | 3.687 | 4.045 | **40.7** | 100/0/0 | 0 | −20.35 |
| S5 | on | 11.26 | 3.547 | 3.754 | **17.46** | 0/100/0 | 0 | −8.73 |
| S6 NTC open at 1200 s | on | 30.95 | 3.552 | 4.067 | 30.0 | 48.1/0/51.9 | 1 | 15.84 |
| S7 drive at 5 °C | on | 7.27 | 3.667 | 4.076 | 17.46 | 0/100/0 | 0 | 11.37 (I_dis max 29.1) |

Kabul (FMEA test matrisi): A ve B1–B8 hepsi PASS. S6: LIMP-HOME t = 1200,0 s, sonra I_allow 21,83 A. Hiçbir senaryoda yanlış SAFE-STOP yok.
Grafik: sonuclar/decision_closed_loop.png. Yorumlar: tez_bulgulari.md madde 18–19.

## 11 Kasım 2026 — 4. hafta (kartsız kısım): firmware ortak C kodu, SIL, CAN protokolü

Kod: firmware/common (bms_config.h, bms_algo.c/.h, soh_tree.c/.h, bms_can.c/.h, bms.dbc). float32, dinamik bellek yok. Cortex-M4F (arm-none-eabi-gcc -O2): bms_algo 5,3 KB + bms_can 1,9 KB + soh_tree 0,2 KB ≈ 7,4 KB flash; bms_t durumu 232 bayt; `double` yazılım çağrısı 0 (sadece expf, sqrtf, memset).

### SIL: C (float32) vs Python (float64), aynı CAN girdi dizisi (firmware/sil/sil_test.py)
| Scenario | Samples | SOC max diff [pts] | T_core max diff [°C] | I_allow max diff [A] | State mismatch | Transitions (Py/C) | Cause mismatch |
|---|---|---|---|---|---|---|---|
| S1 normal | 24940 | 0.0011 | 4.8e-5 | 1.4e-14 | 0 | 0/0 | 0 |
| S2 thermal | 24940 | 0.00083 | 6.9e-5 | 4.8e-4 | 0 | 1/1 | 0 |
| S3 deep + weak | 24940 | 0.00021 | 4.9e-5 | 1.1e-4 | 0 | 3/3 | 0 |
| S4 charge + weak | 18000 | 0.0011 | 3.8e-5 | 1.4e-14 | 0 | 1/1 | 0 |
| S6 NTC open | 24940 | 0.0011 | 6.3e-5 | 1.4e-14 | 0 | 1/1 | 0 |
Kabul 1 (SOC farkı < 0,05 puan): PASS (en fazla 0,0011; 45 kat pay). Kabul 2 (durum dizisi ve geçiş anları birebir): PASS. İnovasyon kapısı kararları ve sensör bayrakları da birebir. Simulink karşılığı: simulink/test_sil.m (MinGW ile; henüz çalıştırılmadı).

### CAN (firmware/sil/can_test.c, can_crosscheck.py)
DBC: 0x101 EMU_Meas1 (V 0,1 V, I 0,1 A, T_surf 0,1 °C), 0x102 EMU_Meas2 (V_min/V_max 1 mV, T_amb 0,1 °C), 0x201 ECU_Control (I_allow_dis/chg 0,1 A, durum, neden), 0x202 ECU_Status (SOC 0,01 %, T_core 0,1 °C, SOH 0,5 %, Ψ 0,005), 0x301 PC_Command. Hepsinde 4 bit alive counter + CRC-8 SAE J1850 (poly 0x1D, init/xorout 0xFF) [ID düşük, ID yüksek, veri 0..6] üzerinden.
C birim testleri 13/13 PASS: CRC kontrol değeri 0x4B; gidiş-dönüş yarım LSB içinde; doyma; 56 tek bit hatasının 56'sı yakalandı; yanlış kimlikle gelen çerçeve reddedildi; donmuş sayaç reddedildi; 1 kayıp çerçeve sayıldı ama kabul edildi; sessizlikte 250 ms'de arıza, 500 ms'de SAFE-STOP; trafik dönünce SAFE kalıcı.
cantools ile çapraz kontrol: C'nin ürettiği 4 çerçeve DBC ile birebir çözüldü, Python CRC = C CRC: PASS.
Karar: periyot 100 ms (algoritmalar 10 Hz) olduğundan plandaki "100 ms'de SAFE-STOP" tek kayıp çerçevede aracı durdururdu; 250 ms arıza / 500 ms SAFE-STOP olarak revize edildi.

## 13 Kasım 2026 — 4. hafta: PIL, NUCLEO-G431RB üzerinde (firmware/ecu, pil_test.py)

Kart: NUCLEO-G431RB (STM32G431RB, Cortex-M4F), 170 MHz (HSI16 → PLL /4 ×85 /2, boost modu, flash 4 bekleme durumu). STM32CubeIDE 2.2.0, boş proje, HAL'siz: kart katmanı kayıt seviyesinde (bsp.c: FPU, saat, GPIO, LPUART1 115200 8N1, DWT). Debug yapılandırması (-O0). Protokol: PC → kart 28 bayt (6 ölçüm), kart → PC 48 bayt (9 çıktı, durum, neden, bayraklar, DWT döngü sayısı), CRC-8 SAE J1850 ile. Referans: aynı C kodunun PC'de derlenmiş çıktısı (SIL), aynı CAN girdi dizisi.

| Scenario | Samples | SOC max diff [pts] | T_core max diff [°C] | I_allow max diff [A] | State mismatch | Cause mismatch | Step mean [µs] | Step max [µs] | Cycles max |
|---|---|---|---|---|---|---|---|---|---|
| S6 NTC open | 24940 | 0.000577 | 6.41e-5 | 3.05e-6 | 0 | 0 | 53.2 | 59.3 | 10080 |
| S3 deep + weak | 24940 | 0.00014 | 1.44e-5 | 1.04e-4 | 0 | 0 | 55.3 | 59.3 | 10080 |

Kabul 1 (SOC farkı < 0,05 puan, durumlar birebir): PASS. Kabul 2 (bms_step < 1 ms, hedef < 200 µs): PASS — en fazla 59,3 µs, ortalama 54,3 µs.
Yorum: 100 ms döngüde işlemci yükü %0,06; hedefe 3,4 kat, 1 ms sınırına 17 kat pay. **Düzeltme (15 Kasım):** bu değerler başta -O0 diye kaydedilmişti; 15 Kasım ölçümü bunların -O2 değerleri olduğunu gösterdi (-O0: ort. 200,6 / maks. 212,3 µs). Kart ve PC farkı (en fazla 0,0006 puan) float32 kütüphane fonksiyonlarının (expf, sqrtf) farklı uygulamalarından.

## 15 Kasım 2026 — Donanım entegrasyonu ve STM32 kapasite paketleri (NUCLEO-G431RB)

CAN hattı sonlandırması (güç kapalı, CANH–CANL): 61,5 Ω (beklenen 60 Ω; ilk ölçüm ~120 Ω, MCP2515 J1 düzeltildi). Arduino tarafında LCD (I2C, A4/A5) ve LM35 (A1) test edildi; DHT11 arızalı çıktı, LM35 ile değiştirildi.

| Step | Measurement | Result | Commit |
|---|---|---|---|
| 1. CAN endurance | 600 s, 6002 frames, lost 0, TEC 0, REC 0, bus-off 0 | PASS | 493746e |
| 2. Timing | -O2: 54.3 µs mean / 59.3 µs max (0.059 % CPU); -O0: 200.6 / 212.3 µs (0.21 %) | PIL PASS (both) | f6eab4d |
| 4. Headlight PWM + contactor | 1 kHz; measured duty = commanded; NORMAL ramp 25 → 100 %, LIMP 25 %, SAFE 0 % + contactor open | PASS (pin measurement) | c348fc5 |
| 5. Logic analyser (on-chip, TIM+DMA) | 0x101 and 0x102 decoded, CRC-15 OK, ACK present, bit time 2.0002 µs | PASS | 6c64862 |
| 6. Functional safety | Flash CRC 214 µs; wrong CRC → SAFE; watchdog reset at 1.02 s → "WDG reset" + SAFE; exit by command | PASS | a851d50 |
| 7. CORDIC | exp 162 → 72 cycles (2.25×), ln 142 → 41 (3.5×), error ~3e-6 | Measured | 32efe27 |
| 9. Live panel | 10 Hz telemetry, CSV and PNG | PASS | ae0a696 |

Kalan: 3. adım (Arduino emülatörü: ikiz, pedal, LM35, butonlar, LCD) ve 8. adım (19 hücre grubu + pasif dengeleme). Far ve kontaktör pin seviyesinde doğrulandı; LED'ler (ULN2003) ve röle henüz fiziksel bağlanmadı.
Yorumlar: bit süresi hatası %0,01 (2,0002 / 2,0000 µs). -O2 optimizasyonu 3,7 kat hızlandırıyor. CORDIC sayısal hatası (~3e-6) float32 duyarlılığı mertebesinde.

### 15 Kasım akşam — Gerçek yüklerle çıkış testi (BMS_OUTPUTS; ULN2003 + LED, röle modülü)
| Time | State | Low beam (PA8) | High beam (PA9) | Contactor (PB5) |
|---|---|---|---|---|
| 1–2 s | NORMAL | 25 % (floor), 1000 Hz | 0 % | 1 |
| 3–8 s | NORMAL, I_allow rising | 34 → 92 % | on at 80 % (7 s), then 92 % | 1 |
| 9–13 s | NORMAL, 87.3 A | 100 % | 100 % | 1 |
| 14–18 s | LIMP (NTC open, cause 32) | 25 %, 999 Hz | 0 % | 1 |
| ≥ 19 s | SAFE (CAN silent, cause 128) | 0 % | 0 % | 0 |

Sonuç: PASS. Durum geçişleri gerçek far LED'leri (ULN2003 üzerinden) ve kontaktör rölesiyle beklenen davranışı verdi: rampa, LIMP'te uzun farın sönmesi ve kısa farın tabana inmesi, SAFE'te tüm yüklerin kesilmesi ve kontaktörün açılması.
