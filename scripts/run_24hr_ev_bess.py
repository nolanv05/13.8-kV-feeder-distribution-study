# BESS - Battery Energy Storage System
import sqlite3
import opendssdirect as dss
import matplotlib.pyplot as plt

# Section 1. Load feeder topology and pending CR from SQLite
conn = sqlite3.connect("feeder_model.db")
cursor = conn.cursor()

cursor.execute("SELECT * FROM lines")
lines = cursor.fetchall()

cursor.execute("SELECT * FROM loads")
loads = cursor.fetchall()

cursor.execute("SELECT * FROM change_requests WHERE status = 'PENDING'")
pending_crs = cursor.fetchall()
conn.close()

# Section 2. 24-hour multipliers (Hour 0 = midnight ... Hour 23 = 11 PM)
# Base load follows a typical residential daily curve
base_mult = [
	0.55, 0.50, 0.48, 0.48, 0.52, 0.60,
	0.72, 0.85, 0.88, 0.82, 0.78, 0.76,
	0.78, 0.80, 0.82, 0.88, 0.95, 1.00,
	1.00, 0.96, 0.90, 0.80, 0.68, 0.60
]

# EV charging kW at Bus4 (spiking 5 PM - 10 PM)
ev_kw_profile = [
	150, 100, 50, 50, 50, 80,
	120, 150, 100, 80, 80, 100,
	120, 150, 200, 350, 600, 950,
	1200, 1150, 900, 550, 300, 200
]

# BESS dispatch kW at Bus4 (negative kW = discharging into the grid)
bess_kw_profile = [
	0, 0, 0, 0, 0, 0,
	0, 0, 0, 0, 0, 0,
	0, 0, 0, 0, 0, -400,
	-550, -500, -350, 0, 0, 0
]

# Helper function to solve one hour and return Bus4 voltage (p.u.)
def solve_hour(hour, include_ev=False, include_bess=False):
	dss.Text.Command("Clear")
	dss.Text.Command("New Circuit.BaseLineFeeder basekv=13.8 pu=1.00 phases=3 bus1=SourceBus")

	for line in lines:
		line_name, bus1, bus2, phases, length_km, r1, x1, ampacity = line
		dss.Text.Command(
			f"New Line.{line_name} bus1={bus1} bus2={bus2} phases={phases} "
			f"Length={length_km} units=km r1={r1} x1={x1} normamps={ampacity}"
		)

	m = base_mult[hour]
	for load in loads:
		load_name, bus, phases, kv, kw, pf, phase_conn = load
		dss.Text.Command(
			f"New Load.{load_name} bus1={bus}.{phase_conn} phases={phases} "
			f"kv={kv} kw={kw * m} pf={pf}"
		)

	# Add CR-2026-001 (850 kVA subdivision) scaled by hourly demand
	for cr in pending_crs:
		cr_id, desc, target_bus, added_kva, status = cr
		added_kw = added_kva * 0.95 * m
		dss.Text.Command(
			f"New Load.{cr_id} bus1={target_bus}.1.2.3 phases=3 "
			f"kv=13.8 kw={added_kw} pf=0.95"
		)

	# Optional EV charging load at Bus4
	if include_ev:
		dss.Text.Command(
			f"New Load.EV_Cluster bus1=Bus4.1.2.3 phases=3 "
			f"kv=13.8 kw={ev_kw_profile[hour]} pf=0.98"
		)

	# Optional BESS peak-shaving injection at Bus4
	if include_bess and bess_kw_profile[hour] != 0:
		dss.Text.Command(
			f"New Load.BESS_Unit bus1=Bus4.1.2.3 phases=3 "
			f"kv=13.8 kw={bess_kw_profile[hour]} pf=1.0"
		)

	dss.Text.Command("Set Voltagebases=[13.8]")
	dss.Text.Command("Calcvoltagebases")
	dss.Text.Command("Solve")

	dss.Circuit.SetActiveBus("Bus4")
	return dss.Bus.puVmagAngle()[0]

# Section 3. Run all 24 hours for the three scenarios
hours = list(range(24))
v_base = []
v_ev = []
v_bess = []

for h in hours:
	v_base.append(solve_hour(h, include_ev=False, include_bess=False))
	v_ev.append(solve_hour(h, include_ev=True, include_bess=False))
	v_bess.append(solve_hour(h, include_ev=True, include_bess=True))

# Section 4. Print peak-hour summary (6 PM = Hour 18) and violation count
violations_ev = sum(1 for v in v_ev if v < 0.95)
violations_bess = sum(1 for v in v_bess if v < 0.95)

print("- 24-Hour Bus4 Summary (CR-2026-001 + EV Peak vs. BESS) -")
print(f"Min Voltage (No EV)     : {min(v_base):.4f} p.u.")
print(f"Min Voltage (With EV)   : {min(v_ev):.4f} p.u. | Hours < 0.95: {violations_ev}")
print(f"Min Voltage (EV + BESS) : {min(v_bess):.4f} p.u. | Hours < 0.95: {violations_bess}")

# Section 5. Plot 24-hour comparison
plt.figure(figsize=(9, 4.8))
plt.plot(hours, v_base, marker="o", label="CR-2026-001 Baseline (No EV)")
plt.plot(hours, v_ev, marker="s", label="With EV Charging Peak")
plt.plot(hours, v_bess, marker="^", label="With EV + BESS Peak Shaving")
plt.axhline(0.95, color="red", linestyle="--", label="Min Voltage Limit (0.95 p.u.)")

plt.title("24-Hour Bus4 Voltage Profile: EV Peak vs BESS Peak Shaving")
plt.xlabel("Hour of Day (0 = Midnight, 18 = 6 PM)")
plt.ylabel("Voltage at Bus4 (p.u.)")
plt.xticks(range(0, 24, 2))
plt.grid(True, linestyle=":")
plt.legend()
plt.tight_layout()
plt.savefig("ev_bess_24hr_profile.png", dpi=150)
plt.show()








