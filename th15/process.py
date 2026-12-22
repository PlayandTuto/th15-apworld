"""Windows process access through kernel32 only (no extra packages)."""
import ctypes


class Process:
    def __init__(self, pid):
        from ctypes import wintypes as w
        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        size_p = ctypes.POINTER(ctypes.c_size_t)
        k.OpenProcess.restype = w.HANDLE
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.ReadProcessMemory.restype = k.WriteProcessMemory.restype = w.BOOL
        k.ReadProcessMemory.argtypes = [w.HANDLE, w.LPCVOID, w.LPVOID, ctypes.c_size_t, size_p]
        k.WriteProcessMemory.argtypes = [w.HANDLE, w.LPVOID, w.LPCVOID, ctypes.c_size_t, size_p]
        k.VirtualProtectEx.restype = w.BOOL
        k.VirtualProtectEx.argtypes = [w.HANDLE, w.LPVOID, ctypes.c_size_t, w.DWORD,
                                       ctypes.POINTER(w.DWORD)]
        k.FlushInstructionCache.argtypes = [w.HANDLE, w.LPCVOID, ctypes.c_size_t]
        k.CloseHandle.argtypes = [w.HANDLE]
        self.dword = w.DWORD
        # VM_OPERATION | VM_READ | VM_WRITE | QUERY_LIMITED_INFORMATION
        self.h = k.OpenProcess(0x8 | 0x10 | 0x20 | 0x1000, False, pid)
        if not self.h:
            raise PermissionError("cannot open th15.exe")

    def read(self, addr, size):
        buf, n = ctypes.create_string_buffer(size), ctypes.c_size_t()
        if not self.k.ReadProcessMemory(self.h, addr, buf, size, ctypes.byref(n)) or n.value != size:
            raise OSError(f"read 0x{addr:X}")
        return buf.raw

    def write(self, addr, data):
        n, old = ctypes.c_size_t(), self.dword()
        code = 0x401000 <= addr < 0x4BE000
        if code and not self.k.VirtualProtectEx(self.h, addr, len(data), 0x40, ctypes.byref(old)):
            raise OSError(f"protect 0x{addr:X}")
        ok = self.k.WriteProcessMemory(self.h, addr, data, len(data), ctypes.byref(n))
        if code:
            self.k.VirtualProtectEx(self.h, addr, len(data), old.value, ctypes.byref(old))
            self.k.FlushInstructionCache(self.h, addr, len(data))
        if not ok or n.value != len(data):
            raise OSError(f"write 0x{addr:X}")

    def close(self):
        self.k.CloseHandle(self.h)


def find_pid(exe="th15.exe"):
    from ctypes import wintypes as w

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("pid", w.DWORD),
                    ("heap", ctypes.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                    ("parent", w.DWORD), ("pri", ctypes.c_long), ("flags", w.DWORD),
                    ("name", ctypes.c_wchar * 260)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    for f in (k.Process32FirstW, k.Process32NextW):
        f.restype, f.argtypes = w.BOOL, [w.HANDLE, ctypes.POINTER(Entry)]
    k.CloseHandle.argtypes = [w.HANDLE]
    snap, e = k.CreateToolhelp32Snapshot(2, 0), Entry()
    e.dwSize = ctypes.sizeof(Entry)
    try:
        more = k.Process32FirstW(snap, ctypes.byref(e))
        while more:
            if e.name.lower() == exe:
                return e.pid
            more = k.Process32NextW(snap, ctypes.byref(e))
    finally:
        k.CloseHandle(snap)
    return None
