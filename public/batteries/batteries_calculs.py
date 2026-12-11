"""Les calculs de la page /batteries de navitekrobolabs.com (le fondateur, 7.12.2026 12:54 : « On va ajouter une page sur le site Navitek
/batteries, c'est la page qui manque »).

Tout ce que la page chiffre sur les batteries de nos robots se refait ici, et seulement ici : les fiches des cellules et des moteurs
(chaque valeur avec la clé de sa source, BATTERIES-sources.json), la puissance que nos simulations mesurent quand elles la mesurent, les
hypothèses (nommées, dans HYP), puis :
  1. l'énergie par kilo et la puissance de chaque cellule lue ;
  2. le branchement direct : quelles batteries restent, de la pleine charge à la décharge, dans la plage de tension de chaque moteur ;
  3. la puissance de chaque robot (mesurée en simulation, ou estimée depuis les fiches) ;
  4. le dimensionnement : la batterie choisie, son énergie, l'autonomie estimée, le courant moyen et le courant de pointe ;
  5. les humanoïdes : ce qui se déduit de leurs chiffres publiés (l'énergie du G1, la puissance moyenne d'une autonomie annoncée).

Les symboles (le § 2 de la page) :
  N_s  le nombre de cellules en série ;            V_c   la tension d'une cellule (nominale, pleine, vide) ;
  V    la tension de la batterie, N_s V_c ;          Q     sa capacité (Ah) ;          E = V Q, son énergie (Wh) ;
  P    la puissance demandée par le robot (W) ;     eta   le rendement du régulateur ;  k_u   la part de l'énergie qu'on s'autorise ;
  t = k_u E eta / P, l'autonomie (h) ;              I = P / (eta V), le courant moyen tiré de la batterie (A) ;
  I_pk la somme des courants bloqués des moteurs (le pire cas : tous bloqués en même temps) ;
  C    le taux de décharge : I / Q (un taux de 1 C vide la batterie en une heure).

    python -X utf8 batteries_calculs.py            -> écrit batteries-calculs.json à côté du script (et l'affiche en résumé)

Python 3 seul, aucune bibliothèque : il tourne seul, dans un dossier vide, et réécrit le même json."""
import json
import os

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "batteries-calculs.json")

# ---------------------------------------------------------------------------------------------------------------------------------
# Les hypothèses : chacune nommée ; la page les dit.
HYP = {
    "k_u": 0.9,          # la part de l'énergie qu'on s'autorise (on ne vide pas une batterie au lithium jusqu'à sa tension de fin)
    "eta": 0.9,          # le rendement d'un régulateur abaisseur (la fiche Pololu lue : 80 à 95 %, pololu-d36v50f6)
    "f_bas": 0.3,        # le grand robot : la part du courant bloqué que tire en moyenne un servo de jambe en marchant (fourchette)
    "f_milieu": 0.5,     #   R-309 : ses hanches de côté sont à leur couple maximal de 46 à 77 % du temps ; nous prenons 0,3, 0,5, 0,7
    "f_haut": 0.7,
    "kt_sg90_Nm_par_A": 0.277,   # notre modèle des watts au banc (R-161, rl_n0.py) : un SG90 vu de sa sortie, 0,18 N·m pour 0,65 A
    "tolerance_V": 0.1,  # le branchement direct : la tension nominale de la batterie peut être 0,1 V sous la tension minimale du moteur
    "chute_V": 0.5,      # la chute d'un régulateur abaisseur : sa batterie vide doit rester 0,5 V au-dessus de sa sortie
}

