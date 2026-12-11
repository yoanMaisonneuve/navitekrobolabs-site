"""couples_manutention.py : le couple que demandent des gestes de manutention à un humanoïde de taille humaine, et à nos robots
(la page /moteurs de navitekrobolabs.com ; le fondateur, 5.12.2026 à 12:20 : « ce que ça prend comme couple en fonction de tâches de
manutention courantes »).

    python -X utf8 couples_manutention.py                      # les tableaux à l'écran ; couples-manutention.json écrit à côté
    python -X utf8 couples_manutention.py --md MOTEURS.md      # et les tableaux du texte de la page réécrits entre leurs marques

LE MODÈLE : la statique dans le plan de la marche (x vers l'avant, z vers le haut, en mètres), chaque symbole et son unité.
- g = 9,81 m/s² ; H (m) la taille, M (kg) la masse du corps ; m (kg) la masse de la caisse ; F (N) la force d'une poussée.
- Le corps : les segments du tableau de Winter (Biomechanics and Motor Control of Human Movement, 4e éd. 2009, tableau 4.1 et figure
  4.1, d'après Dempster 1955 et Drillis et Contini 1966 ; la source et ce qui y a été lu : MOTEURS-sources.json). Chaque longueur est une
  fraction de H, chaque masse une fraction de M, chaque centre de masse une fraction de la longueur du segment depuis son bout proche du
  tronc. Une articulation de robot est placée au centre de l'articulation humaine.
- Le couple statique d'une articulation j (N·m) : τ_j = Σ_i [ (x_i − x_j)·F_z,i − (z_i − z_j)·F_x,i ], la somme sur tout ce que
  l'articulation porte : les segments au-delà d'elle, la caisse, la force de la poussée ; un poids est F = (0, −m_i·g). Rapporté en
  valeur absolue, PAR ARTICULATION : sur deux pieds, chaque jambe porte la moitié (les postures sont symétriques) ; chaque bras porte la
  moitié de la caisse. En appui sur une jambe, elle porte tout.
- L'équilibre : le centre de masse G (le corps et la caisse) au-dessus des pieds, gardé dans la moitié centrale du pied (la leçon de
  R-309 : une posture au bord de sa marge tombe). Quand on pousse, le centre de pression est x_p = x_G − F·h / W (W = (M + m)·g le poids,
  h la hauteur des mains) : c'est lui qu'on garde dans le pied.
- Les postures debout : le corps droit, penché d'un angle φ autour des chevilles jusqu'à l'équilibre. Les postures au sol et sur une
  jambe : cherchées sur une grille au degré (la méthode de R-307) : parmi les postures permises (les angles d'un humain, l'équilibre, la
  caisse atteinte), celle dont le plus grand couple est le plus petit.
- Ce que le modèle ne compte pas : l'accélération (la statique seule : un geste rapide demande plus), le frottement des réducteurs, la
  souplesse ; les deux côtés du corps sont égaux. Les hypothèses chiffrées sont dans HYP, écrites une fois, relues partout.

Les nombres de nos robots (N0.8, le grand robot) viennent de nos fichiers : la masse de N0.8 (taille-minimale.json, R-307), celle du grand
robot (R-309 § 6.1), les fiches des servos (navitek-sim/gpu/moteurs_n0.py). Le script se télécharge aussi seul, depuis la page
(navitekrobolabs.com/moteurs/couples_manutention.py) : sans nos fichiers, il prend les valeurs écrites plus bas (SERVOS_ECRITS, N08_ECRIT),
les mêmes ; avec eux, il vérifie qu'elles n'ont pas changé. Il demande Python 3 et NumPy."""
import argparse
import json
import math
import os
import re
import sys

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
KGCM = 0.0980665                                   # 1 kg·cm en N·m

# Les fiches de nos servos, telles que navitek-sim/gpu/moteurs_n0.py les donne (le couple de blocage N·m, la vitesse à vide rad/s, la
# masse kg) ; écrites ici pour que le script tourne seul ; vérifiées contre moteurs_n0.py quand il est là
SERVOS_ECRITS = {
    "SG90@4.8": (0.1766, 0.1766 / 0.02, 0.009),                        # TowerPro SG90 : 1,8 kg·cm à 4,8 V ; la convention de notre modèle
    "MG92B@6": (3.5 * KGCM, math.radians(60.0) / 0.08, 0.0138),        # TowerPro MG92B : 3,5 kg·cm, 0,08 s/60° à 6 V, 13,8 g
    "XL330@6": (6.12 * KGCM, math.radians(60.0) / 0.081, 0.018),       # Dynamixel XL330-M288-T : 6,12 kg·cm, 0,081 s/60° à 6 V, 18 g
    "A15-1810@8.4": (20.0 * KGCM, math.radians(60.0) / 0.10, 0.042),   # KST A15-1810 : 20 kg·cm, 0,10 s/60° à 8,4 V, 42 g
    "DS3240@6.8": (45.0 * KGCM, math.radians(60.0) / 0.17, 0.060),     # DSServo DS3240 : 45 kg·cm, 0,17 s/60° à 6,8 V, 60 g
}
N08_ECRIT = {"masse_kg": 0.6646700000000001, "H0_m": 0.36801067026427486}   # N0.8 au record M-150321 (taille-minimale.json, R-307)


class _Fiches:
    SERVOS = SERVOS_ECRITS


sys.path.insert(0, os.path.normpath(os.path.join(ICI, "..", "navitek-sim", "gpu")))
try:
    import moteurs_n0 as MN  # noqa: E402  (les fiches des servos : SERVOS[nom] = (couple N·m, vitesse à vide rad/s, masse kg))
    for _k, _v in SERVOS_ECRITS.items():
        assert all(abs(a - b) < 1e-12 for a, b in zip(MN.SERVOS[_k], _v)), "la fiche %s a changé dans moteurs_n0.py" % _k
except ImportError:                                # le script téléchargé seul : les valeurs écrites
    MN = _Fiches

G = 9.81                                           # m/s²
DEG = math.pi / 180.0

# ------------------------------------------------------------------------------------------------------------------- le corps
# Winter 2009, tableau 4.1 (les masses, les centres de masse) et figure 4.1 (les longueurs), lus et vérifiés : MOTEURS-sources.json
LONG = {                                           # fraction de la taille H
    "bras": 0.186,                                 # l'épaule (axe gléno-huméral) -> le coude
    "avant_bras": 0.146,                           # le coude -> le poignet
    "main": 0.108,                                 # le poignet -> le bout du majeur
    "cuisse": 0.245,                               # la hanche (0,530 H) -> le genou (0,285 H)
    "jambe": 0.246,                                # le genou -> la cheville (0,039 H)
    "tronc": 0.288,                                # la hanche (0,530 H) -> l'épaule (0,818 H)
    "cheville": 0.039,                             # la hauteur de la cheville au-dessus du sol
    "pied": 0.152,                                 # la longueur du pied
}
MASSE = {                                          # fraction de la masse M
    "main": 0.006, "avant_bras": 0.016, "bras": 0.028,
    "cuisse": 0.100, "jambe": 0.0465, "pied": 0.0145,
    "tronc_tete": 0.578,                           # le tronc, la tête et le cou (du grand trochanter à l'épaule)
}
CDM = {                                            # le centre de masse, fraction de la longueur depuis le bout proche du tronc
    "main": 0.506, "avant_bras": 0.430, "bras": 0.436,
    "cuisse": 0.433, "jambe": 0.433, "tronc_tete": 0.66,
}
assert abs(2 * (MASSE["main"] + MASSE["avant_bras"] + MASSE["bras"] + MASSE["cuisse"] + MASSE["jambe"] + MASSE["pied"])
           + MASSE["tronc_tete"] - 1.0) < 1e-9, "les fractions de masse ne font pas 1"

