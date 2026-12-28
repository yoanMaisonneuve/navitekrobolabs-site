#!/usr/bin/env python3
"""La carte de la méthode, en données publiques (25.12.2026).

Lit la carte du harnais (carte.json, calculée ; lecture.json, le jugement) et les textes publics réécrits à la main
(scripts/methode_textes.json), puis écrit src/data/methode.json (français) et src/data/methode-en.json (anglais), que lisent
/methode/ et /en/method/ (src/components/methode/CarteMethode.astro).

Les règles du site :
  - aucun nom de personne, aucun chemin de fichier interne, aucun lien vers un dépôt privé : les numéros d'études (R-NNN) restent ;
  - les faits viennent de la carte ; les mots publics, de methode_textes.json. Chaque texte public porte l'empreinte (« src ») du
    texte source qu'il réécrit. Si la source a changé depuis, le script le dit (« à réécrire ») et publie à sa place la source
    filtrée (en français, même sur la page anglaise, marquée comme telle), jusqu'à la réécriture ;
  - une étude neuve sans texte public est publiée de même, et signalée.

Relancer quand la carte change :
    python scripts/methode_publique.py                      # écrit les deux fichiers, liste ce qui est à réécrire
    python scripts/methode_publique.py --films <dossier>    # copie aussi les films de la carte dans public/methode/films/
    python scripts/methode_publique.py --sceller            # après avoir réécrit les textes signalés : pose les empreintes

Le script échoue (code 1) si un nom de personne ou un chemin interne passe dans les fichiers écrits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CARTE = Path('C:/Users/Utilisateur/Documents/openClaude/pilotage/harnais/carte')
TEXTES = RACINE / 'scripts' / 'methode_textes.json'
SORTIES = {'fr': RACINE / 'src' / 'data' / 'methode.json', 'en': RACINE / 'src' / 'data' / 'methode-en.json'}
FILMS = RACINE / 'public' / 'methode' / 'films'
URL_FILMS = '/methode/films/'

# l'ordre de la légende ; les états du jeu de données qui n'y sont pas passent après
ORDRE_ETATS = ['acquis', 'score', 'processeur+', 'processeur?', 'scripte', 'mur', 'processeur-', 'ouverte', 'retiree', 'brouillard', 'sans_objet']

# ---------- le filtre : ce qui ne sort jamais ----------
NOMS = ['Yoan']  # le prénom du fondateur ; « le fondateur » à sa place
INTERDITS = [
    (re.compile(r'\b(?:' + '|'.join(NOMS) + r')\b'), 'un nom de personne'),
    (re.compile(r'(?:pilotage|gpu|resultats|recherche|loops|fondation|navitek-sim|navitek-recherche)/'), 'un chemin interne'),
    (re.compile(r'\.(?:py|json|jsonl|md|xml)\b'), 'un nom de fichier'),
    (re.compile(r'github\.com', re.I), 'un lien de dépôt'),
    (re.compile(r'\bPID\b'), 'un numéro de processus'),
]


def filtrer(s: str) -> str:
    """Un texte source rendu publiable : sans nom, sans chemin, sans numéro de processus (le repli, quand la réécriture manque)."""
    if not s:
        return ''
    t = s
    for nom in NOMS:
        t = re.sub(r'\s*\([^()]*\b' + nom + r'\b[^()]*\)', '', t)  # « (Yoan, 16:55 : …) » : la parenthèse entière part
        t = re.sub(r'\b' + nom + r'\b', 'le fondateur', t)
    t = re.sub(r'\s*\(?\bPID \d+[^);]*\)?', '', t)
    t = re.sub(r'[\w./-]*(?:pilotage|gpu|resultats|recherche|loops|fondation|navitek-sim|navitek-recherche)/[\w./-]*', '', t)
    t = re.sub(r'\b[\w-]+\.(?:py|json|jsonl|md|xml)\b', '', t)
    t = re.sub(r'\(\s*[,;]?\s*\)', '', t)
    t = re.sub(r'\s+([,;.])', r'\1', t)
    t = re.sub(r'\s{2,}', ' ', t).strip()
    return t


def apostrophes(o):
    """l'apostrophe typographique partout, même après un chiffre (« N2's » ; le site ne la pose qu'entre deux lettres)"""
    if isinstance(o, str):
        return re.sub(r"(?<=[0-9A-Za-zÀ-ÿ])'(?=[A-Za-zÀ-ÿ])", '’', o)
    if isinstance(o, list):
        return [apostrophes(x) for x in o]
    if isinstance(o, dict):
        return {k: apostrophes(v) for k, v in o.items()}
    return o