# ---------------------------------------------------------------------------------------------------------------------------------
# Les cellules, lues sur leurs fiches (la clé de la source entre crochets dans la page). Tensions par cellule (V), capacité (Ah),
# masse (g), courant continu maximal (A). « v_vide » : la tension où nous arrêtons la décharge (la règle de la page, § 7).
CELLULES = [
    {"nom": "LiPo, pack de modélisme 2S 1 300 mAh 45C (Gens Ace)", "chimie": "LiPo", "cellules": 2, "v_nom": 3.7, "v_pleine": 4.2,
     "v_vide": 3.0, "q_Ah": 1.3, "masse_g": 90.0, "i_max_A": 45 * 1.3, "cycles": None,
     "source": "prix-gensace-2s1300", "note": "un pack : la masse compte le fil, la prise et l'emballage"},
    {"nom": "Li-ion 18650, Samsung INR18650-25R", "chimie": "Li-ion (NCA)", "cellules": 1, "v_nom": 3.6, "v_pleine": 4.2, "v_vide": 3.0,
     "q_Ah": 2.5, "masse_g": 45.0, "i_max_A": 20.0, "cycles": None, "source": "samsung-25r",
     "note": "la masse : le maximum de la fiche (43,5 g mesurés) ; fin de décharge de la fiche : 2,5 V"},
    {"nom": "Li-ion 21700, Molicel INR-21700-P45B", "chimie": "Li-ion", "cellules": 1, "v_nom": 3.6, "v_pleine": 4.2, "v_vide": 3.0,
     "q_Ah": 4.5, "masse_g": 70.0, "i_max_A": 45.0,
     "cycles": "au moins 80 % de la capacité mesurée à 4,5 A (4,20 Ah) après 500 cycles à 4,5 A", "source": "molicel-p45b",
     "note": "la masse : le maximum de la fiche ; fin de décharge de la fiche : 2,5 V"},
    {"nom": "LiFePO4 26650, Lithium Werks ANR26650M1B", "chimie": "LiFePO4", "cellules": 1, "v_nom": 3.3, "v_pleine": 3.6, "v_vide": 2.5,
     "q_Ah": 2.6, "masse_g": 76.0, "i_max_A": 52.0, "cycles": "plus de 4 000 cycles à 1C, vidée à 100 %", "source": "lithiumwerks-26650",
     "note": "8,58 Wh publiés ; 2 V : sa tension minimale"},
    {"nom": "NiMH AA, Panasonic eneloop BK-3MCC", "chimie": "NiMH", "cellules": 1, "v_nom": 1.2, "v_pleine": 1.375, "v_vide": 1.0,
     "q_Ah": 2.0, "masse_g": 27.0, "i_max_A": None, "cycles": None, "source": "eneloop-bk3mcc",
     "note": "1,375 V chargée : nos fichiers (4 piles à 5,5 V, choix-moteurs.json) ; aucun courant maximal publié"},
]
SOLIDE = {"nom": "électrolyte solide, échantillon QuantumScape QSE-5 (non vendu)", "wh_kg": 301, "wh_l": 844, "e_Wh": 21.6,
          "source": "quantumscape-qse5", "note": "mesuré sur un échantillon de 2024, à C/5 et 25 °C"}