HYP = {                                            # nos hypothèses (pas des faits) : chacune dite sur la page
    "cheville_dans_pied": 0.25,                    # l'axe de la cheville au quart de la longueur du pied depuis le talon
    "tete_metatarse": 0.75,                        # la tête du 2e métatarse aux trois quarts (le centre de masse du pied à mi-chemin)
    "marge_pied": 0.25,                            # le centre de pression gardé dans la moitié centrale du pied (R-309)
    "largeur_hanches": 0.10,                       # les centres des deux hanches à 0,10 H l'un de l'autre (17,5 cm à 1,75 m)
    "caisse_cote_m": 0.30,                         # la caisse : un cube de 30 cm (à 1,75 m ; à l'échelle pour nos robots), posée au
                                                   # sol contre la pointe des pieds ; les mains sur ses côtés, à mi-hauteur
    "pousser_h_m": 1.00,                           # la poignée du chariot à 1 m (à 1,75 m)
    "pousser_F_N": [100.0, 200.0],                 # deux poussées (à 70 kg) : 15 % et 29 % du poids du corps
    "marche_genou_deg": [15.0, 20.0],              # le genou d'appui en marchant
    "marche_genou_monter_deg": [55.0, 65.0],       # le genou d'appui au moment où il porte tout, en montant une marche
    "accroupi_genou_deg": [60.0, 135.0],           # « accroupi » : le genou plié de 60° au moins
    "penche_genou_deg": [0.0, 15.0],               # « penché » : les jambes presque tendues
    "portee_utile": 0.98,                          # le bras jamais tendu au-delà de 98 %
    "cheville_avant_deg": [-10.0, 35.0],           # la jambe penchée vers l'avant (la flexion dorsale de la cheville)
    "flexion_hanche_deg": [-10.0, 135.0],
    "tronc_deg": [-10.0, 120.0],                   # le tronc penché vers l'avant depuis la verticale ; un tronc rigide (un robot
                                                   # sans colonne) : pour atteindre le sol jambes tendues, il passe sous l'horizontale
    "hanche_haute_min": 0.15,                      # au plus bas, la hanche à 0,15 H du sol
    "grille_deg": 1.0,
}

H_REF, M_REF = 1.75, 70.0                          # l'humanoïde de référence : un adulte de 1,75 m et 70 kg (notre choix)
CHARGES_REF = [0.0, 5.0, 10.0, 20.0]               # kg

# La densité de couple de quelques techniques (le § 5) : (le nom, le couple de crête ou de blocage en N·m, la masse en kg, la source).
# Nos servos : leurs fiches, telles que moteurs_n0.py les lit ; les autres : leurs fiches, citées dans MOTEURS-sources.json.
TECHNIQUES = [("servo de modélisme, SG90", MN.SERVOS["SG90@4.8"][0], MN.SERVOS["SG90@4.8"][2], "moteurs_n0.py"),
              ("servo à bus, XL330-M288 (6 V)", MN.SERVOS["XL330@6"][0], MN.SERVOS["XL330@6"][2], "moteurs_n0.py"),
              ("servo de modélisme, DS3240 (6,8 V)", MN.SERVOS["DS3240@6.8"][0], MN.SERVOS["DS3240@6.8"][2], "moteurs_n0.py"),
              ("quasi direct drive, AK80-9 V3.0 (sa pointe)", 22.0, 0.490, "CubeMars, fiche du 5.12.2026"),
              ("quasi direct drive, AK80-9 V3.0 (son nominal)", 9.0, 0.490, "CubeMars, fiche du 5.12.2026"),
              ("quasi direct drive, RobStride RS-04 (sa pointe)", 120.0, 1.420, "Robotics Center (revendeur), lu le 5.12.2026"),
              ("quasi direct drive, RobStride RS-04 (son nominal)", 40.0, 1.420, "Robotics Center (revendeur), lu le 5.12.2026")]

# La chaleur pour tenir (le § 4) : P = (τ / (N·η·K_m))², avec le moteur de genou d'une thèse de l'UCLA (T. Zhu, 2023, tableau 2.1 :
# K_m = 1,08 N·m/√W), le même moteur derrière chaque rapport ; le couple tenu à la sortie, 10 N·m
KM_EXEMPLE, TAU_TENU = 1.08, 10.0

# N2, notre robot d'un mètre (nos notes de conception, reprises par R-307 § 0 : environ 1 m, 15 kg estimés)
N2_H, N2_M = 1.00, 15.0

# L'exemple de la réduction (le § 4) : le rapport N, le rendement η supposé (un ordre de grandeur ; les plages publiées sont dans
# MOTEURS.md avec leurs sources), le nom
REDUCTIONS = [(1, 1.00, "aucune (entraînement direct)"),
              (6, 0.95, "un étage planétaire (quasi direct drive)"),
              (9, 0.95, "un étage planétaire (quasi direct drive)"),
              (50, 0.80, "harmonique"),
              (100, 0.75, "harmonique")]


class Corps:
    """Les longueurs (m) et les masses (kg) d'un corps de taille H et de masse M, aux proportions de Winter."""

    def __init__(self, nom, H, M):
        self.nom, self.H, self.M = nom, float(H), float(M)
        self.l = {k: v * self.H for k, v in LONG.items()}
        self.m = {k: v * self.M for k, v in MASSE.items()}
        self.s = self.H / H_REF                    # l'échelle des longueurs de la caisse, des mains, de la poignée
        lp = self.l["pied"]
        self.talon = -HYP["cheville_dans_pied"] * lp            # le talon et la pointe, depuis l'axe de la cheville (m)
        self.pointe = (1.0 - HYP["cheville_dans_pied"]) * lp
        self.x_pied = 0.5 * (HYP["tete_metatarse"] - HYP["cheville_dans_pied"]) * lp   # le centre de masse du pied
        self.p_min = self.talon + HYP["marge_pied"] * lp        # le centre de pression permis
        self.p_max = self.pointe - HYP["marge_pied"] * lp
        self.za = self.l["cheville"]
        self.w = HYP["largeur_hanches"] * self.H                # entre les centres des deux hanches (m)
        self.portee1 = self.l["bras"]                           # le bras ; puis l'avant-bras et la demi-main jusqu'à la prise
        self.portee2 = self.l["avant_bras"] + 0.5 * self.l["main"]


def jambes_tronc(c, a, g_, b):
    """Les points du plan (tableaux numpy) : a = la jambe penchée vers l'avant (rad), g_ = la cuisse (la hanche derrière le genou, rad),
    b = le tronc penché vers l'avant (rad). La flexion du genou est a + g_, celle de la hanche b + g_."""
    A = (np.zeros_like(a), np.full_like(a, c.za))
    K = (A[0] + c.l["jambe"] * np.sin(a), A[1] + c.l["jambe"] * np.cos(a))
    Hp = (K[0] - c.l["cuisse"] * np.sin(g_), K[1] + c.l["cuisse"] * np.cos(g_))
    S = (Hp[0] + c.l["tronc"] * np.sin(b), Hp[1] + c.l["tronc"] * np.cos(b))
    return A, K, Hp, S


def le_long(P, Q, f):
    return (P[0] + f * (Q[0] - P[0]), P[1] + f * (Q[1] - P[1]))


