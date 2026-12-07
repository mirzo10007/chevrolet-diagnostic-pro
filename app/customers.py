"""Local SQLite customer/vehicle and service visit management."""
import sqlite3
from contextlib import closing
from datetime import datetime
from .storage import init_db

def _open(path=None):
    db=init_db(path)
    conn=sqlite3.connect(db)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS customers(
      id INTEGER PRIMARY KEY,
      name TEXT NOT NULL,
      phone TEXT NOT NULL DEFAULT '',
      created TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS vehicles(
      id INTEGER PRIMARY KEY,
      customer_id INTEGER NOT NULL REFERENCES customers(id),
      vin TEXT NOT NULL DEFAULT '',
      plate TEXT NOT NULL DEFAULT '',
      model TEXT NOT NULL,
      year INTEGER NOT NULL,
      UNIQUE(customer_id,vin,plate)
    );
    CREATE TABLE IF NOT EXISTS visits(
      id INTEGER PRIMARY KEY,
      vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
      ts TEXT NOT NULL,
      mileage_km INTEGER,
      phase TEXT NOT NULL,
      dtcs TEXT NOT NULL,
      note TEXT NOT NULL,
      source TEXT NOT NULL
    );
    """)
    conn.commit()
    return conn

def add_visit(name, model, year, vin="", plate="", phone="", mileage_km=None,
              dtcs=(), phase="before", note="", source="MANUAL", path=None):
    name=name.strip()
    if not name or len(name)>150:raise ValueError("Mijoz ismi kiritilishi kerak (150 belgigacha)")
    vin=vin.upper().strip()
    if vin and (len(vin)!=17 or not vin.isalnum() or set(vin)&set("IOQ")):
        raise ValueError("VIN 17 ta belgi bo‘lishi va I/O/Q qatnashmasligi kerak")
    year=int(year)
    if not 2013<=year<=2026:raise ValueError("Yil 2013–2026 oralig‘ida bo‘lishi kerak")
    if mileage_km not in (None,""):
        mileage_km=int(mileage_km)
        if not 0<=mileage_km<=2_000_000:raise ValueError("Yurgan masofa noto‘g‘ri")
    else:mileage_km=None
    if phase not in ("before","after"):raise ValueError("Noto‘g‘ri tashrif bosqichi")
    with closing(_open(path)) as con, con:
        row=con.execute("SELECT id FROM customers WHERE name=? AND phone=?",(name,phone.strip())).fetchone()
        if row:customer_id=row[0]
        else:customer_id=con.execute(
            "INSERT INTO customers(name,phone,created) VALUES(?,?,?)",
            (name,phone.strip(),datetime.now().isoformat(timespec="seconds"))).lastrowid
        row=con.execute(
            "SELECT id FROM vehicles WHERE customer_id=? AND vin=? AND plate=? AND model=? AND year=?",
            (customer_id,vin,plate.upper().strip(),model,year)).fetchone()
        if row:vehicle_id=row[0]
        else:vehicle_id=con.execute(
            "INSERT INTO vehicles(customer_id,vin,plate,model,year) VALUES(?,?,?,?,?)",
            (customer_id,vin,plate.upper().strip(),model,year)).lastrowid
        return con.execute(
            "INSERT INTO visits(vehicle_id,ts,mileage_km,phase,dtcs,note,source) VALUES(?,?,?,?,?,?,?)",
            (vehicle_id,datetime.now().isoformat(timespec="seconds"),mileage_km,phase,
             ",".join(sorted(set(dtcs))),note,source)).lastrowid

def list_visits(limit=100,path=None):
    with closing(_open(path)) as con:
        return con.execute("""
          SELECT visits.id, visits.ts, customers.name, vehicles.model, vehicles.year,
                 vehicles.vin, vehicles.plate, visits.mileage_km,
                 visits.phase, visits.dtcs, visits.note, visits.source
          FROM visits JOIN vehicles ON vehicles.id=visits.vehicle_id
          JOIN customers ON customers.id=vehicles.customer_id
          ORDER BY visits.id DESC LIMIT ?
        """,(max(1,min(int(limit),1000)),)).fetchall()
