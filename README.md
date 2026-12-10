# BMS ECU firmware and hardware-in-the-loop bench

Firmware and tools of the bachelor's thesis *Digital-Twin-Based Battery Management System with Cloud Monitoring and SOC Estimation* (İzmir Institute of Technology, Electronics and Communication Engineering, December 2026). Models, thesis text and result figures are in the companion repository [`bitirme_model`](https://github.com/berkantalhayanbas-stack/bitirme_model).

```
 Arduino Uno twin ──CAN 500 kbit/s──> STM32G431 BMS ──UART──> PC gateway ──HTTPS──> web dashboard
 (19S12P pack model)  <── current limit ──  (EKF, SOH, thermal, decision)
```

## Contents

| Path | Content |
|---|---|
| `bms/common/` | Platform-independent BMS algorithms in C (float32, no dynamic memory): SOC EKF, thermal observer and anomaly detector, sensor diagnostics, decision logic and stress index, capacity SOH, passive balancing, CAN encoding with alive counter + CRC-8. Compiled unchanged for the STM32 and the PC tests. |
| `bms/bsp/` | Register-level drivers for the NUCLEO-G431RB (no HAL): clock, LPUART1, FDCAN1, IWDG/CRC, PWM outputs, flash record. |
| `bms/pil/` | Applications: full BMS (`APP_ECU`), PIL test, CAN loopback/node/soak, on-board Monte Carlo (`APP_MC`). |
| `bms/sim/` | Twin model and Monte Carlo core shared by the STM32 and the PC. |
| `Src/main.c` | Application selection with `APP_MODE` (default 4 = BMS). |
| `arduino/twin_emu/` | Digital twin on an Arduino Uno + MCP2515: 19 groups, 2-RC + thermal model, vehicle model, five fault buttons. |
| `arduino/mcp2515_bridge/` | PC ↔ CAN bridge for replay tests (`tools/pil_test/can_replay.py`). |
| `tools/` | Build/flash (`fw_build.py`), PIL and CAN replay tests, Monte Carlo (`mc_run.py`), CAN logging and DBC (`tools/can/`), demo scenarios (`demo_run.py`), web gateway and dashboard (`tools/web/`). |
| `docs/` | Bench wiring sheet, SOH and stress-index design notes, presentation cheat sheet. |

## Hardware

NUCLEO-G431RB, Arduino Uno with MCP2515 (8 MHz), two TJA1050 transceivers, relay (contactor) and ULN2003 + LED bar (headlights). Pins and wiring: [`docs/bench_wiring.md`](docs/bench_wiring.md). The bench Uno's hardware MOSI (D11) is damaged, so `twin_emu` and `mcp2515_bridge` use software SPI with MOSI on D9 (`sw_spi_cfg.h`, `TW_SW_SPI 1`).

## Build and test

```
python tools/fw_build.py --app 4 --flash                 # BMS firmware, build + ST-LINK flash
python tools/fw_build.py --app 4 --define BMS_SAFETY=1 --define BMS_OUTPUTS=1 --crc-ref --flash   # bench demo build
python tools/pil_test/sil_ref.py --check                 # C on the PC vs. stored references
python tools/mc_run.py --pc-only                         # Monte Carlo on the PC
python tools/web/gateway.py COM9 --emu COM10             # telemetry to the dashboard
```

Arduino sketches are built and uploaded in the Arduino IDE. Start the twin (COM10) before the BMS (COM9).

## Verification summary

- C, Python and MATLAB give the same results on all closed-loop scenarios (`sil_ref.py --check`).
- PIL on the STM32 matches the PC references; one BMS step takes at most 116 µs.
- 1000 randomised closed-loop runs on the STM32: all passed, verdicts identical to the PC build.
- Bench scenarios with the hardware twin: graded states, watchdog, lost CAN, cooling failure, overheating.

API keys for the web server (`tools/web/api_key.txt`, `tools/web/cmd_key.txt`, and `config.php` on the server) are not in git.
