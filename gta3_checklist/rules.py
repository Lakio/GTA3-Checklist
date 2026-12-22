"""Évaluation des règles du catalogue à partir d'un Snapshot."""

from dataclasses import dataclass, field

from .model import MODEL_PACKAGE, PACKAGES_VAR, TOTAL_PACKAGES, Snapshot

CRANE_DONE_VAR = 1035     # $cran_activated_before : les 7 véhicules livrés


@dataclass
class CollectState:
    """État de chaque paquet caché : positions + ramassé / pas ramassé / inconnu."""
    points: list[tuple[float, float, float]] = field(default_factory=list)
    done: list[bool | None] = field(default_factory=list)
    count: int | None = None


def compute_packages(snap: Snapshot | None, known: dict) -> CollectState:
    st = CollectState(points=[tuple(p) for p in known.get("packages", [])])
    st.done = [None] * len(st.points)
    if snap and snap.pickups is not None and snap.pickups_reliable:
        # un paquet encore présent dans le tableau des pickups n'est pas ramassé
        present = [p for p in snap.pickups if p.model == MODEL_PACKAGE]
        st.done = [not any(abs(p.x - x) < 1.5 and abs(p.y - y) < 1.5 for p in present)
                   for x, y, _z in st.points]
    if snap and snap.has_globals:
        st.count = snap.g(PACKAGES_VAR)
    elif st.done and all(d is not None for d in st.done):
        st.count = sum(1 for d in st.done if d)
    return st


def evaluate(rule, snap: Snapshot | None, packages: CollectState) -> bool | None:
    """True = fait, False = pas fait, None = inconnu (pas de données)."""
    if rule is None:
        return None
    op = rule[0]

    if op == "packages":
        return None if packages.count is None else packages.count >= TOTAL_PACKAGES
    if op == "stat>=":
        value = snap.stat(rule[1]) if snap else None
        return None if value is None else value >= rule[2]

    if snap is None or not snap.has_globals:
        return None
    g = snap.g

    if op == "g>=":
        return g(rule[1]) >= rule[2]
    if op == "g!=0":
        return g(rule[1]) != 0
    if op == "any!=0":
        return any(g(v) != 0 for v in rule[1:])
    if op == "crane":
        if g(CRANE_DONE_VAR) != 0:
            return True
        if snap.crane_mask is None:
            return None
        return bool(snap.crane_mask & rule[1])
    raise ValueError(f"Règle inconnue : {rule!r}")
