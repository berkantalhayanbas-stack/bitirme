r"""Tezgâhı tek tıkla açar (start_bench.bat çağırır).

    python tools/start_bench.py

1. Portları USB kimliğinden bulur: ST-LINK VCP (0483:374x) = ECU, CH340 (1A86:7523) = Uno.
   COM numarası değişse de çalışır.
2. tools/web/gateway.py <ECU> --emu <Uno> başlatır (aynı pencerede, klavye komutları çalışır).
3. Gateway Uno'nun portunu açınca Uno sıfırlanır (~2 s susar, ECU SAFE'e düşer); bu yüzden
   EMU_WAIT sonra ECU SWD'den sıfırlanır (STM32_Programmer_CLI), ECU temiz açılır.
Ctrl+C gateway'i kapatır.
"""
import glob
import pathlib
import subprocess
import sys
import time

import serial.tools.list_ports

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATEWAY = ROOT / "tools" / "web" / "gateway.py"
CLI_GLOB = (r"C:\ST\STM32CubeIDE_2.2.0\STM32CubeIDE\plugins"
            r"\com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.win32_*\tools\bin\STM32_Programmer_CLI.exe")
EMU_WAIT = 4.0                                          # s, Uno açılışı (~2 s) + pay


def find_ports():
    ecu = emu = None
    for p in serial.tools.list_ports.comports():
        if p.vid == 0x0483 and p.pid in (0x374B, 0x374E, 0x374F, 0x3752, 0x3753):
            ecu = p.device
        elif p.vid == 0x1A86 and p.pid == 0x7523:
            emu = p.device
    return ecu, emu


def reset_ecu():
    cli = sorted(glob.glob(CLI_GLOB))
    if not cli:
        print("!! STM32_Programmer_CLI not found: press the black RESET button on the Nucleo")
        return
    r = subprocess.run([cli[-1], "-c", "port=SWD", "mode=HOTPLUG", "-rst"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        print("== ECU reset over SWD")
    else:
        print("!! SWD reset failed (is a CubeIDE debug session open?): press RESET on the Nucleo")


def main():
    ecu, emu = find_ports()
    print(f"== ECU (Nucleo): {ecu or 'NOT FOUND'}   twin (Uno): {emu or 'NOT FOUND'}")
    if not ecu:
        print("!! Nucleo not found: check its USB cable.")
        return 1
    args = [sys.executable, str(GATEWAY), ecu]
    if emu:
        args += ["--emu", emu]
    else:
        print("!! Uno not found: starting without the twin port (buttons are not forwarded).")
    gw = subprocess.Popen(args, cwd=ROOT)
    try:
        if emu:
            time.sleep(EMU_WAIT)
            reset_ecu()
        print("== Bench ready. Open the panel on the tablet. Ctrl+C stops.")
        return gw.wait()
    except KeyboardInterrupt:
        try:
            return gw.wait(timeout=10)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            gw.kill()
            return 1


if __name__ == "__main__":
    sys.exit(main())
