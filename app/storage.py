"""SQLite history in the local user's application data directory."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime

def data_dir():
    if os.name=='nt':
        base=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))
    else:
        base=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local'/'share')))
    return base/'ChevroletDiagnosticPro'

def init_db(path=None):
    db=Path(path) if path else data_dir()/'service.sqlite3'
    db.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute('''CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, model TEXT NOT NULL, year INTEGER NOT NULL,
            vin TEXT, mode TEXT NOT NULL, dtcs TEXT NOT NULL, note TEXT NOT NULL
        )''')
    return db

def record_session(model,year,mode,dtcs,vin='',note='',path=None):
    if not 2013 <= int(year) <= 2026:
        raise ValueError('Yil 2013–2026 oralig‘ida bo‘lishi kerak')
    vin=vin.strip().upper()
    if vin and (len(vin)!=17 or any(c in 'IOQ' or not c.isalnum() for c in vin)):
        raise ValueError('VIN 17 ta belgi bo‘lishi kerak, I/O/Q kiritilmaydi')
    db=init_db(path)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute('INSERT INTO sessions(ts,model,year,vin,mode,dtcs,note) VALUES(?,?,?,?,?,?,?)',
                    (datetime.now().isoformat(timespec='seconds'),model,int(year),vin,mode,
                    ','.join(dtcs),note))
    return db

def get_sessions(limit=100,path=None):
    db=init_db(path)
    with closing(sqlite3.connect(db)) as con, con:
        return con.execute('SELECT ts,model,year,vin,mode,dtcs,note FROM sessions ORDER BY id DESC LIMIT ?',
            (max(1,min(int(limit),1000)),)).fetchall()
