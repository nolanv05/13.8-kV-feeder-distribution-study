import sqlite3
import opendssdirect as dss

# 1. Open feeder_model.db and grab lines, loads, and pending change requests
conn = sqlite3.connect("feeder_model.db")
cursor = conn.cursor()

cursor.execute("SELECT * FROM lines")
lines = cursor.fetchall()

cursor.execute("SELECT * FROM loads")
loads = cursor.fetchall()

# WHERE filters SQL so it only grabs rows marked 'PENDING'
cursor.execute("SELECT * FROM change_requests WHERE status = 'PENDING'")
pending_crs = cursor.fetchall()

conn.close()

# 2. Helper function to build and solve the base 13.8 kV circuit
def build_baseline(): 
	dss.Text.Command("Clear")
	dss.Text.Command("New Circuit.BaseLineFeeder basekv=13.8 pu=1.00 phases=3 bus1=SourceBus")

	for line in lines:
		line_name, bus1, bus2, phases, length_km, r1, x1, ampacity = line
		dss.Text.Command(
			f"New Line.{line_name} bus1={bus1} bus2={bus2} phases={phases} "
			f"Length={length_km} units=km r1={r1} x1={x1} normamps={ampacity}"
		)

	for load in loads: 
		load_name, bus, phases, kv, kw, pf, phase_conn = load
		dss.Text.Command(
			f"New Load.{load_name} bus1={bus}.{phase_conn} phases={phases} "
			f"kv={kv} kw={kw} pf={pf}"
		)
	dss.Text.Command("Set Voltagebases=[13.8]")
	dss.Text.Command("Calcvoltagebases")

# 3. Run the BEFORE case (Baseline)
build_baseline()
dss.Text.Command("Solve")

buses = ["SourceBus", "Bus1", "Bus2", "Bus3", "Bus4"]
before_v = {}
for bus in buses:
	dss.Circuit.SetActiveBus(bus)
	before_v[bus] = dss.Bus.puVmagAngle()[0]

# 4. Run the AFTER case (Baseline + 850 kVA Subdivision from SQL)
build_baseline()
for cr in pending_crs:
	cr_id, desc, target_bus, added_kva, status = cr
	# Convert kVA to kW assuming 0.95 power factor (kW = kVA * PF)
	added_kw = added_kva * 0.95
	dss.Text.Command(
		f"New Load.{cr_id} bus1={target_bus}.1.2.3 phases=3 "
		f"kv=13.8 kw={added_kw} pf=0.95"
	)
dss.Text.Command("Solve")

after_v = {}
for bus in buses:
	dss.Circuit.SetActiveBus(bus)
	after_v[bus] = dss.Bus.puVmagAngle()[0]

# 5. Print Before vs After side by side
print("- Feeder Voltage Impact: CR-2026-001 (850 kVA Subdivision @ Bus4) -")
print(f"{'Bus':10s} | {'Before (p.u.)':14s} | {'After (p.u.)':14s} | {'Drop':8s} | Status")
print("-" * 68)
for bus in buses:
	b = before_v[bus]
	a = after_v[bus]
	drop = b - a
	status = "OK" if 0.95 <= a <= 1.05 else "VIOLATION!"
	print(f"{bus:10s} | {b:<14.4f} | {a:<14.4f} | {drop:<8.4f} | [{status}]")

# 6. Check thermal loading (Line Current vs. Rated Ampacity)
print("\n- Line Thermal Loading (After CR-2026-001 @ Bus4) -")
print(f"{'Line':14s} | {'Current (A)':12s} | {'Limit (A)':10s} | {'Loading (%)':12s} | Status")
print("-" * 68)

for line in lines:
	line_name, bus1, bus2, phases, length_km, r1, x1, ampacity = line
	# Select this specific line in OpenDSS
	dss.Circuit.SetActiveElement(f"Line.{line_name}")
	# Obtain Phase A current magnitude in Amps (first number of CurrentMagAng)
	amps = dss.CktElement.CurrentsMagAng()[0]
	loading_pct = (amps / ampacity) * 100
	status = "OK" if loading_pct <= 100.0 else "OVERLOAD!"
	print(f"{line_name:14s} | {amps:<12.2f} | {ampacity:<10.1f} | {loading_pct:<12.1f} | [{status}]")


import matplotlib.pyplot as plt

# 7. Plot Before vs. After Voltage Profile
before_list = [before_v[bus] for bus in buses]
after_list = [after_v[bus] for bus in buses]

plt.figure(figsize=(8, 4.5))
plt.plot(buses, before_list, marker="o", label="Baseline (Before CR-2026-001)")
plt.plot(buses, after_list, marker="s", label="With 850 kVA Subdivision (After)")
plt.axhline(0.95, color="red", linestyle="--", label="Min Voltage Limit (0.95 p.u.)")

plt.title("13.8 kV Feeder Voltage Profile: Before vs. After CR-2026-001")
plt.xlabel("Bus")
plt.ylabel("Voltage (p.u.)")
plt.ylim(0.93, 1.01)
plt.grid(True, linestyle=":")
plt.legend()
plt.tight_layout()
plt.savefig("voltage_profile.png", dpi=150)
plt.show()













