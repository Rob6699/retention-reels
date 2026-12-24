// Lit la courbe de rétention des Reels du compte Instagram connecté dans cet onglet.
// À exécuter dans un onglet https://www.instagram.com ouvert (outil JavaScript de Claude in Chrome, ou console du navigateur).
//
// Lecture seule : une demande par Reel, 10 à 20 s d'écart, 20 Reels au plus, arrêt au premier message d'alerte.
// Ne lit aucun cookie et n'envoie rien ailleurs qu'à Instagram. Instagram ne répond que pour les Reels du compte connecté.
//
//   __retention.lancer(['CODE1', 'CODE2'])   le code est dans le lien : instagram.com/reel/CODE/
//   __retention.etat()                       attendre fini: true
//   __retention.lire('CODE1')                morceaux à recoller tels quels dans retention/donnees/CODE1.json
//
// DOC et BLOKS sont des identifiants internes d'Instagram, relevés le 24 décembre 2026 : s'ils changent, plus de courbe.
// Ils viennent de l'extension ReelCurve et de christianjohnston-ai/claude-retention-teardown (MIT).
window.__retention = (() => {
  const DOC = '34117726176169458716316101';
  const BLOKS = '06d2ce5b718bc1f7b81c5c853dadef374aea8a009110982b5b80ff74164fd5dc';
  const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  const ALERTE = /checkpoint_required|challenge_required|feedback_required|sentry_block|please wait a few minutes|login_required/i;
  const s = { fini: true, faits: [], erreurs: [], arret: null, donnees: {} };
  const pause = ms => new Promise(r => setTimeout(r, ms));
  const id = code => [...code].reduce((n, c) => n * 64n + BigInt(ALPHABET.indexOf(c)), 0n).toString();
  const publie = code => new Date(Number((BigInt(id(code)) >> 23n) + 1314220021721n)).toISOString(); // date cachée dans le code
  const net = x => Array.isArray(x) ? x.map(net) : (x && typeof x === 'object')
    ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k.replace(/^1f/, ''), net(v)])) : x;
  const val = x => (x && typeof x === 'object') ? x.value : x;

  function morceaux(t) { // la réponse est une suite d'objets JSON collés
    const out = []; let prof = 0, debut = 0, texte = false, echap = false;
    for (let i = 0; i < t.length; i++) {
      const c = t[i];
      if (texte) { if (echap) echap = false; else if (c === '\\') echap = true; else if (c === '"') texte = false; }
      else if (c === '"') texte = true;
      else if (c === '{') { if (!prof) debut = i; prof++; }
      else if (c === '}' && --prof === 0) out.push(JSON.parse(t.slice(debut, i + 1)));
    }
    return out;
  }
  function fusion(parts) {
    let d = null;
    for (const p of parts) {
      if (!p.path) { for (const [k, v] of Object.entries(p.data || {})) if (k.includes('ig_reel_insights(') && v) d = { ...d, ...v }; }
      else if (p.path.length === 1 && String(p.path[0]).includes('ig_reel_insights(')) d = { ...d, ...(p.data || {}) };
    }
    return d && net(d);
  }
  async function un(code) {
    const u = 'https://i.instagram.com/graphql_www?' + new URLSearchParams({
      client_doc_id: DOC, variables: JSON.stringify({ bloksVersioningId: BLOKS, mediaIgid: id(code) }), method: 'get', format: 'json',
      enable_canonical_naming: 'true', enable_canonical_variable_overrides: 'true', enable_canonical_naming_ambiguous_type_prefixing: 'true' });
    const r = await fetch(u, { credentials: 'include', cache: 'no-store' });
    const t = await r.text();
    if (r.status === 429 || ALERTE.test(t)) throw Object.assign(Error('alerte Instagram, HTTP ' + r.status), { stop: true });
    const d = fusion(morceaux(t));
    if (!d) throw Error('pas de statistiques (Reel d’un autre compte ?), HTTP ' + r.status);
    const pts = (d.retention || {}).retention_curve || [];
    if (pts.some((p, i) => p.timestamp_seconds !== i)) throw Error('la courbe n’a pas un point par seconde');
    const courbe = pts.map(p => Math.round(p.percentage * 1000)); // en pour mille
    const likes = ((d.like_timing || {}).likes_by_timing || []).map(x => [x.seconds, x.like_count]);
    const taux = Object.fromEntries((d.performance_factors || []).map(f => [f.id, [f.value, (f.benchmark || {}).value ?? null]]));
    return { code, releve_le: new Date().toISOString(), publie_le: publie(code), courbe, somme_courbe: courbe.reduce((a, b) => a + b, 0),
      likes, somme_likes: likes.reduce((a, b) => a + b[1], 0), vues: d.total_views, moyen_ms: Math.round(val(d.avg_watch_time) || 0),
      taux_depart_3s: taux.reels_skip_rate || null, vues_abonnes: d.followers_views, vues_non_abonnes: d.non_followers_views,
      nouveaux_abonnes: d.follows, sources: (d.views_sources || []).map(x => [x.label, Math.round(x.value * 1000) / 10]) };
  }
  async function boucle(codes) {
    for (const [i, code] of codes.entries()) {
      if (i) await pause(10000 + Math.random() * 10000);
      try { s.donnees[code] = await un(code); s.faits.push(code); }
      catch (e) { s.erreurs.push(code + ' : ' + e.message); if (e.stop) { s.arret = e.message; break; } }
    }
    s.fini = true;
  }
  return {
    lancer(codes) {
      if (!s.fini) return 'déjà en cours';
      if (location.origin !== 'https://www.instagram.com') return 'ouvrir instagram.com d’abord';
      if (!codes.length || codes.length > 20 || codes.some(c => !/^[A-Za-z0-9_-]{5,40}$/.test(c))) return 'codes invalides (1 à 20 Reels)';
      Object.assign(s, { fini: false, faits: [], erreurs: [], arret: null }); boucle(codes); return 'lancé : ' + codes.length;
    },
    etat: () => ({ fini: s.fini, faits: s.faits, erreurs: s.erreurs, arret: s.arret }),
    lire: code => JSON.stringify(s.donnees[code] || null).match(/.{1,900}/gs), // une chaîne de plus de 1 000 caractères serait coupée
  };
})();
'prêt';
