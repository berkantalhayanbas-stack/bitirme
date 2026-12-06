# Tez ve sunum için önemli bulgular

Projede çıkan, raporda ayrıca açıklanacak ve sunumda kullanılacak ilginç noktalar.
Her maddede: ne bulduk, neden önemli, kanıt (dosya/grafik) ve sunum için tek cümlelik İngilizce özet.
Yeni bulgular çıktıkça buraya eklenir.

---

## 1. Paket gerilimi zayıf hücreyi gizliyor (1. hafta)
- **Bulgu:** Derin deşarjda paket gerilimi normal görünürken tek bir zayıf seri grup (%10 düşük kapasite, %20 yüksek direnç) 2,04 V'a iniyor. Bu, veri sayfasındaki 2,5 V kesmenin bile altında. Zayıf grup 2,8 V tasarım sınırına 190 s erken ulaşıyor.
- **Neden önemli:** Koruma algoritması paket gerilimine bakarsa hücre aşırı deşarj olur. Karar mekanizması en düşük hücre gerilimini (V_cell_min) kullanmalı ve zamanlamayı zayıf gruba göre yapmalı.
- **Kanıt:** test_week1_extras.m, sonuclar/weak_cell_test.png
- **Slide:** "The pack voltage looks healthy while one weak group is already at 2.04 V — protection must act on the minimum cell voltage."

## 2. Sıcaklığın zararı çoğunlukla parktayken (yaşlanma modeli)
- **Bulgu:** 40 °C'de yıllık kapasite kaybı 2,3 kat artıyor, ama artışın neredeyse tamamı park halindeki takvim yaşlanmasından geliyor. Çevrim (sürüş) yaşlanması 25–42 °C arasında neredeyse sabit.
- **Neden önemli:** Sıcak iklimde ömrü uzatmak için sürüş sırasında akım kısmaktan çok, park halinde yüksek SOC'de beklememek etkili.
- **Kanıt:** aging_model.m, sonuclar/aging_projected_fade.png
- **Slide:** "In hot climates the battery ages mostly while parked, not while driving."