# ---------------------------------------------------------------------------------------------------------------------------------
# Les moteurs de nos robots, lus sur leurs fiches. Plage de tension (V) ; courants (A) ; None : non publié dans les pages ouvertes.
MOTEURS = {
    "SG90": {"nom": "TowerPro SG90", "v_min": 4.8, "v_max": 6.0, "v_service": 5.0, "i_repos": 0.010, "i_marche": "0,10 à 0,25",
             "i_bloque": 0.65, "i_bloque_texte": "0,36 mesuré ; « jusqu'à environ 0,65 »",
             "sources": ["towerpro-sg90", "protosupplies-sg90", "pcboard-sg90"],
             "note": "TowerPro : 4,8 V seulement, aucun courant ; un revendeur : 4,8 à 6 V ; les courants : deux revendeurs, à 5 V"},
    "MG92B": {"nom": "TowerPro MG92B", "v_min": 5.0, "v_max": 6.6, "v_service": 6.0, "i_repos": None, "i_marche": None,
              "i_bloque": None, "couple_bloque_Nm": 0.343, "sources": ["towerpro-mg92b", "adafruit-mg92b"],
              "note": "aucun courant publié ; pour le pire cas, notre hypothèse : I = couple / 0,277 N·m/A (le SG90 de notre modèle)"},
    "DS3240": {"nom": "DSServo DS3240", "v_min": 4.8, "v_max": 6.8, "v_service": 6.8, "i_repos": 0.005, "i_marche": None,
               "i_bloque": 3.9, "couple_bloque_Nm": 45 * 0.0980665, "sources": ["evelta-ds3240"],
               "note": "un revendeur (Evelta) ; 5 mA à l'arrêt et 3,9 A bloqué, à 6,8 V"},
    "KST": {"nom": "KST A15-1810", "v_min": 6.0, "v_max": 8.4, "v_service": 8.4, "i_repos": None, "i_marche": None, "i_bloque": None,
            "couple_bloque_Nm": 20 * 0.0980665, "sources": ["kst-a15-1810"],
            "note": "aucun courant publié ; pour le pire cas, notre hypothèse : la même constante de couple que le DS3240"},
    "STS3215": {"nom": "Feetech STS3215 (version 7,4 V)", "v_min": 4.0, "v_max": 7.4, "v_service": 7.4, "i_repos": 0.006,
                "i_marche": "0,15 à vide ; 0,65 à son couple nominal", "i_vide": 0.15, "i_nominal": 0.65, "i_bloque": 2.5,
                "sources": ["feetech-sts3215"], "note": "la fiche du fabricant, à 7,4 V (2 A bloqué à 6 V)"},
    "Pololu4753": {"nom": "Pololu #4753 (50:1, 12 V)", "v_min": None, "v_max": None, "v_service": 12.0, "i_repos": None,
                   "i_vide": 0.2, "i_marche": "0,2 à vide ; 0,66 au rendement maximal", "i_bloque": 5.5, "couple_bloque_Nm": 21 * 0.0980665,
                   "sources": ["pololu-4753"], "note": "le fabricant, à 12 V (le blocage est extrapolé par Pololu)"},
    "XC330": {"nom": "Dynamixel XC330-M288-T", "v_min": 3.7, "v_max": 6.0, "v_service": 5.0, "i_repos": 0.017, "i_marche": None,
              "i_bloque": 1.80, "kt_Nm_par_A": 0.517, "sources": ["robotis-xc330"], "note": "le fabricant, à 5 V (2,15 A à 6 V)"},
    "XL330": {"nom": "Dynamixel XL330-M288-T", "v_min": 3.7, "v_max": 6.0, "v_service": 5.0, "i_repos": 0.017, "i_marche": None,
              "i_bloque": 1.47, "sources": ["robotis-xl330"], "note": "le fabricant, à 5 V (1,74 A à 6 V)"},
}

# La puissance que nos simulations mesurent (leurs fichiers, lus le 7.12.2026).
BANC_N08 = {"course": "N0.8-R304-R-150333", "banc": "banc-course-80-110", "commande_cm_s": 90, "vitesse_cm_s": 75.29,
            "watts_meca": 7.431, "watts_joule": 43.568}
BANC_N01 = {"course": "N0.1-R263-T-MK2J3-150261", "cahier": "R-263", "vitesse_cm_s": 65.08, "watts_meca": 3.087, "watts_joule": 17.844,
            "note": "la course de la page /moteurs, le 29.11 ; le record de N0.1 est monté le soir même à 65,35 cm/s (R-267)"}
ROUES = {"couple_max_Nm": 0.24, "vitesse_max_rad_s": 9.4}          # R-ROUES-conception.md : rouler 50 cm en 2,5 s, au banc
MAIN_COUPLE_95_Nm = 0.241                                            # R-306 § 12 : le 95e centile du couple, la course borne-170322
RPI5_ALIM_W = 27.0                                                   # l'alimentation officielle du Raspberry Pi 5 (prix-rpi-27w)


def r(x, d=2):
    return None if x is None else round(x, d)


