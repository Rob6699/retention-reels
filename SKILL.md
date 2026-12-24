---
name: retention-reels
description: Donne la vraie courbe de rétention d'un Reel Instagram de l'utilisateur, seconde par seconde, avec la phrase dite et les likes à chaque instant. À utiliser dès que l'utilisateur parle de rétention, de courbe, de « où les gens partent », « pourquoi ce Reel a fait un flop », « à quel moment je perds les gens », ou veut comparer l'accroche ou la tenue de plusieurs de ses Reels, même sans dire le mot « rétention ». Ne marche que pour les Reels du compte Instagram de l'utilisateur, pas pour ceux des autres.
compatibility: Claude in Chrome (ou un autre outil qui exécute du JavaScript dans le navigateur connecté à Instagram), Python 3.9+. Pour les phrases dites, ffmpeg et faster-whisper.
---

# Rétention d'un Reel

Instagram montre la courbe de rétention seulement dans l'app du téléphone, et l'API officielle ne la donne pas. Ce skill la lit dans l'onglet où l'utilisateur est déjà connecté, puis en fait une page : courbe, likes par seconde, et phrases qui font partir les gens.

`<skill>` désigne le dossier de ce fichier. Les résultats vont dans `retention/`, dans le dossier de travail.

## Avant de commencer

- **Seulement ses propres Reels.** Instagram ne donne la courbe qu'au propriétaire du compte. Pour le Reel de quelqu'un d'autre, le dire tout de suite et s'arrêter : aucune autre méthode ne donne la vraie courbe.
- **Compte professionnel** (Créateur ou Entreprise) : sans ça, Instagram ne calcule pas ces statistiques.
- **Première fois :** prévenir l'utilisateur que la demande n'est pas officielle. Elle ne fait que lire, mais Instagram peut la bloquer ou demander une vérification du compte. Attendre son accord.

## 1. Lire la courbe

1. Ouvrir un des Reels de l'utilisateur sur `https://www.instagram.com` dans son navigateur. S'il n'est pas connecté, c'est lui qui se connecte : ne jamais taper son mot de passe.
2. Exécuter dans la page le contenu de `<skill>/scripts/collecte.js`, puis :
   ```js
   __retention.lancer(['CODE1', 'CODE2'])   // le code est dans le lien : instagram.com/reel/CODE/
   ```
3. Attendre que `__retention.etat()` donne `fini: true`. Compter 10 à 20 secondes par Reel : cet écart est voulu, pour ne pas ressembler à un robot. Ne pas le raccourcir, ne pas dépasser 20 Reels par passage.
4. `__retention.lire('CODE1')` rend une liste de morceaux de texte. Les recoller bout à bout, sans rien changer, dans `retention/donnees/CODE1.json`. Une somme de contrôle repère une erreur de copie.
5. Fermer l'onglet ouvert.

Si `arret` n'est pas vide, Instagram a envoyé une alerte. S'arrêter là, le dire à l'utilisateur et lui demander d'ouvrir Instagram pour voir s'il y a un message. Réessayer pourrait faire bloquer son compte.

## 2. Faire la page

```bash
python3 <skill>/scripts/retention.py --reel CODE1 --video chemin/du/reel.mp4 --titre "Nom du Reel"
```

- `--video` est le fichier publié. Il sert à placer chaque phrase sous la courbe. Demander à l'utilisateur où il est ; sans vidéo, la page montre quand même la courbe et les likes.
- La transcription demande `faster-whisper`. S'il manque, proposer de l'installer dans un environnement à part (`python3 -m venv retention/.venv && retention/.venv/bin/pip install faster-whisper`), puis lancer le script avec `retention/.venv/bin/python`. Le modèle se télécharge au premier lancement (environ 1,6 Go) : prévenir avant.
- `--langue en` pour une vidéo en anglais, `--modele small` pour un modèle plus léger.

Si le script refuse (mauvaise vidéo, données mal recopiées), corriger la cause. Ne pas contourner le contrôle : une courbe fausse mène à de mauvaises décisions.

Ouvrir la page `retention/pages/CODE1.html` pour l'utilisateur.

## 3. Expliquer le résultat

Répondre en quelques lignes, avec des mots simples :

1. Combien partent avant 3 secondes, comparé à son habitude (le chiffre est sur la page). C'est la note de l'accroche.
2. Les 1 à 3 phrases qui font partir le plus de monde, citées, avec leur moment.
3. Une chose concrète à changer dans le prochain Reel.

À garder en tête :

- **La courbe descend toujours**, et plus vite au début. Ce qui compte est une chute plus forte que juste avant et juste après.
- **Une phrase ne prouve pas la cause.** Le départ peut venir de l'image, d'une coupe ou d'une longueur. Dire « ils partent pendant cette phrase », pas « à cause de cette phrase ».
- **Peu de monde, pas de conclusion.** Quand il reste moins de 100 personnes environ, la page le signale : ne rien en tirer.
- **Attendre 24 à 48 h** après la publication, les chiffres bougent encore avant.
- Pour comparer des Reels, comparer la part encore là à la même seconde, et ne tirer une règle que si elle revient sur au moins 3 Reels.

## Si ça ne marche plus

- **Pas de statistiques :** le Reel n'est pas au compte connecté, ou le compte n'est pas professionnel. Vérifier quel compte est ouvert.
- **Courbe vide sur un Reel qui a des vues :** trop récent, ou Instagram a changé ses identifiants internes (`DOC` et `BLOKS` en haut de `collecte.js`). Le dire franchement à l'utilisateur au lieu d'inventer une courbe.
