// Les outils communs des graphiques de l'agenda (18.12.2026) : les nombres à la française et des graduations rondes.
export const nf = (x: number, d = 0) => {
	const [e, f] = x.toFixed(d).split('.');
	return e.replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + (f ? ',' + f : '');
};

/** Des graduations « rondes » (1, 2, 5 × 10^n) qui couvrent [a, b], environ n marques. */
export const graduations = (a: number, b: number, n = 5) => {
	const brut = (b - a) / Math.max(1, n);
	const p = Math.pow(10, Math.floor(Math.log10(brut || 1)));
	const pas = [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= brut) ?? 10 * p;
	const out: number[] = [];
	for (let v = Math.ceil(a / pas) * pas; v <= b + 1e-9; v += pas) out.push(Math.round(v * 1e6) / 1e6);
	return { pas, marques: out };
};
