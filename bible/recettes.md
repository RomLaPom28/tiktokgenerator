# Recettes virales

> Trois parties, sans redite :
> 1. **Bibliothèque des mécaniques** (générée) : ce que disent les analyses, avec le niveau de preuve. Observations, pas obligations.
> 2. **Règles de fabrication** : choix éditoriaux validés par l'utilisateur, appliqués par /creer et contrôlés par `outils/verifier.py`. Chaque contrôle a une nature déclarée dans `bible/controles.json` : **technique** (bloquant : casse le pack, Grok, ChatGPT ou la conformité), **editorial** (recommandation), **preference** (préférence de réalisation, informative). Les techniques de rythme sont des outils à utiliser quand elles servent l'histoire, jamais des quotas ; une recommandation écartée exprès se déclare dans `choix_creatifs`. Le Script Doctor (`/doctor`) juge l'histoire elle-même (grille narrative en 11 critères). Ce sont des décisions, pas des preuves ; les ids entre crochets renvoient aux mécaniques qui les fondent.
> 3. **Conformité** et **repères externes** (presse, guides : non mesurés par nos analyses).
> On garde les MÉCANIQUES, jamais le texte des autres.

<!-- BIBLIOTHEQUE:DEBUT -->
## Bibliothèque des mécaniques (générée le 03/12/2026 : 72 vidéos, 15 comptes)
> Section réécrite par `python3 outils/mecaniques.py` depuis `bible/mecaniques.json` (fiche complète de chaque mécanique : effet, fonctionnement, conditions, variantes, erreurs, sources). Chiffres détaillés : `analyses/MECANIQUES.md`.
> Niveaux : à tester (1 compte ou moins de 3 histoires) · récurrente (2+ comptes, 3+ histoires) · fortement documentée (4+ comptes, 6+ histoires, 3 fiches v2 vérifiées, performance mesurée sur 4+ comptes). « Plus/moins vue » = dans son propre compte, hors suites : une corrélation, jamais une preuve de cause. Rien ici n'est obligatoire.

### Ce qu'on retrouve souvent (socle du genre)
- **Le spectateur sait, les personnages non** (`ironie_dramatique`, narration) — récurrente (confiance moyenne), 30 vidéos, 13 comptes · plus vue dans son compte (×1,82, 9 comptes), mais s'inverse en partie 1 ×0,84.
- **Injustice publique contre le héros qu'on aime** (`humiliation_injuste`, emotion) — récurrente (confiance moyenne), 21 vidéos, 13 comptes · plus vue dans son compte (×1,94, 10 comptes), mais s'inverse en vidéo unique ×0,94.
- **Couper la vidéo au seuil de la révélation** (`coupure_avant_payoff`, retention) — récurrente (confiance moyenne), 22 vidéos, 13 comptes · pas d'écart net de vues dans son compte (×1,21, 10 comptes).
- **Le méprisé se révèle supérieur devant ceux qui l'ont méprisé** (`renversement_statut`, emotion) — récurrente (confiance moyenne), 24 vidéos, 12 comptes · plus vue dans son compte (×1,37, 8 comptes), mais s'inverse en vidéo unique ×0,77.
- **Série en parties avec reprise exacte de la fin** (`suite_partie_n`, format) — récurrente (confiance moyenne), 20 vidéos, 11 comptes · effet sur les vues non mesurable (moins de 2 comptes où comparer).
- **Un gros chiffre lisible dans l'image** (`chiffre_ecran`, realisation) — récurrente (confiance moyenne), 13 vidéos, 9 comptes · plus vue dans son compte (×1,35, 5 comptes), stable dans tous les sous-groupes.
- **Une règle absurde du monde annoncée à 0 s** (`regle_du_monde`, hook) — récurrente (confiance moyenne), 11 vidéos, 6 comptes · pas d'écart net de vues dans son compte (×1,56, 4 comptes).
- **Une question ou un appel adressé au spectateur** (`question_au_spectateur`, interaction) — récurrente (confiance moyenne), 9 vidéos, 6 comptes · plus vue dans son compte (×2,45, 5 comptes), écart non net en hors ton noir ×1,65.
- **Un tiers vulnérable fait monter l'enjeu** (`proche_en_danger`, emotion) — récurrente (confiance moyenne), 8 vidéos, 5 comptes · pas d'écart net de vues dans son compte (×1,3, 4 comptes).
- **Le héros pourrait riposter mais s'en empêche** (`retenue_volontaire`, narration) — récurrente (confiance moyenne), 3 vidéos, 3 comptes · pas d'écart net de vues dans son compte (×1,02, 3 comptes).

