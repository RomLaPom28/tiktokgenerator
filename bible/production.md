# Méthode de production (validée par l'utilisateur le 17/12/2026, après la première production)

Source unique de ces règles. Lue par `/creer` (étape C), `/episode`, `/copier`, `/adapter-video` (avant d'écrire les plans) et par `/doctor` (avant de juger). Valable pour tous les univers (`bible/univers.json` : humains, animaux, créatures, objets ; 3D, squishy, 2D, réaliste). Le ton reste celui de `bible/adn_creatif.md`.
Contrôles : `outils/verifier.py` (épisodes `"controle": 3` ; `"controle": 4` depuis le 17/12/2026 pour `focus`, `apport`, `atelier_hooks`, voix stable et prononciation ; `"controle": 5` pour le prompt image structuré de la règle 9 ; les épisodes plus anciens restant contrôlés et assemblés comme avant), Script Doctor (`.claude/skills/doctor/SKILL.md`), rapport de `/monter`.

## 1. Durée : 1 min 05 à 1 min 10
- Vidéo finale de **65 à 70 s**. **Jamais plus de 70 s sans l'autorisation de l'utilisateur** (alors `"duree_autorisee": <s>` dans `episode.json`, avec sa date dans `choix_creatifs`).
- À l'écriture, durée finale estimée = rush × 0,85 (silences coupés au montage) : viser **76 à 82 s de rush** (ex. 8 × 6 s + 3 × 10 s = 78 s ; 9 à 13 plans). `verifier.py` bloque au-delà de 70 s estimées.
- Couper les passages répétitifs ou peu intéressants ; garder les événements indispensables à la compréhension. Rythme rapide, progression continue.
- Plus court que 65 s : ne **jamais** remplir (réplique, plan ou silence ajoutés pour la durée). Vérifier seulement qu'aucun événement indispensable ne manque.
- Adaptation d'une vidéo plus longue : jusqu'à ~85 s de source, **une** vidéo resserrée (répliques répétitives dans `coupees`) ; au-delà, des parties de 65-70 s (série).

## 2. Mise en scène avant génération
Un plan n'illustre pas une phrase : il montre une **action, une réaction, une interaction ou une information importante**. Exemples : se retourner brusquement, repousser un objet, une mallette qui tombe sur la table, reculer sous le choc, attraper quelqu'un par le bras, une expression qui change brutalement, traverser le décor.
- Chaque plan a dans `timeline` au moins une action visible autre que « parle » (ou un `muet` qui porte une tension). Les dialogues accompagnent la mise en scène, ils ne la remplacent pas.
- Les limites Grok restent (`CLAUDE.md`, Style) : 2 gestes simples (3 en 10 s), 1 caméra simple, rien qui apparaît. Un geste fort et simple vaut mieux qu'une action complexe.
- Les actions de `timeline` ne disent jamais « parle », « répond »… : la parole est seulement dans `dialogues` (sinon Grok croit à une deuxième prise de parole). `pack.py` retire ces verbes du prompt ; `verifier.py` les signale (`parole_dans_actions`).

**Découper avant d'écrire** (dans la tête, pas dans un fichier) : pour chaque plan, sa fonction dans l'histoire, l'action visible, ce qui doit attirer l'œil, le cadrage et l'angle, le point de vue, la place des personnages, le premier plan et le fond, le mouvement de caméra, l'émotion que doit ressentir le spectateur, ce qui change par rapport au plan précédent. Deux champs l'écrivent dans `episode.json` (obligatoires en `"controle": 4`) :
- `focus` : ce que le spectateur doit regarder (« la main de Chloé qui cache la lettre », « les deux face à face », « la porte qui s'ouvre derrière lui ») ; recopié dans le prompt image (sujet net et lisible) et dans le prompt Grok (point d'attention) ;
- `apport` : ce que le plan apporte à l'histoire, un code de `bible/realisation.json` `apports` (revelation, reaction, confrontation, information, action, escalade, decision, consequence, suspense, transition).
Le vérificateur contrôle seulement leur présence ; leur pertinence est jugée par l'auteur (six questions) puis par le Script Doctor.

## 3. Dynamisme et variété visuelle
- Filmer un petit film, pas une suite de personnages qui parlent face caméra. Palette (codes de `bible/realisation.json`) : très gros plan et gros plan (`TGP`, `GP`, émotion), plan rapproché (`PR`), plan taille (`PT`), plan américain (`PA`), plan moyen (`PM`), plan d'ensemble (`PE`), par-dessus l'épaule (`AMORCE`), vue subjective (`POV`), détail sur un objet ou une main (`INSERT`) ; angles face, trois-quarts, profil, dos, plongée (écrase), contre-plongée (domine, caméra basse) ; profondeur avec un personnage flou au premier plan (`place: premier_plan`).
- Chaque choix a une raison narrative. Celui qui parle n'est pas forcément à l'écran en gros plan : montrer celui qui écoute (`apport: reaction`), les deux dans le même cadre, un détail qui donne du sens, une action pendant le dialogue. Repères (non bloquants, controle 4) : au moins deux plans de réaction (`plans_reaction`) ; pas deux « têtes parlantes » de suite ni plus de trois dans l'épisode (un seul personnage, qui parle, serré, de face : `tete_parlante`).
- Exemple, une dispute dans une cuisine, mêmes décor et personnages : `PT` les deux face à face, postures tendues (confrontation) → `INSERT` la main de Lucas qui lâche le bol (action) → `AMORCE` par-dessus l'épaule de Lucas, Chloé recule (reaction) → `TGP` Chloé comprend (revelation) → `PE` la cuisine, Lucas sort (consequence).
- Jamais deux plans de suite avec la même composition (même lieu, même cadrage, mêmes personnages aux mêmes places). Un même cadrage reste permis quand la fonction change (`apport` différent) ; ce qui est signalé : deux plans proches (même famille de cadrage, même angle, même nombre de personnages) avec le même apport (`composition_proche`), plus de 3 plans de suite au même angle (`angles_repetes`).
- Ne pas changer de décor seulement pour varier : la variété vient d'abord du cadrage, de l'angle et de ce qu'on regarde.
- Le décor évolue et apporte une information nouvelle (lieu, objet, texte ou chiffre dans le décor). Les réactions sont visibles et assez expressives quand la situation le justifie, dans le registre du rendu (exagérées en cartoon, intenses mais crédibles en réaliste).

## 4. Hook et progression narrative
**Le hook se pense avant le storyboard.** En 3 à 4 secondes, le spectateur doit se demander « qu'est-ce qui va se passer à la fin ? ». Le hook montre quelque chose d'anormal, d'injuste, de choquant, de mystérieux ou de spectaculaire, compris tout de suite, qui pose une question précise, qui a un vrai rapport avec l'histoire et que la fin paie. Visuel, dialogué ou les deux ; un plan large spectaculaire peut être un meilleur hook qu'un gros plan (en controle 4, plan 1 large permis si son `focus` est déclaré). Jamais : introduction, présentation des personnages, explication avant le conflit, début lent, situation déjà vue sans surprise.

**Atelier de hooks (obligatoire en `"controle": 4`)**, avant d'écrire les plans :
1. résumer l'histoire en une phrase ; nommer le protagoniste, son désir, l'obstacle, l'enjeu, le conflit central et le retournement ;
2. imaginer **trois hooks de mécanismes différents** (vocabulaire `hook_types` de `bible/grille.json` : revelation, injustice, conflit_immediat, mystere, situation_absurde, danger, humiliation, provocation, surprise_visuelle…), pas trois formulations d'une même idée ;
3. pour chacun : la première image exacte, la réplique s'il y en a une, la question qu'il pose, le payoff qui y répond ;
4. vérifier que la suite tient la promesse, choisir et dire pourquoi.
Où l'écrire : `/creer`, dans la variante d'`histoire.json` (`hooks`), montrée à l'étape B ; `/episode`, `/copier`, `/adapter-video`, dans `episode.json` (`atelier_hooks`). Format : `{"options": [{"id": "A", "mecanisme": "…", "premiere_image": "…", "replique": "facultatif", "question": "…", "payoff": "…"}, …], "choisi": "A", "pourquoi": "…", "payoff_plan": 12}`. Adaptation : une option garde le mécanisme du hook de la source (défaut, pour la fidélité) ; les deux autres vérifient qu'il n'y a pas mieux. À ne pas confondre avec `hooks_alternatifs` (plans 1 de rechange pour republier).

**Progression** (adaptable) : accroche · mise en place rapide · problème ou conflit · escalade · retournement ou complication · résolution ou cliffhanger. Plusieurs événements marquants, des émotions visibles, des conséquences. Chaque plan a un `apport` identifiable ; un plan qui répète une information déjà comprise se coupe. Un silence, une réaction ou un geste valent souvent mieux qu'une réplique de plus. Pas de personnages qui discutent toute la vidéo sans que rien ne change. Le retournement est fort et préparé ; pas de rebondissement ajouté pour multiplier les surprises.

## 5. Voix et dialogues : Grok natif
- Dialogues, voix, synchronisation labiale et émotions générés **directement par Grok** dans chaque clip. Aucune étape ElevenLabs ni audio externe à synchroniser (sauf demande explicite de l'utilisateur). Les règles ci-dessous **réduisent** les erreurs (mauvaise bouche, mots changés ou ajoutés, voix mélangées) ; aucune ne les supprime : chaque clip se réécoute.
- **Locuteurs par clip** : 1 = idéal quand la scène le permet ; 2 qui se répondent = permis et souhaitable pour un échange ; 3 = à éviter (autre clip, ou l'un des trois réagit sans parler) ; plus de 3 = à proscrire. Deux répliques courtes du même personnage vont très bien. `verifier.py` signale 3 locuteurs et plus sans bloquer (`locuteurs_clip`) ; une exception se justifie dans `choix_creatifs`.
- **Échange à deux dans un clip** : A dit sa réplique pendant que B écoute bouche fermée ; A termine avant que B réponde ; B répond pendant que A se tait ; aucun chevauchement de timecodes ; personne d'autre ne parle. `pack.py` l'écrit ainsi (bloc DIALOGUES EXACTS du prompt).
- **Voix = identité fixe** : `voix` de `personnages.json` dit sexe, âge, timbre, accent, débit (« voix d'homme de 50 ans, grave et rocailleuse, débit lent, accent du Sud »), recopiée mot pour mot dans chaque clip, jamais reformulée. Elle ne contient aucune variation (« quand il s'énerve », « puis devient… », « plus tard… ») : l'**émotion** va dans chaque réplique (`emotion`), le **comportement** dans `timeline` et `jeu`. Champ facultatif `jeu_vocal` du personnage (jamais envoyé à Grok) : mémoire de son jeu, pour écrire les émotions. `verifier.py` : `voix_stable` (controle 4).
- **Personnages silencieux** : seuls ceux qui parlent dans le plan reçoivent leur voix dans le prompt ; les autres sont écrits « silencieux, bouche fermée ». Un bébé, un animal ou un figurant qui ne dit rien ne reçoit aucune voix.
- **Ambiances** : foule, public, fête, rires, applaudissements : `pack.py` ajoute « sans paroles distinctes ni dialogue intelligible ». Grok n'ajoute pas de musique (`/monter` la pose).
- **Répliques faciles à dire** : phrases courtes et naturelles (débit 3,8 mots/s visé) ; chiffres en lettres (« trois millions », pas « 3 000 000 ») et seulement s'ils sont indispensables ; pas de sigle, d'anglicisme ni de nom propre difficile quand un mot courant suffit. `verifier.py` (`prononcable`, controle 4) repère ces formulations et propose une reformulation de même sens. Mot difficile indispensable : aide facultative dans la réplique, `"prononcer": {"Vortex": "vor-tèx"}`, ajoutée au prompt après la réplique. Hypothèse non vérifiée : rien ne garantit que Grok suive une indication phonétique, il peut même la lire à voix haute ; à tester sur quelques clips avant d'en faire une habitude.
- `/monter` garde le son des clips Grok.

## 6. Coûts et temps : le moins de générations possible
- **Une image par plan** (image de début). **Deux images** (`fin`) seulement quand un changement visuel important le justifie (révélation, résultat chiffré, objet cassé, personnage qui arrive ou part). Un plan de 10 s sans changement important n'a pas d'image de fin.
- Ne jamais régénérer une image déjà validée sans raison précise (visage changé, erreur visible). Réutiliser les portraits `refs/` et les fiches existantes (`adn`, `tenues`, `voix`, `etiquette`) : un épisode de série ne refait aucun portrait.
- Un clip raté se régénère seul, à partir de la même image.
- Pas d'analyse ni de rapport interminable, pas d'outil nouveau quand un outil existant suffit.
- **Portrait de tenue** (`personnages.json` `refs_tenues`) : seulement pour une tenue récurrente (3 plans ou plus) ET visuellement différente de la base. Il se génère une fois, à partir du portrait de base joint. Jamais un portrait par tenue par principe.
- **Rappel de référence** (épisodes `"controle": 5`) : rejoindre un portrait déjà fait quand le personnage revient après une longue absence ou que sa référence est loin dans la conversation. Aucune génération en plus.

## 7. Validation éditoriale : six questions, plan par plan, avant toute génération
1. Le spectateur comprend-il ce qui se passe ?
2. Le plan montre-t-il quelque chose d'intéressant ?
3. La scène fait-elle progresser l'histoire ?
4. Le cadrage apporte-t-il quelque chose ?
5. Le plan donne-t-il envie de voir la suite ?
6. Peut-on supprimer ce plan sans perdre quelque chose d'important ? (oui = le couper ou le fusionner)

Un plan qui montre seulement un personnage qui parle, sans intérêt visuel : chercher une meilleure mise en scène (geste, objet, réaction, autre cadrage, autre décor). L'auteur se pose les six questions avant `verifier.py` ; le Script Doctor les repose de façon indépendante (faiblesses `plan_confus`, `plan_illustratif`, `composition_repetee`, `scene_inutile`).

## 8. Improve Prompt (bouton d'amélioration de prompt de grok.com)
État des connaissances au 17/12/2026 :
- **Confirmé officiellement** : rien. La documentation xAI n'a pas pu être lue depuis le studio (accès réseau), et les recherches n'ont trouvé aucune description officielle de cette fonction. Son fonctionnement interne est inconnu : ne pas l'inventer.
- **Observé par la communauté** (blogs tiers, non vérifiés) : pour les dialogues, ce qui aide est la réplique entre guillemets avec qui la dit et comment, une action muette pour celui qui écoute, un bloc audio en fin de prompt, des répliques courtes, une bouche visible (pas de plan trop large).
- **Hypothèses** (à confirmer par nos clips) : un outil de réécriture peut traduire ou paraphraser une réplique, changer la façon de désigner un personnage, ajouter des gestes ou des sons, diluer les consignes de silence.
Donc c'est un outil de reformulation, pas une garantie de meilleur son ; un prompt plus long n'est pas un meilleur prompt, et il ne corrige ni les erreurs de locuteur ni la prononciation. Par défaut, le prompt de `pack.py` s'utilise tel quel. Si on l'améliore, relire avant de générer : (1) répliques mot pour mot, en français, entre guillemets ; (2) chaque réplique au même personnage, désigné pareil ; (3) aucune réplique, voix, narrateur ni foule parlante ajoutés ; (4) gestes ni multipliés ni compliqués ; (5) aucune consigne qui contredit les règles audio. Un seul point faux : reprendre le prompt d'origine. Noter dans `/suivi` (notes) si un clip a été fait avec ou sans, pour comparer.


## 9. Images ChatGPT : identité, continuité, composition (épisodes `"controle": 5`)
Objectif : des images de cinéma, des personnages reconnaissables d'une image à l'autre, une vraie variété de plans, sans générer davantage. `pack.py` assemble chaque prompt image en blocs courts, dans cet ordre : ce qu'on voit (`focus`, `detail_image`), personnages (identité courte, tenue, référence jointe, place, jeu, accessoires toujours visibles), composition (cadrage, angle, orientation de chacun, visages de ceux qui parlent), profondeur (selon le cadrage), décor (selon le cadrage), lumière (prime sur celle du style), style une seule fois, rendu, continuité, texte du décor.
- **Identité** : `identite` (fiche personnage, 200 caractères environ : nature, silhouette, 3 traits qui le distinguent) remplace l'`adn` complet dans chaque image, puisque le portrait est joint ; `signature` = accessoires qui doivent toujours se voir (chevalière, cicatrice, pendentif). Sans ces champs : l'`adn` complet, comme avant.
- **Continuité narrative, gardée** : ce qui doit persister d'un plan au suivant (objets, accessoires, tenues, positions, saletés, état du décor) persiste. Même lieu que le plan précédent : « même décor, avec les objets et l'état qu'il avait ». Champ `continuite` du plan pour le dire précisément (« le contrat déchiré reste par terre »). Changement de tenue : annoncé dans le prompt, pour que ChatGPT ne garde pas celle des images précédentes.
- **Continuité de composition, évitée** : chaque image demande une composition nouvelle (cadrage, angle, placement), sauf l'image `fin`, qui est le même plan quelques secondes plus tard. Le contrôle `composition_fenetre` compare chaque plan aux 3 précédents ; un écho voulu va dans `choix_creatifs`.
- **Décor selon le cadrage** (`bible/realisation.json` `decor_cadrage`) : plan large = description complète du lieu et figurants ; plan serré = `decor_court` du lieu (ce qui se voit derrière, flou), sinon la description complète. Un gros plan qui reçoit tout le décor devient un plan large.
- **Locuteurs exploitables par Grok** (`locuteur_visage`) : qui parle a le visage et la bouche visibles dans l'image de début. Le profil est permis si la bouche se voit ; de dos, masqué, au premier plan flou, au fond ou dans un INSERT : non (voix off voulue = `hors_champ`).
- Les contrôles d'images sont des alertes : seule l'image réelle dit si un visage a dérivé ou si une composition se répète. Les tests du code ne prouvent pas que les images sont meilleures ; la comparaison se fait sur de vraies images.
