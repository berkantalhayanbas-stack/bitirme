# Uzaktan izleme (telemetri → gateway → web paneli)

```
STM32 (LPUART1, COM9) --UART--> gateway.py (PC) --HTTPS POST--> server/api.php --> MySQL
                                                         tarayıcı <-- index.html + data.php
```

## Kart tarafı
- **Canlı ECU:** `python tools/fw_build.py --app 4 --define BMS_SAFETY=1 --define BMS_OUTPUTS=1 --define BMS_TELEMETRY=1 --crc-ref --flash`
  - 10 Hz `D,<t_ms>,0,<soc>,<soh>,<Tc>,<I_allow>,<state>,<tec>,<rec>` satırları gelir; durum kodları 1 NORMAL, 2 DERATE, 3 LIMP-HOME, 4 SAFE-STOP.
  - Değişimlerde `E,<t_ms>,0,<code>,<detail>` olayları gelir: BOOT, durum adları, THERMAL_DERATE, COOLING_ALARM, SOP_*, DATASHEET_T_LIMIT, SENSOR_FAULT, SOC_EMPTY, CAN_TIMEOUT, CONTACTOR_OPEN/CLOSE.
  - `BMS_TELEMETRY=2` ayrıca geniş `DX,...` satırını ekler (`tools/live_panel.py` ve gateway). Gateway DX'i aynı adımın D satırına ekler (`t_ms` eşleşmesi); panel ölçülen akımı, paket gerilimini, min/maks grup gerilimini, yüzey ve ölçülen sıcaklığı, şarj I_allow'u, ψ'yi ve neden bitlerini ancak bununla gösterir (=1'de bu alanlar boş, panel uyarı yazar). Panel için önerilen: `--define BMS_TELEMETRY=2`.
  - Sunucu: geniş alanlar `telemetry` tablosunun ek kolonlarıdır (`schema.sql`); eski veritabanına `config.php` `db()` ilk istekte `ALTER TABLE` ile ekler (`TELEMETRY_X`). `data.php?q=linkhist` yığın başına RTT verir (panel grafiği).
- **Senaryo merkezi (Monte Carlo):** `python tools/fw_build.py --app 8 --define MC_N=200 --define MC_AUTO=0 --flash`
  - Gateway penceresine `RUN <id>`, `ALL [n]` ya da `STOP` yazılır.
  - Her koşu `RS`/`RE` satırı üretir. İzli koşular (her `MC_TRACE_EVERY`. koşu ve `RUN`) 1 Hz `D` satırları gönderir; `run` alanı koşu numarasıdır.

