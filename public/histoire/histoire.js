/* L'histoire des robots : l'amélioration progressive de /histoire/ et /en/history/ (12.12.2026). Écrit par
   navitek-recherche/construire_histoire.py (dépôt dyad), jamais à la main ; adapté du script du prototype
   (communication/cmo/navitek/histoire-timeline.html). Il lit les données embarquées dans la page (<script id="data">) et les mots de la
   page (<script id="hi-t">), puis AMÉLIORE la liste statique au lieu de la refaire : une seule liste, des jalons cachés ou montrés. Il
   ajoute la barre (Récit ou Exploration, la recherche, l'ère en cours), les filtres par couloir, la vue d'ensemble (douze couloirs,
   l'échelle comprimée avant 1940), la fiche (Précédent, Suivant, Copier le lien, Fermer ; flèches gauche et droite, Échap) et les liens
   profonds : #e-<id> ouvre la fiche, ?mode=recit, ?lanes=hum,ia. Aucun appel réseau. */
(function () {
	'use strict';
	var racine = document.querySelector('.hi');
	var eD = document.getElementById('data'), eT = document.getElementById('hi-t');
	if (!racine || !eD || !eT || !('URLSearchParams' in window)) return;
	var D = JSON.parse(eD.textContent), C = JSON.parse(eT.textContent), T = C.t, LANG = C.lang;
	var params = new URLSearchParams(location.search);
	// le lien profond est lu tout de suite : appliquer() réécrit l'adresse (vu le 12.12 : lu après, le #e-<id> était déjà effacé)
	var depart = location.hash.match(/^#e-(.+)$/);
	// ?lang= du prototype : une route par langue, désormais
	var pl = params.get('lang');
	if ((pl === 'fr' || pl === 'en') && pl !== LANG) {
		params.delete('lang');
		var reste = params.toString();
		location.replace(C.autre + (reste ? '?' + reste : '') + location.hash);
		return;
	}
	var parId = {}, couloir = {}, ere = {};
	D.lanes.forEach(function (l) { couloir[l.id] = l; });
	D.eras.forEach(function (r) { ere[r.id] = r; });
	D.events.forEach(function (e) { e.rev = []; parId[e.id] = e; });
	D.events.forEach(function (e) { e.links.forEach(function (l) { if (parId[l]) parId[l].rev.push(e.id); }); });
	var numero = {}, ns = 0;
	D.events.forEach(function (e) { if (!(e.source in numero)) numero[e.source] = ++ns; });
	var cites = {};
	C.cites.forEach(function (p) { cites[p[0] + ' ' + p[1]] = true; });

	function L(o) { return o[LANG]; }
	function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
	var NB = ' ';
	function typo(s) {
		s = String(s);
		if (LANG !== 'fr') return s.replace(/(^|[\s(\[\u201c])'(?=[A-Za-z0-9])/g, '$1\u2018').replace(/'/g, '\u2019');
		return s.replace(/'/g, '\u2019').replace(/ ([;:?!\u00bb])/g, NB + '$1')
			.replace(/\u00ab /g, '\u00ab' + NB).replace(/(\d) (?=\d{3}(?!\d))/g, '$1' + NB)
			.replace(/(\d) (?=(?:\$|%|m|cm|mm|km|kg|g|W|kW|Wh|kWh|V|A|h|min|s|ms|Hz)(?![A-Za-zÀ-ÿ]))/g, '$1' + NB);
	}
	function tx(s) { return esc(typo(s)); }
	function norm(s) { return String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/’/g, "'"); }
	D.events.forEach(function (e) { e.h = norm([L(e.title), L(e.why), L(e.date), L(couloir[e.lane]), L(ere[e.era])].join(' ')); });

	var S = { mode: params.get('mode') === 'recit' ? 'recit' : 'explo', q: '', lanes: {}, sel: null };
	var plan = params.has('lanes') ? params.get('lanes').split(',') : null;
	D.lanes.forEach(function (l) { S.lanes[l.id] = plan ? plan.indexOf(l.id) >= 0 : true; });
	function visible(e) {
		if (!S.lanes[e.lane]) return false;
		if (S.mode === 'recit' && !e.pivot) return false;
		if (S.q && e.h.indexOf(norm(S.q)) < 0) return false;
		return true;
	}

	var lis = {};
	racine.querySelectorAll('li.hi-j').forEach(function (li) { lis[li.id.slice(2)] = li; });
	var sections = racine.querySelectorAll('section.hi-ere');
	var q = document.getElementById('hi-q'), compte = document.getElementById('hi-compte');
	var bRecit = document.getElementById('hi-recit'), bExplo = document.getElementById('hi-explo');
	var dlg = document.getElementById('hi-dlg'), dlgc = document.getElementById('hi-dlgc'), annonce = document.getElementById('hi-annonce');
	var ov = document.getElementById('hi-ov');

	// ---------- la vue d'ensemble : douze couloirs, le temps de gauche à droite, l'échelle comprimée avant 1940
	var W = 1160, LW = 150, TOP = 26, RH = 26;
	var BR = [[1200, 0], [1940, 0.16], [1980, 0.37], [2005, 0.58], [2027, 1]];
	function X(y) {
		for (var i = 0; i < BR.length - 1; i++) { var a = BR[i], b = BR[i + 1]; if (y <= b[0]) return LW + (W - LW - 10) * (a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])); }
		return W - 10;
	}
	var rang = {}, premiers = 0;
	D.lanes.forEach(function (l, i) { rang[l.id] = i; if (l.group === D.lanes[0].group) premiers++; });
	function Y(lane) { var i = rang[lane]; return TOP + i * RH + RH / 2 + (i >= premiers ? 10 : 0); }
	function f(x) { return Math.round(x * 10) / 10; }
	var H = TOP + D.lanes.length * RH + 10 + 26;
	function dessiner() {
		if (!ov) return;
		var s = '';
		D.eras.forEach(function (r, i) {
			var x1 = X(Math.max(r.start, 1200)), x2 = X(Math.min(r.end + 0.01, 2027));
			s += '<rect class="bande' + (i % 2 ? ' b2' : '') + '" x="' + f(x1) + '" y="' + (TOP - 6) + '" width="' + f(x2 - x1) + '" height="' + (H - TOP - 14) + '"></rect>';
			s += '<text class="ere-t" x="' + f(x1 + 4) + '" y="14">' + tx(L(r)) + '</text>';
		});
		[1200, 1500, 1800, 1940, 1960, 1980, 1990, 2000, 2010, 2020, 2026].forEach(function (y) {
			var x = f(X(y));
			s += '<line class="tic" x1="' + x + '" x2="' + x + '" y1="' + (H - 24) + '" y2="' + (H - 18) + '"></line><text x="' + x + '" y="' + (H - 6) + '" text-anchor="middle">' + y + '</text>';
		});
		s += '<text x="' + f(X(1939.5)) + '" y="' + (H - 30) + '" text-anchor="middle" style="font-size:10px">//</text>';
		D.lanes.forEach(function (l) {
			var y = Y(l.id);
			s += '<line class="rail" x1="' + LW + '" x2="' + (W - 10) + '" y1="' + y + '" y2="' + y + '"></line><text class="couloir-t" x="8" y="' + (y + 4) + '" style="fill:var(--hi-' + l.id + ')">' + tx(L(l)) + '</text>';
		});
		s += '<line class="sep" x1="8" x2="' + (W - 10) + '" y1="' + (TOP + premiers * RH + 5) + '" y2="' + (TOP + premiers * RH + 5) + '"></line>';
		s += '<g id="hi-lnk"></g>';
		D.events.forEach(function (e) {
			var x = f(X(e.sort)), y = Y(e.lane), r = e.pivot ? 6.5 : 4.5, c = 'fill:var(--hi-' + e.lane + ')';
			var t = '<title>' + tx(L(e.date) + ' · ' + L(e.title)) + '</title>';
			if (couloir[e.lane].group === D.lanes[0].group) s += '<circle class="hi-pt" data-id="' + e.id + '" cx="' + x + '" cy="' + y + '" r="' + r + '" style="' + c + '">' + t + '</circle>';
			else s += '<rect class="hi-pt" data-id="' + e.id + '" x="' + f(x - r) + '" y="' + (y - r) + '" width="' + 2 * r + '" height="' + 2 * r + '" transform="rotate(45 ' + x + ' ' + y + ')" style="' + c + '">' + t + '</rect>';
		});
		ov.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
		ov.innerHTML = s;
	}
	function lies(id) { var e = parId[id]; return e.links.concat(e.rev); }
	function peindre() {
		if (!ov) return;
		var rel = S.sel ? lies(S.sel).concat([S.sel]) : null;
		ov.querySelectorAll('.hi-pt').forEach(function (d) {
			var e = parId[d.getAttribute('data-id')];
			d.classList.toggle('dim', !visible(e) || (rel !== null && rel.indexOf(e.id) < 0));
			d.classList.toggle('sel', S.sel === e.id);
		});
		var g = '';
		if (S.sel) {
			var a = parId[S.sel];
			lies(S.sel).forEach(function (o) {
				var b = parId[o], x1 = X(a.sort), y1 = Y(a.lane), x2 = X(b.sort), y2 = Y(b.lane), my = Math.max(0, Math.min(y1, y2) - 18 - Math.abs(x2 - x1) * 0.04);
				g += '<path class="lien" d="M' + f(x1) + ' ' + y1 + ' Q' + f((x1 + x2) / 2) + ' ' + f(my) + ' ' + f(x2) + ' ' + y2 + '"></path>';
			});
		}
		var lk = document.getElementById('hi-lnk');
		if (lk) lk.innerHTML = g;
	}

	// ---------- les filtres, le mode, la recherche : on cache ou on montre les jalons de la liste statique
	function appliquer() {
		var nb = 0;
		D.events.forEach(function (e) { var v = visible(e); if (v) nb++; if (lis[e.id]) lis[e.id].hidden = !v; });
		sections.forEach(function (s) {
			var id = s.id.slice(4), vide = s.querySelector('.hi-vide');
			if (vide) vide.hidden = D.events.some(function (e) { return e.era === id && visible(e); });
		});
		racine.querySelectorAll('[data-couloir]').forEach(function (b) { b.setAttribute('aria-pressed', String(!!S.lanes[b.getAttribute('data-couloir')])); });
		racine.querySelectorAll('[data-groupe]').forEach(function (b) {
			var g = b.getAttribute('data-groupe');
			var tous = D.lanes.filter(function (l) { return l.group === g; }).every(function (l) { return S.lanes[l.id]; });
			b.textContent = tous ? T.none : T.all;
		});
		if (bRecit) bRecit.setAttribute('aria-pressed', String(S.mode === 'recit'));
		if (bExplo) bExplo.setAttribute('aria-pressed', String(S.mode === 'explo'));
		if (compte) compte.textContent = T.compte.replace('%n', nb).replace('%t', D.events.length);
		peindre();
		adresse();
	}
	function qs() {
		var p = [];
		if (S.mode === 'recit') p.push('mode=recit');
		if (D.lanes.some(function (l) { return !S.lanes[l.id]; })) p.push('lanes=' + D.lanes.filter(function (l) { return S.lanes[l.id]; }).map(function (l) { return l.id; }).join(','));
		return p.length ? '?' + p.join('&') : '';
	}
	function adresse() {
		var h = S.sel ? '#e-' + S.sel : (/^#e-/.test(location.hash) ? '' : location.hash);
		try { history.replaceState(null, '', location.pathname + qs() + h); } catch (x) { /* rien */ }
	}

	// ---------- la fiche
	var ouvreur = null, prec = dlg && dlg.querySelector('[data-pas="-1"]'), suiv = dlg && dlg.querySelector('[data-pas="1"]');
	function forme(lane) {
		return '<span class="hi-forme ' + (couloir[lane].group === D.lanes[0].group ? 'hi-rond' : 'hi-losange') + '" style="--c:var(--hi-' + lane + ')" aria-hidden="true"></span>';
	}
	function boutons(ids, paire) {
		if (!ids.length) return '<span class="hi-an">—</span>';
		return '<div class="hi-rel">' + ids.map(function (o) {
			var b = parId[o];
			return '<button type="button" data-ouvrir="' + o + '">' + forme(b.lane) + '<span>' + tx(L(b.date)) + ' · ' + tx(L(b.title)) +
				(cites[paire(o)] ? ' <span class="hi-dit">' + tx(T.dit) + '</span>' : '') + '</span></button>';
		}).join('') + '</div>';
	}
	function fiche(e) {
		var r = ere[e.era], n = numero[e.source], li = lis[e.id], tm = li && li.querySelector('time'), src = document.getElementById('s-' + n);
		var court = src && src.querySelector('a.hi-url') ? src.querySelector('a.hi-url').textContent : e.source;
		return '<div class="hi-pan" style="--c:var(--hi-' + e.lane + ')"><p class="hi-meta"><time' + (tm ? ' datetime="' + esc(tm.getAttribute('datetime')) + '"' : '') + '>' + tx(L(e.date)) + '</time>' +
			'<span class="hi-couloir">' + forme(e.lane) + tx(L(couloir[e.lane])) + '</span>' + (e.pivot ? '<span class="hi-pv">' + tx(T.pivot) + '</span>' : '') +
			(e.confidence === 'p' ? '<span class="hi-chk">' + tx(T.chk) + '</span>' : '') + '</p>' +
			'<h2 id="hi-dlgt" tabindex="-1">' + tx(L(e.title)) + '</h2><p class="hi-pourquoi">' + tx(L(e.why)) + '</p><dl>' +
			'<dt>' + tx(T.era) + '</dt><dd>' + tx(L(r)) + ' <span class="hi-an">(' + tx(L(r.sub)) + ')</span></dd>' +
			'<dt>' + tx(T.enabled) + '</dt><dd>' + boutons(e.links, function (o) { return e.id + ' ' + o; }) + '</dd>' +
			'<dt>' + tx(T.enables) + '</dt><dd>' + boutons(e.rev, function (o) { return o + ' ' + e.id; }) + '</dd>' +
			'<dt>' + tx(T.conf) + '</dt><dd>' + (e.confidence === 'p' ? '<span class="hi-chk">' + tx(T.chk) + '</span> ' + tx(T.confp) : tx(T.confv)) + '</dd>' +
			'<dt>' + tx(T.src) + ' [' + n + ']</dt><dd><a href="' + esc(e.source) + '" target="_blank" rel="noopener">' + tx(T.open) + '</a> <span class="hi-an">' + esc(court) + '</span></dd>' +
			'</dl></div>';
	}
	function suite() {
		var s = D.events.filter(visible);
		return s.some(function (e) { return e.id === S.sel; }) ? s : D.events;
	}
	function bornes() {
		var s = suite(), i = -1;
		s.forEach(function (e, k) { if (e.id === S.sel) i = k; });
		if (prec) prec.setAttribute('aria-disabled', String(i <= 0));
		if (suiv) suiv.setAttribute('aria-disabled', String(i < 0 || i >= s.length - 1));
	}
	function ouvrir(id, depuis, garderFocus) {
		var e = parId[id];
		if (!e || !dlg) return;
		if (!dlg.open) ouvreur = depuis || document.activeElement;
		var dedans = dlgc.contains(document.activeElement);
		S.sel = id;
		dlgc.innerHTML = fiche(e);
		if (!dlg.open) { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', ''); }
		if (!garderFocus || dedans) { var h = document.getElementById('hi-dlgt'); if (h) h.focus(); }
		if (annonce) annonce.textContent = '';
		bornes();
		peindre();
		adresse();
	}
	function pas(d) {
		var s = suite(), i = -1;
		s.forEach(function (e, k) { if (e.id === S.sel) i = k; });
		if (i >= 0 && s[i + d]) ouvrir(s[i + d].id, null, true);
	}
	function fermer() {
		var id = S.sel;
		S.sel = null;
		if (dlg.open) { if (dlg.close) dlg.close(); else dlg.removeAttribute('open'); }
		peindre();
		adresse();
		var li = id && lis[id], a = li && !li.hidden ? li.querySelector('.hi-ouvrir') : null, cible = a || ouvreur;
		ouvreur = null;
		if (cible && cible.focus) cible.focus();
	}
	function secours(u, b) {
		var t = document.createElement('textarea'), ok = false;
		t.value = u; t.setAttribute('readonly', ''); t.style.position = 'fixed'; t.style.top = '0'; t.style.opacity = '0';
		dlg.appendChild(t); t.select();
		try { ok = document.execCommand('copy'); } catch (x) { ok = false; }
		dlg.removeChild(t);
		b.focus();
		return ok;
	}
	function copier(b) {
		var u = location.origin + location.pathname + qs() + (S.sel ? '#e-' + S.sel : '');
		var fait = function () {
			b.textContent = T.copied;
			if (annonce) annonce.textContent = T.copied;
			setTimeout(function () { b.textContent = T.copy; }, 2000);
		};
		if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(fait, function () { if (secours(u, b)) fait(); });
		else if (secours(u, b)) fait();
	}

	// ---------- les gestes
	document.addEventListener('click', function (ev) {
		var t = ev.target;
		if (!t || !t.closest) return;
		var o = t.closest('[data-ouvrir]');
		if (o) { ouvrir(o.getAttribute('data-ouvrir'), null, false); return; }
		var a = t.closest('a[href^="#e-"]');
		if (a && racine.contains(a) && !(ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) && ev.button === 0) {
			var id = a.getAttribute('href').slice(3);
			if (parId[id]) { ev.preventDefault(); ouvrir(id, a); }
			return;
		}
		var d = t.closest('.hi-pt');
		if (d) { ouvrir(d.getAttribute('data-id'), null); return; }
		var c = t.closest('[data-couloir]');
		if (c) { var l = c.getAttribute('data-couloir'); S.lanes[l] = !S.lanes[l]; appliquer(); return; }
		var g = t.closest('[data-groupe]');
		if (g) {
			var gr = g.getAttribute('data-groupe'), ls = D.lanes.filter(function (x) { return x.group === gr; });
			var on = !ls.every(function (x) { return S.lanes[x.id]; });
			ls.forEach(function (x) { S.lanes[x.id] = on; });
			appliquer();
			return;
		}
		var p = t.closest('[data-pas]');
		if (p) { pas(+p.getAttribute('data-pas')); return; }
		if (t.closest('[data-fermer]')) { fermer(); return; }
		var cp = t.closest('[data-copier]');
		if (cp) { copier(cp); return; }
		if (t === dlg) fermer();
	});
	if (dlg) dlg.addEventListener('cancel', function (ev) { ev.preventDefault(); fermer(); });
	document.addEventListener('keydown', function (ev) {
		if (!dlg || !dlg.open) return;
		if (ev.key === 'ArrowRight') { ev.preventDefault(); pas(1); }
		else if (ev.key === 'ArrowLeft') { ev.preventDefault(); pas(-1); }
		else if (ev.key === 'Escape' && !dlg.showModal) { ev.preventDefault(); fermer(); }
	});
	if (q) q.addEventListener('input', function () { S.q = q.value.trim(); appliquer(); });
	if (bRecit) bRecit.addEventListener('click', function () { S.mode = 'recit'; appliquer(); });
	if (bExplo) bExplo.addEventListener('click', function () { S.mode = 'explo'; appliquer(); });
	window.addEventListener('hashchange', function () {
		var m = location.hash.match(/^#e-(.+)$/);
		if (m && parId[m[1]] && S.sel !== m[1]) ouvrir(m[1], null);
	});

	// ---------- l'ère en cours s'allume ; la barre se loge sous le menu du site quand il reste collé en haut
	var pastilles = racine.querySelectorAll('.hi-eres a');
	function allumer(id) {
		pastilles.forEach(function (a) {
			var on = a.getAttribute('data-ere') === id;
			a.classList.toggle('on', on);
			if (on) {
				a.setAttribute('aria-current', 'true');
				var n = a.parentNode, ra = a.getBoundingClientRect(), rn = n.getBoundingClientRect();
				if (ra.left < rn.left || ra.right > rn.right) n.scrollLeft += ra.left - rn.left - 16;
			} else a.removeAttribute('aria-current');
		});
	}
	function eteindre(id) {
		pastilles.forEach(function (a) { if (a.getAttribute('data-ere') === id) { a.classList.remove('on'); a.removeAttribute('aria-current'); } });
	}
	if ('IntersectionObserver' in window) {
		// une ère qui quitte la bande s'éteint (vu le 12.12 : « Apprendre » restait allumée sur la méthode, où aucune ère n'est à l'écran)
		var io = new IntersectionObserver(function (es) {
			es.forEach(function (x) { var id = x.target.id.slice(4); if (x.isIntersecting) allumer(id); else eteindre(id); });
		}, { rootMargin: '-30% 0px -60% 0px' });
		sections.forEach(function (s) { io.observe(s); });
	}
	function mesurer() {
		var nav = document.querySelector('.site-nav'), haut = 0, b = racine.querySelector('.hi-barre');
		if (nav && getComputedStyle(nav).position === 'sticky') haut = Math.round(nav.getBoundingClientRect().height);
		racine.style.setProperty('--hi-haut', haut + 'px');
		racine.style.setProperty('--hi-decalage', (haut + (b ? b.offsetHeight : 0)) + 'px');
	}
	window.addEventListener('resize', mesurer);

	dessiner();
	appliquer();
	mesurer();
	racine.classList.add('hi-pret');
	if (depart && parId[depart[1]]) {
		var li = lis[depart[1]];
		if (li && !li.hidden) li.scrollIntoView({ block: 'center' });
		ouvrir(depart[1], li ? li.querySelector('.hi-ouvrir') : null);
	}
})();
