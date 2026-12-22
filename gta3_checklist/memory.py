"""Lecture en direct de la mémoire de gta3.exe (lecture seule).

Adresses connues (1.1 Rockstar Launcher, 1.0) essayées en premier ; sinon les structures sont retrouvées
en balayant l'image de l'exécutable, puis mémorisées par build dans
%APPDATA%/GTA3_Checklist/addresses.json.
"""

import ctypes
import ctypes.wintypes as wt
import math
import struct
import time
from pathlib import Path

from . import gamefiles
from .model import (MODEL_PACKAGE, MODEL_RAMPAGE, NUM_STATS, STAT_AMBULANCE_LEVEL,
                    STAT_PROGRESS_MADE, STAT_TOTAL_PROGRESS, STAT_UNIQUE_JUMPS, Pickup,
                    Snapshot)

PROCESS_NAMES = {"gta3.exe", "gta-3.exe"}

V10 = {
    "script_space": 0x74B248,    # CTheScripts::ScriptSpace (1.0 et 1.1)
}
# CWorld::Players[0] (le 1er champ est le CPed*) : 1.1 (Rockstar Launcher / Steam), puis 1.0
PLAYERS_CANDIDATES = (0x9414A8, 0x9412F0)
# Statistiques (variables CStats séparées) de la 1.1 Rockstar Launcher, relevées
# dans la fonction qui les écrit dans la sauvegarde. Validées par le total = 154.
BUILD_11 = "67d000-3d131204"
STATS_11 = {
    STAT_PROGRESS_MADE: 0x8F63DC,
    STAT_TOTAL_PROGRESS: 0x885ADC,
    STAT_UNIQUE_JUMPS: 0x885B24,
    STAT_AMBULANCE_LEVEL: 0x8F2AB8,
}
NUM_PICKUPS = 336
PICKUP_SIZE = 28
PICKUP_MODELS = {MODEL_PACKAGE, MODEL_RAMPAGE}

k32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
TH32CS_SNAPPROCESS = 0x2
TH32CS_SNAPMODULE = 0x8
TH32CS_SNAPMODULE32 = 0x10
MEM_COMMIT = 0x1000
PAGE_NOACCESS = 0x01
PAGE_GUARD = 0x100
STILL_ACTIVE = 259


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("th32ModuleID", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("GlblcntUsage", wt.DWORD), ("ProccntUsage", wt.DWORD),
                ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", wt.DWORD),
                ("hModule", wt.HMODULE), ("szModule", ctypes.c_wchar * 256),
                ("szExePath", ctypes.c_wchar * 260)]


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
                ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
                ("Protect", wt.DWORD), ("Type", wt.DWORD)]


k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
k32.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.Module32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                  ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MEMORY_BASIC_INFORMATION),
                               ctypes.c_size_t]
k32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
INVALID_HANDLE = wt.HANDLE(-1).value


def find_game_process() -> int | None:
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE:
        return None
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() in PROCESS_NAMES:
                return entry.th32ProcessID
            ok = k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return None


def _main_module(pid: int) -> tuple[int, int, str] | None:
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    if snap == INVALID_HANDLE:
        return None
    try:
        entry = MODULEENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        if k32.Module32FirstW(snap, ctypes.byref(entry)):
            return entry.modBaseAddr, entry.modBaseSize, entry.szExePath
    finally:
        k32.CloseHandle(snap)
    return None


class GameNotRunning(Exception):
    pass


