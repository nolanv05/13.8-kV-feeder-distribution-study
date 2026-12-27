# 13.8 kV Distribution Feeder Study

Power flow, thermal loading, 24-hour EV/BESS dispatch, and 3-phase short-circuit study for a 13.8 kV radial distribution feeder. Built with AutoCAD Electrical, SQLite, Python, and OpenDSS.

## Single-Line Diagram

![SLD-138-001](drawings/SLD-138-001_preview.png)

PDF version: [SLD-138-001_RevA.pdf](drawings/SLD-138-001_RevA.pdf)

## System Overview

The feeder is supplied by substation transformer T1 (10/13.3 MVA, 44–13.8 kV, ONAN/ONAF) through breaker CB-101 (13.8 kV, 600 A) with 50/51 overcurrent protection. The study evaluates the addition of an 850 kVA subdivision load (CR-2026-001) at Bus4, along with evening EV charging peaks and a battery energy storage system (BESS) for peak shaving.

## Results

### Bus Voltages & Short-Circuit Currents

| Bus | Baseline (pu) | After CR-2026-001 (pu) | Drop (pu) | 3-Phase Fault (kA) |
| --- | :---: | :---: | :---: | :---: |
| SourceBus | 0.9995 | 0.9993 | 0.0002 | 83.67 |
| Bus1 | 0.9979 | 0.9968 | 0.0010 | 26.07 |
| Bus2 | 0.9949 | 0.9920 | 0.0029 | 9.91 |
| Bus3 | 0.9926 | 0.9871 | 0.0055 | 5.46 |
| Bus4 | 0.9913 | 0.9822 | 0.0091 | 3.38 |

All bus voltages remain within the 0.95–1.05 pu operating limit after adding CR-2026-001.

### Line Thermal Loading (Post-CR-2026-001)

| Line | Current (A) | Limit (A) | Loading (%) |
| --- | :---: | :---: | :---: |
| Line_Sub_B1 | 111.80 | 300.0 | 37.3% |
| Line_B1_B2 | 94.14 | 250.0 | 37.7% |
| Line_B2_B3 | 69.72 | 200.0 | 34.9% |
| Line_B3_B4 | 49.65 | 200.0 | 24.8% |

### 24-Hour EV & BESS Impact at Bus4

Without EV charging, the minimum voltage at Bus4 is 0.9822 pu. Adding an evening EV charging peak pulls it down to 0.9699 pu (still above 0.95 pu). Dispatching the BESS for peak shaving brings the minimum back up to 0.9745 pu.

### Fault Study Validation

To double-check the OpenDSS model, the 3-phase fault current at Bus4 was calculated by hand using the source impedance (R = 0.0231 Ω, X = 0.0924 Ω) and total line impedance (R = 1.4450 Ω, X = 1.7540 Ω), giving |Z_th| = 2.3589 Ω.

- Hand calculation: 3,377.6 A
- OpenDSS result: 3,377.6 A (0.00% difference)

## Plots

![Voltage Profile](results/voltage_profile.png)

![24-Hour EV and BESS Profile](results/ev_bess_24hr_profile.png)

## Running the Scripts

```bash
pip install -r requirements.txt
python scripts/setup_db.py
python scripts/run_baseline.py
python scripts/run_cr_impact.py
python scripts/run_24hr_ev_bess.py
python scripts/run_short_circuit.py

