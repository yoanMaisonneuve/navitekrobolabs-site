/**
 * Le registre des problèmes ouverts (25.12.2026, « Publie sur notre accueil nos problèmes en ordre d'importance », avec « le statut des
 * problèmes comme pour les problèmes du millénaire »). Les données : src/data/problemes.json (la référence : l'ordre, le statut, les
 * études, le texte français) et src/data/problemes-en.json (le texte anglais, par id). Lu par la page /problemes/ (/en/problems/), par
 * l'accueil (fr et en) et par les composants RegistreProblemes.astro et FicheProbleme.astro.
 *
 * Les règles :
 *  - l'ordre, le statut et les études viennent toujours du fichier français : l'anglais ne peut pas se désaccorder sur les faits ;
 *  - un texte anglais absent (un problème neuf, un champ pas encore traduit) reprend le texte français, marqué lang="fr" ;
 *  - les comptes par statut sont calculés ici, jamais écrits à la main ;
 *  - le champ facultatif `pistes` (une liste de {titre, idee, source, difference, premier_essai, plus_de_la_meme_chose}) et la
 *    `recommandation` (la piste à essayer en premier) s'affichent quand ils existent ; sans eux, rien ne change. La recommandation est lue
 *    sur le problème, ou dans `pistes` si `pistes` est un objet. L'ordre des pistes et leur drapeau viennent du français ; l'anglais n'en
 *    donne que les textes, pris par rang quand il a autant de pistes que le français, sinon les pistes restent en français ;
 *  - un statut inconnu arrête la construction (comme les autres contrôles du site) : un compte faux ne doit pas être publié.
 */
import donneesFr from '../data/problemes.json';
import donneesEn from '../data/problemes-en.json';
import etat from '../data/etat-site.json';

export type Langue = 'fr' | 'en';
export type Statut = 'ouvert' | 'attaque' | 'partiel' | 'resolu';
/** l'ordre des comptes : du plus avancé au moins avancé */
export const STATUTS: Statut[] = ['resolu', 'partiel', 'attaque', 'ouvert'];

/** un texte, avec sa langue réelle (le français quand la traduction manque) */
export type Texte = { t: string; lang: Langue };
/** l'essai d'une piste, quand elle a été essayée (champ facultatif `essai` : {verdict, resume, fichier}) ; le verdict vient du français */
export type Verdict = 'tient' | 'ne tient pas' | 'à moitié' | 'en cours';
export const VERDICTS: Verdict[] = ['tient', 'ne tient pas', 'à moitié', 'en cours'];
export type Essai = { verdict: string; connu: boolean; resume?: Texte };
export type Piste = { titre: Texte; idee: Texte; source?: Texte; difference?: Texte; premier?: Texte; essai?: Essai; divergente: boolean | null };
export type Probleme = {
	id: string;
	statut: Statut;
	titre: Texte;
	enonce: Texte;
	pourquoi: Texte;
	sait: Texte[];
	enCours: Texte | null;
	prochaine: Texte | null;
	etudes: string[];
	pistes: Piste[];
	recommandation: Texte | null;
};

type Brut = Record<string, any>;

const ETIQUETTES: Record<Langue, Record<Statut, string>> = {
	fr: { ouvert: 'Ouvert', attaque: 'Attaqué', partiel: 'Résolu en partie', resolu: 'Résolu' },
	en: { ouvert: 'Open', attaque: 'Under attack', partiel: 'Partly solved', resolu: 'Solved' },
};
/** l'étiquette d'une pastille : un mot, jamais la couleur seule */
export const etiquette = (s: Statut, langue: Langue) => ETIQUETTES[langue][s];

/** le mot d'un compte : « 0 résolu », « 5 résolus en partie » (en français, 0 et 1 restent au singulier) */
export function motCompte(s: Statut, n: number, langue: Langue): string {
	if (langue === 'en') return { ouvert: 'open', attaque: 'under attack', partiel: 'partly solved', resolu: 'solved' }[s];
	const pl = n > 1 ? 's' : '';
	return { ouvert: `ouvert${pl}`, attaque: `attaqué${pl}`, partiel: `résolu${pl} en partie`, resolu: `résolu${pl}` }[s];
}