### Mérite d'être testé
- **L'information change de camp une seconde fois** (`double_retournement`, retention) — 2 vidéos, 2 comptes · manque 1 histoire indépendante de plus.
- **Un témoin réagit juste après la réplique-choc** (`temoin_reaction`, montage) — 1 vidéo, 1 compte · manque 1 compte de plus, 2 histoires indépendantes de plus.
- **Compilation « le film » d'une série terminée** (`compilation_film`, format) — 1 vidéo, 1 compte · manque 1 compte de plus, 2 histoires indépendantes de plus.

### Dépend du contexte
- **Une question binaire posée tôt, tranchée à la fin** (`epreuve_verdict`, retention) — récurrente (confiance moyenne), 17 vidéos, 10 comptes · moins vue dans son compte (×0,69, 6 comptes), mais s'inverse en vidéo unique ×1,19. Garder l'épreuve comme moteur mais l'adosser à une identité révélée ou une force cachée ; jamais seule.
- **Tension muette, plans courts, peu de mots** (`style_muet`, montage) — récurrente (confiance moyenne), 8 vidéos, 2 comptes · effet sur les vues non mesurable (moins de 2 comptes où comparer). Pas de style par défaut : silence pour la menace physique, parole continue pour les conflits sociaux ; « 55 % de parole par plan » est une préférence de réalisation (bible/controles.json), jamais un quota : un silence qui porte la tension est un choix assumé.
- Ton « drame » — 14 comptes · plus vue dans son compte (×1,51, 11 comptes), écart non net en partie 1 ×2,55, vidéo unique ×1, hors ton noir ×1,02.
- Ton « noir » — 8 comptes · moins vue dans son compte (×0,54, 8 comptes), écart non net en vidéo unique ×0,99.
- Ton « horreur » — 2 comptes · plus vue dans son compte (×1,86, 2 comptes), écart non net en hors ton noir ×1,06.
- Domaine « couple » — 10 comptes · plus vue dans son compte (×1,38, 10 comptes), mais s'inverse en partie 1 ×0,84, vidéo unique ×0,94, hors ton noir ×0,87.
- Domaine « famille » — 8 comptes · moins vue dans son compte (×0,51, 8 comptes), écart non net en hors ton noir ×0,85.
- Domaine « concours » — 3 comptes · moins vue dans son compte (×0,71, 3 comptes), écart non net en vidéo unique ×0,88.
- Domaine « sport » — 3 comptes · plus vue dans son compte (×1,52, 3 comptes), écart non net en partie 1 ×3,21.
- Numéroter « Partie 1 » fait-il des vues ? → Non démontré : ne pas numéroter pour faire des vues ; numéroter seulement quand une suite est prévue.

### À éviter
- Aucun facteur négatif stable mesuré à ce jour.
- Erreurs connues : champ `erreurs` de chaque mécanique (`bible/mecaniques.json`) et section « Conformité » de ce fichier.

Aucune mécanique fortement documentée : les codages viennent surtout des fiches v1 non vérifiées. Les plus proches : `ironie_dramatique` (manque fiches v2 vérifiées 2/3 dans 2/2 comptes) ; `humiliation_injuste` (manque fiches v2 vérifiées 2/3 dans 2/2 comptes) ; `coupure_avant_payoff` (manque fiches v2 vérifiées 2/3 dans 2/2 comptes).
<!-- BIBLIOTHEQUE:FIN -->

## Règles de fabrication (validées par l'utilisateur)

