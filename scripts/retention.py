"""Transforme la courbe de rétention lue par collecte.js en une page : courbe, likes et phrases dites.

Usage : python3 retention.py --reel <lien ou code> [--video reel.mp4] [--titre "Mon Reel"] [--langue fr] [--dossier retention]

Lit <dossier>/donnees/<CODE>.json et écrit <dossier>/pages/<CODE>.html.
La transcription (--video) demande ffmpeg et le paquet faster-whisper ; sans vidéo, la page montre la courbe et les likes.
"""
import argparse
import json
import pathlib
import re
import subprocess

MODELE_PAGE = pathlib.Path(__file__).resolve().parent / "modele.html"
DEBUT, FIN = 3, 5  # secondes exclues du classement des phrases : l'accroche et la toute fin perdent toujours plus


def code_du_reel(lien):
    trouve = re.search(r"/(?:reel|reels|p)/([A-Za-z0-9_-]+)", lien)
    code = trouve.group(1) if trouve else lien
    if not re.fullmatch(r"[A-Za-z0-9_-]{5,40}", code):
        raise SystemExit(f"Lien ou code de Reel non reconnu : {lien}")
    return code


def controler(reel):
    """S'arrête si la courbe a été mal recopiée ; prévient si elle ne colle pas au visionnage moyen."""
    courbe = reel["courbe"]
    if len(courbe) < 2:
        raise SystemExit("Instagram n'a pas encore calculé la courbe de ce Reel (trop récent ou trop peu de vues).")
    if sum(courbe) != reel["somme_courbe"] or sum(n for _, n in reel["likes"]) != reel["somme_likes"]:
        raise SystemExit("Données mal recopiées : la somme de contrôle ne correspond pas. Relire le Reel avec __retention.lire.")
    # Instagram ajoute parfois un point à 0 juste après la dernière seconde de la vidéo : ce n'est pas une mesure.
    if len(courbe) > 2 and courbe[-1] == 0 and courbe[-2] > 0:
        courbe.pop()
    # La surface sous la courbe est le temps de visionnage d'un passage : elle doit être proche de la moyenne d'Instagram.
    surface = sum((a + b) / 2 for a, b in zip(courbe, courbe[1:])) / 1000
    moyen = reel["moyen_ms"] / 1000
    print(f"Surface sous la courbe : {surface:.1f} s · visionnage moyen selon Instagram : {moyen:.1f} s")
    if moyen and not 0.6 <= surface / moyen <= 1.25:
        print("ATTENTION : ces deux chiffres devraient être proches (sauf Reel très revu en boucle). Comparer avec le téléphone.")


def duree(video):
    sortie = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                            capture_output=True, text=True, check=True).stdout
    return float(sortie)


def transcrire(video, langue, modele):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("Il manque faster-whisper dans ce Python : l'installer (pip install faster-whisper), "
                         "ou relancer sans --video pour une page sans les phrases.")
    print(f"Transcription de la vidéo (modèle {modele}, téléchargé au premier lancement)…", flush=True)
    segments, _ = WhisperModel(modele, device="cpu", compute_type="int8").transcribe(
        str(video), language=langue, word_timestamps=True, condition_on_previous_text=False)
    mots = []
    for segment in segments:
        for w in segment.words:
            if mots and not w.word.startswith(" "):  # suite du mot précédent (« c » + « 'est »)
                mots[-1][0] += w.word.strip()
                mots[-1][2] = round(w.end, 2)
            else:
                mots.append([w.word.strip(), round(w.start, 2), round(w.end, 2)])
    return mots


def phrases_de(mots):
    phrases, en_cours = [], []
    for i, (mot, debut, fin) in enumerate(mots):
        en_cours.append((mot, debut, fin))
        suivant = mots[i + 1][1] if i + 1 < len(mots) else None
        longue = len(en_cours) >= 14 and mot.endswith(",") or len(en_cours) >= 40
        if suivant is None or mot[-1:] in ".?!…" or suivant - fin > 0.7 or longue:
            phrases.append({"texte": " ".join(m for m, _, _ in en_cours), "debut": en_cours[0][1], "fin": en_cours[-1][2]})
            en_cours = []
    return phrases


