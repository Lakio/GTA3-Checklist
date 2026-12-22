"""Lecture d'une sauvegarde PC (GTA3sf1.b ... GTA3sf8.b).

Format documenté sur https://gtamods.com/wiki/Saves_(GTA_3) : une suite de
blocs, chacun précédé de sa taille. Ordre des blocs utiles :
0 variables simples + scripts, 6 grues, 7 pickups, 17 statistiques.
"""

import struct
from datetime import datetime
from pathlib import Path

from .model import NUM_STATS, Pickup, Snapshot

B_SIMPLE, B_CRANES, B_PICKUPS, B_STATS = 0, 6, 7, 17
NUM_PICKUPS = 336
PICKUP_SIZE = 28


def _split_blocks(data: bytes) -> list[bytes]:
    blocks, o = [], 0
    while o + 4 <= len(data) and len(blocks) < 20:
        size = struct.unpack_from("<I", data, o)[0]
        if size == 0 or o + 4 + size > len(data):
            break
        blocks.append(data[o + 4:o + 4 + size])
        o += 4 + size
    return blocks


def list_saves(folder: Path) -> list[Path]:
    saves = [p for p in folder.glob("GTA3sf*.b") if p.is_file()]
    return sorted(saves, key=lambda p: p.stat().st_mtime, reverse=True)


def read_pickups(raw: bytes, offset: int, count: int) -> list[Pickup]:
    """Pickups actifs d'un tableau CPickup (28 octets chacun)."""
    out = []
    for i in range(count):
        o = offset + i * PICKUP_SIZE
        ptype = raw[o]
        if not ptype:
            continue
        model = struct.unpack_from("<h", raw, o + 12)[0]
        x, y, z = struct.unpack_from("<3f", raw, o + 16)
        out.append(Pickup(model, ptype, x, y, z))
    return out


def read_save(path: Path) -> Snapshot:
    data = path.read_bytes()
    blocks = _split_blocks(data)
    if len(blocks) < 18:
        raise ValueError(f"{path.name} n'est pas une sauvegarde GTA III complète "
                         f"({len(blocks)} blocs)")

    simple = blocks[B_SIMPLE]
    name = simple[0:48].decode("utf-16-le", "replace").split("\0")[0].strip().strip("'")
    snap = Snapshot(source="save", label="")

    # Caméra = position approximative du joueur au moment de la sauvegarde
    cx, cy, cz = struct.unpack_from("<3f", simple, 72)
    if abs(cx) < 3000 and abs(cy) < 3000:
        snap.player = (cx, cy, cz, 0.0)

    i = simple.find(b"SCR\0")
    if i < 0:
        raise ValueError(f"{path.name} : variables du script introuvables")
    size = struct.unpack_from("<I", simple, i + 8)[0]
    snap.globals_raw = bytes(simple[i + 12:i + 12 + size])

    stats = blocks[B_STATS]
    if len(stats) >= 4 + NUM_STATS * 4:
        snap.stats = list(struct.unpack_from(f"<{NUM_STATS}i", stats, 4))

    cranes = blocks[B_CRANES]
    if len(cranes) >= 12:
        snap.crane_mask = struct.unpack_from("<i", cranes, 8)[0]

    pk = blocks[B_PICKUPS]
    if len(pk) >= 4 + NUM_PICKUPS * PICKUP_SIZE:
        snap.pickups = read_pickups(pk, 4, NUM_PICKUPS)
        snap.pickups_reliable = True

    when = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m %H:%M")
    slot = path.stem.replace("GTA3sf", "")
    snap.label = f"Sauvegarde n°{slot} « {name} » ({when})"
    snap.diagnostics = {"Fichier": str(path), "Nom": name,
                        "Variables globales": len(snap.globals_raw) // 4}
    return snap