def bras_fixes(c, S, u1, u2):
    """Un bras dont les deux segments ont une direction fixe dans le monde : u1 le bras, u2 l'avant-bras (vecteurs unités)."""
    E = (S[0] + c.l["bras"] * u1[0], S[1] + c.l["bras"] * u1[1])
    W = (E[0] + c.l["avant_bras"] * u2[0], E[1] + c.l["avant_bras"] * u2[1])
    P = (W[0] + 0.5 * c.l["main"] * u2[0], W[1] + 0.5 * c.l["main"] * u2[1])      # la prise : le milieu de la main
    return E, W, P


def bras_vers(c, S, T, coude):
    """La cinématique inverse plane du bras : l'épaule S vers la prise T (deux segments : le bras ; l'avant-bras et la demi-main).
    coude = +1 ou -1 : le coude d'un côté ou de l'autre de la droite S-T. Rend (ok, E, W, P)."""
    dx, dz = T[0] - S[0], T[1] - S[1]
    d = np.hypot(dx, dz)
    l1, l2 = c.portee1, c.portee2
    ok = (d <= HYP["portee_utile"] * (l1 + l2)) & (d >= abs(l1 - l2) + 1e-9)
    dd = np.clip(d, abs(l1 - l2) + 1e-9, l1 + l2 - 1e-9)
    ca = np.clip((l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd), -1.0, 1.0)
    ang = np.arctan2(dz, dx) + coude * np.arccos(ca)
    E = (S[0] + l1 * np.cos(ang), S[1] + l1 * np.sin(ang))
    ux, uz = (T[0] - E[0]) / l2, (T[1] - E[1]) / l2
    W = (E[0] + c.l["avant_bras"] * ux, E[1] + c.l["avant_bras"] * uz)
    return ok, E, W, (np.broadcast_to(T[0], d.shape), np.broadcast_to(T[1], d.shape))


def moment(pts, j, Fx=None, ph=None):
    """Σ des moments autour du point j : pts = [(masse kg, (x, z))...] (des poids) ; Fx (N, horizontale) appliquée en ph."""
    t = 0.0
    for m, (x, z) in pts:
        t = t + (x - j[0]) * (-m * G)
    if Fx is not None:
        t = t - (ph[1] - j[1]) * Fx
    return t


def evaluer(c, A, K, Hp, S, E, W, P, mc, appui="deux", Fx=0.0):
    """Les couples (N·m, valeur absolue, PAR articulation), le centre de masse et le centre de pression d'une posture (tableaux).
    appui = « deux » (deux pieds, la posture symétrique) ou « un » (la jambe d'appui porte tout ; l'autre pend sous sa hanche).
    Fx (N) : la force horizontale sur les mains, au total (une poussée vers l'avant : le chariot repousse les mains, Fx < 0)."""
    m = c.m
    jambe = le_long(K, A, CDM["jambe"])                         # depuis le genou
    cuisse = le_long(Hp, K, CDM["cuisse"])                      # depuis la hanche
    tronc = le_long(Hp, S, CDM["tronc_tete"])                   # depuis la hanche
    bras = le_long(S, E, CDM["bras"])
    avb = le_long(E, W, CDM["avant_bras"])
    main = P                                                    # la main : sa masse à la prise (le milieu de la main)
    un_bras = [(m["bras"], bras), (m["avant_bras"], avb), (m["main"], main), (0.5 * mc, P)]
    un_avb = [(m["avant_bras"], avb), (m["main"], main), (0.5 * mc, P)]
    haut = [(m["tronc_tete"], tronc), (2 * m["bras"], bras), (2 * m["avant_bras"], avb), (2 * m["main"], main), (mc, P)]
    pied = (np.full_like(A[0], c.x_pied), np.full_like(A[0], 0.5 * c.za))
    r = {}
    r["epaule"] = np.abs(moment(un_bras, S, 0.5 * Fx, P))
    r["coude"] = np.abs(moment(un_avb, E, 0.5 * Fx, P))
    if appui == "deux":
        sur_hanche = haut
        sur_genou = haut + [(2 * m["cuisse"], cuisse)]
        sur_cheville = sur_genou + [(2 * m["jambe"], jambe)]
        tout = sur_cheville + [(2 * m["pied"], pied)]
        k = 0.5
    else:
        hanche_libre = (Hp[0], Hp[1] - 0.447 * (c.l["cuisse"] + c.l["jambe"]))   # la jambe libre pend sous sa hanche (Winter : la
        mj = m["cuisse"] + m["jambe"] + m["pied"]                                # jambe entière, son centre de masse à 0,447)
        sur_hanche = haut + [(mj, hanche_libre)]
        sur_genou = sur_hanche + [(m["cuisse"], cuisse)]
        sur_cheville = sur_genou + [(m["jambe"], jambe)]
        tout = sur_cheville + [(m["pied"], pied)]
        k = 1.0
    r["hanche"] = k * np.abs(moment(sur_hanche, Hp, Fx, P))
    r["genou"] = k * np.abs(moment(sur_genou, K, Fx, P))
    r["cheville"] = k * np.abs(moment(sur_cheville, A, Fx, P))
    Mt = sum(mm for mm, _ in tout)
    xg = sum(mm * x for mm, (x, _) in tout) / Mt
    xp = xg + Fx * P[1] / (Mt * G)                              # le centre de pression (Fx < 0 : il recule de F·h/W)
    # le contrôle : l'équilibre autour de la cheville. Le haut (au-delà) et le bas (le pied, la réaction du sol en x_p, le frottement
    # -Fx au sol) se compensent : leurs moments somment à zéro.
    haut_c = moment(sur_cheville, A, Fx, P)
    pieds = [(2 * m["pied"], pied)] if appui == "deux" else [(m["pied"], pied)]
    bas_c = moment(pieds, A) + (xp - A[0]) * (Mt * G) - (0.0 - A[1]) * (-Fx)
    r["_controle"] = np.max(np.abs(haut_c + bas_c)) if np.ndim(haut_c) else abs(haut_c + bas_c)
    r["xg"], r["xp"], r["masse"] = xg, xp, Mt
    return r


ARTS = ("epaule", "coude", "hanche", "genou", "cheville")


JAMBE = ("hanche", "genou", "cheville")


def choisir(c, r, ok):
    """La posture dont le plus grand couple DE JAMBE (hanche, genou, cheville) est le plus petit, parmi les permises (la règle de R-307) ;
    à égalité (au centième de N·m près), la plus petite somme des carrés des cinq couples."""
    pire = np.max(np.stack([r[k] for k in JAMBE]), axis=0)
    pire = np.where(ok, pire, np.inf)
    if not np.isfinite(pire).any():
        return None
    p0 = float(np.min(pire))
    egaux = pire <= p0 * (1.0 + 1e-3)
    somme = np.sum(np.stack([r[k] ** 2 for k in ARTS]), axis=0)
    somme = np.where(egaux, somme, np.inf)
    return int(np.argmin(somme))


def grille(c, genou_deg, appui):
    """Toutes les postures de la grille (a, g_, b), filtrées par les angles permis."""
    p = HYP["grille_deg"]
    a = np.arange(HYP["cheville_avant_deg"][0], HYP["cheville_avant_deg"][1] + 1e-9, p)
    g_ = np.arange(-30.0, 135.0 + 1e-9, p)
    b = np.arange(HYP["tronc_deg"][0], HYP["tronc_deg"][1] + 1e-9, p)
    A_, G_, B_ = np.meshgrid(a, g_, b, indexing="ij")
    A_, G_, B_ = A_.ravel(), G_.ravel(), B_.ravel()
    gen = A_ + G_
    han = B_ + G_
    ok = (gen >= genou_deg[0]) & (gen <= genou_deg[1]) & (han >= HYP["flexion_hanche_deg"][0]) & (han <= HYP["flexion_hanche_deg"][1])
    return A_[ok] * DEG, G_[ok] * DEG, B_[ok] * DEG


