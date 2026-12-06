# Claude Code prompt paketi — webCAN + Tesla tarzı BMS dashboard (30 Kasım 2026)

Kaynaklar: CSS Electronics webCAN sayfası (mühendis ekranı) + "How to Vibe Code a Car Dashboard with Claude" videosu (sürücü HMI).
Hedef: `hizlipdf.net/bitirmeprj` üzerinde iki sekmeli dashboard: **DRIVE** (Tesla tarzı) + **ENGINEER** (webCAN tarzı).

## 0. Claude Code'a önce verilecekler
- `claude_code_devir.md` (proje özeti, pinler, UART protokolü)
- `bitirmeprj/` klasörü: `api.php`, `data.php`, `config.php`, `schema.sql`, `index.html`, `.htaccess`
- `bms.dbc`, `gateway.py`
- Kısıtlar: paylaşımlı hosting (PHP + MySQL), WebSocket/sürekli süreç yok, npm yok, harici font/görsel yok, koddaki yorumlar ve UI metinleri İngilizce.

---

## Prompt 1 — Plan (brief.md)
```
Read claude_code_devir.md, bms.dbc and the bitirmeprj/ folder. Write brief.md: a one-page design brief for a two-tab browser dashboard for our EV BMS test bench.
Constraints: plain HTML/CSS/JS, no npm, no build step, no external images or fonts (inline SVG + CSS only), served from shared PHP+MySQL hosting, data via polling data.php (no WebSockets). UI text in English.
Tab 1 DRIVE (Tesla-style, 1280x720, scales to fit): left panel = top-down car SVG, gear P R N D, big speed (from pedal current demand), SOC % ring, range estimate; centre = battery card (T_surf, T_core, SOH, Psi_stress, I_allow, cell Vmin/Vmax); state banner NORMAL green #3DF5A8 / LIMP-HOME amber #FFB547 / SAFE-STOP red #FF4D5E; icons for low beam duty %, high beam on/off, contactor open/closed; alert card for E events (FAULT_OT, SENSOR_OPEN, WDG_RESET, CONTACTOR_OPEN); bottom dock = link status (last packet age, TEC/REC), run id, day/night toggle.
Tab 2 ENGINEER (webCAN-style): Summary (one row per CAN ID: id, name, dlc, data hex, period ms, count, alive-counter OK, CRC-8 OK; changed bytes fade-highlighted), Trace (time-sorted frames, R/T direction, filter by ID/signal, pause), Signals (decoded from bms.dbc), Plot (multi-signal live chart, last 30 min, zoom), State timeline (NORMAL/LIMP/SAFE-STOP over time), Transmit (0x301 fault-injection buttons + DBC-encoded form), Export CSV, dark mode.
Colours: base #0B0D10, panels #15181D, borders #262B33, accent #2FD3FF, text #E8ECF1, muted #7C8592. Font: system-ui with tabular numerals.
List the data each widget needs and which source it comes from (D/E/RS/RE lines, new C lines, data.php endpoints). Keep it short.
```

## Prompt 2 — Veri yolu (STM + gateway + sunucu)
```
Implement the data path for brief.md. Do not break existing PIL tests or the D/E/RS/RE protocol.
1) STM32: add UART line type  C,<t_ms>,<R|T>,<id_hex>,<dlc>,<data_hex>  for every received and transmitted CAN frame (behind a compile flag CAN_TRACE, default on). Keep total UART load under 50% of 115200 baud; print the computed load once at boot.
2) STM32: accept UART command  TX,<id_hex>,<dlc>,<data_hex>  (only id 0x301 allowed) and send it on CAN.
3) gateway.py: parse C lines, batch all lines every 1 s into one POST to api.php (same X-API-Key). In each response read pending commands and write them to UART. Add --local mode: serve the same dashboard from localhost with a WebSocket feed (~50 ms latency) for the live demo.
4) Server: schema.sql add tables can_frames(t_ms, run, dir, can_id, dlc, data, rx_time) with index on (can_id, t_ms) and commands(id, payload, status, created, sent). api.php: insert frames in one multi-row INSERT; return pending commands and mark them sent. Delete can_frames older than 1 hour on each insert (cheap DELETE ... LIMIT).
5) data.php: add q=frames&since=<id> (incremental, max 500 rows), q=summary (latest frame per can_id + count + period), q=state_timeline&run=<id>. New cmd.php: POST a 0x301 command (API key or session check).
6) Convert bms.dbc to bms_dbc.json with cantools (script tools/dbc2json.py); the browser decodes signals from it, including alive counter and CRC-8 (SAE J1850) check — reuse the logic of bms_can.c.
Write unit tests for the parsers and the JS decoder (compare against cantools on recorded frames).
```

## Prompt 3 — Ekranı canlandır
```
Build index.html, style.css, app.js from brief.md with the data path above.
Poll data.php every 500 ms (q=live and q=frames&since=last); back off to 2 s when the tab is hidden; show "LINK LOST" in the dock if no packet for 2 s.
DRIVE: smooth SOC ring and speed digits (requestAnimationFrame, ease toward target), state banner changes colour with a short pulse, alert card stacks the last 3 E events, beam/contactor icons follow the state.
ENGINEER: Summary/Trace/Signals/Plot/Timeline/Transmit as in brief.md. Keep a ring buffer of 50 000 frames in memory; Trace uses virtual scrolling. Plot uses a small canvas renderer (no library) or the existing Chart.js only if already present. Filters apply to all views and to CSV export.
Transmit: buttons for bad CRC, frozen alive counter, message dropout, over-temperature injection → POST cmd.php; show sent/acked status.
Save settings (selected signals, filters, dashboard layout, theme) in localStorage inside try/catch; export/import settings as JSON.
Add a demo mode (?demo=1) that replays a recorded CSV so the page works without hardware.
```

## Prompt 4 — Cila ve kontrol
```
Polish: boot animation (logo glow, panels slide in), pressed states, glassy panels, day/night toggle, responsive layout under 900 px (DRIVE stacks, ENGINEER tabs become a menu).
Then verify: no console errors; 10-minute run with real hardware shows 0 lost frames in Summary counts vs STM counters; end-to-end latency (STM t_ms vs browser receive time) measured and printed in the dock; data.php responses under 100 ms; screenshots of both tabs saved to sonuclar/ for the thesis.
Commit with a clear message.
```

---

## Notlar
- Sıra: önce Prompt 2'nin 1–4 adımları (veri yolu), sonra ekran. Ekran `?demo=1` ile donanımsız da geliştirilebilir.
- Hosting gecikmesi ~0,5–1 s. Demo videosunda `gateway.py --local` kullanılırsa akış anlık görünür.
- Tez bulgusu adayları: UART yükü %, uçtan uca gecikme, 10 dk kayıp frame = 0, sunucu yanıt süresi.
