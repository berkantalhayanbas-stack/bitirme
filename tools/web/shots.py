"""Panelin tez/sunum görüntüleri: kayıttan oynatma (?demo=1) belirli bir anda durdurulur, tezin yazı tipiyle
(Latin Modern, ?font=lm) başsız Edge ile çekilir. Açık tema tez için, koyu tema sunum için.

    python tools/web/mock_server.py --port 8080        # ayrı pencerede (fontları MiKTeX'ten verir)
    python tools/web/shots.py [--out C:/bitirme/results] [--port 8080]

Çıktı: dashboard_overview.png, dashboard_technical.png (açık), *_dark.png (koyu). Görüntü 2x çözünürlükte
alınır, alttaki boş zemin kırpılır."""
import argparse
import os
import subprocess
import tempfile

from PIL import Image, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=r"C:\bitirme\results")
ap.add_argument("--port", type=int, default=8080)
a = ap.parse_args()

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
W = 1400                                  # eski görüntülerle aynı genişlik (CSS px)
# ad, sekme, yükseklik (CSS px, kırpılmadan önce), sahne, sahnedeki saniye: 1. sahne 172 s = otoyol, 73 km/h, NORMAL
# keep: tutulacak dikey bantlar (CSS px, kart aralıklarından; panel düzeni değişirse yeniden ölç), aralarına 12 px
# zemin. Technical: başlık + durum, üst kartlar, sayı kutuları, durum çizgisi + stres + ölçüm grafikleri
# (atlananlar: canlı görüş/buton testleri/uyarılar/bağlantı, "All live values", olay ve bağlantı tabloları)
SHOTS = [("dashboard_overview", "ov", 900, 1, 172, None),
         ("dashboard_technical", "eng", 2600, 1, 172, [(0, 101), (116, 328), (871, 968), (1061, 2013)])]


def shot(name, tab, h, scene, at, keep, theme):
    url = (f"http://localhost:{a.port}/?demo=1&font=lm&scene={scene}&at={at}&pause&shot&tab={tab}&theme={theme}")
    png = os.path.join(a.out, name + ("" if theme == "light" else "_dark") + ".png")
    prof = tempfile.mkdtemp()             # boş profil: tarayıcıda kalan sekme/tema seçimi karışmasın
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}",
                    f"--window-size={W},{h}", "--force-device-scale-factor=2", "--virtual-time-budget=12000",
                    f"--screenshot={png}", url], check=True, capture_output=True, timeout=120)
    im = Image.open(png).convert("RGB")
    bgc = im.getpixel((im.width - 2, im.height - 2))
    if keep:                              # bantları alt alta diz (2x çözünürlük)
        parts = [im.crop((0, 2 * a, im.width, 2 * b)) for a, b in keep]
        out = Image.new("RGB", (im.width, sum(p.height for p in parts) + 24 * (len(parts) - 1) + 24), bgc)
        y = 0
        for p in parts:
            out.paste(p, (0, y));  y += p.height + 24
        im = out
    else:
        box = ImageChops.difference(im, Image.new("RGB", im.size, bgc)).getbbox()
        if box:                           # alttaki boş zemini kırp (24 px pay bırak)
            im = im.crop((0, 0, im.width, min(im.height, box[3] + 48)))
    im.save(png)
    print(f"{png}  {im.width}x{im.height}")


for theme in ("light", "dark"):
    for s in SHOTS:
        shot(*s, theme)
