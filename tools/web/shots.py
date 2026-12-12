"""Panelin tez/sunum görüntüleri: kayıttan oynatma (?demo=1) belirli bir anda durdurulur, tezin yazı tipiyle
(Latin Modern, ?font=lm) başsız Edge ile çekilir. Panelde yalnız gece modu var; tez ve sunum aynı görüntüyü kullanır.
3B sahne (three.js) için WebGL yazılımla (SwiftShader) çizilir.

    python tools/web/mock_server.py --port 8080        # ayrı pencerede (fontları MiKTeX'ten verir)
    python tools/web/shots.py [--out C:/bitirme/results] [--port 8080]

Çıktı: dashboard_overview.png (sürücü ekranı), dashboard_technical.png (3B araç), dashboard_battery.png ve
dashboard_decisions.png (Technical alt sekmeleri). Görüntü 2x çözünürlükte alınır, alttaki boş zemin kırpılır."""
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
W, H = 1400, 900                          # CSS px (yatay tablet oranı)
# ad, ana sekme, Technical alt sekmesi, sahne, sahnedeki saniye
#  1. sahne 172 s: otoyol, 72 km/h, NORMAL;  5. sahne 55 s: aşırı ısınma, anomali LIMP-HOME, Ψ yükseliyor
SHOTS = [("dashboard_overview", "ov", None, 1, 172),
         ("dashboard_technical", "eng", "none", 1, 172),
         ("dashboard_battery", "eng", "bat", 1, 172),
         ("dashboard_decisions", "eng", "dec", 5, 55)]


def shot(name, tab, etab, scene, at):
    url = f"http://localhost:{a.port}/?demo=1&font=lm&scene={scene}&at={at}&pause&shot&tab={tab}"
    if etab:
        url += f"&etab={etab}"
    png = os.path.join(a.out, name + ".png")
    prof = tempfile.mkdtemp()             # boş profil: tarayıcıda kalan sekme seçimi karışmasın
    subprocess.run([EDGE, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                    "--hide-scrollbars", "--force-prefers-reduced-motion", f"--user-data-dir={prof}", f"--window-size={W},{H}",
                    "--force-device-scale-factor=2", "--virtual-time-budget=30000", f"--screenshot={png}", url],
                   check=True, capture_output=True, timeout=180)
    im = Image.open(png).convert("RGB")
    bgc = im.getpixel((im.width - 2, im.height - 2))
    box = ImageChops.difference(im, Image.new("RGB", im.size, bgc)).getbbox()
    if box:                               # alttaki boş zemini kırp (24 px pay bırak)
        im = im.crop((0, 0, im.width, min(im.height, box[3] + 48)))
    im.save(png)
    print(f"{png}  {im.width}x{im.height}")


for s in SHOTS:
    shot(*s)
