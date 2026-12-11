// Le plan du site pour les moteurs de recherche (25.11.2026) ; la date : celle des chiffres (src/data/labo.json).
// Chaque page française qui a sa version anglaise l'ajoute, trouvée seule (29.11.2026, src/lib/langue.ts).
import labo from '../data/labo.json';
import { versAnglais } from '../lib/langue';

const PAGES = ['/', '/en/', '/these/', '/questions/', '/robots/', '/bras/', '/mains/', '/moteurs/', '/batteries/', '/carte/', '/exercices/', '/recherche/', '/recherche/choix-des-moteurs/', '/recherche/le-palier/',
	'/recherche/plusieurs-cartes/', '/recherche/reseau/', '/films/', '/build/', '/achat/', '/code/', '/journal/', '/pourquoi/', '/participer/'];
const EN = PAGES.filter((p) => p !== '/' && p !== '/en/')
	.map((p) => versAnglais(p))
	.filter((p): p is string => Boolean(p));

export function GET() {
	const jour = labo.ecrit.slice(0, 10);
	const urls = [...PAGES, ...EN].map((p) => `<url><loc>https://navitekrobolabs.com${p}</loc><lastmod>${jour}</lastmod></url>`).join('\n');
	const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls}
</urlset>
`;
	return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
