// La carte de la méthode (25.12.2026) : les types des données publiques (src/data/methode.json, methode-en.json, écrits par
// scripts/methode_publique.py depuis la carte du harnais), les classes des états et les dates. La page : src/pages/methode.astro,
// en anglais src/pages/en/method.astro ; le corps : src/components/methode/CarteMethode.astro.

export type Langue = 'fr' | 'en';
export type Etat = { id: string; mot: string; def: string; grille: boolean; n: number };
export type Corps = { id: string; nom: string; court: string; dit: string };
export type Geste = { id: string; nom: string; dit: string; vide: boolean };
export type Etude = { id: string; date: string; etat: string; resume: string; reponse: 'oui' | 'non' | null; brut?: boolean };
export type Route = {
	id: string;
	court: string;
	titre: string;
	question: string;
	front: string;
	brouillard: string;
	brut: boolean;
	n: number;
	compte: Record<string, number>;
	points: { id: string; etat: string }[];
};
export type Film = { etude: string; src: string; affiche: string; titre: string; legende: string; largeur: number; hauteur: number };
export type Methode = {
	langue: Langue;
	calcule: string;
	n_etudes: number;
	cases_possibles: number;
	compte: Record<string, number>;
	etats: Etat[];
	corps: Corps[];
	gestes: Geste[];
	grille: Record<string, { etat: string; etudes: string[] }>;
	etudes: Record<string, Etude>;
	routes: Route[];
	boussole: {
		date: string;
		apres: string;
		lecture: string[];
		cap: { quoi: string; pourquoi: string; depuis: { id: string; etat: string; reponse: 'oui' | 'non' | null }[] }[];
		depuis: string[];
		brut: boolean;
	};
	films: Film[];
};

/** un texte coupé en morceaux : le texte courant et les numéros d'études (R-NNN), montrés en petit, jamais liés */
export function morceaux(s: string): { t: string; ref?: boolean }[] {
	const out: { t: string; ref?: boolean }[] = [];
	let i = 0;
	for (const m of (s || '').matchAll(/R-\d{3,4}(?:-[A-Za-z0-9]+)?/g)) {
		if (m.index! > i) out.push({ t: s.slice(i, m.index) });
		out.push({ t: m[0], ref: true });
		i = m.index! + m[0].length;
	}
	if (i < (s || '').length) out.push({ t: s.slice(i) });
	return out;
}

/** la classe CSS d'un état (« processeur+ » n'est pas un nom de classe) */
export const classeEtat = (e: string) =>
	'm-e-' + ({ 'processeur+': 'tenu', 'processeur?': 'tranche', 'processeur-': 'casse', sans_objet: 'so' }[e] ?? e);

/** l'ancre d'une case : « N0.1|G02 » devient « case-N0-1-G02 » */
export const ancreCase = (cle: string) => 'case-' + cle.replace(/[^A-Za-z0-9]+/g, '-');

const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
const MOIS_C = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const MONTHS_C = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** « 2026-12-25 18:29 » : la date longue, avec l'heure si elle est là */
export function dateLongue(s: string, langue: Langue): string {
	const m = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):(\d{2}))?/.exec(s || '');
	if (!m) return s;
	const [, a, mo, j, h, mi] = m;
	const jour = Number(j), mois = Number(mo) - 1;
	if (langue === 'en') return `${MONTHS[mois]} ${jour}, ${a}` + (h ? ` at ${h}:${mi}` : '');
	return `${jour === 1 ? '1er' : jour} ${MOIS[mois]} ${a}` + (h ? ` à ${Number(h)} h ${mi}` : '');
}

/** « 2026-12-25 » : le jour court (« 25 déc. », « Dec 25 ») */
export function jourCourt(s: string, langue: Langue): string {
	const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || '');
	if (!m) return s;
	const jour = Number(m[3]), mois = Number(m[2]) - 1;
	return langue === 'en' ? `${MONTHS_C[mois]} ${jour}` : `${jour === 1 ? '1er' : jour} ${MOIS_C[mois]}`;
}
