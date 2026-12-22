"""Catalogue de tout ce qu'il faut faire pour le 100 %, avec la règle de détection.

Les numéros de variables globales ($N) viennent du main.scm d'origine (noms
Sanny Builder) : chaque mission met son drapeau « passed » à 1 quand elle est
réussie. Ils sont identiques pour toutes les versions PC tant que le main.scm
n'est pas modifié.

Règles (évaluées dans rules.py) :
    ("g>=", var, n)        variable globale >= n
    ("g!=0", var)          variable globale non nulle
    ("any!=0", v1, v2...)  l'une des variables globales est non nulle
    ("stat>=", id, n)      statistique >= n
    ("crane", bit)         véhicule livré à la grue d'urgence
    ("packages",)          100 paquets cachés ramassés
    None                   pas de détection : à cocher à la main
"""

from dataclasses import dataclass, field

from .model import STAT_AMBULANCE_LEVEL


@dataclass
class Item:
    id: str
    name: str
    category: str
    rule: tuple | None
    pos: tuple[float, float] | None = None  # coordonnées monde (x, y)
    approx: bool = False                     # position approximative
    note: str = ""
    group: str = ""                          # sous-groupe (donneur de mission...)


@dataclass
class Category:
    id: str
    name: str
    items: list[Item] = field(default_factory=list)


# Lieux de départ, relevés dans le main.scm (icônes des contacts, téléphones,
# zones qui déclenchent les missions)
LOC = {
    "luigi": (893, -426), "joey": (1192, -870), "toni": (1220, -321),
    "frankie": (1456, -187), "eightball": (1272, -93), "marty": (1225, -840),
    "el_burro": (938, -230), "asuka": (524, -639), "kenji": (459, -1413),
    "ray": (39, -725), "love": (86, -1549), "king_courtney": (121, -272),
    "asuka_condo": (367, -328), "d_ice": (-444, -6), "catalina": (-364, 246),
    "rc_diablo": (1014, -120), "rc_mafia": (1158, -309), "rc_rumpo": (-636, 65),
    "rc_casino": (366, -1312),
    "patriot": (1305, -647), "ride_park": (63, -590), "gripped": (-220, 265),
    "mayhem": (252, -540),
    "garage_portland": (1496, -674), "garage_shoreside": (-1106, 151),
    "crane": (1570, -686),
}

# Garages d'import/export : (nom affiché, variable du drapeau de livraison)
PORTLAND_LIST = ["Securicar", "Moonbeam", "Coach", "Flatbed", "Linerunner", "Trashmaster",
                 "Patriot", "Mr Whoopee", "Blista", "Mule", "Yankee", "Bobcat", "Dodo",
                 "Bus", "Rumpo", "Pony"]
PORTLAND_FIRST_VAR = 931      # $industrial_slot1 .. $industrial_slot16
SHORESIDE_LIST = ["Sentinel", "Cheetah", "Banshee", "Idaho", "Infernus", "Taxi", "Kuruma",
                  "Stretch", "Perennial", "Stinger", "Manana", "Landstalker", "Stallion",
                  "BF Injection", "Cabbie", "Esperanto"]
SHORESIDE_FIRST_VAR = 982     # $suburban_slot1 .. $suburban_slot16
# Grue des véhicules d'urgence (Portland) : bit de chaque véhicule (CCranes)
CRANE_LIST = [("Camion de pompiers", 0x01), ("Ambulance", 0x02), ("Enforcer", 0x04),
              ("Voiture du FBI", 0x08), ("Rhino", 0x10), ("Barracks OL", 0x20),
              ("Voiture de police", 0x40)]


# Le jeu remet à 0 le drapeau de ces missions quand la 4e du même contact est réussie
ALSO_PASSED = {278: (300, 281),   # Turismo : $flag_diablo1_passed_before, Big 'N' Veiny
               339: (342,)}       # Bling-Bling Scramble : Kingdom Come


def item_spot_specs() -> dict[str, tuple]:
    """Éléments placés d'après les positions extraites du main.scm (gamefiles)."""
    specs = {}
    for n in range(20):
        specs[f"rmp_{n + 1}"] = ("rampages", n)
        specs[f"usj_{n + 1}"] = ("jumps", n)
    return specs


def _strand(cat, group, flags, names, loc):
    """Missions d'un même donneur, avec le drapeau « passed » de chacune."""
    return [Item(f"m_{flag}", name, cat, ("any!=0", flag, *ALSO_PASSED.get(flag, ())),
                 LOC.get(loc), group=group)
            for flag, name in zip(flags, names)]


