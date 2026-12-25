/**
 * La typographie française du site, posée à la construction sur le HTML de chaque page (src/middleware.ts) : passe typographique du
 * 25.12.2026. Aucun mot n'est changé ; seuls des caractères de typographie le sont, dans les nœuds de texte du <body> :
 *  - l'espace avant « ; : ! ? » et à l'intérieur des guillemets « » devient insécable (U+00A0, l'espace déjà employée par le texte
 *    du site, que Geist et Newsreader dessinent) : la ponctuation ne tombe plus seule en début de ligne ;
 *  - l'apostrophe droite entre deux lettres devient l'apostrophe typographique (’), en français comme en anglais.
 * Jamais dans les balises, les attributs, les commentaires, <script>, <style>, <pre>, <code>, <kbd>, <samp>, <textarea>.
 * Les pages en anglais ne reçoivent que les guillemets et l'apostrophe (l'anglais ne met pas d'espace avant « : ; ! ? »).
 */

const BRUT = new Set(['script', 'style', 'pre', 'code', 'kbd', 'samp', 'textarea']);
// une balise, un commentaire ou une déclaration ; les valeurs d'attribut entre guillemets peuvent contenir « > »
const JETON = /(<!--[\s\S]*?-->|<![^>]*>|<\/?[a-zA-Z][^\s/>]*(?:[^>"']|"[^"]*"|'[^']*')*>)/;
const NOM = /^<\/?([a-zA-Z][^\s/>]*)/;

const NBSP = ' ';

function texte(t: string, fr: boolean): string {
	let s = t;
	if (fr) {
		// l'espace ordinaire (ou plusieurs) avant ; : ! ? et avant le guillemet fermant
		s = s.replace(/ +([;:!?»]|&raquo;)/g, `${NBSP}$1`);
	} else {
		s = s.replace(/ +(»|&raquo;)/g, `${NBSP}$1`);
	}
	s = s.replace(/(«|&laquo;) +/g, `$1${NBSP}`);
	// l'apostrophe droite entre deux lettres (Astro l'écrit parfois &#39;)
	s = s.replace(/(\p{L})(?:'|&#39;|&#x27;)(?=\p{L})/gu, '$1’');
	return s;
}

export function typographie(html: string): string {
	const debut = html.search(/<body[\s>]/i);
	if (debut < 0) return html;
	const fr = /<html[^>]*\blang="fr/i.test(html.slice(0, debut));
	const tete = html.slice(0, debut);
	const morceaux = html.slice(debut).split(JETON);
	let brut: string | null = null; // le nom de l'élément brut ouvert, s'il y en a un
	for (let i = 0; i < morceaux.length; i++) {
		const m = morceaux[i];
		if (i % 2 === 1) {
			// une balise
			const n = m.match(NOM);
			if (!n) continue;
			const nom = n[1].toLowerCase();
			if (brut) {
				if (m.startsWith('</') && nom === brut) brut = null;
			} else if (!m.startsWith('</') && BRUT.has(nom) && !m.endsWith('/>')) {
				brut = nom;
			}
			continue;
		}
		if (brut || !m) continue;
		morceaux[i] = texte(m, fr);
	}
	return tete + morceaux.join('');
}
