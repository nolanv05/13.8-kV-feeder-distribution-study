import math
import sqlite3
import opendssdirect as dss

# Section 1. Load feeder lines from SQLite
conn = sqlite3.connect("feeder_model.db")
cursor = conn.cursor()
cursor.execute("SELECT * FROM lines")
lines = cursor.fetchall()
conn.close()

# Section 2. Build the 13.8 kV feeder in OpenDSS
dss.Text.Command("Clear")
dss.Text.Command("New Circuit.BaseLineFeeder basekv=13.8 pu=1.00 phases=3 bus1=SourceBus")

total_r = 0.0
total_x = 0.0

for line in lines:
	line_name, bus1, bus2, phases, length_km, r1, x1, ampacity = line
	dss.Text.Command(
		f"New Line.{line_name} bus1={bus1} bus2={bus2} phases={phases} "
		f"Length={length_km} units=km r1={r1} x1={x1} normamps={ampacity}"
	)
	total_r += r1 * length_km
	total_x += x1 * length_km

dss.Text.Command("Set Voltagebases=[13.8]")
dss.Text.Command("Calcvoltagebases")

# Secion 3. Run OpenDSS Fault Study (3-phase bolted fault at every bus)
dss.Text.Command("Solve mode=faultstudy")

buses = ["SourceBus", "Bus1", "Bus2", "Bus3", "Bus4"]
print("- 3-Phase Short-Circuit Study (OpenDSS) -")
print(f"{'Bus':10s} | {'3-Phase Isc (A)':15s}")
print("-" * 30)

dss_isc_bus4 = 0.0
for bus in buses:
	dss.Circuit.SetActiveBus(bus)
	# Isc() returns a list of complex fault currents; index [0] is the 3-phase fault (A)
	isc_vec = dss.Bus.Isc()
	isc_3ph = math.sqrt(isc_vec[0]**2 + isc_vec[1]**2)
	print(f"{bus:10s} | {isc_3ph:15.1f}")
	if bus == "Bus4":
		dss_isc_bus4 = isc_3ph


# Section 4. Analytical Hand Calculation at Bus4 (Including Source Impedance)
v_ll = 13800.0

# Get exact source impedance magnitude from SourceBus fault current
dss.Circuit.SetActiveBus("SourceBus")
isc_src_vec = dss.Bus.Isc()
isc_source = math.sqrt(isc_src_vec[0]**2 + isc_src_vec[1]**2)
z_source_mag = v_ll / (math.sqrt(3) * isc_source)

# OpenDSS default Vsource X/R ratio is 4.0
xr_ratio = 4.0
r_source = z_source_mag / math.sqrt(1 + xr_ratio**2)
x_source = r_source * xr_ratio

# Total Thevenin impedance (Source + Lines)
r_thevenin = r_source + total_r
x_thevenin = x_source + total_x
z_thevenin = math.sqrt(r_thevenin**2 + x_thevenin**2)

hand_isc_bus4 = v_ll / (math.sqrt(3) * z_thevenin)
pct_diff = abs(dss_isc_bus4 - hand_isc_bus4) / hand_isc_bus4 * 100

print("\n- Analytical Validation @ Bus4 (with Source Z) -")
print(f"Source Z (mag)  : {z_source_mag:.4f} ohms (R={r_source:.4f}, X={x_source:.4f})")
print(f"Total Line Z    : R={total_r:.4f} ohms, X={total_x:.4f} ohms")
print(f"Total |Z_th|    : {z_thevenin:.4f} ohms")
print(f"Hand Calc Isc   : {hand_isc_bus4:.1f} A")
print(f"OpenDSS Isc     : {dss_isc_bus4:.1f} A")
print(f"Difference      : {pct_diff:.2f}%")