def build_catalog() -> list[Category]:
    cats: list[Category] = []

    # -------------------------------------------------------------- Portland
    c = Category("story_portland", "Histoire — Portland")
    c.items += _strand(c.id, "Luigi", [248, 249, 250, 251, 252], [
        "Give Me Liberty / Luigi's Girls", "Don't Spank Ma Bitch Up", "Drive Misty For Me",
        "Pump-Action Pimp", "The Fuzz Ball"], "luigi")
    c.items += _strand(c.id, "Joey Leone", [254, 255, 256, 257, 258, 259], [
        "Mike Lips Last Lunch", "Farewell 'Chunky' Lee Chong", "Van Heist",
        "Cipriani's Chauffeur", "Dead Skunk in the Trunk", "The Getaway"], "joey")
    c.items += _strand(c.id, "Marty Chonks", [289, 290, 291, 292], [
        "The Crook", "The Thieves", "The Wife", "Her Lover"], "marty")
    c.items += _strand(c.id, "Toni Cipriani", [261, 262, 263, 264, 265], [
        "Taking Out the Laundry", "The Pick-Up", "Salvatore's Called a Meeting",
        "Triads and Tribulations", "Blow Fish"], "toni")
    c.items += _strand(c.id, "El Burro", [278, 279, 280, 281], [
        "Turismo", "I Scream, You Scream", "Trial by Fire", "Big 'N' Veiny"], "el_burro")
    c.items += _strand(c.id, "Salvatore Leone", [267, 268, 269, 270, 271], [
        "Chaperone", "Cutting the Grass", "Bomb Da Base: Act I", "Bomb Da Base: Act II",
        "Last Requests"], "frankie")
    c.items[-2].pos = LOC["eightball"]          # Act II commence chez 8-Ball
    cats.append(c)

    # ------------------------------------------------------- Staunton Island
    c = Category("story_staunton", "Histoire — Staunton Island")
    c.items += _strand(c.id, "Asuka Kasen", [316, 317, 318, 319, 320], [
        "Sayonara Salvatore", "Under Surveillance", "Paparazzi Purge", "Payday for Ray",
        "Two-Faced Tanner"], "asuka")
    c.items += _strand(c.id, "Kenji Kasen", [329, 330, 331, 332, 333], [
        "Kanbu Bust-Out", "Grand Theft Auto", "Deal Steal", "Shima", "Smack Down"], "kenji")
    c.items += _strand(c.id, "Ray Machowski", [322, 323, 324, 325, 326, 327], [
        "Silence the Sneak", "Arms Shortage", "Evidence Dash", "Gone Fishing",
        "Plaster Blaster", "Marked Man"], "ray")
    c.items += _strand(c.id, "Donald Love", [335, 336, 337], [
        "Liberator", "Waka-Gashira Wipeout!", "A Drop in the Ocean"], "love")
    c.items += _strand(c.id, "King Courtney", [339, 340, 341, 342], [
        "Bling-Bling Scramble", "Uzi Rider", "Gangcar Round-Up", "Kingdom Come"],
        "king_courtney")
    cats.append(c)

    # -------------------------------------------------------- Shoreside Vale
    c = Category("story_shoreside", "Histoire — Shoreside Vale")
    c.items += _strand(c.id, "D-Ice", [359, 360, 361, 362, 363], [
        "Uzi Money", "Toyminator", "Rigged to Blow", "Bullion Run", "Rumble"], "d_ice")
    c.items += _strand(c.id, "Donald Love", [349, 350, 351, 352], [
        "Grand Theft Aero", "Escort Service", "Decoy", "Love's Disappearance"], "love")
    c.items += _strand(c.id, "Asuka Kasen", [354, 355, 356], [
        "Bait", "Espresso-2-Go!", "S.A.M."], "asuka_condo")
    c.items += _strand(c.id, "Catalina", [368], ["The Exchange"], "catalina")
    cats.append(c)

    # ------------------------------------------------------ Missions annexes
    c = Category("side", "Missions annexes")
    c.items += [
        Item("rc_1", "Diablo Destruction", c.id, ("g!=0", 409), LOC["rc_diablo"],
             group="Missions RC"),
        Item("rc_2", "Mafia Massacre", c.id, ("g!=0", 410), LOC["rc_mafia"],
             group="Missions RC"),
        Item("rc_3", "Rumpo Rampage", c.id, ("g!=0", 411), LOC["rc_rumpo"],
             group="Missions RC"),
        Item("rc_4", "Casino Calamity", c.id, ("g!=0", 412), LOC["rc_casino"],
             group="Missions RC"),
        Item("x4_1", "Patriot Playground", c.id, ("g!=0", 378), LOC["patriot"],
             group="Défis 4x4"),
        Item("x4_2", "A Ride in the Park", c.id, ("g!=0", 379), LOC["ride_park"],
             group="Défis 4x4"),
        Item("x4_3", "Gripped!", c.id, ("g!=0", 380), LOC["gripped"], group="Défis 4x4"),
        Item("mayhem", "Multistorey Mayhem", c.id, ("g!=0", 381), LOC["mayhem"],
             group="Défis 4x4"),
    ]
    cats.append(c)

    # ---------------------------------------------------- Missions véhicule
    c = Category("vehicle", "Missions de véhicule")
    c.items += [
        Item("v_paramedic", "Ambulancier — niveau 12", c.id,
             ("stat>=", STAT_AMBULANCE_LEVEL, 12), group="Ambulancier",
             note="Se lance depuis n'importe quelle ambulance."),
        Item("v_paramedic_35", "Ambulancier — 35 patients sauvés (au total)", c.id,
             ("g>=", 1079, 1), group="Ambulancier"),
        Item("v_paramedic_70", "Ambulancier — 70 patients sauvés (au total)", c.id,
             ("g>=", 1079, 2), group="Ambulancier"),
        Item("v_fire", "Pompier — 20 incendies dans chaque île", c.id, ("g!=0", 1055),
             note="Se lance depuis n'importe quel camion de pompiers."),
        Item("v_vig_portland", "Justicier — 20 criminels à Portland", c.id,
             ("g>=", 1075, 20), group="Justicier",
             note="Se lance depuis n'importe quelle voiture de police."),
        Item("v_vig_staunton", "Justicier — 20 criminels à Staunton Island", c.id,
             ("g>=", 1076, 20), group="Justicier"),
        Item("v_vig_shoreside", "Justicier — 20 criminels à Shoreside Vale", c.id,
             ("g>=", 1077, 20), group="Justicier"),
        Item("v_taxi", "Taxi — 100 courses", c.id, ("g>=", 395, 100),
             note="Se lance depuis n'importe quel taxi."),
    ]
    cats.append(c)

    # ------------------------------------------------------ Import / Export
    c = Category("exports", "Import / Export")
    for n, name in enumerate(PORTLAND_LIST):
        c.items.append(Item(f"ex_p_{n + 1}", name, c.id, ("g!=0", PORTLAND_FIRST_VAR + n),
                            LOC["garage_portland"], group="Garage de Portland Harbor"))
    for n, name in enumerate(SHORESIDE_LIST):
        c.items.append(Item(f"ex_s_{n + 1}", name, c.id, ("g!=0", SHORESIDE_FIRST_VAR + n),
                            LOC["garage_shoreside"], group="Garage de Shoreside Vale"))
    for name, bit in CRANE_LIST:
        c.items.append(Item(f"crane_{bit}", name, c.id, ("crane", bit), LOC["crane"],
                            group="Grue des véhicules d'urgence (Portland)"))
    cats.append(c)

    # --------------------------------------------------------------- Rampages
    c = Category("rampages", "Rampages")
    for n in range(20):
        c.items.append(Item(f"rmp_{n + 1}", f"Rampage n°{n + 1}", c.id, ("g!=0", 862 + n),
                            note="Après un échec, l'icône change de place : les deux "
                                 "emplacements sont sur la carte."))
    cats.append(c)

    # ---------------------------------------------------------- Sauts uniques
    c = Category("jumps", "Sauts uniques")
    for n in range(20):
        c.items.append(Item(f"usj_{n + 1}", f"Saut unique n°{n + 1}", c.id, ("g!=0", 783 + n),
                            note="Point = zone d'élan."))
    cats.append(c)

    # ---------------------------------------------------------- Collectibles
    c = Category("collectibles", "Collectibles")
    c.items.append(Item("col_packages", "100 paquets cachés", c.id, ("packages",)))
    cats.append(c)

    return cats


def all_items(cats: list[Category]) -> list[Item]:
    return [it for c in cats for it in c.items]