def posture_cherchee(c, mc, genou_deg, appui, bras):
    """Les gestes « au sol » et « sur une jambe » : la grille, puis la meilleure posture. bras = « sol » (les mains à la caisse posée)
    ou « pres » (le bras pend, l'avant-bras à l'horizontale : la caisse près du corps)."""
    a, g_, b = grille(c, genou_deg, appui)
    A, K, Hp, S = jambes_tronc(c, a, g_, b)
    ok = Hp[1] >= HYP["hanche_haute_min"] * c.H
    if bras == "sol":
        cote = HYP["caisse_cote_m"] * c.s
        xr = c.pointe                                           # la face arrière de la caisse, contre la pointe des pieds
        T = (np.full_like(a, xr + 0.5 * cote), np.full_like(a, 0.5 * cote))   # les mains sur ses côtés, à mi-hauteur
        # la jambe ne traverse pas la caisse : le genou n'est pas dedans, et le tibia passe au-dessus de son arête arrière
        dedans = (K[0] >= xr) & (K[0] <= xr + cote) & (K[1] <= cote)
        z_tibia = A[1] + (K[1] - A[1]) * np.clip((xr - A[0]) / np.where(np.abs(K[0] - A[0]) > 1e-12, K[0] - A[0], 1e-12), 0.0, 1.0)
        traverse = (K[0] > xr) & (z_tibia < cote)
        ok = ok & ~dedans & ~traverse
        rs, pts_s = [], []
        for coude in (+1, -1):                                  # les deux coudes possibles : réunis, puis la même règle de choix
            okb, E, W, P = bras_vers(c, S, T, coude)
            r = evaluer(c, A, K, Hp, S, E, W, P, mc, appui)
            r["_ok"] = ok & okb & (r["xp"] >= c.p_min) & (r["xp"] <= c.p_max)
            rs.append(r)
            pts_s.append((a, g_, b, A, K, Hp, S, E, W, P))
        n = len(a)
        r = {k: np.concatenate([rs[0][k], rs[1][k]]) for k in ARTS + ("xg", "xp", "_ok")}
        r["_controle"] = max(rs[0]["_controle"], rs[1]["_controle"])
        i = choisir(c, r, r["_ok"])
        if i is None:
            return None
        j = 0 if i < n else 1
        pts = pts_s[j]
        r = {k: (v[j * n:(j + 1) * n] if k in ARTS + ("xg", "xp") else v) for k, v in r.items()}
        i = i - j * n
    else:
        E, W, P = bras_fixes(c, S, (0.0, -1.0), (1.0, 0.0))
        r = evaluer(c, A, K, Hp, S, E, W, P, mc, appui)
        o = ok & (r["xp"] >= c.p_min) & (r["xp"] <= c.p_max)
        i = choisir(c, r, o)
        if i is None:
            return None
        pts = (a, g_, b, A, K, Hp, S, E, W, P)
    a, g_, b = pts[0], pts[1], pts[2]
    sortie = {k: float(r[k][i]) for k in ARTS}
    sortie.update({"xg": float(r["xg"][i]), "xp": float(r["xp"][i]), "controle": float(r["_controle"]),
                   "angles_deg": {"jambe_avant": round(float(a[i]) / DEG, 1), "genou_flexion": round(float(a[i] + g_[i]) / DEG, 1),
                                  "hanche_flexion": round(float(b[i] + g_[i]) / DEG, 1), "tronc": round(float(b[i]) / DEG, 1)},
                   "hanche_z": float(pts[5][1][i]), "pos_epaule": (float(pts[6][0][i]), float(pts[6][1][i])),
                   "pos_mains": (float(pts[9][0][i]), float(pts[9][1][i]))})
    return sortie


def debout(c, mc, bras, Fx=0.0):
    """Debout, le corps droit penché de φ autour des chevilles jusqu'à ce que le centre de pression soit au milieu du pied permis.
    bras = « pres » (le bras pend, l'avant-bras à l'horizontale), « tendus » (les bras à l'horizontale) ou « pousser » (les bras tendus
    vers la poignée, à la hauteur HYP["pousser_h_m"]·s)."""
    cible = 0.5 * (c.p_min + c.p_max)

    def poser(phi):
        a = np.array([phi])
        A, K, Hp, S = jambes_tronc(c, a, -a, a)
        if bras == "pres":
            E, W, P = bras_fixes(c, S, (0.0, -1.0), (1.0, 0.0))
        elif bras == "tendus":
            E, W, P = bras_fixes(c, S, (1.0, 0.0), (1.0, 0.0))
        else:
            h = HYP["pousser_h_m"] * c.s
            L = c.portee1 + c.portee2
            dz = h - S[1]
            dx = np.sqrt(np.maximum(L * L - dz * dz, 0.0))
            u = (dx / L, dz / L)
            E, W, P = bras_fixes(c, S, u, u)
        return A, K, Hp, S, E, W, P

    def xp_de(phi):
        A, K, Hp, S, E, W, P = poser(phi)
        return float(evaluer(c, A, K, Hp, S, E, W, P, mc, "deux", Fx)["xp"][0]) - cible

    lo, hi = -40 * DEG, 40 * DEG
    flo, fhi = xp_de(lo), xp_de(hi)
    if flo * fhi > 0:
        return None
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        fm = xp_de(mid)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    phi = 0.5 * (lo + hi)
    A, K, Hp, S, E, W, P = poser(phi)
    r = evaluer(c, A, K, Hp, S, E, W, P, mc, "deux", Fx)
    sortie = {k: float(r[k][0]) for k in ARTS}
    sortie.update({"xg": float(r["xg"][0]), "xp": float(r["xp"][0]), "controle": float(r["_controle"]),
                   "angles_deg": {"penche": round(phi / DEG, 2)}, "pos_mains": (float(P[0][0]), float(P[1][0])),
                   "pos_epaule": (float(S[0][0]), float(S[1][0]))})
    return sortie


def hanche_roulis(c, mc, w=None):
    """En appui sur une jambe (la marche), dans le plan frontal : la convention de R-307, le centre de masse du haut du corps et de la
    caisse sur la ligne du milieu, la hanche d'appui à w/2 de cette ligne, la jambe libre à w/2 de l'autre côté (m) :
    τ = g·[(m_tronc + m_bras + m)·w/2 + m_jambe·w]. R-309 a mesuré, sur un appui statique (la jambe penchée), 126 % de cette valeur.
    w : l'écart des deux hanches (m) ; par défaut, notre hypothèse (HYP["largeur_hanches"]·H)."""
    m = c.m
    w = c.w if w is None else w
    haut = m["tronc_tete"] + 2 * (m["bras"] + m["avant_bras"] + m["main"]) + mc
    jambe = m["cuisse"] + m["jambe"] + m["pied"]
    return G * (haut * 0.5 * w + jambe * w)


TACHES = [                                          # (clé, le nom sur la page, la fonction)
    ("pres", "Tenir la caisse près du corps (debout ; le bras pend, l'avant-bras à l'horizontale)"),
    ("tendus", "Tenir la caisse bras tendus (debout ; les bras à l'horizontale)"),
    ("accroupi", "La soulever du sol, accroupi (le genou plié de 60° au moins)"),
    ("penche", "La soulever du sol, penché (les jambes presque tendues)"),
    ("marche", "La porter en marchant (l'appui sur une jambe ; la caisse près du corps)"),
    ("marche_roulis", "La porter en marchant : la hanche de côté (l'appui sur une jambe)"),
    ("monter", "Monter une marche avec la caisse (le genou d'appui plié de 55 à 65°)"),
]


