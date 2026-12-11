// Le plan du site pour les moteurs de recherche (25.11.2026) ; la date : celle du site (11.12.2026 : la plus récente de
// src/data/etat-site.json et du dernier commit, comme le pied de page de Base.astro), et non plus celle des chiffres du labo.
// Les pages neuves (Participer, le projet en une page, les Benchmarks) n'y sont que si leur fichier existe à la construction.
// Chaque page française qui a sa version anglaise l'ajoute, trouvée seule (29.11.2026, src/lib/langue.ts).
import { execSync } from 'node:child_process';
import etat from '../data/etat-site.json';
import { existe, versAnglais } from '../lib/langue';

const PAGES = ['/', '/en/', '/these/', '/questions/', '/robots/', '/bras/', '/mains/', '/moteurs/', '/batteries/', '/carte/', '/exercices/', '/recherche/', '/recherche/choix-des-moteurs/', '/recherche/le-palier/',
	'/recherche/plusieurs-cartes/', '/recherche/reseau/', '/films/', '/build/', '/achat/', '/code/', '/journal/', '/pourquoi/',
	...['/participer/', '/projet/', '/benchmarks/'].filter((p) => existe(p))];
const EN = PAGES.filter((p) => p !== '/' && p !== '/en/')
	.map((p) => versAnglais(p))
	.filter((p): p is string => Boolean(p));

export function GET() {
	let commit = '';
	try {
		commit = execSync('git log -1 --format=%cs', { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
	} catch {
		commit = '';
	}
	const jour = [etat.ecrit.slice(0, 10), commit].filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort().pop();
	const urls = [...PAGES, ...EN].map((p) => `<url><loc>https://navitekrobolabs.com${p}</loc><lastmod>${jour}</lastmod></url>`).join('\n');
	const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls}
</urlset>
`;
	return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
