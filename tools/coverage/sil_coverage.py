"""SIL testlerinin bms/common üzerindeki kod kapsamını (coverage) ölçer: gcc --coverage + gcov.

Kullanım: python tools/coverage/sil_coverage.py [--mc-n 1000]
Çıktı  : build/coverage/summary.txt (dosya + fonksiyon tablosu, hiç gidilmeyen dallar),
         build/coverage/*.c.gcov (satır satır sayaçlar)

Yöntem: bms/common (+ bms/sim) kaynakları -O0 ile bir kez nesne dosyasına derlenir (yalnız ECU
kodu --coverage ile); beş PC düzeneği (sil_ref, mc_sil, can_sil, soh_sil, dbc_check_enc) bu
nesnelere bağlanır ve koşturulur. Sayaçlar (.gcda) aynı nesnelerde birikir: sonuç altısının toplamı.
Ölçülenler (gcc 8.1, MATLAB MinGW-w64):
  line     : en az bir kez çalışan satır oranı (statement coverage)
  branch   : en az bir kez gidilen dal oranı. gcc her && / || alt koşulunu ayrı dal sayar;
             decision + condition kapsamına yakındır. MC/DC değildir (MC/DC gcc 14 ister).
  function : en az bir kez çağrılan fonksiyon oranı
gcc 8 fonksiyon özetinde dal vermediği için fonksiyon bazında dallar .gcov dosyasından sayılır.
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "build", "coverage")
OBJ = os.path.join(OUT, "obj")
COM = os.path.join(ROOT, "bms", "common")
SIM = os.path.join(ROOT, "bms", "sim")
TARGETS = ["bms_algo.c", "bms_bal.c", "bms_can.c", "stress_model.c"]   # soh_tree.c artık çağrılmıyor

RE_FUNC = re.compile(r"function (\S+) called (\d+)")
RE_SRC = re.compile(r"\s*([^:]+):\s*(\d+):(.*)")
RE_BR = re.compile(r"branch\s+\d+ (?:taken (\d+)|never executed)")   # -c: mutlak sayı
RE_LINES = re.compile(r"Lines executed:([\d.]+)% of (\d+)")
RE_TAKEN = re.compile(r"Taken at least once:([\d.]+)% of (\d+)")


def toolchain():
    g = shutil.which("gcc") or next(iter(glob.glob(
        r"C:\ProgramData\MATLAB\SupportPackages\*\3P.instrset\mingw_w64.instrset\bin\gcc.exe")), None)
    if not g:
        sys.exit("gcc not found")
    gcov = os.path.join(os.path.dirname(g), "gcov.exe")
    env = dict(os.environ, PATH=os.path.dirname(g) + os.pathsep + os.environ["PATH"])
    return g, gcov, env


def build(g, env):
    # Önceki ölçümü sil: sayaçlar yalnız bu koşudan gelsin
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OBJ)
    flags = ["-O0", "-std=c99", "-I", COM, "-I", SIM]
    objs = {}
    for src in [os.path.join(COM, f) for f in TARGETS + ["soh_tree.c"]] + \
               [os.path.join(SIM, f) for f in ("twin_model.c", "mc_core.c")]:
        o = os.path.join(OBJ, os.path.basename(src)[:-2] + ".o")
        cov = ["--coverage"] if os.path.basename(src) in TARGETS else []   # yalnız ECU kodu ölçülür
        subprocess.run([g, *flags, *cov, "-c", src, "-o", o], check=True, env=env)
        objs[os.path.basename(src)] = o
    common = [objs[f] for f in TARGETS + ["soh_tree.c"]]
    harness = {
        "sil_ref": ["tools/pil_test/sil_ref.c"],
        "mc_sil": ["tools/mc/mc_sil.c", objs["mc_core.c"], objs["twin_model.c"]],
        "can_sil": ["tools/can/can_sil.c", objs["twin_model.c"]],
        "soh_sil": ["tools/soh/soh_sil.c", objs["twin_model.c"]],
        "dbc_check_enc": ["tools/can/dbc_check_enc.c"],
        "decision_vec": ["tools/coverage/decision_vec.c"],
    }
    exes = {}
    for name, parts in harness.items():
        exe = os.path.join(OUT, name + ".exe")
        srcs = [os.path.join(ROOT, p) if p.endswith(".c") else p for p in parts]
        subprocess.run([g, *flags, "--coverage", *srcs, *common, "-lm", "-o", exe], check=True, env=env, cwd=ROOT)
        exes[name] = exe
    return exes


def run(exes, env, mc_n):
    def go(args, label):
        subprocess.run(args, check=True, env=env, cwd=ROOT, stdout=subprocess.DEVNULL)
        print(f"  ran {label}")
    for fin in sorted(glob.glob(os.path.join(ROOT, "tools", "pil_test", "data", "*_in.csv"))):
        go([exes["sil_ref"], fin, os.path.join(OUT, "sil_ref_" + os.path.basename(fin))], "sil_ref " + os.path.basename(fin))
    go([exes["mc_sil"], str(mc_n), "1"], f"mc_sil {mc_n} runs")
    for sc in ("drive", "park", "ntc", "heat"):
        go([exes["can_sil"], "600", sc], f"can_sil {sc} 600 s")
    go([exes["soh_sil"], "100", "0.8", "1", os.path.join(OUT, "soh_ev.csv"), os.path.join(OUT, "soh_days.csv")],
       "soh_sil 100 days")
    go([exes["dbc_check_enc"]], "dbc_check_enc 2000 x 11 frames")
    vec = r"C:\bitirme\simulink\decision_vectors.csv"   # Python test_decision_unit.py üretir
    if os.path.exists(vec):
        go([exes["decision_vec"], vec, "0"], "decision_vec 34 830 Python vectors")
    else:
        print(f"  skipped decision_vec ({vec} not found)")


def report(gcov, env):
    files, funcs, gaps = {}, [], []
    for f in TARGETS:
        o = os.path.join(OBJ, f[:-2] + ".o")
        r = subprocess.run([gcov, "-b", "-c", "-o", OBJ, o], capture_output=True, text=True, env=env, cwd=OUT)
        in_file = False
        for line in r.stdout.splitlines():
            if line.startswith("File "):
                in_file = True
            if not in_file:
                continue
            m = RE_LINES.search(line)
            if m:
                files.setdefault(f, {})["line"] = (float(m.group(1)), int(m.group(2)))
            m = RE_TAKEN.search(line)
            if m:
                files.setdefault(f, {})["branch"] = (float(m.group(1)), int(m.group(2)))
        cur, src_line, src_text = None, 0, ""
        with open(os.path.join(OUT, f + ".gcov"), encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                m = RE_FUNC.match(raw)
                if m:
                    cur = {"file": f, "name": m.group(1), "called": int(m.group(2)),
                           "lines": 0, "lines_hit": 0, "br": 0, "br_hit": 0}
                    funcs.append(cur)
                    continue
                if raw.startswith("branch"):
                    m = RE_BR.match(raw)
                    if m and cur:
                        hit = m.group(1) is not None and int(m.group(1)) > 0
                        cur["br"] += 1
                        cur["br_hit"] += int(hit)
                        if not hit:
                            gaps.append((f, cur["name"], src_line, src_text.strip()))
                    continue
                if raw.startswith("call"):
                    continue
                m = RE_SRC.match(raw)
                if m:
                    cnt, src_line, src_text = m.group(1).strip(), int(m.group(2)), m.group(3)
                    if cur and cnt != "-":
                        cur["lines"] += 1
                        cur["lines_hit"] += 0 if cnt.startswith("#") or cnt.startswith("=") else 1
    return files, funcs, gaps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc-n", type=int, default=1000)
    a = ap.parse_args()
    g, gcov, env = toolchain()
    print("build (gcc -O0 --coverage)")
    exes = build(g, env)
    print("run SIL harnesses")
    run(exes, env, a.mc_n)
    files, funcs, gaps = report(gcov, env)

    out = ["SIL code coverage of bms/common (gcc 8.1 gcov; harnesses: sil_ref x3, "
           f"mc_sil x{a.mc_n}, can_sil x4, soh_sil 100 d, dbc_check_enc, decision_vec 34 830)", "",
           f"{'file':18s}{'lines':>16s}{'branches':>18s}{'functions':>14s}"]
    for f in TARGETS:
        fl = [x for x in funcs if x["file"] == f]
        called = sum(1 for x in fl if x["called"] > 0)
        ln = files.get(f, {}).get("line", (0, 0))
        br = files.get(f, {}).get("branch", (0, 0))
        out.append(f"{f:18s}{ln[0]:8.1f} % of {ln[1]:4d}{br[0]:9.1f} % of {br[1]:4d}{called:7d} / {len(fl):3d}")
    out += ["", "called functions below 100 % branch coverage:",
            f"{'file':14s}{'function':30s}{'lines':>9s}{'branches':>18s}"]
    part = [x for x in funcs if x["br"] and x["br_hit"] < x["br"] and x["called"] > 0]
    for x in sorted(part, key=lambda x: x["br_hit"] / x["br"]):
        out.append(f"{x['file']:14s}{x['name']:30s}{100 * x['lines_hit'] / max(x['lines'], 1):7.1f} %"
                   f"{100 * x['br_hit'] / x['br']:9.1f} % of {x['br']:3d}")
    never = [x["name"] for x in funcs if x["called"] == 0]
    out += ["", "never called: " + (", ".join(never) if never else "none"), "",
            "source lines with a branch never taken (called functions only):"]
    seen = set()
    for f, fn, ln, src in gaps:
        if (f, ln) in seen or fn in never:
            continue
        seen.add((f, ln))
        out.append(f"  {f}:{ln:<5d} [{fn}] {src[:88]}")
    out += ["", "line-by-line detail: build/coverage/*.c.gcov ('#####' = never executed)"]
    txt = "\n".join(out)
    with open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8") as fh:
        fh.write(txt + "\n")
    print()
    print(txt)


if __name__ == "__main__":
    main()
