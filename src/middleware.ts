/**
 * Le middleware du site : passe typographique du 25.12.2026. À la construction, chaque page HTML reçoit la typographie française
 * (src/lib/typographie.ts : les espaces insécables et l'apostrophe typographique), sans qu'un mot du texte change. Les flux (rss.xml,
 * sitemap.xml) et tout ce qui n'est pas du HTML passent tels quels.
 */
import { defineMiddleware } from 'astro:middleware';
import { typographie } from './lib/typographie';

export const onRequest = defineMiddleware(async (_contexte, suite) => {
	const reponse = await suite();
	const type = reponse.headers.get('content-type') ?? '';
	if (reponse.status !== 200 || !type.includes('text/html')) return reponse;
	const html = await reponse.text();
	return new Response(typographie(html), { status: reponse.status, statusText: reponse.statusText, headers: reponse.headers });
});