def cellule(c):
    """L'énergie (Wh), l'énergie par kilo, la puissance continue au plus (à la tension nominale : une borne haute, la tension baisse
    sous un fort courant), le taux C de la fiche."""
    e = c["cellules"] * c["v_nom"] * c["q_Ah"]
    p = None if c["i_max_A"] is None else c["cellules"] * c["v_nom"] * c["i_max_A"]
    return dict(c, e_Wh=r(e), wh_kg=r(e / (c["masse_g"] / 1000.0), 1),
                p_max_W=r(p, 1), w_kg=None if p is None else r(p / (c["masse_g"] / 1000.0), 0),
                taux_C=None if c["i_max_A"] is None else r(c["i_max_A"] / c["q_Ah"], 1))


def direct(moteur, c):
    """Peut-on brancher N_s cellules directement sur ce moteur ? Oui si la batterie pleine ne dépasse pas la tension maximale du moteur
    et si sa tension nominale atteint sa tension minimale (en fin de décharge, elle descend sous la nominale : le moteur y perd de la
    force). Rend le N_s qui convient, ou None."""
    for n in range(1, 13):
        if n * c["v_pleine"] <= moteur["v_max"] + 1e-9 and n * c["v_nom"] >= moteur["v_min"] - HYP["tolerance_V"] - 1e-9:
            return {"n_s": n, "v_pleine": r(n * c["v_pleine"]), "v_nom": r(n * c["v_nom"]), "v_vide": r(n * c["v_vide"])}
    return None


def ns_regulateur(v_sortie, c, chute=HYP["chute_V"]):
    """Le plus petit N_s dont la batterie vide reste au-dessus de la tension de sortie d'un régulateur abaisseur, plus sa chute."""
    n = 1
    while n * c["v_vide"] < v_sortie + chute:
        n += 1
    return n


def autonomie(e_Wh, p_W, k_u=HYP["k_u"], eta=HYP["eta"]):
    return k_u * e_Wh * eta / p_W


