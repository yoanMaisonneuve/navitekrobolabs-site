# Le design d'avant la refonte du 24 décembre 2026

## Pourquoi cette archive

Le 24 décembre 2026, le site a changé d'habit : une identité visuelle commune à toutes les pages, au niveau des sites des
laboratoires de la frontière (consigne du fondateur, 22 h 34 et 22 h 36 : « on est jugé sur tout en tout temps »). Rien n'a été
retiré du contenu ni des adresses ; seule la présentation a changé. On ne supprime jamais : voici les fichiers d'avant, tels quels.

## Ce qu'il y a ici

| Fichier archivé | Remplacé par |
|---|---|
| `src/layouts/Base.astro` | le même fichier, réécrit ; ses styles globaux sont partis dans `src/styles/systeme.css` |
| `src/components/Nav.astro` | le même fichier : même liste de pages (la forme exacte que lit `exporter_these_navitek.py`), nouveau balisage, et la partie « pied » |
| `src/styles/pages.css` | le même fichier, mêmes classes, nouveau style |
| `src/styles/histoire.css` | inchangé (copié par prudence) |
| `src/components/Replay3D.astro`, `GalerieFilms.astro` | les mêmes, seule la teinte d'accent (bronze vers orange) change |
| `src/pages/index.astro`, `src/pages/en/index.astro` | les accueils, réordonnés (mêmes textes, mêmes chiffres lus des données) |
| `public/these/index.html` | la thèse ; la nouvelle version ajoute une feuille `/these/refonte.css` |
| `public/favicon.svg`, `public/favicon.ico` | l'icône d'Astro par défaut, remplacée le 24.12 par la marque (le N et le point orange) ; l'ico porte 16, 32 et 48 px |

L'ancien design : Newsreader (titres), Inter (texte), JetBrains Mono ; le papier crème `#fafaf7` et le bronze `#8a6d3b` ; une
constellation animée en fond et une barre de défilement en haut.

## Comment le rétablir

Depuis la racine du dépôt du site :

```bash
cp archive/design-avant-refonte-2026-12-24/src/layouts/Base.astro src/layouts/Base.astro
cp archive/design-avant-refonte-2026-12-24/src/components/*.astro src/components/
cp archive/design-avant-refonte-2026-12-24/src/styles/*.css src/styles/
cp archive/design-avant-refonte-2026-12-24/src/pages/index.astro src/pages/index.astro
cp archive/design-avant-refonte-2026-12-24/src/pages/en/index.astro src/pages/en/index.astro
cp archive/design-avant-refonte-2026-12-24/public/these/index.html public/these/index.html
cp archive/design-avant-refonte-2026-12-24/public/favicon.* public/
npx astro build
```

Les fichiers neufs (`src/styles/systeme.css`, `src/styles/accueil.css`, `public/these/refonte.css`) peuvent rester : plus rien ne
les lit une fois l'ancien gabarit remis. Ou, plus simple, `git revert` des commits de la branche `refonte-2026-12-24`.
