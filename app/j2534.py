"""Experimental read-only SAE J2534 / ISO15765 OBD-II transport."""
import ctypes as C
import os
import sys
import time
from .core import AdapterError, PIDS, decode_pid, decode_dtcs

ISO15765 = 6
FLOW_CONTROL_FILTER = 3
BAUD = 500000
FRAME_PAD = 0x40

class Msg(C.Structure):
    _fields_ = [
        ('ProtocolID', C.c_uint32), ('RxStatus', C.c_uint32),
        ('TxFlags', C.c_uint32), ('Timestamp', C.c_uint32),
        ('DataSize', C.c_uint32), ('ExtraDataIndex', C.c_uint32),
        ('Data', C.c_ubyte * 4128),
    ]

def registered_drivers():
    if sys.platform != 'win32':
        return []
    import winreg
    found = []
    for base in (r'SOFTWARE\PassThruSupport.04.04',
                 r'SOFTWARE\WOW6432Node\PassThruSupport.04.04'):
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base)
        except OSError:
            continue
        with key:
            for i in range(winreg.QueryInfoKey(key)[0]):
                try:
                    sub = winreg.EnumKey(key, i)
                    with winreg.OpenKey(key, sub) as entry:
                        name = winreg.QueryValueEx(entry, 'Name')[0]
                        dll = winreg.QueryValueEx(entry, 'FunctionLibrary')[0]
                        if os.path.isfile(dll) and (name, dll) not in found:
                            found.append((name, dll))
                except OSError:
                    pass
    return found

def _msg(canid, payload=b'', flags=0):
    message = Msg()
    message.ProtocolID = ISO15765
    message.TxFlags = flags
    data = canid.to_bytes(4, 'big') + bytes(payload)
    message.DataSize = len(data)
    for i, byte in enumerate(data):
        message.Data[i] = byte
    return message

