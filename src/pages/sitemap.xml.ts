// Le plan du site pour les moteurs de recherche (25.11.2026) ; la date : celle du site (11.12.2026 : la plus récente de
// src/data/etat-site.json et du dernier commit, comme le pied de page de Base.astro), et non plus celle des chiffres du labo.
// Les pages neuves (Participer, le projet en une page, les Benchmarks) n'y sont que si leur fichier existe à la construction.
// Chaque page française qui a sa version anglaise l'ajoute, trouvée seule (29.11.2026, src/lib/langue.ts).
// 11.12.2026 (revue du lot A) : le `lastmod` de chaque page est la date de sa dernière modification dans git : le dernier commit qui a
// touché son fichier (src/pages/…astro, ou public/these/index.html pour la thèse) ou un fichier qu'elle importe (les données, les textes,
// les composants ; pas le gabarit, Base.astro) ; plus la date du site partout. Dans un clone sans historique (git « shallow », .github/workflows/deploy.yml doit
// garder fetch-depth: 0), on ne la connaît pas : la date du site, comme avant.
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import etat from '../data/etat-site.json';
import { existe, versAnglais } from '../lib/langue';

const PAGES = ['/', '/en/', '/these/', '/problemes/', '/methode/', '/questions/', '/robots/', '/bras/', '/mains/', '/moteurs/', '/batteries/', '/vision/', '/histoire/', '/carte/', '/exercices/', '/recherche/', '/recherche/choix-des-moteurs/', '/recherche/le-palier/',
	'/recherche/plusieurs-cartes/', '/recherche/reseau/', '/films/', '/build/', '/achat/', '/code/', '/journal/', '/pourquoi/',
	...['/participer/', '/projet/', '/benchmarks/'].filter((p) => existe(p))];
const EN = PAGES.filter((p) => p !== '/' && p !== '/en/')
	.map((p) => versAnglais(p))
	.filter((p): p is string => Boolean(p));

const git = (args: string) => {
	try {
		return execSync('git ' + args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
	} catch {
		return '';
	}
};
/** le fichier d'une page, puis ceux qu'elle importe (données JSON, composants), en chemins relatifs au dépôt */
const fichiers = (p: string): string[] => {
	if (p === '/these/') return ['public/these/index.html'];
	const r = p.replace(/^\/+|\/+$/g, '');
	const page = ['src/pages/' + (r ? r + '.astro' : 'index.astro'), 'src/pages/' + (r ? r + '/' : '') + 'index.astro'].find((f) => fs.existsSync(f));
	if (!page) return [];
	const deps = [...fs.readFileSync(page, 'utf8').matchAll(/from\s+'(\.{1,2}\/[^'?]+\.(?:json|astro|html))(?:\?raw)?'/g)].map((m) =>
		path.posix.normalize(path.posix.join(path.posix.dirname(page), m[1])),
	);
	return [page, ...deps.filter((f) => fs.existsSync(f) && !f.includes('/layouts/'))]; // le gabarit (menu, pied) n'est pas le contenu de la page
};

export function GET() {
	let commit = '';
	try {
		commit = execSync('git log -1 --format=%cs', { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
	} catch {
		commit = '';
	}
	const jour = [etat.ecrit.slice(0, 10), commit].filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort().pop();
	const historique = git('rev-parse --is-shallow-repository') === 'false';
	const lastmod = (p: string) => {
		const f = fichiers(p);
		const d = historique && f.length ? git('log -1 --format=%cs -- ' + f.map((x) => `"${x}"`).join(' ')) : '';
		return /^\d{4}-\d{2}-\d{2}$/.test(d) ? d : jour;
	};
	const urls = [...PAGES, ...EN].map((p) => `<url><loc>https://navitekrobolabs.com${p}</loc><lastmod>${lastmod(p)}</lastmod></url>`).join('\n');
	const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls}
</urlset>
`;
	return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
