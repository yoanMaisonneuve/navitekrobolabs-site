"""Les calculs de la page /vision/ de navitekrobolabs.com (12.12.2026) : la focale d'une RealSense D435, l'erreur de profondeur de
la stéréo, la portée sans ambiguïté d'une caméra à temps de vol, l'aller-retour d'une impulsion, la mémoire des images de profondeur.
Les entrées viennent des sources de la page (VISION-sources.json) ; écrit vision-calculs.json à côté de lui.

    python -X utf8 vision_calculs.py"""
import json
import math
import os

C = 299_792_458.0                       # la vitesse de la lumière, m/s

# La stéréo : une D435 à 848 pixels de large, 87° de champ horizontal, base de 50 mm ; Δd ≈ 0,08 pixel (guide Intel, sources 22 et 24)
W, CHAMP, B, DD = 848, 87.0, 0.050, 0.08
f = (W / 2) / math.tan(math.radians(CHAMP) / 2)
erreur = {z: z * z / (f * B) * DD for z in (1.0, 2.0)}

# Le temps de vol indirect : Z_max = c / (2 f_mod)
portee = {mhz: C / (2 * mhz * 1e6) for mhz in (20, 100)}

# Le temps de vol direct : l'aller-retour d'une impulsion pour 100 m
aller_retour_ns = 2 * 100.0 / C * 1e9

# La mémoire : une image de profondeur de 64 × 48 en flottants de 4 octets, pour 4096 robots
octets = 64 * 48 * 4
par_trame = octets * 4096

r = {
    "focale_D435_px": round(f, 1),
    "erreur_stereo_mm": {"1 m": round(erreur[1.0] * 1000, 2), "2 m": round(erreur[2.0] * 1000, 2)},
    "portee_itof_m": {"20 MHz": round(portee[20], 2), "100 MHz": round(portee[100], 2)},
    "aller_retour_100m_ns": round(aller_retour_ns, 1),
    "image_profondeur_64x48_octets": octets,
    "image_profondeur_64x48_ko": round(octets / 1024, 1),
    "trame_4096_robots_mo": round(par_trame / 1e6, 1),
    "entrees": {"largeur_px": W, "champ_horizontal_deg": CHAMP, "base_m": B, "delta_d_px": DD, "c_m_s": C},
}
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vision-calculs.json"), "w", encoding="utf-8", newline="\n").write(
    json.dumps(r, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(r, ensure_ascii=False, indent=1))
