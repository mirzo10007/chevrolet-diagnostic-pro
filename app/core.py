"""Offline standard OBD-II read-only logic and demo simulator."""
import math
import time

MODELS = ('Cobalt', 'Gentra', 'Spark', 'Lacetti')
PIDS = {
    'rpm': (0x0C, 'RPM', 'rpm'),
    'coolant': (0x05, 'Antifriz', '°C'),
    'speed': (0x0D, 'Tezlik', 'km/h'),
    'map': (0x0B, 'MAP', 'kPa'),
    'throttle': (0x11, 'Drossel', '%'),
    'iat': (0x0F, 'Havo harorati', '°C'),
    'load': (0x04, 'Dvigatel yuklamasi', '%'),
    'stft': (0x06, 'Qisqa fuel trim', '%'),
    'voltage': (0x42, 'ECU kuchlanishi', 'V')
}
DTC_DESCRIPTIONS = {
    'P0300': "Tasodifiy / ko'p silindrli yonish uzilishi",
    'P0171': "Yonilg'i-havo aralashmasi kambag'al (Bank 1)",
    'P0106': "MAP / barometrik bosim signali diapazoni",
    'P0117': "Sovutish suyuqligi harorati sensori signali past",
    'P0128': "Termostat harorat darajasiga yetmayapti",
    'P0420': "Katalizator samaradorligi past (Bank 1)"
}

class AdapterError(Exception):
    pass

def decode_pid(pid, data):
    d = list(data)
    if pid == 0x0C and len(d) >= 2: return (256*d[0]+d[1])/4
    if pid in (0x05,0x0F) and d: return d[0]-40
    if pid in (0x0D,0x0B) and d: return d[0]
    if pid in (0x11,0x04) and d: return 100*d[0]/255
    if pid == 0x06 and d: return 100*d[0]/128-100
    if pid == 0x42 and len(d) >= 2: return (256*d[0]+d[1])/1000
    return None

def decode_dtcs(data):
    result = []
    d = list(data)
    for i in range(0, len(d)-1, 2):
        a,b = d[i:i+2]
        if a == b == 0: continue
        prefix = ('P','C','B','U')[(a>>6)&3]
        result.append(f'{prefix}{(a>>4)&3}{a&15:X}{b>>4:X}{b&15:X}')
    return result

class Simulator:
    def __init__(self):
        self.started = time.monotonic()
        self.fault = "Yo'q"
        self.load = 24
        self.running = True
    def connect(self): return 'Simulyator ulandi'
    def close(self): pass
    def set_fault(self, value): self.fault = value
    def read(self):
        t = time.monotonic()-self.started
        rpm = 850 + round(self.load*24) + math.sin(t*1.3)*48 if self.running else 0
        coolant = min(91,30+t*.16)+math.sin(t*.1)*.5
        speed = max(0,self.load-35)*1.6 if self.running else 0
        x = {'rpm':rpm,'coolant':coolant,'speed':speed,
             'map':25+self.load*.65,'throttle':5+self.load*.6,
             'iat':28+math.sin(t*.09)*2,'load':self.load,
             'stft':math.sin(t*.7)*4,'voltage':14.1 if self.running else 12.4}
        if self.fault == 'P0117': x['coolant']=-40
        if self.fault == 'P0106': x['map']=101+math.sin(t*3)*12
        if self.fault == 'P0171': x['stft']=22+math.sin(t)*3
        if self.fault == 'P0300': x['rpm']+=math.sin(t*17)*160
        return {k:round(v,1) for k,v in x.items()}
    def dtcs(self): return [] if self.fault == "Yo'q" else [self.fault]
