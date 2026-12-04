r"""Panelin kayıttan oynatma verisi (index.html?demo=1): gateway'in tezgâh kayıtlarından sahneler keser,
server/demo.json yazar. Donanım yokken (savunmada tezgâh çökerse, geliştirme) panel aynı ekranı gösterir.

    python tools/web/make_demo.py            # SCENES listesindeki sahneler -> tools/web/server/demo.json
    python tools/web/make_demo.py --list 20261129_231910    # bir kaydın oturumları ve buton basışları

Kaynak: build/web/log_<damga>.txt (ECU UART: D/DX/E), link_<damga>.csv (yığın başına PC zamanı),
emu_<damga>.txt (Uno: R satırı hız, B basış; PC zamanlı). D satırlarının PC zamanı yığınların
alış zamanından (seq - yaş) doğrusal aradeğerlenir; hız ve basışlar bu zamanla eşlenir.
REACTION olayları gateway.py track_reaction ile aynı kuralla bulunur; süre yazılmaz (aradeğerleme ±0,5 s).
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "build", "web")
OUT = os.path.join(HERE, "server", "demo.json")

# sahne: (kayıt damgası, oturum no (0'dan, ECU yeniden başlayınca artar), başlangıç s (ilk oturumda), bitiş s
# (son oturumda; None = sonuna kadar), ad, sahneye katılan ek oturum sayısı). Servis basışları (NORMAL) dışarıda:
# tepkisi bir sonraki oturumda, sahnede "bekliyor" kalırdı.
SCENES = [
    ("20261126_200509", 1, 0, 200, "Drive: start-up, motorway and regeneration", 0),
    ("20261129_231910", 2, 120, 200, "Temperature sensor open: limp-home", 0),
    ("20261129_231910", 3, 0, 45, "Measurement link lost: safe stop", 0),
    ("20261129_231910", 4, 140, 60, "Software hang: watchdog restart, latched safe stop", 1),
    ("20261129_231910", 7, 0, 160, "Overheating: derate, thermal anomaly, safe stop, thermal event", 0),
]
DATE = {"20261126_200509": "2026-11-26", "20261129_231910": "2026-11-29"}

# gateway.py EV ile aynı: olay -> (basış adı, bırakma adı, beklenen durumlar, zaman aşımı s)
EV = {0: ("NORMAL: service (clear faults, restart)", None, [1], 60),
      1: ("DERATE (short): full battery, fast charge", None, [2], 60),
      2: ("LIMP: temperature sensor open", "LIMP: sensor reconnected", [3], 60),
      3: ("STOP (short): measurement link lost", "STOP (short): link restored", [4], 60),
      4: ("WATCHDOG: software hang", None, [4], 60),
      5: ("DERATE (long): cooling fault", "DERATE (long): cooling repaired", [2], 900),
      6: ("STOP (long): overheating", "STOP (long): heat source removed", [3, 4], 300)}
ST_NAME = {1: "NORMAL", 2: "DERATE", 3: "LIMP-HOME", 4: "SAFE-STOP"}

# panelin kullandığı alanlar (gateway.parse ile aynı adlar; DX 36 alan)
COLS = ["t_ms", "state", "cause", "soc", "soh", "temp", "ts", "i_allow", "i_chg", "psi", "i_meas", "v_pack", "t_meas",
        "v_min", "v_max", "psi_t", "psi_c", "psi_tdot", "psi_h", "psi_s", "psi_dom", "tdot", "k_r", "soh_c", "soh_n",
        "efc", "soh_anchor", "rest_s", "soh_ratio", "psi_a", "psi_b", "psi_p", "r_cyc", "r_cal", "dmg", "tec", "rec", "v_kmh"]
DX_IDX = {"state": 2, "cause": 3, "soc": 4, "temp": 5, "ts": 6, "i_allow": 7, "i_chg": 8, "psi": 9, "soh": 10,
          "i_meas": 11, "v_pack": 12, "t_meas": 13, "v_min": 14, "v_max": 15, "psi_t": 16, "psi_c": 17, "psi_tdot": 18,
          "psi_h": 19, "psi_s": 20, "psi_dom": 21, "tdot": 22, "k_r": 23, "soh_c": 24, "soh_n": 25, "efc": 26,
          "soh_anchor": 27, "rest_s": 28, "soh_ratio": 29, "psi_a": 30, "psi_b": 31, "psi_p": 32, "r_cyc": 33,
          "r_cal": 34, "dmg": 35}


def num(s):
    v = float(s)
    return int(v) if v.is_integer() and "." not in s else v


def load(stamp):
    """Bir kaydın D satırları (DX eklenmiş, PC zamanlı), olaylar, buton basışları, yığınlar."""
    rows, events = [], []
    for line in open(os.path.join(SRC, f"log_{stamp}.txt"), encoding="utf-8", errors="ignore"):
        p = line.strip().split(",")
        if p[0] == "D" and len(p) == 10:
            rows.append(dict(t_ms=int(p[1]), soc=float(p[3]), soh=float(p[4]), temp=float(p[5]), i_allow=float(p[6]),
                             state=int(p[7]), tec=int(p[8]), rec=int(p[9])))
        elif p[0] == "DX" and len(p) == 36 and rows and rows[-1]["t_ms"] == int(p[1]):
            rows[-1].update({k: num(p[i]) for k, i in DX_IDX.items()})
        elif p[0] == "E" and len(p) >= 4 and int(p[2]) == 0:
            events.append(dict(row=len(rows), t_ms=int(p[1]), code=p[3], detail=",".join(p[4:])))
    # başarısız yığının satırları sonraki yığınla yeniden gider: yalnız kabul edilenler
    batches = [b for b in csv.DictReader(open(os.path.join(SRC, f"link_{stamp}.csv"))) if b["status"] == "ok"]
    pc = []
    for b in batches:          # yığındaki satırların alış zamanı: seq - yaş (ilk/son) arası doğrusal
        n, s = int(b["rows"]), int(b["seq"])
        a0, a1 = s - int(b["age_first_ms"]), s - int(b["age_last_ms"])
        b["row0"] = len(pc)
        pc += [a0 + (a1 - a0) * k / max(1, n - 1) for k in range(n)]
    pc += [pc[-1] + 100 * (k + 1) for k in range(len(rows) - len(pc))]       # son yığın gönderilmeden kapanmış
    for r, t in zip(rows, pc):
        r["pc"] = t
    speed, presses = [], []
    for line in open(os.path.join(SRC, f"emu_{stamp}.txt"), encoding="utf-8", errors="ignore"):
        q = line.split(maxsplit=1)
        if len(q) < 2 or not q[0].isdigit():
            continue
        if q[1].startswith("R,"):
            try:
                speed.append((int(q[0]), float(q[1].split(",")[3])))
            except (IndexError, ValueError):
                pass
        elif q[1].startswith("B,"):
            _, ev, on = q[1].strip().split(",")
            presses.append((int(q[0]), int(ev), int(on)))
    k = 0
    for r in rows:                                 # gateway gibi: 2,5 s'den eski hız eklenmez
        while k + 1 < len(speed) and speed[k + 1][0] <= r["pc"]:
            k += 1
        r["v_kmh"] = speed[k][1] if speed and 0 <= r["pc"] - speed[k][0] < 2500 else None
    sessions, s0 = [], 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i]["t_ms"] < rows[i - 1]["t_ms"]:
            sessions.append((s0, i))
            s0 = i
    return rows, events, presses, batches, sessions


def reactions(rows, presses):
    """BUTTON ve REACTION olayları (satır indeksiyle): gateway.py emu_reader + track_reaction ile aynı kural."""
    out, i = [], 0
    for n, (t, ev, on) in enumerate(presses):
        if ev not in EV:
            continue
        name_on, name_off, expect, tmo = EV[ev]
        label = name_on if on or name_off is None else name_off
        while i < len(rows) and rows[i]["pc"] < t:
            i += 1
        exp = list(expect) if on else []
        out.append(dict(row=i, code="BUTTON", detail=label + (f" (expect {ST_NAME[exp[0]]})" if exp else "")))
        if not exp:
            continue
        # basış zamanı satırlara ~0,3 s doğrulukla oturur: "zaten o modda" için 0,5 s öncesine bak
        if ev != 0 and i >= 5 and rows[i - 5]["state"] == exp[0]:
            out.append(dict(row=i, code="REACTION", detail=f"{label} -> already in {ST_NAME[exp[0]]}"))
            continue
        need_reset, j = ev == 0, i
        t_next = presses[n + 1][0] if n + 1 < len(presses) else float("inf")
        while j < len(rows) and exp and rows[j]["pc"] < t_next:
            dt = (rows[j]["pc"] - t) / 1000
            if need_reset and j and rows[j]["t_ms"] < rows[j - 1]["t_ms"]:
                need_reset = False
            if not need_reset and rows[j]["state"] == exp[0]:
                # süre yazılmaz: satırların PC zamanı yığından aradeğerlenir (±0,5 s), canlı gateway ölçümü kadar kesin değil
                out.append(dict(row=j, code="REACTION", detail=f"{label} -> {ST_NAME[exp.pop(0)]}"))
            elif dt > tmo:
                out.append(dict(row=j, code="REACTION", detail=f"{label} -> no {ST_NAME[exp[0]]} within {tmo} s"))
                break
            j += 1
    return out


def listing(stamp):
    rows, events, presses, _, sessions = load(stamp)
    t0 = rows[0]["pc"]
    for n, (a, b) in enumerate(sessions):
        sts = sorted({r["state"] for r in rows[a:b]})
        ev = " ".join(f"{e['t_ms'] // 1000}:{e['code']}" for e in events if a <= e["row"] < b)
        print(f"session {n}: rows {a}-{b - 1}, {(b - a) / 10:.0f} s, PC {(rows[a]['pc'] - t0) / 1000:.0f} s, states {sts}\n    {ev}")
    for t, ev, on in presses:
        i = min(range(len(rows)), key=lambda k: abs(rows[k]["pc"] - t))
        n = next(n for n, (a, b) in enumerate(sessions) if a <= i < b)
        print(f"B,{ev},{on} at session {n}, ECU t = {rows[i]['t_ms'] / 1000:.1f} s")


def pct(v, q):
    v = sorted(x for x in v if x is not None)
    return int(v[min(len(v) - 1, int(round(q / 100 * (len(v) - 1))))]) if v else None


def build():
    cache, out_rows, out_ev, out_tests, scenes, rtt = {}, [], [], [], [], []
    link = {"rtt": [], "age": [], "jit": [], "miss": 0, "bad": 0, "n": 0}
    for stamp, sess, t0, t1, name, extra in SCENES:
        if stamp not in cache:
            rows, events, presses, batches, sessions = cache[stamp] = load(stamp)
            cache[stamp] = (rows, events, reactions(rows, presses), batches, sessions)
        rows, events, tests, batches, sessions = cache[stamp]
        a, b = sessions[sess][0], sessions[sess + extra][1]
        lo = next(i for i in range(a, b) if rows[i]["t_ms"] >= t0 * 1000)
        z = sessions[sess + extra][0]             # bitiş zamanı son oturumun içinde
        hi = b if t1 is None else next((i for i in range(max(lo, z), b) if rows[i]["t_ms"] > t1 * 1000), b)
        base = len(out_rows)
        scenes.append(dict(name=name, row=base, date=DATE.get(stamp, stamp[:8])))
        out_rows += [[r.get(c) for c in COLS] for r in rows[lo:hi]]
        # olaylar: sahne içindekiler; sahne ortadan başlıyorsa oturumun BOOT'u da (izleme bütünlüğü bunu ister)
        boot = [e for e in events if a <= e["row"] <= lo and e["code"] == "BOOT"][-1:]
        for e in boot + [e for e in events if lo < e["row"] < hi or (e["row"] == lo and e["code"] != "BOOT")]:
            out_ev.append([base + max(0, e["row"] - lo), e["t_ms"], e["code"], e["detail"]])
        shown = set()                             # basışı sahne dışında kalan tepki gösterilmez
        for e in tests:
            lab = e["detail"].split(" (expect")[0].split(" -> ")[0]
            if lo <= e["row"] < hi and (e["code"] == "BUTTON" or lab in shown):
                shown.add(lab)
                out_tests.append([base + e["row"] - lo, e["code"], e["detail"]])
        for bt in batches:
            if lo <= bt["row0"] < hi:
                rtt.append([base + bt["row0"] - lo, int(bt["rtt_ms"])])
                link["rtt"].append(int(bt["rtt_ms"]))
                link["age"].append(int(bt["age_first_ms"]))
                link["jit"].append(int(bt["jitter_ms"]))
                link["miss"] += int(bt["uart_missing"])
                link["bad"] += int(bt["uart_bad"])
                link["n"] += int(bt["rows"])
    nb = len(link["rtt"])
    summary = {"batches": nb, "rows": link["n"], "uart_missing": link["miss"], "uart_bad": link["bad"], "resent": 0,
               "loss_pct": round(100 * link["miss"] / (link["n"] + link["miss"]), 3) if link["n"] else None,
               "rtt_p50": pct(link["rtt"], 50), "rtt_p95": pct(link["rtt"], 95),
               "age_p50": pct(link["age"], 50), "age_p95": pct(link["age"], 95), "jit_p95": pct(link["jit"], 95)}
    doc = {"note": "Recorded on the test bench (real STM32 ECU, Arduino twin over CAN); scenes cut by tools/web/make_demo.py",
           "cols": COLS, "scenes": scenes, "rows": out_rows, "events": out_ev, "tests": out_tests,
           "rtt": rtt, "link": summary}
    with open(OUT, "w", encoding="utf-8") as fo:
        json.dump(doc, fo, separators=(",", ":"))
    print(f"{OUT}: {len(out_rows)} rows ({len(out_rows) / 600:.1f} min), {len(out_ev)} events, {len(out_tests)} test events, "
          f"{os.path.getsize(OUT) / 1e6:.2f} MB")
    for s in scenes:
        print(f"  row {s['row']:5d}  {s['name']}")


if __name__ == "__main__":
    if "--list" in sys.argv:
        listing(sys.argv[sys.argv.index("--list") + 1])
    else:
        build()
