# Rétention Reels

Un skill pour Claude qui donne la vraie courbe de rétention de **tes** Reels Instagram, seconde par seconde, avec la phrase que tu dis au moment où les gens partent.

Instagram montre cette courbe seulement dans l'app du téléphone, et son API officielle ne la donne pas. Ici, Claude la lit dans ton navigateur, là où tu es déjà connecté, et en fait une page.

![Exemple de page, avec des chiffres inventés](exemple/apercu.png)

*Exemple avec des chiffres inventés.*

## Ce que tu obtiens

- La part des spectateurs encore là à chaque seconde.
- Les likes donnés à chaque seconde.
- Les 3 phrases qui font partir le plus de monde.
- Les vues, le visionnage moyen, et les départs avant 3 secondes comparés à ton habitude.

## Ce qu'il te faut

- Un compte Instagram professionnel (Créateur ou Entreprise).
- Claude Code avec l'extension Claude in Chrome, et ton compte Instagram ouvert dans Chrome.
- Python 3.9 ou plus récent.
- Pour les phrases dites : `ffmpeg` et le paquet Python `faster-whisper`. Sans eux, tu as quand même la courbe et les likes.

## Installer

Télécharge ce dépôt (bouton **Code**, puis **Download ZIP**), décompresse-le et mets le dossier ici, sous ce nom exact :

```
~/.claude/skills/retention-reels
```

Ouvre ensuite une nouvelle session Claude Code.

## Utiliser

Écris à Claude, par exemple :

> Donne-moi la courbe de rétention de ce Reel : https://www.instagram.com/reel/CODE/
> La vidéo est dans ~/Videos/mon-reel.mp4

## Les limites

- **Tes Reels seulement.** Instagram ne donne pas la courbe des vidéos des autres.
- **Demande non officielle.** L'outil utilise la même source que l'app, mais Instagram ne l'a pas prévue pour ça. Il peut la bloquer, la changer, ou demander une vérification du compte. À toi de décider si tu acceptes ce risque.
- **Peu de vues, pas de conclusion.** En dessous de 100 personnes encore là, la page te prévient.

## Tes données

- L'outil ne fait que lire : il ne publie, ne modifie et ne supprime rien.
- Il ne demande ni mot de passe, ni jeton, et ne lit pas tes cookies.
- La lecture parle seulement à Instagram. Les résultats restent sur ton ordinateur, dans le dossier `retention/`, et Claude les voit pour te répondre.
- Il espace ses demandes de 10 à 20 secondes, s'arrête à 20 Reels par passage et au premier message d'alerte.

## Crédits

L'idée de lire la courbe dans le navigateur, et les identifiants internes d'Instagram, viennent de [claude-retention-teardown](https://github.com/christianjohnston-ai/claude-retention-teardown) (licence MIT) et de l'extension ReelCurve.

## Licence

MIT : tu peux utiliser, modifier et partager ce skill librement, sans garantie. Voir [LICENSE](LICENSE).
