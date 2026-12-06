# Gerçek paket ölçümü ve dijital ikizle karşılaştırma (26 Kasım 2026)

> Claude Code'a verilecek. Kaynak: bataryası alınan aracın paketi (etiket "12 inch, 72V 3000W"), multimetre DT-830D.

## 1. Ölçümler
- Hücre: etiket kodu `LGG8M5021700 R018A185NT` → **LG INR21700 M50 (M50T)**. Kod yapısı bilinen M50T etiketiyle aynı (`LGGBM50T21700 R229H165A2`); "R018…" parti/tarih kodu.
- Konfigürasyon: **19S12P** (228 hücre). Fiziksel sayım + 19 dengeleme ucu.
- B− ile B+ arası (dinlenmede, 200 V kademesi): **71,9 V**.
- Grup gerilimleri tek tek (20 V kademesi, 10 mV çözünürlük): **17 grup 3,77 V, 1 grup 3,76 V, 1 grup 3,78 V**. Fark (max − min) = 20 mV. Hangi grupların 3,76 / 3,78 olduğu (sıra numarası) henüz bilinmiyor.
- Tutarlılık: toplam 17 × 3,77 + 3,76 + 3,78 = 71,63 V; doğrudan ölçüm 71,9 V. Fark 0,27 V, DT-830D'nin 200 V kademesindeki doğruluğu (±%0,5 + 2 hane ≈ ±0,56 V) içinde.
- Birikimli ölçüm (200 V kademesi, B−'den): 3,7 / 7,5 / 11,3 / 15,1 / 18,9 / 22,7 / 26,5 / 30,3 / 34,1 / 37,9 / 41,8 / 45,5 / 49,4 / 53,2 / 57,0 / 60,8 / 64,6 / 68,5 / 72,3 V. Adımlardaki ±0,1 V sapmalar 0,1 V çözünürlükten; tek tek ölçümle doğrulandı.
- Belirsizlik: mutlak ±~20 mV (alet doğruluğu). Göreli: ±1 hane (10 mV) yuvarlama → gerçek fark 10–30 mV arasında olabilir. Gruplar arası karşılaştırma mutlak değerden daha güvenilir.

## 2. İkizle uyum
| Büyüklük | İkiz / firmware (bms_config.h, sonuclar.md) | Gerçek paket | Uyum |
|---|---|---|---|
| Hücre | LG INR21700 M50T | LG M50 (= M50T) | ✓ |
| Seri | 19S (V_pack/19) | 19S | ✓ |
| Paralel | 12P (87,3 A = 1,5C × 12 × 4,85 Ah) | 12P | ✓ |
| Grup kapasitesi | 58,2 Ah (12 × 4,85) | 58,2 Ah min, ~60 Ah tipik | ✓ |
| Deşarj sınırı | 87,3 A (1,5C) | veri sayfası 12 × 7,275 A = 87,3 A | ✓ |
| Şarj sınırı | −40,7 A (0,7C); 10 °C altı 17,46 A | veri sayfası aynı | ✓ |
| Soğuk deşarj | 29,1 A (0,5C, S7) | veri sayfası <10 °C 0,5C | ✓ |
| Gerilim aralığı | OV 4,25 / UV 2,5 V, OCV(100) 4,181 V | tam dolu 79,8 V, kesme 47,5 V | ✓ |
| Motor talebi | aggressive senaryo | 3000 W / ~70 V ≈ 43 A (0,74C) | ✓ ikizin sınırları içinde |
| Grup dengesizliği | MC: kapasite ±%2, R0 ±%5; zayıf grup testi %90 / %120 | dinlenmede 20 mV (orta SOC'de ≈ %1–2 SOC farkı) | ✓ MC aralığı gerçekçi; zayıf grup testi muhafazakâr |

Sonuç: ikiz parametreleri gerçek paketle birebir tutarlı; yeniden parametrelemeye gerek yok.

## 3. Claude Code için işler
1. **Başlangıç SOC:** her grubun gerilimini (3,76 / 3,77 / 3,78 V) ikizin OCV tablosundan (Chen 2020, 23 nokta) ters çevir → grup başına başlangıç SOC'si (kabaca %50–60). Demo/HIL için "real pack initial state". Grup sırası bilinmiyorsa 3,76'yı grup 1'e, 3,78'i grup 19'a koy (sıra kullanıcıdan gelince güncellenir).
2. **Adım 8 (19 hücre + dengeleme), gerçek başlangıçla beklenen davranış** (eşik: açma V_i − V_min > 10 mV, kapama < 5 mV):
   - 3,78 V grubu: 20 mV > 10 mV → dengeleme **açılmalı**, V_min'e 5 mV yaklaşınca kapanmalı.
   - 17 adet 3,77 V grup: tam 10 mV → eşikte, **açılmamalı** (katı `>`). Sınır durumu: karşılaştırma `>` ve `>=` ile ayrı koşturulup fark raporlanmalı; ölçüm gürültüsü (σ_V) altında titreşim olmamalı (histerezis kontrolü).
   - 3,76 V grubu (en düşük) asla dengelenmemeli.
   - Sadece şarjda/beklemede; sürüşte kapalı.
   - Kabul: yalnızca beklenen grup dengelenir, son fark ≤ 10 mV, açma/kapama titreşimi 0, dengeleme süresi tabloya (10 Ω, ~0,45 A ile).
3. **Tez bulgusu (İngilizce, sonuclar/):** "Real pack vs. digital twin" tablosu (§2) + 19 grup gerilim çubuk grafiği (`real_pack_cell_voltages.png`), ±10 mV çözünürlük hata çubuklarıyla. Not: ölçülen dengesizlik alet çözünürlüğü mertebesinde; AFE (< 1,2 mV hata) gerekliliğinin gerçek veriyle gerekçesi.
4. Not: ikizde 4,85 Ah (min.) kullanılıyor; gerçek hücreler tipik ~5,0 Ah. Muhafazakâr tarafta, değiştirme.
