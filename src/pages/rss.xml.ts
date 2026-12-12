// Le flux RSS du journal de recherche (25.11.2026) : les quarante derniers cahiers, tirés de src/data/labo.json, chacun avec ce que ses
// prédictions sont devenues. 11.12.2026 : le lien mène au cahier entier seulement s'il est en ligne sur ymiaconseil.com (la liste de
// src/data/etat-site.json, lue dans la branche poussée par navitek-sim/exporter_etat_site.py) ; sinon, au journal du site. La description
// ne dit plus « l'humanoïde imprimé » : rien n'est encore imprimé, et le journal ne parle plus seulement de N0.1.
import labo from '../data/labo.json';
import etat from '../data/etat-site.json';

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const NOMS: { [k: string]: string } = { confirmée: 'confirmée(s)', réfutée: 'réfutée(s)', partielle: 'en partie', 'à revoir': 'à revoir', 'en attente': 'en attente' };
const EN_LIGNE = new Set<string>(etat.cahiers_en_ligne);

// 11.12.2026 (revue du lot A) : un cahier est daté de midi à Montréal ; la date du flux est la plus récente de l'export du journal et de
// ses cahiers, pour qu'aucun cahier ne paraisse plus récent que le flux.
const midi = (d: string) => new Date(d + 'T12:00:00-05:00');

export function GET() {
	const liste = labo.cahiers_liste.slice(0, 40);
	const construit = new Date(Math.max(new Date(labo.ecrit.replace(' ', 'T') + ':00-05:00').getTime(), ...liste.map((c) => midi(c.date).getTime())));
	const items = liste
		.map((c) => {
			const v = c.verdicts as { [k: string]: number };
			const bilan = Object.keys(v).length
				? 'Les prédictions : ' + Object.entries(v).map(([k, n]) => `${n} ${NOMS[k] ?? k}`).join(', ') + '.'
				: 'Un cahier sans prédiction chiffrée.';
			const lien = EN_LIGNE.has(c.id) ? `https://ymiaconseil.com/navitek/recherche/#${c.id}` : 'https://navitekrobolabs.com/journal/';
			return `<item><title>${esc(`${c.id} — ${c.titre}`)}</title><link>${lien}</link><guid isPermaLink="false">navitek-${c.id}</guid><pubDate>${midi(c.date).toUTCString()}</pubDate><description>${esc(bilan)}</description></item>`;
		})
		.join('\n');
	const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>Navitek Robolabs — le journal de recherche</title>
<link>https://navitekrobolabs.com/journal/</link>
<atom:link href="https://navitekrobolabs.com/rss.xml" rel="self" type="application/rss+xml"/>
<description>Chaque cahier de recherche de Navitek (des robots humanoïdes à imprimer, qui apprennent en simulation ; aucun n'est encore imprimé) : sa question, ses prédictions écrites avant, son verdict après.</description>
<language>fr-ca</language>
<lastBuildDate>${construit.toUTCString()}</lastBuildDate>
${items}
</channel>
</rss>
`;
	return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
}