## Mod butonları (panelde "Button tests")
```
python tools/web/gateway.py COM9 --emu COM10
```
- Gateway twin_emu'nun portunu da okur: her basışta Uno `B,<olay>,<1|0>` yazar → "BUTTON" olayı; gateway ECU'nun D satırlarındaki durumu izleyip beklenen moda geçiş süresini "REACTION" olayı olarak ekler (PC saati, 0,1 s çözünürlük; NORMAL servisinde önce ECU'nun yeniden başlaması beklenir; ECU zaten o moddaysa "already in ..."). ECU senaryoyu bilmez, CAN değişmez.
- Panel: Overview'da "Button tests" kartı (`data.php?q=tests`).
- COM10'u açmak Uno'yu sıfırlar (~2 s susar; ECU SAFE'e düşer, NORMAL butonuyla dönülür). Klavyeden `emu <komut>` Uno'ya gider (ör. `emu k 2`). `--emu` açıkken `demo_run.py` ve Arduino IDE (yükleme, Serial Monitor) COM10'u kullanamaz: önce gateway'i kapat.
- `--emu-init "y 88"`: Uno açılınca gönderilecek twin_emu komutları (`;` ile ayrılır). Örnek: ikizi gerçek paketin tahmini SOH'una (%88, `C:itirmeeri
eal_pack_age.py`) ayarlamak; COM10 her açılışta Uno'yu sıfırladığı için `y` ayarı başka türlü kaybolur.

## Uzaktan buton (panelden basış, 2026-12-06)
Fiziksel mod butonlarının panelden basılan eşi. Akış: panel düğmesi → `cmd.php` (kuyruk, `commands` tablosu) → gateway'in bir sonraki `api.php` isteğinin yanıtı (`"cmds"`) → twin_emu seri portu (`k <1-5>` kısa, `l <1-5>` uzun basış) → Uno fiziksel basışla aynı kodu çalıştırır. Komut **ECU'ya gitmez**: ikiz arızayı uygular, ECU onu CAN ölçümlerinden kendisi bulur (gerçek araçtaki "üretici arka ucundan uzaktan test" yolunun karşılığı).
- Gateway `--emu` ile çalışmalı (`gateway.py COM9 --emu COM10`). Her istekte `want_cmds` gönderir, veri yokken de 1 s'de bir yoklar. Uno'ya yazdığı komutun numarasını sonraki istekte `cmd_done` ile bildirir.
- **Beyaz liste iki yerde:** `cmd.php` yalnız `^[kl] [1-5]$` kabul eder; gateway sunucudan gelen her komutu yeniden denetler, başka metni seri porta yazmaz.
- **Anahtar:** `config.php` `CMD_KEY` (`make_upload.py` üretir, `tools/web/cmd_key.txt`, git dışı). Panel ilk basışta sorar, tarayıcıda saklar; yanlışsa siler. `API_KEY` tarayıcıya gitmez. `CMD_KEY` boşsa uzaktan komut kapalıdır ve düğmeler görünmez.
- **Sınırlar:** en fazla 3 bekleyen komut, 2 s'de 1 komut (429); 10 s içinde gateway'e verilmeyen komut `expired` olur (bağlantı dönünce birikmiş basışlar uygulanmaz, `CMD_TTL_MS`).
- Panelde "Button tests" kartının üstünde 7 düğme (NORMAL, DERATE şarj / soğutma, LIMP, STOP hat / aşırı ısınma, WATCHDOG) ve son komutun durumu (`data.php?q=cmds`: waiting / sent / pressed on the bench in x s / not picked up). Basış tabloya `[remote]` etiketiyle düşer; ECU tepki süresi Uno'nun `B,` satırından ölçülür (sunucu gecikmesi katılmaz). Kayıttan oynatmada (`?demo=1`) düğmeler gizlidir.
- Yerel deneme (2026-12-06, mock sunucu + TCP üzerinden sahte Uno): yanlış anahtar 401, `c 1 0` 400, art arda basış 429; `l 4` gateway'e 0,33 s'de verildi, Uno'ya yazılıp onaylanması 1,4 s; gateway kapalıyken `k 5` 10 s sonra `expired`.

## PC: gateway
```
pip install pyserial requests
set BMS_API_KEY=<config.php'deki API_KEY>
python tools/web/gateway.py COM9
```
- Anahtar ortam değişkeninden ya da `tools/web/api_key.txt` dosyasından okunur. Bu dosya git dışıdır.
- Adres `BMS_URL` ile değiştirilebilir; varsayılan `https://hizlipdf.net/bitirmeprj/api.php`.
- İnternet yoksa gönderilecekler `build/web/spool.jsonl` dosyasında kuyruğa alınır. Ham satırlar `build/web/log_*.txt` dosyasına yazılır.

## Bağlantı kalitesi (gecikme, kayıp)
Ölçüm gateway'de yapılır; ECU yazılımı değişmez (D satırındaki `t_ms` yeterli).
- **UART kaybı:** aynı run'da ardışık `t_ms` farkı, periyodun (son 21 aralığın medyanı) 1,5 katını aşarsa aradaki satırlar eksik sayılır. 1 s'den uzun boşluk kayıp sayılmaz (ECU duraklaması: ECU adımı ölçüm çiftiyle atar; EMU sıfırlanınca ya da hat kopunca satır da gelmez). İlk sürüm bunu da sayıyordu: senaryo denemesinde (COM10 açılışı Uno'yu ~2 s susturur) %1,2 "kayıp" görünmüştü. Periyot önce "görülen en küçük aralık"tı: Uno yeniden başlayınca ECU adımının fazı kayıp tek bir 38 ms aralık bırakınca sonraki her 100 ms aralığı 2 kayıp satır sayılıyordu (2026-11-21, kartta). `D,` ile başlayıp ayrıştırılamayan satır bozuk sayılır.
- **UART titreşimi** (yalnız canlı mod, run 0): PC alış zamanı ile `t_ms` farkının son 5 s'deki en küçüğünden sapması. İlk sürüm oturumun en küçüğünü alıyordu; ECU ile PC saati arasında ~0,5 ms/s kayma olduğu için (2026-11-21, kartta) değer zamanla doğrusal büyüyüp 20 dakikada ~535 ms'ye çıktı, bu titreşim değil saat kaymasıydı.
- **Upload RTT** ve **uçtan uca gecikme** (satırın UART'tan alınması → sunucu onayı): ikisi de PC saatiyle ölçülür, iki saat eşlemesi gerekmez. Uçtan uca gecikmenin ~1 s'si 1 s'lik yığınlamadan gelir (tasarım gereği).
- Her yığına `meta` eklenir. `api.php` bunu `link` tablosuna yazar; `seq` en son kabul edilenden büyük değilse yığını **tekrar oynatma** sayıp 409 ile reddeder. `meta`'sız istemci (`arduino/esp_gateway`) yine kabul edilir.
- Çıktılar: `build/web/link_*.csv` (yığın başına satır), Ctrl+C ya da port kapanınca özet (p50/p95/max), panelde "Link quality (last 5 min)" kartı (`data.php?q=link&min=5`).
- Yerel deneme (2026-11-21, sahte UART + mock sunucu, 200 satır, bilinen 3 kayıp + 1 bozuk): sayaçlar birebir tuttu; 4 s sunucu kesintisinde 197 satırın hepsi kuyruktan yeniden gönderildi, hiçbiri reddedilmedi; aynı `seq` ile tekrar → 409.
- Gerçek sunucu (2026-11-21, hizlipdf.net, sahte UART 10 Hz, 300 satır, bilinen 3 kayıp + 1 bozuk): 296/296 satır ulaştı, kayıp 4 (bozuk satır da `t_ms` boşluğu açar) = %1,333, bozuk 1; upload RTT p50/p95 98/157 ms, uçtan uca 1154/1248 ms, titreşim p95 1 ms. Tekrar `seq` → 409, meta'sız → 200, yanlış anahtar → 401. `oneway_p50` -959 ms çıktı: PC saati NTP'siz (Local CMOS) ve sunucudan ~1 s ileride; bu yüzden esas ölçüt RTT ve uçtan uca gecikmedir.

## Panel
- **Overview** (varsayılan): sürücü ekranı gibi az ve büyük. Durum sade dille ("Power limited — because the battery is warm"), şarj, güç ölçeri (açık şerit = BMS'in izin verdiği, koyu = kullanılan; sol şarj, sağ sürüş; ölçek veri sayfası nominali 87,3 / 40,7 A), çekirdek sıcaklığı 45 / 55 / 60 °C bölgeleriyle, hücre dengesi, son 1 dk güç eğrisi, son uyarılar, bağlantı özeti.
- **Görünüm (2026-12-04):** koyu araç ekranı varsayılan (sağ üstte açık tema düğmesi, tarayıcıda saklanır). Overview: tam genişlik durum bandı (durum renginde, değişince parlar), üstten araç çizimi (farlar ECU çıkışının aynası: kısa far max(I_allow/I_nom, %25), uzun far oran ≥ %70; SAFE'te sönük; paket dolgusu = SOC), uyarı lambaları (kontaktör, farlar, şarj, sıcaklık, soğutma, sensör, hat), SOC / hız / güç yumuşak geçiş, hızla akan yol çizgileri, P/N/D vites (ikizin hızından ve kontaktörden türetilir), paket nabzı (deşarjda akımla hızlanır, şarjda yeşil). Tablet yatay (1024-1280 px) tek ekrana sığar; dokunmatikte düğmeler büyür.
- **Kayıttan oynatma:** `index.html?demo=1` (veri `data.php?q=demo` üzerinden: hosting .json dosyasını doğrudan 403 ile reddediyor) (hostingde `https://hizlipdf.net/bitirmeprj/?demo=1`). Donanım gerekmez: `demo.json` tezgâh kayıtlarından kesilmiş 5 sahne (sürüş; sıcaklık sensörü kopuk → LIMP; ölçüm hattı → SAFE; watchdog; aşırı ısınma → termal olay), 9,5 dk, başa sarar; sahne seçimi, sahne içi ilerleme çubuğu (tıkla / sürükle atla), 1× / 4× / 16×, duraklat. data.php yanıtları tarayıcıda taklit edilir, panelin geri kalanı canlı moddan farksızdır. Üretim: `python tools/web/make_demo.py` (sahneler betiğin başında; `--list <damga>` bir kaydın oturumlarını ve basışlarını listeler; kaynak `build/web/log_*`, `link_*`, `emu_*`). Buton tepkileri kayıtta süresiz gösterilir (satır zamanı yığından aradeğerlenir, ±0,5 s).
- **Technical details görünümü (2026-12-04, Grafana tarzı):** üstte 8 sayı kutusu (arka planda pencere içi eğri; renk yalnız eşiği BMS kuralına bağlı olanlarda: çekirdek sıcaklığı 45/55/60 °C, güç sınırı = durum rengi, CAN TEC/REC 128; diğerleri nötr), 4 yarım daire gösterge (çekirdek ve ölçülen sıcaklık eşik bölgeli, güç sınırı, Ψ), olaylar önem rengine göre tablo (kritik / ciddi / uyarı / normale dönüş). Grafikler Grafana zaman serisi varsayılanı gibi sade: 1,5 px çizgi, ilk seride %10 dolgu, eşikler yazısız ince kesikli çizgi (eşiğin durum renginde: sıcaklık 45/55/60, dT/dt 3/10, grup farkı 50/150 mV, k_R 1,2/1,3, CAN 128), lejant altta her serinin son değeri ve birimiyle. Koyu temada seriler Grafana'nın yumuşak paletiyle; gösterimde aralık ortalaması (en fazla ~150 nokta, CSV ham); ikincil 7 grafik "More charts" altında, 21 ham değer "All live values" altında kapalı.
- **Engineering**: ham değerler, durum şeridi, akım / sıcaklık / gerilim / SOC grafikleri (1 / 5 dk), CSV, bağlantı ayrıntısı, senaryo merkezi.

## Sunucu (paylaşımlı hosting, PHP + SQLite)
Veritabanı kurulumu gerekmez. PHP ilk istekte SQLite dosyasını kendisi oluşturur: tercihen web kökünün dışında `~/bitirmeprj_data/bms.sqlite`, olmazsa `data/` alt klasöründe, dışarıya kapalı. Tek gizli ayar `config.php` içindeki `API_KEY`'dir ve gateway'deki anahtarla aynı olmalıdır.
1. Paketi hazırla: `python tools/web/make_upload.py` → `build/web/bitirmeprj_upload.zip` (anahtar yoksa üretir, `config.php`'yi `config.sample.php`'den yazar; ikisi de git dışıdır).
2. cPanel > File Manager > `public_html/bitirmeprj/` > Upload > zip'i seç > zip'e sağ tık > Extract > zip'i sil.
3. Kontrol: `https://hizlipdf.net/bitirmeprj/data.php?q=ping` -> `{"ok":true,...}`
   - `.htaccess`, sitenin `.php` uzantısını kaldıran 301 yönlendirmesini bu klasörde kapatır (301, POST'u GET'e çevirir).
   - `config.php`, `config.sample.php` ve `schema.sql` dosyalarına dışarıdan erişim kapalıdır.
   - Uzaktan buton için `cmd.php` de pakettedir; `config.php` `CMD_KEY` ve `cmd_exchange()` içerdiği için eski `config.php` ile çalışmaz: paketi `make_upload.py` ile yeniden üret.

## Yerel deneme (hosting olmadan, sunum yedeği)
```
python tools/web/mock_server.py            # http://127.0.0.1:8080/ (?demo=1 kayıttan oynatma), anahtar "test", build/web/mock.sqlite
set BMS_URL=http://127.0.0.1:8080/api.php
set BMS_API_KEY=test
python tools/web/gateway.py COM9
```
`mock_server.py`, `api.php` ve `data.php` ile aynı alanları ve aynı işlem sırasını kullanır. Yeniden başlayan bir senaryonun eski izi silinir.

## Tez / sunum görüntüleri
`python tools/web/mock_server.py --port 8080` açıkken `python tools/web/shots.py` kayıttan oynatmayı (1. sahne, 172 s,
otoyol) durdurup tezin yazı tipiyle (Latin Modern, MiKTeX'ten) başsız Edge ile çeker: `C:\bitirme\results\dashboard_overview.png`,
`dashboard_technical.png` (açık tema, tez) ve `*_dark.png` (koyu, sunum). Panel URL seçenekleri (yalnız görüntü için):
`font=lm`, `shot` (oynatma çubuğu gizli, animasyon yok), `theme=light|dark`, `tab=eng`, demo `scene=<1..>&at=<s>&pause`.
Hostingde font dosyası yok: `font=lm` yalnız yerel sunucuda çalışır.
