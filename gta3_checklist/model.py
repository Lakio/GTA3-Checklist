"""État du jeu lu en mémoire ou dans une sauvegarde."""

import struct
import time
from dataclasses import dataclass, field

# Modèles des pickups utiles
MODEL_PACKAGE = 1321          # paquet caché
MODEL_RAMPAGE = 1392          # icône de rampage (« killfrenzy »)

# Statistiques : index dans le bloc des stats (CStats, ordre de la sauvegarde)
STAT_PROGRESS_MADE = 28
STAT_TOTAL_PROGRESS = 29
STAT_UNIQUE_JUMPS = 44
STAT_AMBULANCE_LEVEL = 62
NUM_STATS = 64                # stats lues (jusqu'aux feux éteints inclus)

PACKAGES_VAR = 1043           # $number_of_packages_collected
TOTAL_PACKAGES = 100


@dataclass
class Pickup:
    model: int
    type: int
    x: float
    y: float
    z: float


@dataclass
class Snapshot:
    source: str                                   # "memory" ou "save"
    label: str                                    # texte pour la barre d'état
    globals_raw: bytes = b""                      # espace des variables globales
    stats: list[int] | None = None                # stats entières (voir STAT_*)
    pickups: list[Pickup] | None = None           # pickups présents (paquets, rampages)
    pickups_reliable: bool = False                # True si le tableau complet a été lu
    crane_mask: int | None = None                 # véhicules livrés à la grue (bits)
    player: tuple[float, float, float, float] | None = None  # x, y, z, cap (radians)
    timestamp: float = field(default_factory=time.time)
    diagnostics: dict = field(default_factory=dict)

    # -- Variables globales --------------------------------------------
    def g(self, var: int) -> int:
        off = var * 4
        if off + 4 > len(self.globals_raw):
            return 0
        return struct.unpack_from("<i", self.globals_raw, off)[0]

    @property
    def has_globals(self) -> bool:
        return len(self.globals_raw) > 4 * 1100

    # -- Statistiques --------------------------------------------------
    def stat(self, stat_id: int) -> int | None:
        if self.stats and 0 <= stat_id < len(self.stats):
            return self.stats[stat_id]
        return None

    @property
    def progress_percent(self) -> float | None:
        made, total = self.stat(STAT_PROGRESS_MADE), self.stat(STAT_TOTAL_PROGRESS)
        if made is None or not total or total <= 0:
            return None
        return max(0.0, min(100.0, made * 100.0 / total))