/** la définition d'un statut, lue des données (statuts) */
export function definition(s: Statut, langue: Langue): Texte {
	const en = (donneesEn as Brut).statuts?.[s];
	if (langue === 'en' && typeof en === 'string' && en.trim()) return { t: en, lang: 'en' };
	return { t: (donneesFr as Brut).statuts[s], lang: 'fr' };
}

const vide = (x: unknown) => x === null || x === undefined || (typeof x === 'string' && !x.trim()) || (Array.isArray(x) && !x.length);
const texte = (en: unknown, fr: unknown, langue: Langue): Texte | null => {
	if (langue === 'en' && !vide(en) && typeof en === 'string') return { t: en, lang: 'en' };
	if (!vide(fr) && typeof fr === 'string') return { t: fr, lang: 'fr' };
	return null;
};

/** les pistes d'un problème : une liste, ou un objet qui la contient ; chaque piste sans titre ni idée est ignorée */
function lirePistes(p: Brut | undefined): { liste: Brut[]; reco: unknown } {
	if (!p) return { liste: [], reco: undefined };
	const v = p.pistes;
	if (Array.isArray(v)) return { liste: v, reco: p.recommandation };
	if (v && typeof v === 'object') {
		const liste = [v.liste, v.pistes, v.items].find((x) => Array.isArray(x)) ?? [];
		return { liste, reco: v.recommandation ?? p.recommandation };
	}
	return { liste: [], reco: p.recommandation };
}
const champ = (x: Brut | undefined, k: string): string | null => (x && typeof x[k] === 'string' && x[k].trim() ? x[k] : null);
/** une piste : les textes de `e` (l'anglais, s'il y en a) ou de `f` (le français) ; le drapeau toujours du français */
const unePiste = (f: Brut, e: Brut | undefined): Piste | null => {
	if (!f || typeof f !== 'object') return null;
	const t = (k: string): Texte | undefined => {
		const en = champ(e, k);
		if (en) return { t: en, lang: 'en' };
		const fr = champ(f, k);
		return fr ? { t: fr, lang: 'fr' } : undefined;
	};
	const titre = t('titre');
	const idee = t('idee');
	if (!titre && !idee) return null;
	const flag = f.plus_de_la_meme_chose;
	// l'essai : seulement s'il porte un verdict ; le champ `fichier` n'est pas affiché (un chemin de travail, pas une page publique)
	const ef = f.essai && typeof f.essai === 'object' ? f.essai : null;
	const verdict = ef && typeof ef.verdict === 'string' ? ef.verdict.trim() : '';
	const resume = verdict ? (champ(e?.essai, 'resume') ? { t: e!.essai.resume, lang: 'en' as Langue } : champ(ef, 'resume') ? { t: ef.resume, lang: 'fr' as Langue } : undefined) : undefined;
	return {
		titre: titre ?? { t: '', lang: 'fr' },
		idee: idee ?? { t: '', lang: 'fr' },
		source: t('source'),
		difference: t('difference'),
		premier: t('premier_essai'),
		essai: verdict ? { verdict, connu: (VERDICTS as string[]).includes(verdict), resume } : undefined,
		divergente: typeof flag === 'boolean' ? !flag : null,
	};
};

