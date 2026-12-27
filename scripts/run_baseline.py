import sqlite3
import opendssdirect as dss

# Section 1. Connect to SQLite database
conn = sqlite3.connect("feeder_model.db")
cursor = conn.cursor()

# Section 2. Pull all rows from 'lines' and 'loads' using SQL SELECT
cursor.execute("SELECT * FROM lines")
lines = cursor.fetchall()

cursor.execute("SELECT * FROM loads")
loads = cursor.fetchall()

# After obtaining data in Python, close the database
conn.close()

# Section 3. Start afresh 13.8 kV OpenDSS circuit
dss.Text.Command("Clear")
dss.Text.Command("New Circuit.BaseLineFeeder basekv=13.8 pu=1.00 phases=3 bus1=SourceBus")

# Section 4. Loop through very line from SQL and build it in OpenDSS
for line in lines:
	line_name, bus1, bus2, phases, length_km, r1, x1, ampacity = line
	dss.Text.Command(
		f"New Line.{line_name} bus1={bus1} bus2={bus2} phases={phases} "
		f"Length={length_km} units=km r1={r1} x1={x1} normamps={ampacity}"
	)

# Section 5. Loop through every load from SQL and build it in OpenDSS
for load in loads:
	load_name, bus, phases, kv, kw, pf, phase_conn = load
	dss.Text.Command(
		f"New Load.{load_name} bus1={bus}.{phase_conn} phases={phases} "
		f"kv={kv} kw={kw} pf={pf}"
	)

# Section 6. Set base voltage and solve the power flow
dss.Text.Command("Set Voltagebases=[13.8]")
dss.Text.Command("Calcvoltagebases")
dss.Text.Command("Solve")

# Section 7. Print the per-unit voltage at every bus
print("- Baseline Feeder Voltage (Before 850 kVA Subdivision) -")
for bus in ["SourceBus", "Bus1", "Bus2", "Bus3", "Bus4"]:
	dss.Circuit.SetActiveBus(bus)
	pu_v = dss.Bus.puVmagAngle()[0]
	status = "OK" if 0.95 <= pu_v <= 1.05 else "VIOLATION!" 
	print(f"{bus:10s}: {pu_v:.4f} p.u. [{status}]") 