### Principe de transposition
Histoires HUMAINES (test d'amour, faux pauvre, belle-famille, revanche, caïd humilié) ; dans un casting animal, les animaux vivent comme des humains (le casting se choisit par histoire depuis le 17/12/2026 : humains, créatures, objets possibles).
L'espèce sert au look et au caractère. **Assoupli le 23/11/2026** : la nature de l'animal peut servir de ressort si le drame reste humain et donne une image choc lisible en 1 s (bébé d'une espèce impossible = soupçon de tromperie). Jamais une blague de biologie sans enjeu humain.
Les concepts de /creer (v3, 24/11/2026) partent des moteurs narratifs de `bible/editorial.json` et de `bible/dossier_editorial.md` (calculé depuis toutes les analyses) ; `bible/histoires.json` reste la banque de squelettes et de greffes où puiser. L'ancienne grille « GROS » (12 pitchs, 4 montrés) est remplacée par le score éditorial et la faisabilité de `outils/creer.py`.

### Moteur d'histoire (retour utilisateur 22/11/2026 : « pas intéressant » ; assoupli le 24/11/2026)
Une suite de gags ne tient pas. Ce qui tient 75 s : le spectateur VEUT voir quelque chose arriver.
**Obligatoire** : un désir, un conflit, un antagoniste ou un obstacle, un enjeu, un payoff. **Boîte à outils** (les points ci-dessous) : la forme « revanche » en est un cas fréquent, pas le seul ; un dilemme, une enquête, un mensonge qui enfle ou un mentor incompris n'ont pas besoin d'humiliation ni de callback.
1. **Injustice dans les 10 premières secondes** : le héros (qu'on aime) se fait humilier, voler, écraser par un antagoniste odieux et puissant. [`humiliation_injuste`]
2. **Ironie dramatique** : le spectateur sait le secret du héros, les méchants non. [`ironie_dramatique`]
3. **Antagoniste à détester** : il humilie EN PUBLIC, triche, méprise, et a une réplique-signature arrogante qui reviendra contre lui.
4. **Enjeu chiffré qui monte** : un chiffre lisible (contrat 1 M€, 5 000 €, 34 ans) et chaque plan rend la situation pire. [`chiffre_ecran`]
5. **Force cachée montrée une fois au milieu** : le héros prouve sa valeur, le méchant devient jaloux et triche. [`retenue_volontaire`]
6. **Retournement = l'info change de camp**, pas un nouveau gag.
7. **Payoff satisfaisant** : le méchant est puni par SA PROPRE ARME / sa propre réplique (callback), devant tout le monde. [`renversement_statut`]
8. **Kicker final** : une dernière info qui relance + question de vote morale (« il avait le droit ? »). [`question_au_spectateur`]

### Écriture des dialogues
Dialogues naturels et expressifs, toujours au service du conflit. Les points marqués (outil) s'emploient quand ils servent la scène, jamais comme quota.
- Chaque réplique a une FONCTION : attaque, riposte, revelation, reaction, menace, promesse, aveu. Jamais « info ».
- **Clash** (outil) : attaque → riposte immédiate. La riposte doit être meilleure que l'attaque.
- Phrases parlées, courtes, rythmées, qu'on a envie de citer en commentaire. Sous-texte > explication.
- (outil) Le méchant a une phrase-signature → le héros la lui renvoie au payoff.
- (outil, à tester) Témoin qui dit tout haut ce que pense le spectateur, 1-3 mots, juste après une réplique-choc, pas après chacune. [`temoin_reaction`]
- (préférence) Parole dense dans les conflits sociaux : repère ≈ 55 % de chaque plan parlé et pas plus de 1,5 s de silence. Un silence qui porte la tension (menace physique, face-à-face, découverte) se déclare (`muet` sur le plan, ou `choix_creatifs`) ; ne jamais le combler par une réplique de remplissage.

### Structure de rétention (repère, pas un gabarit : les positions des retournements suivent l'histoire)
| Temps | Plan | Rôle |
|---|---|---|
| 0-2 s | 1 | Réplique-choc au cœur du conflit + texte d'accroche à l'écran (7 mots max). Jamais de contexte avant. |
| 6-12 s | 2 | Contexte en une phrase pour ceux qui arrivent au milieu d'une série. |
| 12-30 s | 3-5 | Escalade, 1er retournement avant 35 s. |
| ~30-45 s | 5-8 | Question au milieu en texte à l'écran (« Tu la crois, toi ? »). |
| 35-60 s | 6-10 | 2e retournement : l'information change de camp. |
| 60-70 s | 11-12 | Climax puis coupure au pire moment, après avoir payé quelque chose dans la vidéo. [`coupure_avant_payoff`] |
| fin | — | Question de vote, commentaire épinglé identique ; « Partie N+1 ? » seulement si une suite est prévue. L'épisode suivant reprend le choix gagnant et le DIT. |

### Machine virale v2 (réalisation Grok, 22/11/2026)
- **Plans vivants** : un plan Grok = plusieurs temps forts timecodés (action, réaction, coup de caméra, bruitage). Jamais une action molle sur 6 s ; un silence tendu voulu n'est pas une action molle.
- **Ping-pong** (outil) : 2 personnages se répondent dans le même plan. Répliques courtes (repère : 12 mots).
- **Durées** : 6 ou 10 s (technique, Grok) ; une image de DÉBUT par plan ; une image de FIN seulement pour un changement visuel important (depuis le 17/12/2026, `bible/production.md` ; avant, obligatoire pour les 10 s). Le mélange 6 s / 10 s suit le rythme de l'histoire (préférence : 10 s pour révélation, humiliation, climax).
- **Grok** : segments timecodés « [0-2s] … », décrire le son autant que l'image (il génère voix + bruitages), 1-2 phrases par réplique. Actions simples et lisibles (pointer, se lever, claquer une porte) : Grok anime mal les actions complexes, l'histoire passe par les dialogues.
- **Style cartoon 3D stylisé** (le plus observé dans les vidéos analysées) : lisible sur téléphone, émotions en 0,5 s. Étiquette « généré par IA » activée. **Depuis le 17/12/2026** le rendu et le casting se choisissent par histoire (`bible/univers.json`) ; la 3D cartoon reste le défaut, la règle « émotions lisibles en 0,5 s » vaut pour tous.
- **Texte dans le décor** : tableau, banderole, maillot avec noms fictifs = contexte compris sans voix off.
- **Hooks A/B** : 3 hooks de rechange par vidéo ; si < 2 000 vues en 2 h, refaire seulement le plan 1 et reposter. Noter le résultat dans `tests_ab` de la mécanique testée.
- **Univers étendu** : mêmes familles et clubs fictifs d'une vidéo à l'autre.
- **Durée** : 1 min 05 à 1 min 10 (règle de production du 17/12/2026, `bible/production.md` ; au-delà d'1 min = éligible aux Récompenses Créateurs). Jamais plus de 70 s sans autorisation, jamais de remplissage.

## Conformité (cause probable des 2 vidéos bannies)
La bible imposait « espèce de bâtard » et les épisodes contenaient « garce », « trop con » : TikTok transcrit les voix et
classe les insultes dégradantes en harcèlement. Tout est filtré par `conformite.json` (rouge = bloqué, orange = 2 max).

## Repères externes (novembre 2026, non mesurés par nos analyses)
Sources : Fruit Love Island (Ai Cinema, ~10 M de vues par épisode), articles NBC / Wired sur les « fruit dramas », guides algorithme TikTok 2026 (Sendible, eClincher, OpusClip, Socialync), aide TikTok « contenu généré par IA ». Consensus de blogs, pas de données officielles.
- **Concept lisible en 1 seconde** : un personnage reconnaissable + un format connu (télé-réalité, soap, procès). Chaque personnage = sa nature (animal, créature, objet, type physique) + accessoires qui disent son caractère.
- **Thèmes cités** : tromperie, trahison, triangle amoureux, héritage/argent, belle-famille. Absurde assumé.
- **Signaux de l'algorithme** : complétion (~70 % visé) et revisionnages, puis partages et enregistrements, commentaires, likes. Test sur un petit public puis élargissement si les premières heures sont bonnes : les 2 premières secondes et l'absence de temps mort comptent le plus.



## Appris de la série foot Paris FC / PSG (4 parties, ~200 k vues chacune, 25/11/2026 — fiches `analyses/769*`)
Une série qui garde ~200 k vues sur 4 parties (pas la chute de 40-70 % habituelle) : chaque partie a sa propre victoire.
1. **Chaque épisode = montée puis chute** : une victoire visible au milieu (but, signature) puis une nouvelle tuile à la fin (le méchant est choisi, trahison, blessure). Jamais un épisode d'humiliation pure.
2. **Secret physique posé tôt, payé 2 épisodes plus tard** (genou qui boite en P2 → caché en P3 → vendu par un traître → ciblé en P4). Le spectateur sait, les autres non.
3. **Enjeu social lisible** : mère seule, loyer, factures « RELANCE », « lundi tu commences à la supérette ». Le rêve coûte de l'argent.
4. **Hook = quelqu'un nie le rêve du héros à 0 s** (mère, coach, coéquipier, méchant), riposte dans la même seconde.
5. **Surnoms-insultes répétés** (« le cactus », « le citron », « le p'tit jaune ») et méchants aux noms-jeux de mots : signature de série.
6. **Le méchant de la P1 revient en face** (choisi par le gros club à la place du héros, puis adversaire du derby) ; un **coéquipier jaloux** vend le secret.
7. **Vraie langue de la cité** (wesh, frérot, daronne, « joue ta vie ») + **le succès qui « tourne partout »** (la vidéo virale dans l'histoire).
8. **Vrais clubs et vrais maillots** (PSG, Paris FC, sponsors) : reconnaissance immédiate, pas de retrait constaté sur 4 parties (risque de droit d'auteur non nul).
9. **Sous-titres de 2-3 mots**, blancs avec 1 mot jaune, ~3,3 mots/s ; fondus enchaînés ; 53-72 s ; carton final « Commente Partie N ».


## Appris de la série « concours de force » (.dramatik.fruit, 3 parties : 1,8 M / 500 k / 401 k, 25/11/2026)
Histoire la plus simple possible, une seule question sur 3 parties : « le petit va-t-il gagner les 67 M€ ? ». Peu de mots (2,8 à 3,7 mots/s).
1. **Force cachée prouvée PAR L'IMAGE à 0 s**, avec un chiffre écrit (7 sacs « 70 KG » sur le dos) ; le héros ne s'en rend pas compte (« j'ai pas compté »).
2. **Prix géant sur une affiche** (67 000 000 €) qui déclenche tout, pour un héros pauvre (ouvrier de chantier).
3. **Présentateur-arbitre avec micro** : il raconte, annonce les règles, rappelle l'enjeu. Contexte gratuit, voix continue.
4. **Le chiffre de l'épreuve monte à chaque partie** (100 kg → 500 kg → 1 tonne) et **un moqueur tombe par partie** (il pleure).
5. **Finale d'endurance** (tenir le plus longtemps) : suspense sans action, idéal pour Grok.
6. **Héros en décalage comique** : il ne sent rien (« c'est la première fois que je sens une charge », « ah, j'avais pas compris »). Jamais de vantardise.
7. **Boucle finale sur la vie d'avant** (« fini le chantier ») + question « quel concours ensuite ? » → 0,40 % de commentaires.
Leçon pour nous : nos dialogues trop chargés et nos intrigues à tiroirs cassent l'attente. Une question, des chiffres, des visages.


## Lisibilité « comme au cinéma » (retour utilisateur 30/11/2026 : « on comprend pas ce qui se passe »)
Le spectateur n'a vu ni l'épisode précédent ni l'œuvre qui nous inspire. Chaque scène doit se comprendre seule.
- **Champ `comprendre` dans chaque plan** : une phrase qui dit ce que le spectateur doit avoir compris à la fin du plan. Si on ne peut pas l'écrire simplement, le plan est flou : le réécrire.
- **Une règle = une phrase + un texte à l'écran** : toute règle de jeu ou enjeu est dite à voix haute en 10 mots max ET affichée (« 3 DÉFAITES = DEHORS »). Jamais une règle sous-entendue.
- **Carte d'identité** au montage (`texte_ecran`) à la 1re apparition de chaque personnage : « KÉVIN · 291e · LE RAGEUX ».
- **Cartes de temps et de score** : « LE LENDEMAIN », « 80e MINUTE · 0-4 ». Elles remplacent les scènes de transition qu'on n'a pas le temps de tourner.
- **Cause → effet visible** : chaque retournement montre ce qui le provoque (le rang LED qui a changé, le ballon volé). Pas de « on apprend que » hors champ.
- **Un fil principal par épisode** (+ un kicker qui lance le suivant). Les fils de saison secondaires : une réplique, pas plus.
- **Le thème dit une fois en clair** par un personnage (« Personne passe, tout le monde veut tirer ») : c'est ce que le spectateur retiendra.
- **Dans un clip Grok** : 2-3 gestes simples, une seule caméra, aucun élément qui apparaît ; la rupture toutes les 2-3 s se fait au montage (éléments inventés et mauvais personnage qui parle quand le clip est trop chargé).
- **Pas de nombre long à l'oral** (« 297 » = 5 mots prononcés, la synchro décroche) : le chiffre va dans le décor ou à l'écran.
- **Personnage sur un écran mural** : cadrage GP/PR + place `ecran`, jamais le cadrage `ECRAN` (= cadre de smartphone).
