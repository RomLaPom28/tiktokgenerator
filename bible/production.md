# Méthode de production (validée par l'utilisateur le 17/12/2026, après la première production)

Source unique de ces règles. Lue par `/creer` (étape C), `/episode`, `/copier`, `/adapter-video` (avant d'écrire les plans) et par `/doctor` (avant de juger). Valable pour tous les univers (`bible/univers.json` : humains, animaux, créatures, objets ; 3D, squishy, 2D, réaliste). Le ton reste celui de `bible/adn_creatif.md`.
Contrôles : `outils/verifier.py` (épisodes `"controle": 3`), Script Doctor (`.claude/skills/doctor/SKILL.md`), rapport de `/monter`.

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

## 3. Dynamisme et variété visuelle
- Alterner gros plans émotionnels, plans américains, plans larges, plans à deux ou plus, plans de réaction, mouvements de caméra, actions physiques, changements de décor.
- Jamais deux plans de suite avec la même composition (même lieu, même cadrage, mêmes personnages aux mêmes places).
- Le décor évolue et apporte une information nouvelle (lieu, objet, texte ou chiffre dans le décor). Les réactions sont visibles et assez expressives quand la situation le justifie, dans le registre du rendu (exagérées en cartoon, intenses mais crédibles en réaliste).

## 4. Progression narrative
Hook très fort dès les premières secondes · situation comprise immédiatement · problèmes qui s'accumulent · confrontations · réactions émotionnelles · événements visuellement marquants · retournement ou révélation satisfaisante · fin qui donne envie de commenter ou partager.
Chaque scène fait avancer l'histoire et donne envie de voir la suivante. Pas de transition inutile, pas de réplique qui répète une information déjà comprise.

## 5. Voix : Grok natif
- Dialogues, voix, synchronisation labiale et émotions générés **directement par Grok** dans chaque clip. Aucune étape ElevenLabs ni audio externe à synchroniser (sauf demande explicite de l'utilisateur).
- Cohérence d'un clip à l'autre : la description `voix` de `personnages.json` est **fixe** et recopiée mot pour mot dans chaque prompt Grok. L'écrire précise : sexe, âge, timbre, accent, débit, énergie (« voix d'homme de 50 ans, grave et rocailleuse, débit lent, accent du Sud »). Ne jamais la reformuler d'un épisode à l'autre.
- Chaque réplique porte son `emotion` ; `/monter` garde le son des clips Grok.

## 6. Coûts et temps : le moins de générations possible
- **Une image par plan** (image de début). **Deux images** (`fin`) seulement quand un changement visuel important le justifie (révélation, résultat chiffré, objet cassé, personnage qui arrive ou part). Un plan de 10 s sans changement important n'a pas d'image de fin.
- Ne jamais régénérer une image déjà validée sans raison précise (visage changé, erreur visible). Réutiliser les portraits `refs/` et les fiches existantes (`adn`, `tenues`, `voix`, `etiquette`) : un épisode de série ne refait aucun portrait.
- Un clip raté se régénère seul, à partir de la même image.
- Pas d'analyse ni de rapport interminable, pas d'outil nouveau quand un outil existant suffit.

## 7. Validation éditoriale : six questions, plan par plan, avant toute génération
1. Le spectateur comprend-il ce qui se passe ?
2. Le plan montre-t-il quelque chose d'intéressant ?
3. La scène fait-elle progresser l'histoire ?
4. Le cadrage apporte-t-il quelque chose ?
5. Le plan donne-t-il envie de voir la suite ?
6. Peut-on supprimer ce plan sans perdre quelque chose d'important ? (oui = le couper ou le fusionner)

Un plan qui montre seulement un personnage qui parle, sans intérêt visuel : chercher une meilleure mise en scène (geste, objet, réaction, autre cadrage, autre décor). L'auteur se pose les six questions avant `verifier.py` ; le Script Doctor les repose de façon indépendante (faiblesses `plan_confus`, `plan_illustratif`, `composition_repetee`, `scene_inutile`).
