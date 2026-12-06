@echo off
rem Tezgahi tek tikla acar: portlari bulur, gateway'i baslatir, ECU'yu SWD'den sifirlar.
rem Masaustune kopyalanabilir (tam yol kullanir). Kapatmak icin Ctrl+C.
title BMS bench
cd /d "C:\Users\berka\STM32CubeIDE\workspace_2.2.0\bms_ecu"
python tools\start_bench.py
echo.
pause