class J2534OBD:
    def __init__(self, path):
        if sys.platform != 'win32':
            raise AdapterError('J2534 faqat Windows uchun.')
        if not os.path.isfile(path):
            raise AdapterError('J2534 DLL topilmadi.')
        try:
            self.dll = C.WinDLL(path)
        except OSError as exc:
            raise AdapterError(f'J2534 DLL yuklanmadi (32/64-bitni tekshiring): {exc}') from exc
        self.device = C.c_uint32()
        self.channel = C.c_uint32()
        self.opened = False
        self.connected = False
        self._bind('PassThruOpen', [C.c_void_p, C.POINTER(C.c_uint32)])
        self._bind('PassThruClose', [C.c_uint32])
        self._bind('PassThruConnect', [C.c_uint32,C.c_uint32,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint32)])
        self._bind('PassThruDisconnect', [C.c_uint32])
        self._bind('PassThruStartMsgFilter',[C.c_uint32,C.c_uint32,C.POINTER(Msg),C.POINTER(Msg),C.POINTER(Msg),C.POINTER(C.c_uint32)])
        self._bind('PassThruWriteMsgs',[C.c_uint32,C.POINTER(Msg),C.POINTER(C.c_uint32),C.c_uint32])
        self._bind('PassThruReadMsgs',[C.c_uint32,C.POINTER(Msg),C.POINTER(C.c_uint32),C.c_uint32])
        self._bind('PassThruGetLastError',[C.c_void_p])
    def _bind(self, name, arguments):
        fn = getattr(self.dll, name)
        fn.argtypes = arguments
        fn.restype = C.c_int32
    def _check(self, rv, step):
        if rv:
            buf = C.create_string_buffer(256)
            try:
                self.dll.PassThruGetLastError(C.cast(buf,C.c_void_p))
                detail = buf.value.decode('ascii','replace')
            except Exception:
                detail = ''
            raise AdapterError(f'{step}: J2534 xato {rv}. {detail}')
    def connect(self):
        try:
            self._check(self.dll.PassThruOpen(None,C.byref(self.device)), 'PassThruOpen')
            self.opened = True
            self._check(self.dll.PassThruConnect(self.device.value,ISO15765,0,BAUD,C.byref(self.channel)), 'PassThruConnect')
            self.connected = True
            filters = 0
            for rxid in range(0x7E8,0x7F0):
                mask = _msg(0xFFFFFFFF)
                pattern = _msg(rxid)
                flow = _msg(rxid-8)
                fid = C.c_uint32()
                rv = self.dll.PassThruStartMsgFilter(self.channel.value,FLOW_CONTROL_FILTER,
                    C.byref(mask),C.byref(pattern),C.byref(flow),C.byref(fid))
                if rv == 0:
                    filters += 1
                elif rxid == 0x7E8:
                    self._check(rv, 'FLOW_CONTROL_FILTER')
            if not filters:
                raise AdapterError('ISO15765 filtr o‘rnatilmadi')
            return f'J2534 ulandi (ISO15765, 11-bit, 500 kbit/s, {filters} filtr)'
        except Exception:
            self.close()
            raise
    def close(self):
        if self.connected:
            try:
                self.dll.PassThruDisconnect(self.channel.value)
            except Exception:
                pass
            self.connected = False
        if self.opened:
            try:
                self.dll.PassThruClose(self.device.value)
            except Exception:
                pass
            self.opened = False
    def query(self, mode, pid=None, timeout=1.4, frame=0):
        """Whitelisted read-only SAE OBD modes, response from physical ECU 7E8..7EF."""
        if mode not in (0x01,0x02,0x03,0x07,0x09,0x0A):
            raise AdapterError('Faqat OBD faqat-o‘qish rejimlari ruxsat etilgan.')
        valid_pids=[0,0x20,0x40]+[p[0] for p in PIDS.values()]
        if mode in (1,2) and pid not in valid_pids:
            raise AdapterError('PID ruxsat etilmagan.')
        if mode==9 and pid not in (0x02,0x04):
            raise AdapterError('Mode 09: faqat VIN yoki calibration ID.')
        if mode in (3,7,10) and pid is not None:
            raise AdapterError('DTC rejimida PID bo‘lmasligi kerak.')
        if mode == 2 and frame != 0:
            raise AdapterError('Hozircha faqat 0-frame.')
        payload=bytes([mode]+([] if pid is None else [pid])+
                      ([frame] if mode==2 else []))
        tx=_msg(0x7E0,payload,FRAME_PAD)
        cnt=C.c_uint32(1)
        self._check(self.dll.PassThruWriteMsgs(self.channel.value,C.byref(tx),C.byref(cnt),1000),'WriteMsgs')
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            rx=Msg()
            nr=C.c_uint32(1)
            rv=self.dll.PassThruReadMsgs(self.channel.value,C.byref(rx),C.byref(nr),125)
            if rv or not nr.value or rx.DataSize<5:
                continue
            canid=int.from_bytes(bytes(rx.Data[:4]),'big')
            if not 0x7E8<=canid<=0x7EF:
                continue
            content=bytes(rx.Data[4:rx.DataSize])
            if not content or content[0] != mode+0x40:
                continue
            if pid is not None and (len(content)<2 or content[1]!=pid):
                continue
            if mode==2 and (len(content)<3 or content[2]!=frame):
                continue
            if mode in (3,7,10):
                # SAE DTC response uses a count before 2-byte codes.
                return content[2:] if len(content)>1 else b''
            if mode==2:return content[3:]
            return content[2:]
        return None

    def dtc_status(self):
        results={}
        for mode,label in ((3,'stored'),(7,'pending'),(10,'permanent')):
            payload=self.query(mode,None,timeout=1.5)
            results[label]={"status":"no_response","codes":[]} if payload is None else {
                "status":"responded","codes":decode_dtcs(payload)}
        return results

    def freeze_frame(self):
        """Mode 02 frame 0, with a no-response distinction."""
        out={}
        for key,(pid,_,_) in PIDS.items():
            payload=self.query(2,pid,timeout=.5,frame=0)
            out[key]=None if payload is None else decode_pid(pid,payload)
        return out

    def identity(self):
        """SAE Mode09; returned calibration bytes are not interpreted as BCM identity."""
        from .advanced import decode_vin_payload
        vraw=self.query(9,0x02,timeout=2.5)
        craw=self.query(9,0x04,timeout=2.5)
        decoded = decode_vin_payload(vraw)
        return {
            "vin": decoded,
            "vin_status": ("no_response" if vraw is None else
                           "invalid_or_incomplete_response" if decoded is None else
                           "obd_mode09_read_unverified"),
            "vin_source": "read_only_obd_mode09_pid02",
            "calibration_raw_hex":None if craw is None else craw.hex(),
            "calibration_status":"no_response" if craw is None else "raw_unverified",
            "notice":"OBD Mode 09 VIN hujjatdagi VIN yoki boshqa ECU identifikatsiyasi emas. "
                     "Kuzovdagi VIN bilan mustaqil solishtiring. Kalibrovka baytlari hali tasdiqlanmagan."
        }
    def read(self):
        result = {}
        for name,(pid,_,_) in PIDS.items():
            try:
                data = self.query(1,pid,timeout=.35)
                result[name] = None if data is None else decode_pid(pid,data)
            except AdapterError:
                result[name] = None
        return result
    def dtcs(self):
        try:
            data = self.query(3,None,timeout=1.4)
            return [] if data is None else decode_dtcs(data)
        except AdapterError:
            return []
