"""Read-only host self-test, no vehicle commands."""
import os
import platform
import struct
import sys
from .j2534 import registered_drivers
from .advanced import system_capabilities

def check_environment():
    arch=struct.calcsize("P")*8
    drivers=registered_drivers()
    return {
        "platform":platform.platform(),
        "python":sys.version.split()[0],
        "process_bits":arch,
        "j2534_drivers":[{"name":name,"path":path,"exists":os.path.isfile(path)} for name,path in drivers],
        "scanmatik_detected":any("scanmatik" in (name+" "+path).lower() for name,path in drivers),
        "capabilities":system_capabilities(),
        "notice":"USB ulanishi va avtomobil protokoli bu kompyuter tekshiruvi bilan tasdiqlanmaydi."
    }