def prive(nom: str, texte: str, privees: set, mots: list) -> list[str]:
    """Ce qui est privé et ne sort jamais (E250, la danse) : le numéro d'une étude privée, un mot privé."""
    fautes = []
    for i in sorted(privees):
        for m in re.finditer(r'(?<![\w-])' + re.escape(i) + r'(?![\w-])', texte):
            fautes.append(f'{nom} : une étude privée : « {texte[max(0, m.start() - 40):m.end() + 20]} »')
    bas = texte.lower()
    for mot in mots:
        for m in re.finditer(r'(?<!\w)' + re.escape(mot) + r'(?!\w)', bas):
            fautes.append(f'{nom} : un mot privé ({mot}) : « {texte[max(0, m.start() - 40):m.end() + 20]} »')
    return fautes


def empreinte(o) -> str:
    return hashlib.sha1(json.dumps(o, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:10]


def dimensions(fichier: Path) -> tuple[int, int] | None:
    """La largeur et la hauteur d'une affiche JPEG (son en-tête SOF), sans bibliothèque."""
    try:
        with fichier.open('rb') as f:
            if f.read(2) != b'\xff\xd8':
                return None
            while True:
                b = f.read(1)
                while b and b != b'\xff':
                    b = f.read(1)
                while b == b'\xff':
                    b = f.read(1)
                if not b:
                    return None
                m = b[0]
                n = struct.unpack('>H', f.read(2))[0]
                if m in (0xC0, 0xC1, 0xC2):
                    f.read(1)
                    h, w = struct.unpack('>HH', f.read(4))
                    return w, h
                f.read(n - 2)
    except OSError:
        return None


def reponse(verdict: str) -> str | None:
    m = re.match(r'\s*(oui|non)\b', verdict or '', re.I)
    return m.group(1).lower() if m else None


def principal() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--carte', type=Path, default=CARTE, help='le dossier de carte.json et lecture.json')
    ap.add_argument('--films', type=Path, help='le dossier où prendre les films de la carte (mp4 et affiches), copiés dans public/methode/films/')
    ap.add_argument('--sceller', action='store_true', help="pose l'empreinte des sources actuelles sur chaque texte public (après relecture)")
    a = ap.parse_args()

    carte = json.loads((a.carte / 'carte.json').read_text(encoding='utf-8'))
    lecture = json.loads((a.carte / 'lecture.json').read_text(encoding='utf-8'))
    T = json.loads(TEXTES.read_text(encoding='utf-8'))
    a_reecrire: list[str] = []
    manquants: list[str] = []

    # les études privées (lecture.json « privees », la danse, 27.12, E250) ne sortent jamais : ni l'étude, ni sa case, ni son film
    privees = set(lecture.get('privees', []))
    mots_prives = [m.lower() for m in lecture.get('mots_prives', [])]
    for v in carte['grille'].values():
        v['etudes'] = [i for i in v['etudes'] if i not in privees]
    carte['films'] = [f for f in carte.get('films', []) if f['etude'] not in privees]
    etudes = {e['id']: e for e in carte['etudes'] if e['id'] not in privees}
    routes_src = {r['id']: r for r in carte['routes']}
    films_src = {f['etude']: f for f in carte.get('films', [])}
    bous_src = carte['boussole']

    # les sources de chaque texte public (ce que l'empreinte surveille)
    sources = {}
    for c in carte['corps']:
        sources[('corps', c['id'])] = {'nom': c['nom'], 'dit': c['dit']}
    for g in carte['gestes']:
        sources[('gestes', g['id'])] = {'nom': g['nom']}
    for rid, r in routes_src.items():
        sources[('routes', rid)] = {k: r.get(k, '') for k in ('court', 'titre', 'question', 'front', 'brouillard')}
    sources[('boussole', '')] = {'lecture': bous_src.get('lecture', []), 'cap': bous_src.get('cap', [])}
    for fid, f in films_src.items():
        sources[('films', fid)] = {'titre': f.get('titre', ''), 'legende': f.get('legende', '')}
    for eid, e in etudes.items():
        sources[('etudes', eid)] = {'but': e.get('but', ''), 'verdict': e.get('verdict', '')}

    def entree(groupe: str, cle: str):
        return T['boussole'] if groupe == 'boussole' else T.get(groupe, {}).get(cle)

    if a.sceller:
        n = 0
        for (groupe, cle), src in sources.items():
            e = entree(groupe, cle)
            if e is not None:
                e['src'] = empreinte(src)
                n += 1
        TEXTES.write_text(json.dumps(T, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'scellé : {n} textes publics, {TEXTES.relative_to(RACINE)}')
        return 0

    def publie(groupe: str, cle: str, langue: str):
        """le texte public d'une entrée, ou None si la réécriture manque ou ne vaut plus pour la source"""
        e = entree(groupe, cle)
        nom = f'{groupe}.{cle}' if cle else groupe
        if e is None:
            if langue == 'fr':
                manquants.append(nom)
            return None
        src = sources.get((groupe, cle))
        if src is not None and e.get('src') != empreinte(src):
            if langue == 'fr':
                a_reecrire.append(nom + (' (pas encore scellé)' if not e.get('src') else ' (la source a changé)'))
            return None
        return e.get(langue)

    # le compte des cases de la grille
    grille_src = carte['grille']
    corps_ids = [c['id'] for c in carte['corps']]
    gestes_ids = [g['id'] for g in carte['gestes']]
    dans_grille: list[str] = []
    for v in grille_src.values():
        for i in v['etudes']:
            if i not in dans_grille:
                dans_grille.append(i)
    depuis = [i for i in bous_src.get('etudes_depuis', []) if i in etudes]
    a_decrire = [i for i in etudes if i in dans_grille or i in depuis]

    def faire(langue: str) -> dict:
        fr = langue == 'fr'
        etats_presents = sorted({v['classe'] for v in grille_src.values()} | {etudes[i]['classe'] for i in a_decrire},
                                key=lambda k: ORDRE_ETATS.index(k) if k in ORDRE_ETATS else 99)
        etats = []
        for k in etats_presents:
            t = T['etats'].get(k, {}).get(langue)
            if not t:
                if fr:
                    manquants.append(f'etats.{k}')
                t = {'mot': carte['dit'].get(k, k), 'def': ''}
            etats.append({'id': k, 'mot': t['mot'], 'def': t['def'], 'grille': any(v['classe'] == k for v in grille_src.values()),
                          'n': carte['compte'].get(k, 0)})

        corps = []
        for c in carte['corps']:
            t = publie('corps', c['id'], langue) or {'nom': c['nom'], 'court': '', 'dit': filtrer(c['dit'])}
            corps.append({'id': c['id'], **t})
        gestes = []
        for g in carte['gestes']:
            t = publie('gestes', g['id'], langue) or {'nom': g['nom'], 'dit': ''}
            gestes.append({'id': g['id'], **t, 'vide': g['id'] in carte.get('gestes_vides', [])})

        grille = {}
        for cid in corps_ids:
            for gid in gestes_ids:
                v = grille_src[f'{cid}|{gid}']
                grille[f'{cid}|{gid}'] = {'etat': v['classe'], 'etudes': list(reversed(v['etudes']))}  # la plus récente d'abord

        sortie_etudes = {}
        for i in a_decrire:
            e = etudes[i]
            t = publie('etudes', i, langue)
            brut = t is None
            if brut:
                t = filtrer(e.get('verdict') or e.get('but') or '')
                if len(t) > 260:
                    t = t[:257].rsplit(' ', 1)[0] + '…'
            sortie_etudes[i] = {'id': i, 'date': e.get('date', ''), 'etat': e['classe'], 'resume': t, 'reponse': reponse(e.get('verdict', ''))}
            if brut:
                sortie_etudes[i]['brut'] = True  # le texte source filtré, en français : la page le marque

        routes = []
        for r in carte['routes']:
            t = publie('routes', r['id'], langue)
            brut = t is None
            if brut:
                t = {k: filtrer(r.get(k, '')) for k in ('court', 'titre', 'question', 'front', 'brouillard')}
            ids = [i for i in r['etudes'] if i in etudes]
            compte: dict[str, int] = {}
            for i in ids:
                compte[etudes[i]['classe']] = compte.get(etudes[i]['classe'], 0) + 1
            routes.append({'id': r['id'], **t, 'brut': brut, 'n': len(ids),
                           'compte': {k: compte[k] for k in sorted(compte, key=lambda k: ORDRE_ETATS.index(k) if k in ORDRE_ETATS else 99)},
                           # les points de la route, du plus ancien au plus récent : l'état de chaque étude (le numéro seulement s'il est public)
                           'points': [{'id': i if re.match(r'^R-\d{3}', i) else '', 'etat': etudes[i]['classe']} for i in ids]})

        tb = publie('boussole', '', langue)
        bous_brut = tb is None
        if bous_brut:
            tb = {'lecture': [filtrer(x) for x in bous_src.get('lecture', [])],
                  'cap': [{'quoi': filtrer(c.get('quoi', '')), 'pourquoi': filtrer(c.get('pourquoi', ''))} for c in bous_src.get('cap', [])]}
        cap = []
        for c_src, c_pub in zip(bous_src.get('cap', []), tb['cap']):
            # une étude nommée par ce cap qui a répondu depuis la lecture : le fait, à côté du cap
            nommees = re.findall(r'R-\d{3}(?:-[\w]+)?', c_src.get('quoi', ''))
            faits = [{'id': i, 'etat': etudes[i]['classe'], 'reponse': reponse(etudes[i].get('verdict', ''))}
                     for i in dict.fromkeys(nommees) if i in depuis and etudes[i]['classe'] != 'ouverte']
            cap.append({**c_pub, 'depuis': faits})
        boussole = {'date': bous_src.get('date', ''), 'apres': bous_src.get('derniere_etude_lue', ''), 'lecture': tb['lecture'], 'cap': cap,
                    'depuis': depuis, 'brut': bous_brut}

        films = []
        for f in carte.get('films', []):
            t = publie('films', f['etude'], langue) or {'titre': filtrer(f.get('titre', '')), 'legende': filtrer(f.get('legende', ''))}
            src = Path(f['fichier']).name
            aff = Path(f['affiche']).name if f.get('affiche') else ''
            d = dimensions(FILMS / aff) if aff else None
            films.append({'etude': f['etude'], 'src': URL_FILMS + src, 'affiche': URL_FILMS + aff if aff else '', 'titre': t['titre'],
                          'legende': t['legende'], 'largeur': d[0] if d else 1280, 'hauteur': d[1] if d else 720})

        return {
            '_note': 'Écrit par le script methode_publique (dossier scripts du site) depuis la carte du harnais ; ne pas modifier à la main.',
            'langue': langue,
            'calcule': carte.get('calcule', ''),
            'n_etudes': carte.get('n_etudes', len(etudes)),
            'cases_possibles': carte.get('cases_possibles', 0),
            'compte': carte.get('compte', {}),
            'etats': etats,
            'corps': corps,
            'gestes': gestes,
            'grille': grille,
            'etudes': sortie_etudes,
            'routes': routes,
            'boussole': boussole,
            'films': films,
        }

    if a.films:
        FILMS.mkdir(parents=True, exist_ok=True)
        for f in carte.get('films', []):
            for cle in ('fichier', 'affiche'):
                if f.get(cle):
                    s = a.films / Path(f[cle]).name
                    if s.exists():
                        shutil.copy2(s, FILMS / s.name)
                    else:
                        print(f'film introuvable : {s}')

    fautes = []
    for langue, chemin in SORTIES.items():
        d = apostrophes(faire(langue))
        texte = json.dumps(d, ensure_ascii=False, indent=1)
        avant = len(fautes)
        for motif, quoi in INTERDITS:
            for m in motif.finditer(texte):
                fautes.append(f'{chemin.name} : {quoi} : « {texte[max(0, m.start() - 40):m.end() + 20]} »')
        fautes += prive(chemin.name, texte, privees, mots_prives)
        if len(fautes) > avant:
            print(f'PAS ÉCRIT : {chemin.relative_to(RACINE)} (voir REFUSÉ)')
            continue
        chemin.write_text(texte + '\n', encoding='utf-8')
        print(f'écrit : {chemin.relative_to(RACINE)} ({len(d["etudes"])} études décrites, {len(d["films"])} films)')
    for nom in ('problemes.json', 'problemes-en.json'):   # le registre public, copié par la session : la même garde (E250)
        p = RACINE / 'src' / 'data' / nom
        if p.exists():
            fautes += prive(nom, p.read_text(encoding='utf-8'), privees, mots_prives)

    for f in carte.get('films', []):
        for cle in ('fichier', 'affiche'):
            if f.get(cle) and not (FILMS / Path(f[cle]).name).exists():
                print(f'manque dans public/methode/films/ : {Path(f[cle]).name} (relancer avec --films <dossier>)')
    if manquants:
        print(f'sans texte public ({len(manquants)}), la source filtrée est publiée : ' + ', '.join(dict.fromkeys(manquants)))
    if a_reecrire:
        print(f'à réécrire ({len(a_reecrire)}), la source filtrée est publiée : ' + ', '.join(dict.fromkeys(a_reecrire)))
    if fautes:
        print('REFUSÉ : ce qui ne doit pas sortir est sorti :')
        for f in fautes:
            print('  ' + f)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(principal())