/** les problèmes, dans l'ordre d'importance du fichier français, dans la langue demandée */
export function problemes(langue: Langue): Probleme[] {
	const parId = new Map<string, Brut>(((donneesEn as Brut).problemes ?? []).map((p: Brut) => [p.id, p]));
	return (donneesFr as Brut).problemes.map((f: Brut): Probleme => {
		if (!STATUTS.includes(f.statut)) throw new Error(`problemes.json : statut inconnu « ${f.statut} » pour ${f.id} (attendus : ${STATUTS.join(', ')})`);
		const e = langue === 'en' ? parId.get(f.id) : undefined;
		// ce qu'on sait : la liste anglaise si elle a autant d'éléments que la française, sinon la française entière (jamais un mélange)
		const sait: Texte[] =
			e && Array.isArray(e.ce_qu_on_sait) && e.ce_qu_on_sait.length === (f.ce_qu_on_sait ?? []).length && e.ce_qu_on_sait.length
				? e.ce_qu_on_sait.map((t: string) => ({ t, lang: 'en' as Langue }))
				: (f.ce_qu_on_sait ?? []).map((t: string) => ({ t, lang: 'fr' as Langue }));
		// les pistes : l'ordre et le drapeau du français ; les textes de l'anglais, par rang, s'il en a autant (sinon le français)
		const pe = lirePistes(e);
		const pf = lirePistes(f);
		const parRang = langue === 'en' && pe.liste.length === pf.liste.length;
		const pistes = pf.liste.map((x, i) => unePiste(x, parRang ? pe.liste[i] : undefined)).filter((x): x is Piste => Boolean(x));
		return {
			id: f.id,
			statut: f.statut,
			titre: texte(e?.titre, f.titre, langue)!,
			enonce: texte(e?.enonce, f.enonce, langue)!,
			pourquoi: texte(e?.pourquoi, f.pourquoi, langue)!,
			sait,
			// une étude en cours n'existe que si le français en nomme une : l'anglais ne garde pas une étude finie
			enCours: vide(f.en_cours) ? null : texte(e?.en_cours, f.en_cours, langue),
			prochaine: texte(e?.prochaine_attaque, f.prochaine_attaque, langue),
			etudes: Array.isArray(f.etudes) ? f.etudes : [],
			pistes,
			recommandation: texte(langue === 'en' ? pe.reco : undefined, pf.reco, langue),
		};
	});
}

/** les comptes par statut, calculés des données */
export function comptes(): { total: number; par: Record<Statut, number> } {
	const liste = (donneesFr as Brut).problemes as Brut[];
	const par = { ouvert: 0, attaque: 0, partiel: 0, resolu: 0 } as Record<Statut, number>;
	for (const p of liste) if (STATUTS.includes(p.statut)) par[p.statut as Statut]++;
	return { total: liste.length, par };
}

/** un petit nombre en lettres (« les dix fiches ») ; au-delà de vingt, en chiffres */
const LETTRES: Record<Langue, string[]> = {
	fr: ['zéro', 'un', 'deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit', 'neuf', 'dix', 'onze', 'douze', 'treize', 'quatorze', 'quinze', 'seize', 'dix-sept', 'dix-huit', 'dix-neuf', 'vingt'],
	en: ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty'],
};
export const enLettres = (n: number, langue: Langue) => LETTRES[langue][n] ?? String(n);

/** la date de mise à jour du registre (AAAA-MM-JJ) ; l'anglais dit s'il traduit une version plus ancienne */
export const miseAJour = (): string => String((donneesFr as Brut).mis_a_jour ?? '').slice(0, 10);
export const traductionEnRetard = (): boolean => String((donneesEn as Brut).mis_a_jour ?? '') < String((donneesFr as Brut).mis_a_jour ?? '');

/** un texte coupé en morceaux : le texte courant et les références d'études (R-NNN), montrées en petit, liées si le cahier est en ligne */
const EN_LIGNE = new Set<string>((etat as Brut).cahiers_en_ligne ?? []);
export const RECHERCHE = 'https://ymiaconseil.com/navitek/recherche/#';
export type Morceau = { t: string; ref?: string; lien?: string; adresse?: string };
// une adresse web publique (https), sans la ponctuation qui la suit ; ou une référence d'étude
const JETONS = /(https:\/\/[^\s«»"<>]*[^\s«»"<>.,;:)])|(R-\d{3,4})/g;
export function morceaux(s: string): Morceau[] {
	const out: Morceau[] = [];
	let i = 0;
	for (const m of s.matchAll(JETONS)) {
		if (m.index! > i) out.push({ t: s.slice(i, m.index) });
		if (m[1]) out.push({ t: m[1].replace(/^https:\/\//, ''), adresse: m[1] });
		else out.push({ t: m[0], ref: m[0], lien: EN_LIGNE.has(m[0]) ? RECHERCHE + m[0] : undefined });
		i = m.index! + m[0].length;
	}
	if (i < s.length) out.push({ t: s.slice(i) });
	return out;
}
export const enLigne = (ref: string) => (EN_LIGNE.has(ref) ? RECHERCHE + ref : undefined);
/** une source de piste : un lien si c'est une adresse web publique */
export const estAdresse = (s: string) => /^https:\/\/[^\s]+$/.test(s.trim());