## 3. Derin deşarj çevrim stresini ~7 kat artırıyor
- **Bulgu:** SOC %40 → ~%2 senaryosunda ortalama çevrim stresi normal sürüşün 7,3 katı (düşük SOC'de silisyum anot hasarı, Kirkaldy verisiyle kalibre).
- **Neden önemli:** Alt SOC sınırı sadece güvenlik değil, ömür meselesi.
- **Kanıt:** aging_model.m, aging_calibration.py
- **Slide:** "Running the pack down to empty costs seven times more life per cycle."

## 4. Soğutma arızası ilk dakikalarda görünmez (2. hafta)
- **Bulgu:** Gözlemci soğutma arızasını 471. saniyede yakalıyor (Simulink; Python'da 491 s). Normal ve sıcak gün senaryolarında yanlış alarm yok (R_u tahmini en fazla 8,4 K/W, eşik 18 K/W). İlk ~400 s arızayı tespit etmek mümkün değil: batarya henüz ısınmadığı için ortama ısı akmıyor, yani soğutmanın iyi mi kötü mü çalıştığını gösterecek bir iz yok.
- **Neden önemli:** Bu bir tasarım hatası değil, fiziğin sınırı (gözlemlenebilirlik). Soğutma ancak ısı akışı olduğunda ölçülebilir. Sonuç: arıza tespiti ancak yük altında mümkündür; gerçek araçlarda bu yüzden fan/pompa ayrıca doğrudan izlenir.
- **Kanıt:** test_thermal_observer.m, sonuclar/thermal_observer_cooling_fault.png (alt panel: R_u tahmini ~400 s'ye kadar nominalde kalıyor)
- **Slide:** "A cooling fault is invisible until heat starts to flow — observability is set by physics, not by the algorithm."

## 5. Ne sensör ne model tek başına yeterli (2. hafta)
- **Bulgu (Simulink, 60 s sonrası maks. çekirdek sıcaklığı hatası):**

| Yöntem | normal | hot_day | cooling_fault |
|---|---|---|---|
| Yüzey sensörü doğrudan | 2,25 °C | 2,09 | 1,72 |
| Sadece model | 0,11 | 0,09 | **6,10** |
| KF, soğutma nominal | 0,16 | 0,16 | **1,57** |
| Önerilen EKF (soğutma kestirimli) | 0,23 | 0,24 | **0,28** |

- **Neden önemli:** Yüzey sensörü çekirdeği ~2 °C hafife alıyor; model tek başına normalde çok iyi ama arızada 6 °C yanılıyor. İkisini birleştiren (Kalman) ve soğutmayı da kestiren gözlemci her senaryoda < 0,3 °C.
- **İkinci ders (ödünleşim):** Normal koşulda sabit modelli filtre biraz daha iyi (0,16 vs 0,23 °C), çünkü fazladan bir bilinmeyen kestirmek gürültüyü artırır. Uyarlanabilirliğin bedeli normalde küçük bir doğruluk kaybı, kazancı arızada 5 kat daha iyi sonuç. Güvenlik sistemlerinde doğru tercih en kötü durumu iyileştirmektir.
- **Küçük not:** R_u tahmini normalde 8,3 K/W (gerçek 9,0), ~%8 düşük. Isı girdisi ölçümden hesaplandığı için küçük bir sistematik hata var; alarm eşiği (2 kat) yanında önemsiz.
- **Kanıt:** test_thermal_observer.m karşılaştırma tablosu, sonuclar/thermal_observer_cooling_fault.png
- **Slide:** "Neither the sensor alone nor the model alone is enough; the observer fuses both and adapts the cooling estimate."

## 6. EKF ayarı yanlışken "kayma kestirilemiyor" sanılıyordu (1. hafta, metodoloji)
- **Bulgu:** İlk denemede akım sensörü kayması (0,5 A) yanlış (1,04 A) kestiriliyordu. Sebep model değil, başlangıç kovaryansındaki RC gerilimlerinin gereksiz büyük seçilmesiydi; düzeltilince kestirim 0,54 A ve yakınsama 0,2 s oldu.
- **Neden önemli:** Kalman filtrelerinde ayar parametreleri sonucu kökten değiştirir; yanlış sonuç her zaman model hatası değildir.
- **Kanıt:** sonuclar.md, 8 ve 10 Kasım bölümleri
- **Slide:** "A tuning choice, not the model, was hiding the sensor bias."

## 7. Doğrulama yaklaşımı: iki bağımsız uygulama (genel)
- **Bulgu:** Dijital ikiz, senaryolar, yaşlanma modeli, sıcaklık gözlemcisi ve sensör arıza testleri Python ve Simulink'te ayrı ayrı yazıldı; ikiz için sonuçlar 5e-05 mV, senaryolarda dört ondalık, yaşlanmada 0,05 puan içinde aynı. Gürültü içeren testlerde tohumlar farklı, sonuçlar aynı mertebe (ör. kopuk NTC: %35,37 her ikisinde). ML modelinin otomatik üretilen C kodu scikit-learn ile 10 252 girdide < 4e-07 farkla aynı. EKF'de OCV polinomu bilerek ikizin tablosundan farklı (inverse crime önlemi).
- **Neden önemli:** Lisans projelerinde nadir görülen, savunmada güçlü bir doğrulama kanıtı.
- **Slide:** "Every model was implemented twice, in Python and Simulink, and cross-checked."

## 8. Tek bir kopuk kablo SOC'yi %35 bozuyor (2. hafta)
- **Bulgu:** Soğutma arızası sırasında NTC kopunca (−40 °C okunur) teşhis yoksa çekirdek sıcaklığı kestirimi 90,8 °C yanlış, SOC hatası %35,4. Sebep zincirleme: EKF iç direnci −40 °C'ye göre düzeltiyor (Arrhenius ile direnç çok büyük çıkıyor), gerilim düşümünü yanlış yorumluyor. Teşhis açıkken arıza aynı örnekte (0 s) algılanıyor; gözlemci son öğrendiği soğutma değeriyle modelden devam ediyor, EKF onun sıcaklığını kullanıyor: hata 0,80 °C ve %0,17. Donmuş NTC'de de teşhissiz 3,6 °C, teşhisle 0,80 °C.
- **Neden önemli:** Sensör arızası sadece o ölçümü değil, ona bağlı bütün kestirimleri bozar (hata yayılımı). Ayrıca bozulmuş modda iyi çalışabilmesi 5. maddedeki uyarlanabilir gözlemci sayesinde: arızadan önce gerçek soğutmayı öğrenmiş olduğu için ölçümsüz de doğru kalıyor. İki özellik birbirini tamamlıyor.
- **Tehlike yönü:** Teşhissiz sistem bataryayı soğuk sanar; ısınmaya karşı hiçbir koruma devreye girmez.
- **Kanıt:** test_sensor_faults.m, sonuclar/sensor_fault_open_ntc.png
- **Slide:** "One broken temperature wire corrupts the SOC estimate by 35 % — diagnostics plus the learned thermal model keep it within 0.2 %."

## 9. Hatalı ölçümü reddeden kural da tuzağa düşebilir (2. hafta, metodoloji)
- **Bulgu:** EMI sıçramalarını reddetmek için EKF'ye inovasyon kapısı eklendi (44 sıçramanın 44'ü reddedildi). İlk sürümde (5σ, sınırsız red) akım sensörü takılınca model yanlış olduğu için doğru gerilim ölçümleri de reddedildi; filtre körleşti ve SOC hatası %1,9'dan %5,7'ye çıktı. Derin deşarjda da (polinomun zayıf olduğu SOC < %5) 27 doğru ölçüm reddedildi. Çözüm: eşik 10σ ve "5 örnek üst üste red olursa kapıyı aç" kuralı (EMI sıçraması tek örnektir, art arda red modelin yanlış olduğunu gösterir). Sonuç: yanlış red 0, takılı akımda %1,6.
- **Neden önemli:** Bir koruma mekanizması, varsayımı (burada: "model doğru") bozulduğunda zarar verebilir. Güvenlik tasarımında her korumanın kendi arıza modu da düşünülmeli.
- **Kanıt:** twin/test_sensor_faults.py (5 ve 10 eşikli koşular), sonuclar.md 11 Kasım
- **Slide:** "A safeguard can itself fail: outlier rejection blinded the filter until it learned to distrust its own model."

## 10. Bazı arızaları kestirici kendisi emiyor (2. hafta)
- **Bulgu:** Akım sensöründe +3 A ani ofset ayrı bir teşhise gerek kalmadan EKF'nin kayma durumu tarafından yakalanıyor (kestirim 3,50 A, gerçek 3,50 A; SOC hatası %0,13). Takılı akım sensöründe ise kayma kestirimi −11 A'ya gidiyor: filtre arızayı "kayma" olarak açıklamaya çalışıyor.
- **Neden önemli:** Durum genişletme (bias state) yavaş sensör arızalarını otomatik telafi eder. Kayma kestiriminin fiziksel olarak makul olmayan değere gitmesi ise kendi başına bir arıza işaretidir (3. haftada |b̂_I| > 2 A kuralı olarak kullanılacak). Akım bilinmeden SOC sayılamayacağı için takılı akımda karar mekanizması gücü kısmalı.
- **Kanıt:** test_sensor_faults.m (i_offset, i_frozen satırları)
- **Slide:** "The bias state silently absorbs a 3 A sensor offset — and its jump to −11 A reveals a frozen sensor."

## 11. Rastgele test ML'de yalan söyler: veri sızıntısı (ML)
- **Bulgu:** Aynı karar ağacı üç yöntemle test edildi. Rastgele ayırmada en iyi derinlik 8 (RMSE %2,29), hücre bazlı ayırmada 7; ama bir kullanım koşulunu tamamen dışarıda bırakınca en iyi derinlik 3 (%2,93) ve derinlik 8 belirgin kötü (%3,53). Rastgele testte aynı hücrenin komşu ölçümleri ve aynı koşuldaki kardeş hücreler hem eğitimde hem testte bulunuyor.
- **Neden önemli:** Literatürde birçok SOH çalışması rastgele ayırmayla aşırı iyimser sonuç raporlar. Araçtaki gerçek soru "hiç görülmemiş kullanım tarzında ne olur?"; dürüst test bu soruyu sormalı. Model seçimi (derinlik) de test yöntemine göre değişiyor.
- **Kanıt:** ml/03_dogru_test.py, sonuclar/ml_cv_leakage.png
- **Slide:** "A random train/test split picked an 8-level tree; testing on unseen operating conditions showed that 3 levels generalise better."

## 12. Hücrenin bugününü ölçmek, geçmişini bilmekten değerli (ML)
- **Bulgu:** Görülmemiş koşulda SOH hatası: fizik yaşlanma modeli (kullanım geçmişinden) %4,06; ML sadece kullanım sayaçlarıyla %4,05 (fizikten iyi değil); ML sadece direnç oranıyla (tek özellik) %3,08; ikisi birlikte %2,93. Ağacın özellik öneminin %97'si direnç oranında.
- **Neden önemli:** Kullanım sayaçlarından yaşlanma tahmini, görülmemiş kullanım tarzına genellenemiyor (farklı mekanizmalar: Si kaybı, Li kaplama, katot bozulması). İç direnç ise hücrenin şu anki halini doğrudan yansıtan bir sağlık göstergesi. Sonuç: SOH tahmininde ölçülebilir sağlık göstergesi şart; ML'in katkısı onu doğru yorumlamak.
- **Dürüst not:** Fizik modeli + ağaç (hibrit) beklenenden kötü çıktı (%3,60); fizik modelinin koşullar arası hatası ağacın düzeltebileceğinden büyük.
- **Kanıt:** ml/03_dogru_test.py, sonuclar/ml_model_comparison.png
- **Slide:** "What the cell is today (its resistance) predicts its health better than what it has been through (its usage history)."

## 13. Fizik kısıtı, ML'i doğruluk kaybetmeden güvenilir yapıyor (ML)
- **Bulgu:** Kısıtsız ağaç "direnç oranı < 0,9994 ise SOH %96,5; 0,9994–1,0024 ise %100" gibi fiziksel olarak imkânsız bir kural öğrendi (tek bir ölçümü ezberleyerek). Monoton kısıt (SOH; direnç, çevrim ve gün arttıkça artamaz) ve yaprak başına en az 10 ölçüm şartıyla doğruluk aynı kaldı (%2,93 → %2,99), derin ağaçlarda iyileşti (derinlik 5: %3,23 → %2,97). Kısıtlı ağaç veriden fiziksel olarak anlamlı bir kural da buldu: aynı dirençte düşük SOC'de kullanılmış hücrenin SOH'si daha düşük (Si anot hasarı).
- **Neden önemli:** Güvenlik kritik gömülü sistemde ML'in her kuralı okunabilir ve fizikle çelişmemeli. 8 yapraklı ağaç tamamen denetlenebilir (7 if-else); kara kutu değil.
- **Kanıt:** ml/03_dogru_test.py Bölüm C, ml/04_model_aktar.py, ml/soh_tree.c
- **Slide:** "Physics constraints removed an impossible rule at no cost in accuracy; the whole model is 7 readable if-else statements."

## 14. Yaşlı hücrede BMS'in asıl hatası dirençten geliyor; ML bunu düzeltiyor (ML, uçtan uca)
- **Bulgu:** Yaşlanmış pakette (gerçek Kirkaldy hücreleri, SOH %80–95) yeni hücre sanan BMS'in SOC hatası %0,53–1,79. Hatanın büyüğü sürüşün ilk 20 dakikasında: yaşlı hücrenin büyük gerilim düşümünü "SOC düşük" diye yorumluyor (−4 puan). Çevrimiçi direnç kestiricisi (akım basamaklarından, CAN verisiyle) bir sürüşte ~%3, üç sürüşte < %1 hatayla direnci buluyor; ağaç SOH'yi tahmin ediyor; EKF güncellenince hata %0,26–0,73, ideal (oracle) %0,23–0,25. Ara bulgu: sadece R0'ı güncellemek yetmiyor; RC dirençleri de güncellenmezse oracle bile %1,1 hata yapıyor.
- **Neden önemli:** ML burada kendi başına bir gösteri değil, BMS zincirinin bir halkası: sinyal işleme (direnç kestirimi) → ML (SOH) → durum kestirimi (EKF). Hedef 3'ün (sinyal işleme + gömülü ML) somut faydası ölçülebilir.
- **Simulink doğrulaması:** test_ml_soh.m aynı sonucu verdi: ortalama SOC RMSE yeni-hücre BMS %1,27 → ML %0,30 (4,2 kat), oracle %0,25; en yaşlı hücrede (1B, SOH %80) %1,80 → %0,22 (8 kat). Direnç kestirimi 3 sürüşte < %0,7 hata. Üç kabul testi PASS.
- **Kanıt:** ml/05_yaslanmis_hucre.py, sonuclar/ml_aged_pack_soc.png; Simulink: test_ml_soh.m, sonuclar/ml_aged_pack_soc_simulink.png
- **Slide:** "On an aged pack, ML-estimated health cuts the SOC error by up to 7× — close to a BMS that knows the true cell parameters."

## 15. SOC kestiriminde asıl fark sıcaklık düzeltmesinden geliyor (2. hafta)
- **Bulgu:** Aynı gürültülü veriyle 7 yöntem, 6 senaryo. OCV okuması yük altında kullanılamaz (%13–19 RMSE); Coulomb sayımı doğru başlarsa iyi (%0,9) ama yanlış başlangıcı asla düzeltemez (%30). EKF'ler arasında en büyük sıçrama sıcaklık düzeltmesinde: sabit R0'lı EKF 40 °C'de %2,3 (hedefi aşıyor), R0(T) ile %0,22. Kayma durumu küçük ofsette az katkı verir (0,5 A: %0,26 → %0,23) ama 2–3 A ofsette hatayı 2,5–3,5 kat düşürür.
- **Neden önemli:** Bir modele "daha fazla durum" eklemek her zaman fayda sağlamaz; hangi fiziğin önemli olduğunu deney gösterir. Bu hücrede direncin sıcaklığa bağımlılığı, sensör kaymasından daha kritik.
- **Kanıt:** twin/compare_estimators.py, sonuclar/estimator_comparison_table.png, estimator_comparison_normal.png
- **Slide:** "Of all EKF refinements, temperature-dependent resistance matters most: without it the error at 40 °C is ten times larger."

## 16. İki kez süzme: Kalman'a ön filtre zarar verir, eşiklere fayda (2. hafta)
- **Bulgu:** 10 farklı alçak geçiren filtreden hiçbiri EKF'yi iyileştirmedi; hepsi biraz kötüleştirdi (%0,227 → %0,26–0,27). Aynı filtreler eşik tabanlı korumada çok faydalı: 45 °C aşırı sıcaklık eşiğinde gürültü yüzünden alarm bölgesine 159 kez giriliyor; 2. derece Butterworth 0,5 Hz ile 4 kez, gecikme 0,45 s (ısıl zaman sabitleri dakikalar). Alçak gerilim eşiğinde ise filtre sonrası kalan ~9 giriş gürültü değil, ivmelenmedeki gerçek gerilim çukurları: filtre bunu çözemez.
- **Neden önemli:** Kalman filtresi gürültüyü modele dayanarak zaten optimal biçimde süzer; önüne konan ikinci süzgeç, modelde olmayan bir gecikme ve renkli gürültü ekler. Filtrenin yeri, modeli olmayan basit eşik kararlarıdır. Gerilim korumasında ise sorun gürültü değil fizik olduğundan histerezis, süre filtresi ve yük kompanzasyonu gerekir (3. hafta). Ayrıca plandaki "gecikme < 50 ms" ölçütü bu uygulamada anlamsız çıktı: gecikmeyi örnekleme hızı değil kesim frekansı belirliyor; ölçüt gerekçesiyle revize edildi.
- **Kanıt:** twin/prefilter_study.py, simulink/prefilter_design.m, sonuclar/prefilter_tradeoff.png
- **Slide:** "Never filter twice: a prefilter only hurts the Kalman filter, but cuts threshold chatter from 159 to 4 alarms."

## 17. Analog hücre koruması: kimya, tolerans ve gizli bağlaşım (araç BMS dosyaları)
- **Bulgu:** Aracın BMS klasöründeki analog dengeleyici (Andrea 2010, Şekil 5.21) LiFePO4 eşikleriyle (2,50 / 3,40 / 3,57 V) kurulmuş; M50T için 2,80 / 4,10 / 4,21 V'a yeniden tasarlandı ve ngspice ile doğrulandı. Simülasyon iki gizli sorun gösterdi: (1) eşikler tek bölücüyü paylaşınca histerezis geri beslemeleri birbirini etkiliyor; dengeleme açılınca aşırı gerilim eşiği 4,21'den 4,17 V'a kayıyor, çözüm güvenlik eşiğine ayrı bölücü. (2) %1 dirençlerle aşırı gerilim eşiği ±75 mV oynuyor ve devrelerin %3,9'unda 4,25 V'un üstüne çıkıyor; %0,1 dirençle ±24 mV.
- **Neden önemli:** Analog koruma basit görünür ama tolerans ve bağlaşım onu güvenilmez yapabilir; endüstride bu yüzden mV doğruluklu AFE entegreleri kullanılıyor. Yine de bağımsız bir analog katman, yazılımdan bağımsız ikinci koruma (defense in depth) olarak değerli.
- **Kanıt:** donanim/m50t_cell_monitor.cir, sonuclar/analog_monitor_m50t.png, arac_bms_analizi.md
- **Slide:** "A shared voltage divider silently moved the over-voltage threshold by 40 mV — safety functions need their own signal path."

## 18. Gerilime eşik koyma, akımı sınırla: titreşimsiz koruma ve kendiliğinden CC-CV (3. hafta)
- **Bulgu:** Alçak gerilim korumasını eşikle yapmak, hızlanmadaki gerçek gerilim çukurları yüzünden alarm titreşimi üretiyor (bulgu 16: filtre bunu çözemedi). Bunun yerine akımı gerilim payına göre sınırlayan bir güç sınırı (SOP) kullanıldı: hücre sınıra yaklaştıkça izin verilen akım azalıyor. Zayıf hücreli derin deşarjda en düşük hücre gerilimi 2,04 V yerine 2,89 V'ta kaldı (2,8 V tasarım sınırının üstünde). Aynı mekanizma şarjda ayrıca bir algoritma yazmadan sabit akım–sabit gerilim (CC-CV) davranışını kendiliğinden üretti: zayıf hücre 4,36 V yerine 4,19 V'ta kaldı.
- **Tasarım dersi:** Akımı kesen hızlı sınır, durumu da belirleyince her ivmelenmede durum değişiyordu (62 geçiş). Hızlı sınır (güvenlik) ile yavaş kapasite tahmini (durum bilgisi) ayrılınca geçiş 3'e indi. Kalan ileri-geri geçiş gerçek bir fiziksel olay: durunca hücre geriliminin toparlanması.
- **Kanıt:** test_decision.m (S3, S4), sonuclar/decision_closed_loop.png (b), (c)
- **Slide:** "Limiting current instead of tripping on voltage keeps the weakest cell above 2.8 V without a single alarm flicker — and CC-CV charging emerges for free."

## 19. Karar mekanizmasının etkisi ve doğrulaması (3. hafta)
- **Bulgu:** 40 °C + soğutma arızası + agresif sürüşte çekirdek 55,1 °C'den 48,8 °C'ye indi (bedeli %17 daha az enerji). 10 °C'de şarj veri sayfasının 0,3C sınırına (17,5 A), 5 °C'de deşarj 0,5C'ye (29,1 A) indi; kopuk NTC'de 0,1 s içinde LIMP-HOME. Normal sürüşte hiç gereksiz kısma yok. Mantık Python'da tasarlanıp 12 birim testle sınandı; aynı 6250 test vektörüyle MATLAB kodunun birebir aynı karar verdiği (fark 0) gösterildi; kapalı çevrimde Simulink ve Python sonuçları 3 ondalığa kadar aynı.
- **Ayrıntı:** 10 × 0,1 kayan noktada tam 1,0 etmediği için süre sayaçları bir örnek geç tetikleniyordu; tamsayı örnek sayacına geçildi. Gömülü güvenlik kodunda zamanlayıcıların tamsayı olması gerektiğinin somut örneği.
- **Kanıt:** test_decision.m, twin/test_decision_unit.py, decision_vectors.csv
- **Slide:** "Same 6,250 test vectors, two implementations, zero differences — then nine closed-loop FMEA tests, all passed."

## 20. Üç bağımsız uygulama, tek davranış: Python, Simulink ve C (4. hafta)
- **Bulgu:** Bütün BMS zinciri (EKF, sıcaklık gözlemcisi, teşhis, direnç kestirimi, karar) STM32 için float32 C'ye çevrildi ve aynı CAN girdi dizisiyle Python referansına karşı (SIL) test edildi: 5 senaryoda SOC farkı en fazla 0,0011 puan (hedef 0,05), durum dizileri ve geçiş anları birebir. Kod Cortex-M4F'te 7,4 KB flash, 232 bayt RAM; double hesap yok. Karar mantığı ayrıca MATLAB ile 6250 test vektöründe birebir.
- **Neden önemli:** Gömülü yazılımda en büyük risk, masaüstünde doğrulanan algoritmanın kartta farklı davranması. Aynı mantığın üç ayrı dilde, üç ayrı sayısal ortamda (double/float32) aynı kararları verdiği gösterildi; float32'nin yeterli olduğu ölçüldü (45 kat pay).
- **Kanıt:** firmware/sil/sil_test.py, simulink/test_sil.m, sonuclar.md
- **Slide:** "Python, Simulink and the embedded C code make the same decisions at the same 0.1 s instants — float32 is 45× more accurate than needed."

## 21. CAN bütünlüğü: CRC'ye mesaj kimliğini katmak (4. hafta)
- **Bulgu:** CRC-8 SAE J1850 bütün tek bit hatalarını yakaladı (56/56). CRC'nin kapsamına mesaj kimliği de katıldığı için (AUTOSAR E2E "data ID" fikri), aynı veri yanlış kimlikle gelirse de reddediliyor. Alive counter donmuş vericiyi, zaman aşımı izleyicisi kopan hattı yakalıyor. Zaman aşımı eşiği periyoda göre seçildi: 100 ms periyotta tek kayıp çerçeve aracı durdurmamalı; 250 ms arıza, 500 ms güvenli durdurma.
- **Kanıt:** firmware/sil/can_test.c, can_crosscheck.py (cantools ile bağımsız doğrulama)
- **Slide:** "Every single-bit error and every misrouted frame is caught; a silent bus stops the car in 0.5 s, a single lost frame does not."

## 22. Bütün BMS bir adımı 59 µs'de: işlemcinin %0,06'sı (4. hafta, kart üzerinde)
- **Bulgu:** EKF, sıcaklık gözlemcisi, sensör teşhisi, direnç kestirimi, ML SOH ve karar mekanizması NUCLEO-G431RB'de (170 MHz) çalıştırıldı (PIL). İki senaryoda 49 880 adımda bir adım ortalama 54,3 µs, en fazla 59,3 µs (10 080 döngü); 100 ms döngüde işlemci yükü %0,06. Kartın sonuçları PC'deki aynı C koduyla en fazla 0,0006 SOC puanı farklı; durum ve neden dizileri birebir. Ölçüm -O2 derlemede (15 Kasım düzeltmesi; başta -O0 diye kaydedilmişti). Optimizasyonsuz (-O0) derlemede ort. 200,6 / maks. 212,3 µs (%0,21): yine 1 ms sınırının çok altında; -O2 3,7 kat hızlandırıyor.
- **Neden önemli:** Önerilen algoritmaların hepsi ucuz bir mikrodenetleyicide gerçek zamanlı çalışabiliyor; geriye CAN, haberleşme ve ileride daha hızlı örnekleme (ör. 100 Hz) için büyük pay kalıyor. Ayrıca kart katmanı HAL kullanmadan kayıt seviyesinde yazıldı: saat, UART ve zamanlayıcı ayarlarının her biri belgelenmiş ve denetlenebilir.
- **Kanıt:** firmware/ecu (bsp.c, app_pil.c), firmware/pil/pil_test.py, sonuclar.md 13 Kasım
- **Slide:** "The complete BMS — two Kalman filters, diagnostics, ML and the decision logic — runs in 59 µs on a 170 MHz Cortex-M4: 0.06 % of the CPU."

## 23. CAN hattı 10 dakikada sıfır kayıp (4. hafta, iki kart)
- **Bulgu:** STM32 (FDCAN1 + TJA1050) ile Arduino + MCP2515 arasında 500 kbit/s'de 600 s boyunca 6002 çerçevenin hepsi alındı; TEC = REC = 0, bus-off yok. Hat sonlandırması ölçüldü: 61,5 Ω (beklenen 60 Ω). İlk kurulumda tek uç sonlandırılmıştı (~120 Ω); kısa hatta haberleşme yine de çalışıyordu, yani hata sadece ölçümle görülebilirdi.
- **Neden önemli:** "Çalışıyor" ile "doğru kurulmuş" aynı şey değil; sonlandırma eksikliği kısa kabloda görünmez, uzun ve gürültülü araç hattında yansımaya yol açar.
- **Slide:** "6,002 frames in 10 minutes, zero lost, zero error counts — and a missing terminator found with a multimeter, not by luck."

## 24. Mikrodenetleyici kendi lojik analizörü (4. hafta)
- **Bulgu:** Ayrı lojik analizör yerine STM32 kendi CAN RX pinini zamanlayıcı tetikli DMA ile 4 MHz'de örnekledi; Python çözücü 0x101 ve 0x102 çerçevelerini alan alan çözdü (CRC-15 doğru, ACK var). Ölçülen bit süresi 2,0002 µs (beklenen 2,0000; hata %0,01).
- **Sınırlama:** Dijital RX sinyalini gösterir; analog CANH/CANL seviyeleri için osiloskop gerekir.
- **Slide:** "No logic analyser needed: the MCU sampled its own CAN pin at 4 MHz and decoded the frames — bit time 2.0002 µs."

## 25. İşlevsel güvenlik mekanizmaları kartta (4. hafta)
- **Bulgu:** Açılışta flash imajının CRC kontrolü 214 µs sürüyor; bozuk imaj SAFE-STOP'a götürüyor. Donan yazılım bağımsız watchdog ile 1,02 s'de resetleniyor; açılışta reset nedeni okunup SAFE-STOP'ta kalınıyor ve sadece komutla çıkılıyor. Ana kontaktör (röle) SAFE-STOP'ta açılıyor; far PWM'i izin verilen akıma göre kısılıyor (NORMAL rampa %25 → %100, LIMP %25, SAFE %0).
- **Neden önemli:** ISO 26262 tarzı mekanizmalar (bellek bütünlüğü, program akışı izleme, güvenli durum) ucuz bir MCU'da az maliyetle uygulanabiliyor; hepsi ölçülerek doğrulandı.
- **Slide:** "A frozen program is reset in 1.02 s and the contactor opens — the system always falls back to a safe state."

## 26. Donanım hızlandırıcı: CORDIC (4. hafta)
- **Bulgu:** Modeldeki exp ve ln hesapları STM32G4'ün CORDIC birimine taşındı: exp 162 → 72 döngü (2,25×), ln 142 → 41 döngü (3,5×), sayısal hata ~3e-6 (float32 duyarlılığı mertebesinde).
- **Neden önemli:** Arrhenius ve yaşlanma terimlerindeki üstel fonksiyonlar donanımda doğruluk kaybı olmadan hızlanıyor; daha fazla hücre ya da daha yüksek örnekleme hızı için pay.
- **Slide:** "The on-chip CORDIC unit computes exp 2.25× and ln 3.5× faster with float32-level accuracy."