def calculer_tache(c, cle, mc):
    if cle == "pres":
        return debout(c, mc, "pres")
    if cle == "tendus":
        return debout(c, mc, "tendus")
    if cle == "accroupi":
        return posture_cherchee(c, mc, HYP["accroupi_genou_deg"], "deux", "sol")
    if cle == "penche":
        return posture_cherchee(c, mc, HYP["penche_genou_deg"], "deux", "sol")
    if cle == "marche":
        return posture_cherchee(c, mc, HYP["marche_genou_deg"], "un", "pres")
    if cle == "marche_roulis":
        return {"hanche_roulis": hanche_roulis(c, mc)}
    if cle == "monter":
        return posture_cherchee(c, mc, HYP["marche_genou_monter_deg"], "un", "pres")
    raise KeyError(cle)


def pousser(c, F):
    """Pousser un chariot avec la force F (N) : le corps droit penché, les bras tendus vers la poignée ; le centre de pression au milieu
    du pied permis. Rend les couples, l'angle et le frottement minimal μ = F / W."""
    r = debout(c, 0.0, "pousser", Fx=-F)
    if r is None:
        return None
    r["mu_min"] = F / (c.M * G)
    return r


GENOU_PAR_GESTE = {"accroupi": "accroupi_genou_deg", "penche": "penche_genou_deg", "marche": "marche_genou_deg",
                   "monter": "marche_genou_monter_deg"}


def bornes_touchees(c, cle, r, tol=0.51):
    """Les bornes de la recherche qu'une posture trouvée touche (à un demi-degré près, ou à 1 mm près) : la liste de leurs noms."""
    a, t = r["angles_deg"], []
    g0, g1 = HYP[GENOU_PAR_GESTE[cle]]
    if abs(a["genou_flexion"] - g1) < tol:
        t.append("genou à %g° (sa borne haute)" % g1)
    elif abs(a["genou_flexion"] - g0) < tol:
        t.append("genou à %g° (sa borne basse)" % g0)
    for nom, cle_hyp, angle in (("hanche", "flexion_hanche_deg", "hanche_flexion"), ("tronc", "tronc_deg", "tronc"),
                                ("jambe", "cheville_avant_deg", "jambe_avant")):
        b0, b1 = HYP[cle_hyp]
        if abs(a[angle] - b1) < tol:
            t.append("%s à %g° (sa borne haute)" % (nom, b1))
        elif abs(a[angle] - b0) < tol:
            t.append("%s à %g° (sa borne basse)" % (nom, b0))
    if abs(r["hanche_z"] - HYP["hanche_haute_min"] * c.H) < 1e-3:
        t.append("hanche au plus bas permis")
    if abs(r["xp"] - c.p_max) < 1e-3:
        t.append("centre de pression au bord avant permis")
    elif abs(r["xp"] - c.p_min) < 1e-3:
        t.append("centre de pression au bord arrière permis")
    return t


