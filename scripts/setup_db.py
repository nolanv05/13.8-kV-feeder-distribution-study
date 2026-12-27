import sqlite3

# Section 1. Create a database file called feeder_model.db inside the folder

# Open the database file or creates it if it doesn't exsit yet
conn = sqlite3.connect("feeder_model.db")
cursor = conn.cursor()

# Section 2. Wipe old tables if re-running this script
# DROP TABLE is to delete the entire table
# IF EXISTS prevents an error the very first time running the script to get a fresh and clean database
cursor.execute("DROP TABLE IF EXISTS lines")
cursor.execute("DROP TABLE IF EXISTS loads")
cursor.execute("DROP TABLE IF EXISTS change_requests")

# Section 3. Create the 'lines' table (wires connecting buses together)
cursor.execute("""
CREATE TABLE lines (
	-- unique column, no two rows have the same line_name
	line_name TEXT PRIMARY KEY,
	bus1 TEXT,
	bus2 TEXT,
	phases INTEGER,
	length_km REAL,
	r1_ohm_per_km REAL,
	x1_ohm_per_km REAL,
	ampacity_amps REAL
)
""") 

# Section 4. Create the 'loads' table (neighborhoods & customers)
cursor.execute("""
CREATE TABLE loads (
	load_name TEXT PRIMARY KEY,
	bus TEXT,
	phases INTEGER,
	kv REAL,
	kw REAL,
	pf REAL,
	phase_conn TEXT
)
""")


# Section 5. Create the 'change_requests' table (for instance, new projects: the 850 kVA subdivision)
cursor.execute("""
CREATE TABLE change_requests (
	cr_id TEXT PRIMARY KEY,
	description TEXT,
	target_bus TEXT,
	added_kva Real,
	status TEXT
)
""")

# Section 6. Insert a simple 4-bus baseline feeder (Substation -> B1 -> B2 -> B3 -> B4)
lines_data = [
	("Line_Sub_B1", "SourceBus", "Bus1", 3, 0.5, 0.25, 0.35, 300.0),
	("Line_B1_B2", "Bus1", "Bus2", 3, 1.0, 0.30, 0.40, 250.0),
	("Line_B2_B3", "Bus2", "Bus3", 3, 1.2, 0.35, 0.42, 200.0),
	("Line_B3_B4", "Bus3", "Bus4", 3, 1.5, 0.40, 0.45, 200.0),
]
cursor.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?)", lines_data)

loads_data = [
	("Load_B1", "Bus1", 3, 13.8, 400.0, 0.95, "1.2.3"),
	("Load_B2", "Bus2", 3, 13.8, 550.0, 0.95, "1.2.3"),
	("Load_B3", "Bus3", 3, 13.8, 450.0, 0.95, "1.2.3"),
	("Load_B4", "Bus4", 3, 13.8, 300.0, 0.95, "1.2.3"),
]
cursor.executemany("INSERT INTO loads VALUES (?, ?, ?, ?, ?, ?, ?)", loads_data)

# Section 7. Log the pending 850 kVA subdivision request at the end of the feeder (Bus4)
cr_data = [
	("CR-2026-001", "New 850 kVA Residential Subdivision + EV Charging", "Bus4", 850.0, "PENDING") 
]
cursor.executemany("INSERT INTO change_requests VALUES (?, ?, ?, ?, ?)", cr_data)

conn.commit()
conn.close()
print("Success! Created feeder_model.db with lines, loads, and change_requests tables.")
















	