def au_temps(courbe, t):
    """Part encore présente à l'instant t, entre deux points mesurés (un par seconde)."""
    t = min(max(t, 0), len(courbe) - 1)
    i = min(int(t), len(courbe) - 2)
    return (courbe[i] + (courbe[i + 1] - courbe[i]) * (t - i)) / 10


def mesurer(phrases, courbe):
    """Pour chaque phrase : combien, parmi ceux qui étaient encore là, sont partis pendant qu'elle est dite."""
    for i, p in enumerate(phrases):
        p["jusqua"] = phrases[i + 1]["debut"] if i + 1 < len(phrases) else len(courbe) - 1
        avant, apres = au_temps(courbe, p["debut"]), au_temps(courbe, p["jusqua"])
        p["avant"] = round(avant, 1)
        p["partis"] = round((avant - apres) / avant * 100, 1) if avant else 0
        p["par_seconde"] = round(p["partis"] / max(p["jusqua"] - p["debut"], 1), 2)
        p["rang"] = None
    classables = [p for p in phrases if p["debut"] >= DEBUT and p["jusqua"] <= len(courbe) - 1 - FIN]
    for rang, p in enumerate(sorted(classables, key=lambda p: -p["par_seconde"])[:3], 1):
        p["rang"] = rang
    return phrases


def main():
    parser = argparse.ArgumentParser(description="Page de rétention d'un Reel de ton compte.")
    parser.add_argument("--reel", required=True, help="lien ou code du Reel")
    parser.add_argument("--video", type=pathlib.Path, help="la vidéo publiée, pour placer les phrases sous la courbe")
    parser.add_argument("--titre", help="nom du Reel, affiché en haut de la page")
    parser.add_argument("--langue", default="fr", help="langue parlée dans la vidéo (fr par défaut)")
    parser.add_argument("--modele", default="large-v3-turbo", help="modèle Whisper ; small est plus léger mais moins juste")
    parser.add_argument("--dossier", type=pathlib.Path, default=pathlib.Path("retention"))
    args = parser.parse_args()

    code = code_du_reel(args.reel)
    donnees = args.dossier / "donnees" / f"{code}.json"
    if not donnees.exists():
        raise SystemExit(f"Pas encore de courbe pour {code} : la lire avec collecte.js, puis l'enregistrer dans {donnees}.")
    reel = json.loads(donnees.read_text(encoding="utf-8"))
    if reel["code"] != code:
        raise SystemExit(f"{donnees} contient le Reel {reel['code']}.")
    controler(reel)

    fichier_mots = donnees.with_suffix(".mots.json")
    if args.video:
        if not args.video.is_file():
            raise SystemExit(f"Vidéo introuvable : {args.video}")
        d = duree(args.video)
        if not -1.5 <= d - (len(reel["courbe"]) - 1) <= 2.5:
            raise SystemExit(f"Cette vidéo dure {d:.1f} s, la courbe {len(reel['courbe']) - 1} s : ce n'est pas le bon fichier.")
        if not fichier_mots.exists() or fichier_mots.stat().st_mtime < args.video.stat().st_mtime:
            fichier_mots.write_text(json.dumps(transcrire(args.video, args.langue, args.modele), ensure_ascii=False), encoding="utf-8")
    phrases = []
    if fichier_mots.exists():
        phrases = mesurer(phrases_de(json.loads(fichier_mots.read_text(encoding="utf-8"))), reel["courbe"])

    page = {**reel, "titre": args.titre or f"Reel {code}", "lien": f"https://www.instagram.com/reel/{code}/", "phrases": phrases}
    sortie = args.dossier / "pages" / f"{code}.html"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    texte = json.dumps(page, ensure_ascii=False).replace("</", "<\\/")
    sortie.write_text(MODELE_PAGE.read_text(encoding="utf-8").replace("__DONNEES__", texte), encoding="utf-8")
    for p in sorted((p for p in phrases if p["rang"]), key=lambda p: p["rang"]):
        print(f"{p['rang']}. {p['debut']:.0f}-{p['jusqua']:.0f} s, {p['partis']} % partis : {p['texte']}")
    print(f"Page : {sortie}")


if __name__ == "__main__":
    main()