class GameMemory:
    """Connexion à un processus gta3.exe et lecture des structures utiles."""

    def __init__(self, pid: int, main_scm_hint: str | None = None):
        self.pid = pid
        self.handle = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
        if not self.handle:
            raise PermissionError("Impossible d'ouvrir le processus du jeu "
                                  "(lance l'appli avec les mêmes droits que le jeu).")
        mod = None
        for _ in range(20):
            mod = _main_module(pid)
            if mod:
                break
            time.sleep(0.1)
        if not mod:
            self.close()
            raise GameNotRunning("Module principal introuvable")
        self.base, self.size, self.exe_path = mod
        self.game_dir = str(Path(self.exe_path).parent)
        self.build_key = self._build_key()
        self.version = "1.1 (Rockstar Launcher)" if self.build_key == BUILD_11 \
            else "autre version"
        self.addr: dict[str, int] = {}
        self._image: bytes | None = None
        self._last_scan = 0.0
        self._scm = None
        for d in (self.game_dir, main_scm_hint):
            if d and not self._scm:
                self._scm = gamefiles.scm_signature(Path(d) / "data" / "main.scm")
        cache = gamefiles.load_json("addresses.json", {})
        self.addr.update(cache.get(self.build_key, {}))

    # -- Bas niveau ------------------------------------------------------
    def close(self):
        if self.handle:
            k32.CloseHandle(self.handle)
            self.handle = None

    def alive(self) -> bool:
        code = wt.DWORD()
        return bool(self.handle) and k32.GetExitCodeProcess(self.handle, ctypes.byref(code)) \
            and code.value == STILL_ACTIVE

    def read(self, addr: int, size: int) -> bytes | None:
        if addr <= 0 or size <= 0:
            return None
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(got)):
            return None
        return buf.raw[:got.value] if got.value == size else None

    def u32(self, addr: int) -> int | None:
        b = self.read(addr, 4)
        return struct.unpack("<I", b)[0] if b else None

    def i32(self, addr: int) -> int | None:
        b = self.read(addr, 4)
        return struct.unpack("<i", b)[0] if b else None

    def _build_key(self) -> str:
        try:
            with open(self.exe_path, "rb") as f:
                head = f.read(4096)
            pe = struct.unpack_from("<I", head, 0x3C)[0]
            stamp = struct.unpack_from("<I", head, pe + 8)[0]
            return f"{self.size:x}-{stamp:x}"
        except (OSError, struct.error):
            return f"{self.size:x}"

    def _read_image(self) -> bytes:
        """Copie de toute l'image de l'exécutable (sections non lisibles = zéros)."""
        out = bytearray(self.size)
        addr, end = self.base, self.base + self.size
        mbi = MEMORY_BASIC_INFORMATION()
        while addr < end:
            if not k32.VirtualQueryEx(self.handle, ctypes.c_void_p(addr), ctypes.byref(mbi),
                                      ctypes.sizeof(mbi)):
                break
            region_end = min(end, (mbi.BaseAddress or 0) + mbi.RegionSize)
            if mbi.State == MEM_COMMIT and not (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)):
                chunk = self.read(addr, region_end - addr)
                if chunk:
                    out[addr - self.base:region_end - self.base] = chunk
            addr = max(region_end, addr + 0x1000)
        return bytes(out)

    def _in_image(self, p: int) -> bool:
        return self.base <= p < self.base + self.size

    def image(self) -> bytes:
        if self._image is None:
            self._image = self._read_image()
        return self._image

    # -- Recherche des structures ----------------------------------------
    def _save_cache(self):
        cache = gamefiles.load_json("addresses.json", {})
        cache[self.build_key] = self.addr
        gamefiles.save_json("addresses.json", cache)

    def resolve(self, force: bool = False) -> None:
        wanted = ("script_space", "pickups_anchor", "players")
        missing = [k for k in wanted if k not in self.addr]
        if not missing or (not force and time.time() - self._last_scan < 5):
            return
        self._last_scan = time.time()
        changed = False
        for key in missing:
            try:
                value = getattr(self, f"_find_{key}")()
            except (OSError, ValueError, struct.error):
                value = None
            if value:
                self.addr[key] = value
                changed = True
        self._image = None
        if changed:
            self._save_cache()

    def _find_script_space(self) -> int | None:
        if not self._scm:
            return None
        seg2, needle = self._scm
        cand = V10["script_space"]
        if self.read(cand + seg2, len(needle)) == needle:
            return cand
        img = self.image()
        i = img.find(needle)
        while i >= 0:
            ss = self.base + i - seg2
            if self.read(ss, 3) == b"\x02\x00\x01":
                return ss
            i = img.find(needle, i + 1)
        return None

    def _find_pickups_anchor(self) -> int | None:
        """Un paquet ou rampage encore présent, pour situer CPickups::aPickUps."""
        known = gamefiles.load_json("positions.json", {})
        spots = [(MODEL_PACKAGE, p) for p in known.get("packages", [])]
        spots += [(MODEL_RAMPAGE, p) for r in known.get("rampages", []) for p in r]
        img = self.image()
        for model, (x, y, z) in spots:
            needle = struct.pack("<3f", x, y, z)
            i = img.find(needle)
            while i >= 0:
                rec = i - 16
                if rec >= 0 and struct.unpack_from("<h", img, rec + 12)[0] == model \
                        and img[rec] != 0:
                    return self.base + rec
                i = img.find(needle, i + 1)
        return None

    def _ped_pos(self, ped: int):
        raw = self.read(ped, 0x40) if ped else None
        if not raw or not self._in_image(struct.unpack_from("<I", raw, 0)[0]):
            return None                       # 1er champ = vtable dans l'exécutable
        fx, fy = struct.unpack_from("<2f", raw, 0x14)
        x, y, z = struct.unpack_from("<3f", raw, 0x34)
        if not all(math.isfinite(v) for v in (x, y, z, fx, fy)):
            return None
        if not (abs(x) < 2500 and abs(y) < 2500 and -150 < z < 1500):
            return None
        return x, y, z, math.atan2(-fx, fy)

    def _find_players(self) -> int | None:
        for cand in PLAYERS_CANDIDATES:
            ped = self.u32(cand)
            if ped and self._ped_pos(ped):
                return cand
        return None

    # -- Lecture -----------------------------------------------------------
    def global_var(self, var: int) -> int | None:
        ss = self.addr.get("script_space")
        return self.i32(ss + var * 4) if ss else None

    def snapshot(self) -> Snapshot:
        if not self.alive():
            raise GameNotRunning()
        self.resolve()
        snap = Snapshot(source="memory", label=f"Jeu en direct — version {self.version}")
        diag = {"Version": self.version, "Exécutable": self.exe_path, "Build": self.build_key}

        ss = self.addr.get("script_space")
        if ss and self._scm:
            raw = self.read(ss, self._scm[0])
            if raw:
                snap.globals_raw = raw

        anchor = self.addr.get("pickups_anchor")
        if anchor:
            snap.pickups = self._read_pickups(anchor)
            snap.pickups_reliable = snap.pickups is not None

        if self.build_key == BUILD_11 and self.i32(STATS_11[STAT_TOTAL_PROGRESS]) == 154:
            stats: list = [None] * NUM_STATS
            for sid, addr in STATS_11.items():
                stats[sid] = self.i32(addr)
            snap.stats = stats
            diag["stats"] = "adresses 1.1 Rockstar Launcher"

        pl = self.addr.get("players")
        if pl:
            snap.player = self._ped_pos(self.u32(pl) or 0)

        for key, value in self.addr.items():
            diag[key] = f"{value:#x}"
        snap.diagnostics = diag
        return snap

    def _read_pickups(self, anchor: int) -> list[Pickup] | None:
        """Lit une fenêtre couvrant forcément tout le tableau autour de l'ancre."""
        start = max(self.base, anchor - (NUM_PICKUPS - 1) * PICKUP_SIZE)
        count = (anchor - start) // PICKUP_SIZE + NUM_PICKUPS
        raw = self.read(start, count * PICKUP_SIZE)
        if not raw:
            return None
        out = []
        for i in range(count):
            o = i * PICKUP_SIZE
            ptype = raw[o]
            model = struct.unpack_from("<h", raw, o + 12)[0]
            if model not in PICKUP_MODELS or ptype == 0 or ptype > 20 or raw[o + 1] > 1:
                continue
            x, y, z = struct.unpack_from("<3f", raw, o + 16)
            out.append(Pickup(model, ptype, x, y, z))
        return out