def fmt(x, d=1):
    return ("%." + str(d) + "f") % x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=None, help="le texte de la page (MOTEURS.md) : y réécrire les tableaux entre leurs marques")
    a = ap.parse_args()

    ref = Corps("humanoïde de référence (1,75 m, 70 kg)", H_REF, M_REF)
    m_n08, h_n08 = N08_ECRIT["masse_kg"], N08_ECRIT["H0_m"]
    chemin_tm = os.path.join(ICI, "taille-minimale.json")
    if os.path.exists(chemin_tm):                  # dans notre dépôt : la valeur écrite doit être celle de R-307
        tm = json.load(open(chemin_tm, encoding="utf-8"))
        assert float(tm["n08"]["masse_kg"]) == m_n08 and float(tm["n08"]["H0_m"]) == h_n08, "N0.8 a changé dans taille-minimale.json"
    corps = [ref,
             Corps("le grand robot (80 cm, 5,652 kg ; R-309)", 0.80, 5.652),
             Corps("N0.8 (36,8 cm, 0,665 kg ; R-307)", h_n08, m_n08)]

    sortie = {"date": "2026-12-05", "script": "navitek-recherche/couples_manutention.py", "G": G,
              "winter": {"longueurs_fraction_H": LONG, "masses_fraction_M": MASSE, "centres_de_masse": CDM},
              "hypotheses": HYP, "reference": {"H_m": H_REF, "M_kg": M_REF, "charges_kg": CHARGES_REF},
              "taches": [{"cle": k, "nom": n} for k, n in TACHES], "corps": []}
    controle_max = 0.0

    # 1. L'humanoïde de référence : chaque geste, chaque charge
    print("# 1. L'humanoïde de référence, %s : le couple par articulation (N·m)" % ref.nom)
    print("\nla hanche à %.3f m, l'épaule à %.3f m ; le pied de %.3f m (talon %.3f, pointe %.3f depuis la cheville) ; le centre de pression"
          " permis de %.3f à %.3f m ; les hanches à %.3f m l'une de l'autre\n" % (
              ref.za + ref.l["jambe"] + ref.l["cuisse"], ref.za + ref.l["jambe"] + ref.l["cuisse"] + ref.l["tronc"], ref.l["pied"],
              ref.talon, ref.pointe, ref.p_min, ref.p_max, ref.w))
    res_ref = {}
    for cle, nom in TACHES:
        res_ref[cle] = {}
        for mc in CHARGES_REF:
            r = calculer_tache(ref, cle, mc)
            res_ref[cle][str(mc)] = r
            if r and "controle" in r:
                controle_max = max(controle_max, r["controle"])
    for cle, nom in TACHES:
        print("## " + nom)
        if cle == "marche_roulis":
            print("| charge | hanche de côté |")
            print("|---|---|")
            for mc in CHARGES_REF:
                print("| %g kg | %s |" % (mc, fmt(res_ref[cle][str(mc)]["hanche_roulis"])))
            print()
            continue
        print("| charge | épaule | coude | hanche | genou | cheville | posture | x_G (m) |")
        print("|---|---|---|---|---|---|---|---|")
        for mc in CHARGES_REF:
            r = res_ref[cle][str(mc)]
            if r is None:
                print("| %g kg | aucune posture permise |" % mc)
                continue
            print("| %g kg | %s | %s | %s | %s | %s | %s | %.3f |" % (mc, fmt(r["epaule"]), fmt(r["coude"]), fmt(r["hanche"]),
                                                                    fmt(r["genou"]), fmt(r["cheville"]), r["angles_deg"], r["xg"]))
        print()
    print("## Pousser un chariot (la poignée à %.2f m, le corps droit penché, les bras tendus)" % (HYP["pousser_h_m"]))
    print("| F | épaule | coude | hanche | genou | cheville | penché | μ minimal |")
    print("|---|---|---|---|---|---|---|---|")
    res_pousser = {}
    for F in HYP["pousser_F_N"]:
        r = pousser(ref, F)
        res_pousser[str(F)] = r
        controle_max = max(controle_max, r["controle"])
        print("| %g N | %s | %s | %s | %s | %s | %.1f° | %.2f |" % (F, fmt(r["epaule"]), fmt(r["coude"]), fmt(r["hanche"]), fmt(r["genou"]),
                                                                  fmt(r["cheville"]), r["angles_deg"]["penche"], r["mu_min"]))
    print()

    # la sensibilité à l'écart des hanches : la largeur des hanches de la figure 4.1 de Winter (0,191 H) au lieu de notre 0,10 H
    w_winter = 0.191 * ref.H
    sens_hanches = {"w_hyp_m": ref.w, "w_winter_m": w_winter,
                    "roulis_hyp_Nm": {str(q): hanche_roulis(ref, q) for q in CHARGES_REF},
                    "roulis_winter_Nm": {str(q): hanche_roulis(ref, q, w_winter) for q in CHARGES_REF}}
    print("la hanche de côté, l'écart des hanches à 0,191 H (%.3f m) : %s N·m (0, 5, 10, 20 kg), au lieu de %s" % (
        w_winter, ", ".join("%.1f" % v for v in sens_hanches["roulis_winter_Nm"].values()),
        ", ".join("%.1f" % v for v in sens_hanches["roulis_hyp_Nm"].values())))

    # les bornes de la recherche que touchent les postures trouvées (au sol et sur une jambe), charge par charge
    bornes = {cle: {str(q): bornes_touchees(ref, cle, res_ref[cle][str(q)]) for q in CHARGES_REF} for cle in GENOU_PAR_GESTE}
    for cle, d_ in bornes.items():
        print("les bornes touchées, %s : %s" % (cle, " | ".join("%g kg : %s" % (float(q), ", ".join(v) or "aucune") for q, v in d_.items())))

    # 2. Le plus grand couple par articulation, sur tous les gestes, pour chaque charge
    def pires(res, rp=None):
        p = {}
        for k in ARTS + ("hanche_roulis",):
            p[k] = {}
        for cle, _ in TACHES:
            for q, r in res[cle].items():
                if r is None:
                    continue
                for k in ARTS + ("hanche_roulis",):
                    if k in r and (q not in p[k] or r[k] > p[k][q][0]):
                        p[k][q] = (r[k], cle)
        return p

    p_ref = pires(res_ref)
    print("## Le plus grand couple de chaque articulation, tous gestes confondus (N·m ; le geste qui le demande)")
    print("| articulation | " + " | ".join("%g kg" % q for q in CHARGES_REF) + " |")
    print("|---|" + "---|" * len(CHARGES_REF))
    for k in ARTS + ("hanche_roulis",):
        print("| %s | " % k + " | ".join("%s (%s)" % (fmt(p_ref[k][str(q)][0]), p_ref[k][str(q)][1]) for q in CHARGES_REF) + " |")
    print()

    # 3. Nos tailles : les mêmes gestes, la charge à la même part de la masse du corps
    parts = [q / M_REF for q in CHARGES_REF]
    servos = [("SG90@4.8", "TowerPro SG90 (4,8 V)"), ("MG92B@6", "TowerPro MG92B (6 V)"), ("XL330@6", "Dynamixel XL330-M288 (6 V)"),
              ("A15-1810@8.4", "KST A15-1810 (8,4 V)"), ("DS3240@6.8", "DSServo DS3240 (6,8 V)")]
    fiches = [(n, MN.SERVOS[k][0], MN.SERVOS[k][2], k) for k, n in servos]
    print("# 3. Nos tailles : la charge à la même part de la masse du corps (%s)" % ", ".join("%.1f %%" % (100 * x) for x in parts))
    tailles = []
    for c in corps:
        res = {}
        for cle, _ in TACHES:
            res[cle] = {}
            for x in parts:
                r = calculer_tache(c, cle, x * c.M)
                res[cle][str(round(x * c.M, 4))] = r
                if r and "controle" in r:
                    controle_max = max(controle_max, r["controle"])
        p = pires(res)
        charges = [round(x * c.M, 4) for x in parts]
        lignes = []
        for k in ARTS + ("hanche_roulis",):
            vals = [p[k][str(q)][0] for q in charges]
            gestes = [p[k][str(q)][1] for q in charges]
            # le servo le plus léger qui tient la charge du milieu (14 %) sans marge, et avec la marge μ = 2
            v = vals[2]
            sans = next((n for n, t, mm, _ in sorted(fiches, key=lambda f: f[2]) if t >= v), None)
            avec = next((n for n, t, mm, _ in sorted(fiches, key=lambda f: f[2]) if t >= 2 * v), None)
            lignes.append({"articulation": k, "couples_Nm": vals, "gestes": gestes, "servo_sans_marge": sans, "servo_marge_2": avec})
        tailles.append({"nom": c.nom, "H_m": c.H, "M_kg": c.M, "s": c.s, "charges_kg": charges, "lignes": lignes,
                        "detail": res, "pousser": {str(round(F * c.M / M_REF, 4)): pousser(c, F * c.M / M_REF) for F in HYP["pousser_F_N"]}})
        print("\n## %s : charges %s kg" % (c.nom, ", ".join("%.3g" % q for q in charges)))
        print("| articulation | " + " | ".join("%.3g kg" % q for q in charges) + " | servo (14 %, sans marge) | servo (14 %, marge ×2) |")
        print("|---|" + "---|" * (len(charges) + 2))
        for L_ in lignes:
            print("| %s | " % L_["articulation"] + " | ".join("%.3g" % v for v in L_["couples_Nm"]) + " | %s | %s |" % (
                L_["servo_sans_marge"] or "aucun de nos servos", L_["servo_marge_2"] or "aucun de nos servos"))
    # la loi d'échelle : le couple du corps seul (charge nulle) va comme M·H ; à densité égale, comme H⁴
    print("\n## La loi d'échelle : le corps seul (sans charge), rapporté à l'humanoïde de référence")
    print("| taille | M·H / (M·H)_réf | H⁴ / H⁴_réf | genou accroupi / réf | hanche de côté / réf |")
    print("|---|---|---|---|---|")
    loi = []
    for t in tailles:
        mh = (t["M_kg"] * t["H_m"]) / (M_REF * H_REF)
        h4 = (t["H_m"] / H_REF) ** 4
        g_acc = t["detail"]["accroupi"]["0.0"]["genou"] / res_ref["accroupi"]["0.0"]["genou"]
        h_rou = t["detail"]["marche_roulis"]["0.0"]["hanche_roulis"] / res_ref["marche_roulis"]["0.0"]["hanche_roulis"]
        loi.append({"nom": t["nom"], "MH": mh, "H4": h4, "genou_accroupi": g_acc, "hanche_roulis": h_rou})
        print("| %s | %.5f | %.5f | %.5f | %.5f |" % (t["nom"], mh, h4, g_acc, h_rou))

    # 4. Le côté du moteur : la réduction (un exemple : le genou qui monte une marche avec 20 kg)
    tau = res_ref["monter"]["20.0"]["genou"]
    w_out = math.radians(90.0)                    # le genou se tend d'environ 90° en une seconde (notre hypothèse, un ordre de grandeur)
    print("\n# 4. La réduction : le genou qui monte une marche avec 20 kg, %.1f N·m en sortie, %.2f rad/s (90° en une seconde)" % (tau, w_out))
    print("| rapport N | couple au moteur τ/(N·η) (N·m) | vitesse du moteur (tr/min) | inertie du rotor vue de la sortie (× J_m) |")
    print("|---|---|---|---|")
    reduc = []
    for N, eta, nom in REDUCTIONS:
        tm_ = tau / (N * eta)
        rpm = N * w_out * 60 / (2 * math.pi)
        reduc.append({"N": N, "eta": eta, "type": nom, "couple_moteur_Nm": tm_, "tr_min": rpm, "inertie_x": N * N})
        print("| %d (%s, η = %.2f) | %.2f | %.0f | %d |" % (N, nom, eta, tm_, rpm, N * N))
    chaleur = []
    for N, eta, nom in REDUCTIONS:
        P = (TAU_TENU / (N * eta * KM_EXEMPLE)) ** 2
        chaleur.append({"N": N, "eta": eta, "type": nom, "P_W": P})
    print("la chaleur pour tenir %.0f N·m à la sortie, le même moteur (K_m = %.2f N·m/√W) : %s" % (
        TAU_TENU, KM_EXEMPLE, " ; ".join("N = %d : %.3g W" % (c["N"], c["P_W"]) for c in chaleur)))

    # N2 : les mêmes gestes, la caisse à 14 % de sa masse
    n2 = Corps("N2 (1 m, 15 kg estimés)", N2_H, N2_M)
    res_n2 = {cle: calculer_tache(n2, cle, (10.0 / M_REF) * n2.M) for cle, _ in TACHES}
    for r in res_n2.values():
        if r and "controle" in r:
            controle_max = max(controle_max, r["controle"])
    pire_n2 = {}
    for k in ARTS + ("hanche_roulis",):
        vals = [(r[k], cle) for cle, r in res_n2.items() if r and k in r]
        pire_n2[k] = max(vals)
    print("N2 (1 m, 15 kg), la caisse de %.2f kg : %s" % ((10.0 / M_REF) * n2.M, " ; ".join(
        "%s %.1f N·m (%s)" % (k, v, g) for k, (v, g) in pire_n2.items())))

    # 5. La part du robot qui serait du moteur : la somme des couples de jambe (les dix articulations des deux jambes, la caisse à
    # 14 % de la masse du corps), divisée par la densité de couple d'une technique (son couple de crête par kilogramme)
    print("\n# 5. La masse de moteurs des jambes, en part de la masse du robot (la caisse à 14 % du corps ; sans marge, puis marge ×2)")
    masses = []
    for t_ in tailles:
        L_ = {l["articulation"]: l["couples_Nm"][2] for l in t_["lignes"]}
        # par jambe : le tangage de la hanche, la hanche de côté, le genou, la cheville ; la cheville de côté comptée comme la hanche de
        # côté (R-307 les trouve à 4 % l'une de l'autre dans l'appui sur une jambe)
        somme = 2 * (L_["hanche"] + L_["hanche_roulis"] + L_["genou"] + L_["cheville"] + L_["hanche_roulis"])
        ligne = {"nom": t_["nom"], "M_kg": t_["M_kg"], "somme_couples_jambes_Nm": somme, "techniques": []}
        for nom, tau_t, m_t, src in TECHNIQUES:
            rho = tau_t / m_t
            part = somme / rho / t_["M_kg"]
            ligne["techniques"].append({"technique": nom, "densite_Nm_kg": rho, "part": part, "part_marge2": 2 * part, "source": src})
            print("| %s | %s | %.1f N·m/kg | %.0f %% | %.0f %% |" % (t_["nom"], nom, rho, 100 * part, 200 * part))
        masses.append(ligne)

    print("\nle contrôle d'équilibre (le haut et le bas de la cheville, la somme de leurs moments) : au plus %.2e N·m" % controle_max)
    assert controle_max < 1e-6, "l'équilibre ne se ferme pas : une masse ou une force est comptée d'un côté seulement"

    sortie.update({"reference_resultats": res_ref, "pousser": res_pousser, "pires_reference": {k: {q: list(v) for q, v in d.items()}
                                                                                               for k, d in p_ref.items()},
                   "tailles": tailles, "loi_echelle": loi, "reduction_exemple": {"tau_Nm": tau, "w_rad_s": w_out, "lignes": reduc},
                   "servos": [{"nom": n, "couple_Nm": t, "masse_kg": mm, "cle": k} for n, t, mm, k in fiches],
                   "masse_moteurs": masses, "sensibilite_hanches": sens_hanches, "bornes_touchees": bornes,
                   "chaleur_tenir": {"Km_Nm_racineW": KM_EXEMPLE, "tau_Nm": TAU_TENU, "lignes": chaleur},
                   "n2": {"H_m": N2_H, "M_kg": N2_M, "caisse_kg": (10.0 / M_REF) * N2_M, "pires": {k: list(v) for k, v in pire_n2.items()}},
                   "controle_max_Nm": controle_max})

    def propre(o):
        if isinstance(o, dict):
            return {k: propre(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [propre(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return round(float(o), 5)
        if isinstance(o, np.integer):
            return int(o)
        return o

    sortie = propre(sortie)
    chemin = os.path.join(ICI, "couples-manutention.json")
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=1)
    print("\nécrit :", chemin)
    if a.md:
        ecrire_md(a.md, tableaux_md(sortie))
        print("tableaux réécrits dans :", a.md)


# ---------------------------------------------------------------------------------------- les tableaux du texte (MOTEURS.md)
NOMS = {"epaule": "Épaule", "coude": "Coude", "hanche": "Hanche (tangage)", "genou": "Genou", "cheville": "Cheville",
        "hanche_roulis": "Hanche, de côté (roulis)"}
GESTES = {"pres": "Tenir la caisse près du corps", "tendus": "La tenir bras tendus", "accroupi": "La soulever du sol, accroupi",
          "penche": "La soulever du sol, penché", "marche": "La porter en marchant", "marche_roulis": "La porter en marchant",
          "monter": "Monter une marche avec elle"}
LIGNES_GESTES = [("pres", "epaule"), ("pres", "hanche"), ("pres", "cheville"),
                 ("tendus", "epaule"), ("tendus", "coude"), ("tendus", "hanche"),
                 ("accroupi", "hanche"), ("accroupi", "genou"), ("accroupi", "cheville"), ("accroupi", "epaule"),
                 ("penche", "hanche"), ("penche", "genou"),
                 ("marche", "genou"), ("marche_roulis", "hanche_roulis"),
                 ("monter", "hanche"), ("monter", "genou"), ("monter", "cheville")]


def nf(x, d=1):
    return (("%." + str(d) + "f") % x).replace(".", ",")


def sig(x, n=3):
    """n chiffres significatifs, la virgule décimale."""
    if x == 0:
        return "0"
    d = max(0, n - 1 - int(math.floor(math.log10(abs(x)))))
    return nf(x, d)


def milliers(x):
    """Un entier avec une espace entre les milliers : 10 000."""
    return format(int(round(x)), ",").replace(",", " ")


def posture_txt(r):
    a = r["angles_deg"]
    if "penche" in a:
        p = a["penche"]
        return "debout, penché de %s° %s" % (nf(abs(p)), "en avant" if p >= 0 else "en arrière")
    t = a["tronc"]
    tronc = ("tronc penché de %s° en avant" % nf(t, 0)) if t > 0 else (("tronc penché de %s° en arrière" % nf(-t, 0)) if t < 0 else "tronc droit")
    h = a["hanche_flexion"]
    hanche = ("hanche pliée de %s°" % nf(h, 0)) if h >= 0 else ("hanche tendue de %s° en arrière" % nf(-h, 0))
    return "genou plié de %s°, %s, %s" % (nf(a["genou_flexion"], 0), hanche, tronc)


def tableaux_md(s):
    """Les tableaux de la page, en markdown, depuis les résultats (le dict écrit dans couples-manutention.json)."""
    R, Q = s["reference_resultats"], [str(q) for q in s["reference"]["charges_kg"]]
    t = {}
    L_ = ["| Geste | Articulation | Sans caisse | 5 kg | 10 kg | 20 kg | La posture trouvée, avec 20 kg |", "|---|---|---|---|---|---|---|"]
    avant = None
    for g, k in LIGNES_GESTES:
        vals = [R[g][q][k] for q in Q]
        premier = GESTES[g] != avant                            # le geste écrit sur sa première ligne seulement
        nom_g = "**%s**" % GESTES[g] if premier else ""
        if g == "marche_roulis":
            post = "la convention de R-307 (plus bas)"
        else:
            post = posture_txt(R[g][Q[-1]]) if premier else "″"   # « ″ » : la même posture que la ligne du dessus
        avant = GESTES[g]
        L_.append("| %s | %s | %s | %s | %s | %s | %s |" % (nom_g, NOMS[k], *[nf(v) for v in vals], post))
    t["couples-gestes"] = "\n".join(L_)
    P = s["pires_reference"]
    L_ = ["| Articulation | Sans caisse | 5 kg | 10 kg | 20 kg | Le geste qui le demande, avec 20 kg |", "|---|---|---|---|---|---|"]
    for k in ("epaule", "coude", "hanche", "genou", "cheville", "hanche_roulis"):
        L_.append("| %s | %s | %s | %s | %s | %s |" % (NOMS[k], *[nf(P[k][q][0]) for q in Q], GESTES[P[k][Q[-1]][1]].lower()))
    t["couples-pires"] = "\n".join(L_)
    L_ = ["| Poussée | Le corps penché de | Frottement minimal μ | Épaule | Coude | Hanche | Genou | Cheville |", "|---|---|---|---|---|---|---|---|"]
    for F, r in s["pousser"].items():
        L_.append("| %s N | %s° | %s | %s | %s | %s | %s | %s |" % (nf(float(F), 0), nf(r["angles_deg"]["penche"]), nf(r["mu_min"], 2),
                                                                  nf(r["epaule"]), nf(r["coude"]), nf(r["hanche"]), nf(r["genou"]),
                                                                  nf(r["cheville"])))
    t["couples-pousser"] = "\n".join(L_)
    T = s["tailles"]
    ent = ["| Articulation | %s m, %s kg : caisse de %s kg | %s cm, %s kg : %s kg | Le servo qui tient (sans marge ; marge ×2) | %s cm, %s kg : %s g | Le servo qui tient (sans marge ; marge ×2) |"
           % (nf(T[0]["H_m"], 2), nf(T[0]["M_kg"], 0), nf(T[0]["charges_kg"][2], 0),
              nf(100 * T[1]["H_m"], 0), nf(T[1]["M_kg"], 2), nf(T[1]["charges_kg"][2], 2),
              nf(100 * T[2]["H_m"], 1), nf(T[2]["M_kg"], 3), nf(1000 * T[2]["charges_kg"][2], 0)),
           "|---|---|---|---|---|---|"]
    for i, k in enumerate(("epaule", "coude", "hanche", "genou", "cheville", "hanche_roulis")):
        l0, l1, l2 = T[0]["lignes"][i], T[1]["lignes"][i], T[2]["lignes"][i]
        assert l0["articulation"] == l1["articulation"] == l2["articulation"] == k
        sv = lambda l: "%s ; %s" % (l["servo_sans_marge"] or "aucun des nôtres", l["servo_marge_2"] or "aucun des nôtres")
        ent.append("| %s | %s N·m | %s N·m | %s | %s N·m | %s |" % (NOMS[k], nf(l0["couples_Nm"][2]), sig(l1["couples_Nm"][2]), sv(l1),
                                                               sig(l2["couples_Nm"][2]), sv(l2)))
    t["couples-tailles"] = "\n".join(ent)
    X = s["reduction_exemple"]
    L_ = ["| Rapport N | La réduction | Rendement η (supposé) | Couple au moteur τ/(N·η) | Vitesse du moteur | L'inertie du rotor vue du genou (en fois celle du rotor, N²) |",
          "|---|---|---|---|---|---|"]
    for l in X["lignes"]:
        L_.append("| %d | %s | %s | %s N·m | %s tr/min | %s |" % (l["N"], l["type"], nf(l["eta"], 2), sig(l["couple_moteur_Nm"]),
                                                              milliers(l["tr_min"]), milliers(l["inertie_x"])))
    t["couples-reduction"] = "\n".join(L_)
    C = s["chaleur_tenir"]
    L_ = ["| Rapport N | Rendement η (supposé) | Le couple du moteur, τ/(N·η) | La chaleur pour tenir, (τ/(N·η·K_m))² |", "|---|---|---|---|"]
    for l in C["lignes"]:
        tm_ = C["tau_Nm"] / (l["N"] * l["eta"])
        L_.append("| %d | %s | %s N·m | %s W |" % (l["N"], nf(l["eta"], 2), sig(tm_), sig(l["P_W"])))
    t["couples-chaleur"] = "\n".join(L_)
    Mm = s["masse_moteurs"]
    noms_t = [x["technique"] for x in Mm[0]["techniques"]]
    ent = ["| Technique (sa densité de couple) | " + " | ".join("%s, %s kg : sans marge ; marge ×2" % (m["nom"].split(" (")[0], sig(m["M_kg"], 3).rstrip("0").rstrip(","))
                                                               for m in Mm) + " |",
           "|---|" + "---|" * len(Mm)]
    for j, nom in enumerate(noms_t):
        rho = Mm[0]["techniques"][j]["densite_Nm_kg"]
        ent.append("| %s (%s N·m/kg) | " % (nom, nf(rho)) + " | ".join(
            "%s %% ; %s %%" % (nf(100 * m["techniques"][j]["part"], 0), nf(100 * m["techniques"][j]["part_marge2"], 0)) for m in Mm) + " |")
    ent.append("| La somme des couples des deux jambes | " + " | ".join("%s N·m" % sig(m["somme_couples_jambes_Nm"], 3) for m in Mm) + " |")
    t["couples-masse"] = "\n".join(ent)
    # les bornes de la recherche, et celles que touchent les postures trouvées
    H = s["hypotheses"]
    commun = ("la jambe penchée de %s à %s° en avant ; la hanche pliée de %s à %s° ; le tronc penché de %s à %s° ; la hanche à %s H du sol "
              "au moins ; le centre de pression dans la moitié centrale du pied" % (
                  nf(H["cheville_avant_deg"][0], 0), nf(H["cheville_avant_deg"][1], 0), nf(H["flexion_hanche_deg"][0], 0),
                  nf(H["flexion_hanche_deg"][1], 0), nf(H["tronc_deg"][0], 0), nf(H["tronc_deg"][1], 0), nf(H["hanche_haute_min"], 2)))
    L_ = ["| Geste | Le genou plié de | Sans caisse | 5 kg | 10 kg | 20 kg |", "|---|---|---|---|---|---|"]
    for cle in ("accroupi", "penche", "marche", "monter"):
        g0, g1 = H[GENOU_PAR_GESTE[cle]]
        cases = []
        for q in Q:
            v = s["bornes_touchees"][cle][q]
            cases.append(" ; ".join(x.replace(".", ",") for x in v) if v else "aucune")
        L_.append("| %s | de %s à %s° | %s |" % (GESTES[cle], nf(g0, 0), nf(g1, 0), " | ".join(cases)))
    t["couples-bornes"] = ("Les bornes communes : " + commun + ".\n\n" + "\n".join(L_)).replace("-1", "−1")
    return t


def ecrire_md(chemin, tableaux):
    """Remplace, dans le texte, ce qui est entre <!-- debut: X --> et <!-- fin: X --> par le tableau X (les marques restent)."""
    md = open(chemin, encoding="utf-8").read()
    for cle, tab in tableaux.items():
        motif = re.compile(r"<!-- debut: %s -->.*?<!-- fin: %s -->" % (re.escape(cle), re.escape(cle)), re.S)
        if not motif.search(md):
            print("(pas de marque « %s » dans %s : tableau non écrit)" % (cle, chemin))
            continue
        md = motif.sub(lambda m: "<!-- debut: %s -->\n%s\n<!-- fin: %s -->" % (cle, tab, cle), md)
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)


if __name__ == "__main__":
    sys.exit(main())
