// La même page dans l'autre langue (29.11.2026 ; Yoan, 19:36 : « le bouton EN fonctionne seulement pour la page d'accueil, les autres
// pages, quand on clique sur le lien en anglais, renvoient sur la page en français »). La version anglaise d'une page /x est /en/x,
// quand src/pages/en/x.astro existe ; sinon la page n'existe qu'en français, et le menu anglais le dit. Rien à tenir à la main :
// une page traduite de plus, et le menu, la pastille et les liens hreflang la trouvent seuls.
import fs from 'node:fs';
import path from 'node:path';

const PAGES = path.join(process.cwd(), 'src', 'pages');

// Les pages dont le nom change d'une langue à l'autre (12.12.2026 : « L'histoire des robots », /histoire/ ↔ /en/history/,
// navitek-recherche/construire_histoire.py, dyad) : la page française et sa version anglaise, sans barre finale. Le menu, la pastille
// de langue, les liens hreflang et le plan du site passent par ici.
// 25.12.2026 : le registre des problèmes ouverts, /problemes/ ↔ /en/problems/ ; la carte de la méthode, /methode/ ↔ /en/method/.
const PAIRES: Record<string, string> = { '/histoire': '/en/history', '/problemes': '/en/problems', '/methode': '/en/method' };
const INVERSES: Record<string, string> = Object.fromEntries(Object.entries(PAIRES).map(([fr, en]) => [en, fr]));

/** le chemin sans sa barre finale ('/' pour l'accueil) */
export function net(chemin: string): string {
	return chemin.replace(/index\.html$/, '').replace(/\.html$/, '').replace(/\/+$/, '') || '/';
}

/** une page du site, faite par Astro (src/pages/<chemin>.astro ou src/pages/<chemin>/index.astro) */
export function existe(chemin: string): boolean {
	const r = net(chemin).replace(/^\/+/, '');
	const fichiers = r ? [r + '.astro', path.join(r, 'index.astro')] : ['index.astro'];
	return fichiers.some((f) => fs.existsSync(path.join(PAGES, f)));
}

export function estAnglais(chemin: string): boolean {
	const c = net(chemin);
	return c === '/en' || c.startsWith('/en/');
}

/** la même page dans l'autre langue, avec sa barre finale ; undefined si elle n'existe pas */
export function enFace(chemin: string): string | undefined {
	const c = net(chemin);
	const cible = INVERSES[c] ?? PAIRES[c] ?? (estAnglais(c) ? c.slice(3) || '/' : c === '/' ? '/en' : '/en' + c);
	if (!existe(cible)) return undefined;
	return cible === '/' ? '/' : cible + '/';
}

/** un lien du menu (une page française), vu depuis l'anglais : sa version anglaise, si elle existe */
export function versAnglais(href: string): string | undefined {
	const c = net(href);
	const cible = PAIRES[c] ?? (c === '/' ? '/en' : '/en' + c);
	return existe(cible) ? cible + '/' : undefined;
}