def main():
    cel = [cellule(c) for c in CELLULES]
    par_chimie = {c["chimie"]: c for c in cel}

    # 2. le branchement direct, moteur par moteur
    branche = []
    for k, m in MOTEURS.items():
        if m["v_min"] is None:
            continue
        ligne = {"moteur": m["nom"], "plage_V": "%s à %s" % (m["v_min"], m["v_max"]), "options": {}}
        for c in cel:
            d = direct(m, c)
            ligne["options"][c["chimie"]] = d
        branche.append(ligne)

    # 3. la puissance de chaque robot
    kt = HYP["kt_sg90_Nm_par_A"]
    mg92b_bloque = MOTEURS["MG92B"]["couple_bloque_Nm"] / kt                  # notre hypothèse (aucun courant publié)
    ds = MOTEURS["DS3240"]
    kst_bloque = MOTEURS["KST"]["couple_bloque_Nm"] / (ds["couple_bloque_Nm"] / ds["i_bloque"])   # notre hypothèse
    sts = MOTEURS["STS3215"]
    po = MOTEURS["Pololu4753"]
    xc = MOTEURS["XC330"]

    n08_P = BANC_N08["watts_meca"] + BANC_N08["watts_joule"]
    n08_pic_moteurs_W = 13 * MOTEURS["SG90"]["i_bloque"] * MOTEURS["SG90"]["v_service"] + 4 * mg92b_bloque * MOTEURS["MG92B"]["v_service"]

    gr_jambes = {f: 8 * ds["v_service"] * ds["i_bloque"] * HYP[f] + 2 * MOTEURS["KST"]["v_service"] * kst_bloque * HYP[f]
                 for f in ("f_bas", "f_milieu", "f_haut")}
    b0_vide_W = 6 * sts["v_service"] * sts["i_vide"]                       # B0 replié : notre hypothèse = le courant à vide de la fiche (150 mA ; à l'arrêt, la fiche donne 6 mA)
    b0_nominal_W = 6 * sts["v_service"] * sts["i_nominal"]                 # B0 au couple nominal de ses six servos (borne haute)
    gr_P = {f: gr_jambes[f] + b0_vide_W for f in gr_jambes}
    gr_pic_W = 8 * ds["v_service"] * ds["i_bloque"] + 2 * MOTEURS["KST"]["v_service"] * kst_bloque + 6 * sts["v_service"] * sts["i_bloque"]

    i_roue = po["i_vide"] + (po["i_bloque"] - po["i_vide"]) * ROUES["couple_max_Nm"] / po["couple_bloque_Nm"]   # le moteur, droit
    roues_W = 2 * po["v_service"] * i_roue
    base_P_haut = roues_W + b0_nominal_W + RPI5_ALIM_W
    base_P_bas = 2 * po["v_service"] * po["i_vide"] + b0_vide_W                  # sans l'ordinateur (sa consommation n'est pas lue)
    base_pic_W = 2 * po["v_service"] * po["i_bloque"] + 6 * sts["v_service"] * sts["i_bloque"] + RPI5_ALIM_W

    main_I_95 = MAIN_COUPLE_95_Nm / xc["kt_Nm_par_A"]
    main_P_95 = 16 * xc["v_service"] * main_I_95                      # le 95e centile du couple de chacun : ce n'est pas une borne haute
    main_pic_A = 16 * xc["i_bloque"]
    main_P_bloques = 16 * xc["v_service"] * xc["i_bloque"]            # les seize bloqués à la fois, sous 5 V : la borne haute (144 W)

    # 4. le dimensionnement
    def pack(chimie, n_s, n_p):
        """n_s × n_p de la cellule lue ; un pack de modélisme compte déjà ses cellules en série (« cellules »)."""
        c = par_chimie[chimie]
        q = c["q_Ah"] * n_p
        n_s = n_s * c["cellules"]
        return {"chimie": chimie, "cellule": c["nom"], "n_s": n_s, "n_p": n_p, "v_nom": r(n_s * c["v_nom"]),
                "v_pleine": r(n_s * c["v_pleine"]), "v_vide": r(n_s * c["v_vide"]), "q_Ah": r(q), "e_Wh": r(n_s * c["v_nom"] * q, 1),
                "masse_cellules_g": r(n_s // c["cellules"] * n_p * c["masse_g"], 0), "i_max_A": r(c["i_max_A"] * n_p if c["i_max_A"] else None, 1),
                "source": c["source"]}

    def dim(nom, P, pic_W, pk, P_bas=None, P_haut=None, note=""):
        e = pk["e_Wh"]
        t = autonomie(e, P)
        i_moy = P / (HYP["eta"] * pk["v_nom"])
        i_pic = pic_W / (HYP["eta"] * pk["v_vide"])
        out = {"robot": nom, "P_W": r(P, 1), "pack": pk, "t_min": r(60 * t, 0), "i_moy_A": r(i_moy, 1), "C_moy": r(i_moy / pk["q_Ah"], 1),
               "pic_moteurs_W": r(pic_W, 0), "i_pic_A": r(i_pic, 1), "C_pic": r(i_pic / pk["q_Ah"], 1),
               "pic_tenu": (pk["i_max_A"] is None) or (i_pic <= pk["i_max_A"]), "moins_de_100_Wh": e <= 100.0, "note": note}
        if P_bas is not None:
            out["t_min_fourchette"] = [r(60 * autonomie(e, P_haut), 0), r(60 * autonomie(e, P_bas), 0)]
            out["P_fourchette_W"] = [r(P_bas, 1), r(P_haut, 1)]
        return out

    dims = [
        dim("N0.8 (36,8 cm)", n08_P, n08_pic_moteurs_W, pack("Li-ion (NCA)", 3, 1),
            note="la puissance : le banc de son record (simulation), ses servos seulement ; 3 cellules (vides : 9,0 V) pour tenir le rail de "
                 "6 V (MG92B : 6,0 V + 0,5 V de chute ; le Pololu lu demande 6,5 V à l'entrée) ; 2 régulateurs : 6 V (MG92B), 5 V (SG90)"),
        dim("N0.8, pour comparer, avec la LiPo 2S de 1 300 mAh lue (vide à 6,0 V : trop bas pour le rail de 6 V)", n08_P, n08_pic_moteurs_W,
            pack("LiPo", 1, 1), note="le pack de modélisme lu (2 cellules) : son énergie seulement, il ne tiendrait pas le rail de 6 V vide"),
        dim("Le grand robot de 80 cm (avec B0)", gr_P["f_milieu"], gr_pic_W, pack("Li-ion", 4, 1),
            P_bas=gr_P["f_bas"], P_haut=gr_P["f_haut"], note="la puissance : estimée depuis les fiches (non mesurée)"),
        dim("Le grand robot, deux cellules en parallèle", gr_P["f_milieu"], gr_pic_W, pack("Li-ion", 4, 2),
            P_bas=gr_P["f_bas"], P_haut=gr_P["f_haut"], note="le double d'énergie, au-delà de 100 Wh"),
        dim("La base à roues et B0 (borne haute)", base_P_haut, base_pic_W, pack("Li-ion", 3, 2),
            note="la puissance : la borne haute de chaque poste, l'ordinateur compris"),
        dim("La base à roues, avec la LiPo 3S de 2 200 mAh prévue", base_P_haut, base_pic_W,
            {"chimie": "LiPo", "cellule": "Gens Ace 3S 2 200 mAh 60C", "n_s": 3, "n_p": 1, "v_nom": 11.1, "v_pleine": 12.6, "v_vide": 9.0,
             "q_Ah": 2.2, "e_Wh": round(11.1 * 2.2, 1), "masse_cellules_g": 185, "i_max_A": 60 * 2.2, "source": "prix-gensace-3s2200"},
            note="le pack lu (185 g, 60C) ; la batterie prévue par R-ROUES"),
    ]

    # 5. les humanoïdes : ce qui se déduit de leurs chiffres publiés
    g1_e = 13 * 3.6 * 9.0          # Unitree G1 : 13 cellules en série, 9 000 mAh ; 3,6 V par cellule : notre hypothèse
    humanoides = [
        {"robot": "Tesla Optimus (2022)", "e_Wh": 2300, "autonomie_h": None, "P_W_publie": 500, "t_h_a_P": r(2300 / 500, 1),
         "note": "2,3 kWh et 500 W en marche rapide, présentés en 2022 (rapportés par la presse) : 4,6 h à ce rythme"},
        {"robot": "Figure 03", "e_Wh": 2300, "autonomie_h": 5, "P_W_moyenne": r(2300 / 5, 0)},
        {"robot": "Figure 02", "e_Wh": 2250, "autonomie_h": 5, "P_W_moyenne": r(2250 / 5, 0), "note": "5 h « visées »"},
        {"robot": "1X NEO", "e_Wh": 842, "autonomie_h": 4, "P_W_moyenne": r(842 / 4, 0)},
        {"robot": "Unitree H1", "e_Wh": 864, "autonomie_h": None},
        {"robot": "Unitree G1", "e_Wh": r(g1_e, 0), "autonomie_h": 2, "P_W_moyenne": r(g1_e / 2, 0),
         "note": "l'énergie : notre calcul (13 × 3,6 V × 9 Ah), non publiée"},
        {"robot": "Fourier GR-2", "e_Wh": 950, "autonomie_h": 2, "P_W_moyenne": r(950 / 2, 0), "wh_kg_pack_au_moins": int(950 // 9),
         "wh_kg_pack_exact": r(950 / 9, 1), "note": "le pack pèse 9 kg au plus : au moins 105 Wh/kg (950 / 9 = 105,6)"},
    ]

    out = {"date": "2026-12-07", "hypotheses": HYP, "cellules": cel, "solide": SOLIDE, "moteurs": MOTEURS, "branchement_direct": branche,
           "puissance": {
               "N0.8": {"banc": BANC_N08, "P_W": r(n08_P, 2), "part_chaleur": r(BANC_N08["watts_joule"] / n08_P, 3),
                        "W_par_kg": r(n08_P / 0.6647, 1),
                        "mg92b_bloque_A_hypothese": r(mg92b_bloque, 2), "pic_moteurs_W": r(n08_pic_moteurs_W, 1)},
               "N0.1 (29.11)": {"banc": BANC_N01, "P_W": r(BANC_N01["watts_meca"] + BANC_N01["watts_joule"], 2)},
               "grand robot": {"jambes_W": {k: r(v, 1) for k, v in gr_jambes.items()}, "b0_replie_W": r(b0_vide_W, 2),
                               "P_W": {k: r(v, 1) for k, v in gr_P.items()}, "kst_bloque_A_hypothese": r(kst_bloque, 2),
                               "pic_moteurs_W": r(gr_pic_W, 0), "pic_ds3240_A": r(8 * ds["i_bloque"], 1)},
               "base": {"i_roue_A": r(i_roue, 3), "roues_W": r(roues_W, 1), "b0_W": [r(b0_vide_W, 2), r(b0_nominal_W, 1)],
                        "rpi5_W_au_plus": RPI5_ALIM_W, "P_W": [r(base_P_bas, 1), r(base_P_haut, 1)], "pic_W": r(base_pic_W, 0)},
               "main LEAP": {"i_95_A": r(main_I_95, 3), "P_W_95e_centile": r(main_P_95, 1), "P_W_tous_bloques": r(main_P_bloques, 1),
                             "pic_A": r(main_pic_A, 1), "repos_A": r(16 * xc["i_repos"], 2)},
           },
           "dimensionnement": dims,
           "regulateur_ns": {c["chimie"]: {"6,0 V": ns_regulateur(6.0, c), "6,8 V": ns_regulateur(6.8, c), "8,4 V": ns_regulateur(8.4, c)}
                             for c in cel},
           "humanoides": humanoides,
           "controles": {}}

    # Les contrôles : les dimensions et quelques identités
    out["controles"]["E_P45B_Wh"] = r(par_chimie["Li-ion"]["e_Wh"], 2)                      # 3,6 V × 4,5 Ah = 16,2 Wh
    out["controles"]["E_LFP_publiee_contre_calculee"] = [8.58, par_chimie["LiFePO4"]["e_Wh"]]   # 8,58 publiés ; 3,3 × 2,6 = 8,58
    out["controles"]["autonomie_unites"] = "t (h) = k_u (1) × E (Wh) × eta (1) / P (W) : Wh / W = h"
    out["controles"]["N0.8_heures_a_la_main"] = r(0.9 * 27.0 * 0.9 / n08_P, 4)             # 3 × 3,6 V × 2,5 Ah = 27,0 Wh
    out["tableaux"] = tableaux(out)
    json.dump(out, open(SORTIE, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("écrit :", SORTIE)
    for d in dims:
        print("%-55s P %6.1f W  E %6.1f Wh  t %4s min  I moy %5.1f A  I pic %5.1f A  pic tenu %s" % (
            d["robot"], d["P_W"], d["pack"]["e_Wh"], d["t_min"], d["i_moy_A"], d["i_pic_A"], d["pic_tenu"]))


def nf(x, d=1):
    if x is None:
        return "—"
    s = ("%." + str(d) + "f") % x
    return s.replace(".", ",")


def tableaux(o):
    """Les tableaux de la page, en markdown, écrits ici (construire_batteries.py les insère à leurs marques)."""
    T = {}
    # les cellules
    L = ["| Cellule ou pack | Tension d'une cellule : nominale, pleine, vide | Capacité | Masse | Énergie | Énergie par kilo | Courant continu au plus (taux C) | Cycles lus |",
         "|---|---|---|---|---|---|---|---|"]
    for c in o["cellules"]:
        L.append("| %s [@%s] | %s ; %s ; %s V | %s Ah | %s g | %s Wh | %s Wh/kg | %s | %s |" % (
            c["nom"], c["source"], nf(c["v_nom"], 2 if c["v_nom"] * 100 % 10 else 1), nf(c["v_pleine"], 3 if c["chimie"] == "NiMH" else 1),
            nf(c["v_vide"], 1), nf(c["q_Ah"], 1), nf(c["masse_g"], 0), nf(c["e_Wh"], 2), nf(c["wh_kg"], 0),
            "non publié" if c["i_max_A"] is None else "%s A (%s C)" % (nf(c["i_max_A"], 1), nf(c["taux_C"], 0)),
            c["cycles"] or "non lus"))
    s = o["solide"]
    L.append("| %s [@%s] | — | — | — | %s Wh | %s Wh/kg (%s Wh/L) | — | — |" % (s["nom"], s["source"], nf(s["e_Wh"], 1), s["wh_kg"], s["wh_l"]))
    T["cellules"] = "\n".join(L)
    # le branchement direct
    chimies = [c["chimie"] for c in o["cellules"]]
    L = ["| Moteur (sa plage) | " + " | ".join(chimies) + " |", "|---|" + "---|" * len(chimies)]
    for b in o["branchement_direct"]:
        cases = []
        for ch in chimies:
            d = b["options"][ch]
            cases.append("non" if d is None else "%d en série (%s à %s V)" % (d["n_s"], nf(d["v_vide"], 1), nf(d["v_pleine"], 1)))
        L.append("| %s (%s V) | %s |" % (b["moteur"], b["plage_V"].replace(".", ","), " | ".join(cases)))
    T["branchement"] = "\n".join(L)
    # le dimensionnement
    L = ["| Robot | Puissance | La batterie | Énergie | Autonomie estimée | Courant moyen (taux C) | Pointe : tous les moteurs bloqués | La pointe tenue ? |",
         "|---|---|---|---|---|---|---|---|"]
    for d in o["dimensionnement"]:
        pk = d["pack"]
        p = "%s W" % nf(d["P_W"], 1)
        if "P_fourchette_W" in d:
            p += " (de %s à %s)" % (nf(d["P_fourchette_W"][0], 0), nf(d["P_fourchette_W"][1], 0))
        t = "%s min" % nf(d["t_min"], 0)
        if "t_min_fourchette" in d:
            t += " (de %s à %s)" % (nf(d["t_min_fourchette"][0], 0), nf(d["t_min_fourchette"][1], 0))
        L.append("| %s | %s | %dS%dP, %s (%s V ; de %s à %s V) | %s Wh%s | %s | %s A (%s C) | %s W, %s A à la batterie vide (%s C) | %s |" % (
            d["robot"], p, pk["n_s"], pk["n_p"], pk["cellule"], nf(pk["v_nom"], 1), nf(pk["v_vide"], 1), nf(pk["v_pleine"], 1),
            nf(pk["e_Wh"], 1), "" if d["moins_de_100_Wh"] else " (plus de 100 Wh)", t, nf(d["i_moy_A"], 1), nf(d["C_moy"], 1),
            nf(d["pic_moteurs_W"], 0), nf(d["i_pic_A"], 1), nf(d["C_pic"], 1), "oui" if d["pic_tenu"] else "non"))
    T["dimensionnement"] = "\n".join(L)
    # les humanoïdes : la puissance moyenne qu'implique une autonomie annoncée
    L = ["| Robot | Énergie | Autonomie annoncée | Puissance moyenne qu'elle implique |", "|---|---|---|---|"]
    for h in o["humanoides"]:
        if h.get("P_W_moyenne") is None:
            continue
        L.append("| %s | %s Wh | %s h | %s W |" % (h["robot"], nf(h["e_Wh"], 0), nf(h["autonomie_h"], 0), nf(h["P_W_moyenne"], 0)))
    T["humanoides_puissance"] = "\n".join(L)
    return T


if __name__ == "__main__":
    main()
