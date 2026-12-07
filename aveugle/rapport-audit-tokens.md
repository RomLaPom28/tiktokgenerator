# Audit de consommation et comparaison V1 / V2 — 06/12/2026

Mesures tirées des journaux réels des sous-agents (usage renvoyé par l'API à chaque tour), pas d'estimation.
Coût « équivalent API » : Opus 5.5 à 4 $ / M tokens d'entrée et 20 $ / M de sortie, écriture en cache ×1,25,
lecture en cache ×0,1. La session tourne sur l'abonnement : ces dollars servent à comparer, pas à facturer.

## 1. Le test de 6 s (« 96 000 tokens »)

Ce chiffre est la taille du contexte au dernier tour, pas la consommation. Consommation réelle sur 11 tours :

| Poste | Tokens |
|---|---|
| Écriture en cache (contenu nouveau) | 95 570, dont 50 711 de prompt système et définitions d'outils de l'agent généraliste |
| Lecture en cache (contexte relu à chaque tour) | 766 088 |
| Entrée hors cache | 24 |
| Sortie (texte, appels d'outils et réflexion confondus ; la réflexion n'est pas détaillée séparément) | 16 201, dont 12 063 pour écrire l'analyse |

Équivalent API : 1,11 $. Postes inutiles : l'agent généraliste embarque environ 60 outils (navigateur, MCP, etc.),
soit 50 700 tokens relus à chaque tour. Il faut ajouter le test d'étanchéité (1 tour) et la correction après
contrôle (4 tours).

## 2. Comparaison sur une même vidéo de 70 s

Vidéo : épisode 1 de « Concours de la frappe », reconstitué en local à partir des 9 clips. Les dialogues du script
(episode.json) servent de vérité terrain ; la dernière image et les attributions litigieuses ont été vérifiées à
l'image. Même transcription Whisper, mêmes plans, même modèle (Opus 5.5), lancement simultané.

| | V1 (méthode actuelle) | V2 (optimisée) |
|---|---|---|
| Tours d'API | 11 | 5 |
| Écriture en cache | 163 807 | 83 383 |
| Lecture en cache | 1 037 057 | 93 922 |
| Sortie | 48 119 | 23 286 |
| Équivalent API | 2,20 $ | 0,92 $ (−58 %) |
| Temps | 358 s | 190 s |
| Erreurs bloquantes au contrôle | 0 | 0 |

D'où vient l'écart : un prompt système de 8 000 tokens au lieu de 50 600 (agent dédié à 3 outils), une lecture en
un seul tour au lieu de 5, et pas de relecture ni de réécriture complète de l'analyse. V1 a écrit 47 000 caractères,
relu deux fois puis tout réécrit : 20 000 tokens de sortie en plus.

## 3. Précision

| Critère | V1 | V2 |
|---|---|---|
| Fidélité des citations (29 répliques) | 29/29 identiques à la transcription | 29/29 |
| Transcription Whisper vs script | 24 phrases exactes ou presque ; 1 fusion de deux locuteurs (17,9 s) ; « heure » pour « h » | identique (même entrée) |
| Locuteurs | 28/29 conformes à l'image ; 1 fusion non signalée (17,9 s) | 27/29 : erreur à 29,0 s (bison au lieu de la souris, confiance moyenne) ; même fusion non signalée |
| Timecodes | identiques (bornes des plans et de la transcription) ; mécaniques en intervalles | identiques ; mécaniques en instant unique, moins précis |
| Personnages | 6/6 bien décrits, rôles corrects | 6/6 ; bison « identification incertaine », honnête |
| Mécaniques | 7, toutes pertinentes | les mêmes 7, plus une proposition nouvelle pertinente (« litote du surpuissant » : « j'ai pas fait exprès », « je vais faire doucement ») |
| Émotions | 14 points ; fin juste (souris stupéfaite à 70,2 s) | 12 points ; fin fausse : « sourit » alors que la dernière image montre la stupeur |
| Visuel | complet | complet ; 3 images du hook lues sur 7 |
| Structure | epreuve_verdict | episode_de_serie (juste : c'est un épisode 1) et séquence de remplissage repérée à 9-16 s |
| Hallucinations relevées | aucune sur les points vérifiés ; état d'attention « abandonne » à 67 s discutable | « sourit » au dernier plan (erreur d'observation) |

Présent en V1, absent en V2 : intervalles des mécaniques, dernière expression juste, 4 images du hook, 2 points
d'émotion.
Présent en V2, absent en V1 : une mécanique nouvelle, la nature d'épisode de série, le repérage du remplissage.
Constat : la fusion de deux locuteurs dans une phrase Whisper n'est signalée par aucune des deux.

## 4. Pistes vérifiées

- Transcription, plans et images : déjà 100 % locaux (Whisper sur GPU, ffmpeg) ; ils coûtent 0 token. Préparation
  d'un paquet : 33 à 54 s.
- Dédoublonnage des images : inefficace sur les vidéos IA (caméra toujours en mouvement : écart de 20 à 60 sur
  255 entre deux images d'un même plan). Les images (~25 000 tokens pour 70 s) ne sont pas le poste principal.
- Modèle moins cher : Haiku est écarté pour l'analyse narrative. Sonnet 5.5 (moitié prix) n'est pas encore testé.
- Partage du contexte : la grille et la bibliothèque sont dans le prompt système de l'agent, identique d'une vidéo
  à l'autre, donc relu depuis le cache entre deux vidéos lancées à la suite.

## 5. Recommandation : améliorer V2 (V2.1), puis la revalider sur cette même vidéo avant le pilote

1. Retirer du paquet visible ce que l'agent a déjà dans son prompt système : grille.json, bibliotheque.json,
   _mots.json et CONSIGNE.md. V2 les a relus (environ 9 000 tokens en double).
2. Lister dans le message de lancement chaque fichier à lire, dont les 7 images du hook et la dernière planche,
   et exiger une description explicite de la dernière image.
3. Exiger des intervalles pour les mécaniques et `confiance` basse quand la bouche du locuteur n'est pas visible ;
   faire signaler une phrase transcrite qui couvre deux plans ou deux visages (fusion de locuteurs).
4. Contrôle automatique : vérifier ces trois points, plus le nombre d'images déclarées lues.
5. Option à tester après : Sonnet 5.5 sur la même vidéo, comparé avec la même grille de précision.

Projection pour 300 vidéos de 70 s : V1 ≈ 660 $, V2 ≈ 275 $, V2.1 ≈ 255 $ (estimation : −9 000 tokens
relus, +4 images du hook), V2.1 avec Sonnet ≈ 130 $ si sa précision tient. La sortie (≈ 50 % du coût de V2) reste
le premier poste : la réduire voudrait dire analyser moins de répliques en détail, ce que je ne recommande pas.
