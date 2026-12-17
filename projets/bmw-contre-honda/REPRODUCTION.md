# Dossier de reproduction · Le fils Honda (BMW contre Honda)
Source : vidéo TikTok `7651705196229250336` · 76,4 s · 576×1024 · 36 répliques · 19 plans détectés (+3 micro-coupes dans S5). Vues : 38,3 M (chiffre donné par l'utilisateur, non relevé). Notre version : **14 plans Grok (10 × 6 s + 4 × 10 s), ≈ 69,5 s estimées après montage**.
Fichiers : `episodes/ep001/episode.json` (seule source écrite), `episodes/ep001/pack.html` / `pack.json` (prompts), `personnages.json`, `lieux.json`. Images de référence de chaque plan source : `analyses/7651705196229250336/plans/*.jpg` (540 px, dans le dépôt) ; pleine résolution sur le PC après `python outils/adapter.py <snaptik…mp4>` puis `python outils/reproduire.py images 7651705196229250336` (dossier `sources/videos/7651705196229250336/plans/`).

## 1. Ce que montre vraiment la source (à lire avant tout)
- **La mère Audi ne soutient pas son fils** : au plan source S6 (12,9-20,5 s) c'est elle qui dit « Get that disgusting thing away from me / I refuse to raise a budget class peasant / It makes me sick to look at him » (lèvres synchronisées, expression de dégoût, voix féminine). Elle rejette le bébé comme le père.
- **Le soutien vient d'un vieil homme Rolls-Royce en smoking** (S10-S11, 32,8-44,3 s), voix grave masculine ; Honda dit ensuite « He is right ». Nous en faisons le grand-père (Rolls-Royce appartient au groupe BMW : patriarche de la famille). Un médecin Rolls-Royce (plus jeune, blouse blanche) apparaît aussi à la maternité, muet.
- « Don't touch our toys, Honda. Dad says… » est dit par le **grand frère BMW** (enfant en blazer), pas par le père.
- Les répliques 44-51 s (« He is right… what a real engine looks like ») sont dites par Honda ado devant un **miroir**.
- La dernière réplique (« Whoa bro, chill… we were just joking ») est dite par un **élève Mercedes**, pas par le fils Porsche.

## 2. Storyboard final : plan source → notre plan

### Plan 01 ← S1+S2 (0,0-2,4 s) · 6 s de clip · garder 0.0-2.0 s (≈ 2.0 s au montage)
- **Source** : PE trois-quarts puis PA face. Suite de maternité la nuit. Mère Audi au lit au 1er plan gauche, médecin Rolls-Royce au centre avec une tablette, père BMW debout à droite, bébé dans le bras gauche, index pointé, visage furieux. S2 : PA du père seul avec le bébé.
- **Décor** : Suite de maternité de luxe, la nuit · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `PE` · `trois_quarts` · `travelling_avant`
- **Personnages et placement** : le père BMW : debout à droite, à côté du lit ; la mère Audi : allongée dans le lit au premier plan à gauche, adossée aux oreillers
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 001-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Dans les bras du père : un nouveau-né en métal chromé argenté emmailloté dans une couverture bleu ciel, logo Honda en H rouge vif en relief au milieu du front, endormi. Au fond, entre le lit et le père, un médecin en métal chromé en blouse blanche, logo Rolls-Royce à double R sur le front, tablette à la main, qui baisse les yeux sur son écran.
- **Action** : [0-3 s] l'homme chromé au logo BMW baisse les yeux vers le bébé et recule la tête, écœuré · [3-6 s] il écarte le bébé de son torse, le bras tendu
- **Expression / jeu** : le père BMW : tient le bébé emmailloté au creux du bras gauche, le toise de haut, sourcils froncés, bouche tordue de dégoût, index droit pointé vers le bébé ; la mère Audi : bouche entrouverte, regarde son mari, inquiète, une main sur le ventre
- **Focus** : le visage furieux du père BMW penché sur le bébé au logo Honda rouge · **apport** : `revelation`
- **Dialogues** (source → notre version) :
  - `0.3-1.4` **le père BMW** (stupeur dégoûtée, voix qui monte) : « C'est quoi, ça ?! »  ←  r1 « What the fuck is this? »
- **Image de référence** : `analyses/7651705196229250336/plans/001-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 02 ← S3+S4 (2,4-4,9 s) · 6 s de clip · garder 0.0-3.8 s (≈ 3.8 s au montage)
- **Source** : GP plongée (index sur le logo) puis PE (même que S1). Index du père qui tapote le logo sur le front du bébé, bas de son visage en haut à gauche ; S4 : retour au plan large, le père écarte le bébé.
- **Décor** : Suite de maternité de luxe, la nuit · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `GP` · `plongee` · `fixe`
- **Personnages et placement** : le père BMW : en haut à gauche de l'image, en amorce
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 003-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Au centre, net : un nouveau-né en métal chromé argenté emmailloté dans une couverture bleu ciel, logo Honda en H rouge vif en relief au milieu du front, les yeux fermés et la bouche fermée, calé contre le costume noir du père ; le H rouge est grand et parfaitement lisible.
- **Action** : [0-3 s] l'index de l'homme chromé tapote deux fois le logo rouge sur le front du bébé · [3-6 s] le bébé plisse les yeux et grimace
- **Expression / jeu** : le père BMW : le bas de son visage bien visible en haut à gauche, bouche ouverte et tordue de mépris ; il tapote du bout de l'index le logo sur le front du bébé
- **Focus** : l'index métallique du père posé sur le logo Honda rouge du front du bébé · **apport** : `confrontation`
- **Dialogues** (source → notre version) :
  - `0.2-1.6` **le père BMW** (colère, refus) : « C'est pas mon fils ! »  ←  r2 « This is not my son. »
  - `1.8-3.2` **le père BMW** (mépris écœuré) : « Regarde-moi ce logo de pauvre. »  ←  r3 « Look at this cheap logo. »
- **Image de référence** : `analyses/7651705196229250336/plans/003-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 03 ← S5 (4,9-12,9 s) · 6 s de clip · garder 0.0-5.0 s (≈ 5.0 s au montage)
- **Source** : TGP face (micro-coupes à 6,3 / 7,0 / 10,5 s, même cadre). Visage du père qui hurle et postillonne, index pointé sur le bébé qui pleure en bas à droite.
- **Décor** : Suite de maternité de luxe, la nuit · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `TGP` · `face` · `epaule`
- **Personnages et placement** : le père BMW : centre, son visage énorme remplit le haut de l'image
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 005-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). En bas à droite, dans le creux de son bras : un nouveau-né en métal chromé argenté emmailloté dans une couverture bleu ciel, logo Honda en H rouge vif en relief au milieu du front, qui pleure bouche grande ouverte, une larme argentée sur la joue.
- **Action** : [0-4 s] l'homme chromé au logo BMW secoue la tête, l'index pointé vers le bébé qui pleure en gigotant · [4-6 s] il se penche vers le bébé, épaules levées de rage
- **Expression / jeu** : le père BMW : hurle de face, gouttelettes de métal qui jaillissent de sa bouche, sourcils écrasés, index pointé vers le bébé en bas
- **Focus** : la bouche hurlante du père et son index pointé sur le bébé qui pleure · **apport** : `escalade`
- **Dialogues** (source → notre version) :
  - `0.2-2.3` **le père BMW** (incrédule, furieux) : « Une putain de Honda dans ma famille ? »  ←  r4 « A fucking Honda? » / r5 « In my family? »
  - `2.6-4.5` **le père BMW** (hurlé, postillonne) : « Cette camelote va ruiner notre héritage ! »  ←  r7 « This garbage is gonna ruin our entire legacy! »
- **Image de référence** : `analyses/7651705196229250336/plans/005-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 04 ← S6 (12,9-20,5 s) · 6 s de clip · garder 0.0-4.9 s (≈ 4.9 s au montage)
- **Source** : GP trois-quarts. Mère Audi au lit, main devant la bouche, dégoût, regard en coin vers le bébé hors champ ; elle tourne la tête (profil à 15,5 s). C'est ELLE qui parle (lèvres synchronisées).
- **Décor** : Suite de maternité de luxe, la nuit · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `GP` · `trois_quarts` · `fixe`
- **Personnages et placement** : la mère Audi : centre, adossée aux oreillers de satin
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 006-a.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Personne d'autre dans le cadre : le bébé est hors champ à droite.
- **Action** : [0-2 s] la femme chromée au logo Audi plisse le nez, écœurée, la main sur la poitrine · [2-6 s] elle détourne lentement la tête vers la fenêtre
- **Expression / jeu** : la mère Audi : tête de trois quarts, main posée sur la poitrine, nez plissé, lèvres retroussées de dégoût, regard en coin vers la droite hors champ, bouche bien visible
- **Focus** : le regard en coin, dégoûté, de la mère vers le bébé hors champ · **apport** : `reaction`
- **Dialogues** (source → notre version) :
  - `0.5-2.0` **la mère Audi** (dégoût froid) : « Éloigne cette horreur de moi. »  ←  r8 « Get that disgusting thing away from me. »
  - `2.3-4.3` **la mère Audi** (snob, méprisante, sèche) : « J'élèverai pas un modèle d'entrée de gamme. »  ←  r9 « I refuse to raise a budget class peasant. »
- **Image de référence** : `analyses/7651705196229250336/plans/006-a.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 05 ← S7 (20,5-24,3 s) · 6 s de clip · garder 0.0-5.1 s (≈ 5.1 s au montage)
- **Source** : PE trois-quarts. Salle de jeux dorée. Grand frère BMW en blazer bleu marine à gauche qui pointe, petit Audi en pull rayé au centre qui rit, petit Honda (sweat gris) à droite qui pleure avec un cube en or.
- **Décor** : Salle de jeux du manoir familial · lumière `jour`
- **Cadrage / angle / caméra** : `PE` · `trois_quarts` · `fixe`
- **Personnages et placement** : le grand frère BMW : debout à gauche, derrière le circuit doré
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 007-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Assis par terre à droite, recroquevillé : le petit Honda à 3 ans : petit garçon en métal chromé argenté, logo Honda en H rouge vif sur le front, sweat à capuche gris, jean, pieds nus, qui serre un cube en or contre lui, tête baissée. Au centre, assis sur le tapis : un petit garçon de 3 ans en métal chromé, logo Audi à quatre anneaux sur le front, pull crème à rayures bleu marine, qui rit. Entre eux, le château de cubes en or et le circuit doré.
- **Action** : [0-3 s] le petit garçon chromé au logo BMW avance d'un pas, le doigt pointé · [3-6 s] le petit au pull rayé éclate de rire, le petit Honda serre son cube contre lui
- **Expression / jeu** : le grand frère BMW : penché en avant, index pointé vers le petit Honda, rictus moqueur
- **Focus** : le grand frère BMW qui pointe le doigt sur le petit Honda assis par terre · **apport** : `escalade`
- **Dialogues** (source → notre version) :
  - `0.3-2.1` **le grand frère BMW** (méchant, capricieux) : « Touche pas à nos jouets, Honda. »  ←  r11 « Don't touch our toys, Honda. »
  - `2.4-4.5` **le grand frère BMW** (cruel, ravi) : « Papa dit que ta place, c'est la casse. »  ←  r12 « Dad says you belong in a fucking scrap yard. »
- **Image de référence** : `analyses/7651705196229250336/plans/007-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 06 ← S8 (24,3-25,4 s) · 6 s de clip · garder 0.0-2.2 s (≈ 2.2 s au montage)
- **Source** : GP. Petit Honda qui pleure, cube en or dans les mains. Muet.
- **Décor** : Salle de jeux du manoir familial · lumière `jour`
- **Cadrage / angle / caméra** : `GP` · `profil` · `travelling_avant`
- **Personnages et placement** : le grand frère BMW : arrière-plan, flou
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 008-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Au premier plan, net, en gros plan : le petit Honda à 3 ans : petit garçon en métal chromé argenté, logo Honda en H rouge vif sur le front, sweat à capuche gris, jean, pieds nus, assis par terre genoux repliés, qui pleure en silence, larmes argentées qui coulent, cube en or serré dans les mains.
- **Action** : [0-3 s] le petit garçon au H rouge baisse la tête, ses épaules tremblent · [3-6 s] une larme argentée coule jusqu'à son menton
- **Expression / jeu** : le grand frère BMW : blazer bleu marine et jambes flous au fond, immobile
- **Focus** : les larmes argentées sur la joue du petit Honda · **apport** : `reaction`
- **Muet** : aucune parole : le chagrin silencieux d'un enfant de 3 ans suffit après l'insulte
- **Image de référence** : `analyses/7651705196229250336/plans/008-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 07 ← S9 (25,4-32,8 s) · 10 s de clip · garder 0.0-6.7 s (≈ 6.7 s au montage)
- **Source** : PM trois-quarts. Bureau sombre la nuit. Père assis au bureau à gauche, poing sur le bureau ; Honda enfant (sweat bleu marine) debout à droite, tête basse. À 31 s le père lui pousse le front du doigt.
- **Décor** : Bureau du père au manoir, la nuit · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `PM` · `trois_quarts` · `fixe`
- **Personnages et placement** : le père BMW : assis au bureau à gauche, dans le cercle de lumière de la lampe ; le fils Honda (tenue sweat) : debout à droite du bureau, de trois quarts
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 009.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Contrats et stylo plume sur l'acajou ; la lampe de banquier éclaire le visage du père, Honda est à moitié dans la pénombre.
- **Action** : [0-3 s] l'homme chromé au logo BMW frappe le bureau du poing · [3-5 s] il pointe l'index vers le garçon au H rouge · [5-7 s] il pousse du doigt le front du garçon, qui recule d'un pas
- **Expression / jeu** : le père BMW : penché sur ses contrats, poing serré sur le bureau, tête tournée vers Honda, bouche ouverte de colère ; le fils Honda : tête baissée, mains dans la poche du sweat, épaules rentrées, yeux brillants de larmes
- **Focus** : le père qui frappe le bureau du poing et Honda, tête basse, debout à côté · **apport** : `confrontation`
- **Dialogues** (source → notre version) :
  - `0.3-2.4` **le père BMW** (hurlé, haineux) : « Tu seras jamais l'un des nôtres ! »  ←  r13 « You will never be one of us! »
  - `2.6-4.5` **le père BMW** (mépris hurlé) : « T'es une erreur bas de gamme ! »  ←  r14 « You are a cheap, worthless mistake! »
  - `4.8-6.1` **le père BMW** (rage, ordre) : « Dégage de ma vue ! »  ←  r15 « Get the fuck out of my sight! »
- **Image de référence** : `analyses/7651705196229250336/plans/009.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 08 ← S10 (32,8-36,5 s) · 6 s de clip · garder 0.0-4.3 s (≈ 4.3 s au montage)
- **Source** : PA. Devant une cheminée, un vieil homme Rolls-Royce en smoking, un genou fléchi, serre Honda en larmes contre lui.
- **Décor** : Bibliothèque du manoir avec cheminée · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `PA` · `trois_quarts` · `travelling_avant`
- **Personnages et placement** : le grand-père Rolls-Royce : à gauche, penché, un genou fléchi ; le fils Honda (tenue sweat) : à droite, blotti contre le grand-père
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 010-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Derrière eux, le grand feu de la cheminée de pierre éclaire le métal en orangé.
- **Action** : [0-3 s] le vieil homme au logo Rolls-Royce attire le garçon contre lui · [3-6 s] il lui frotte doucement le dos
- **Expression / jeu** : le grand-père Rolls-Royce : serre Honda contre son flanc, une main sur son épaule, l'autre dans son dos, regard dur tourné vers la porte ; le fils Honda : joue contre la veste du grand-père, pleure, larmes argentées
- **Focus** : la grande main ridée du grand-père posée dans le dos de Honda qui pleure · **apport** : `action`
- **Dialogues** (source → notre version) :
  - `0.3-2.4` **le grand-père Rolls-Royce** (calme et ferme) : « Écoute pas cette ordure arrogante, mon grand. »  ←  r16 « Don't listen to that arrogant bastard, my boy. »
  - `2.7-3.7` **le grand-père Rolls-Royce** (doux, plein de mépris pour le père) : « Laisse-le gueuler. »  ←  r17 « Let him yell. »
- **Image de référence** : `analyses/7651705196229250336/plans/010-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 09 ← S11 (36,5-44,3 s) · 10 s de clip · garder 0.0-6.5 s (≈ 6.5 s au montage)
- **Source** : GP deux personnages. Joue du vieil homme contre le crâne de Honda, main sur sa tête ; Honda pleure puis relève les yeux vers lui (42 s).
- **Décor** : Bibliothèque du manoir avec cheminée · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `GP` · `trois_quarts` · `fixe`
- **Personnages et placement** : le grand-père Rolls-Royce : à gauche, visage de trois quarts ; le fils Honda (tenue sweat) : à droite, plus bas
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 011-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Le logo Rolls-Royce et le H rouge sont tous les deux nets et lisibles, l'un au-dessus de l'autre.
- **Action** : [0-4 s] le vieil homme garde sa joue contre le crâne du garçon, la main sur sa tête · [4-6 s] le garçon au H rouge relève lentement les yeux vers lui, ses larmes s'arrêtent
- **Expression / jeu** : le grand-père Rolls-Royce : tête penchée, joue contre le crâne de Honda, main posée sur sa tête, yeux mi-clos ; le fils Honda : joue humide de larmes argentées, yeux baissés
- **Focus** : la joue du grand-père contre le crâne de Honda, puis Honda qui relève les yeux vers lui · **apport** : `revelation`
- **Dialogues** (source → notre version) :
  - `0.3-2.0` **le grand-père Rolls-Royce** (tendre, presque un murmure) : « T'as pas leur logo de luxe… »  ←  r18 « You might not have their luxury badge, »
  - `2.2-4.2` **le grand-père Rolls-Royce** (tendre, fier) : « mais t'as un moteur qui meurt jamais. »  ←  r19 « but you have an engine never dies. »
  - `4.5-5.9` **le grand-père Rolls-Royce** (ferme, grave) : « T'es fiable. Pas comme eux. »  ←  r20 « You are reliable, all of these pretentious fucks. »
- **Image de référence** : `analyses/7651705196229250336/plans/011-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 10 ← S12 (44,3-51,1 s) · 10 s de clip · garder 0.0-6.2 s (≈ 6.2 s au montage)
- **Source** : AMORCE (miroir). Honda ado de face dans un miroir doré, sa nuque floue au 1er plan droit ; regard qui se durcit.
- **Décor** : Bibliothèque du manoir avec cheminée · lumière `nuit_lampe`
- **Cadrage / angle / caméra** : `AMORCE` · `face` · `travelling_avant`
- **Personnages et placement** : le fils Honda (tenue sweat) : de dos, flou, au premier plan à droite ; son reflet net et de face au centre du miroir
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 012-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Le bas du cadre doré mouluré du miroir traverse le bas de l'image ; derrière le reflet, la bibliothèque et deux abat-jour allumés.
- **Action** : [0-3 s] le garçon au H rouge s'essuie la joue du dos de la main · [3-6 s] il serre la mâchoire et fixe son reflet droit dans les yeux
- **Expression / jeu** : le fils Honda : dans le reflet : visage encore humide, mâchoire serrée, regard dur droit dans les yeux, bouche bien visible
- **Focus** : le reflet de Honda dans le miroir doré, son regard qui se durcit · **apport** : `decision`
- **Dialogues** (source → notre version) :
  - `0.3-1.2` **le fils Honda** (voix basse, calme) : « Il a raison. »  ←  r21 « He is right. »
  - `1.5-2.7` **le fils Honda** (froid, déterminé) : « J'ai fini de pleurer. »  ←  r22 « I am done crying. »
  - `3.0-5.6` **le fils Honda** (menace sourde, détache les mots) : « Ces bourges vont voir ce qu'est un vrai moteur. »  ←  r23 « It is time to show these rich assholes » / r24 « what a real engine looks like. »
- **Image de référence** : `analyses/7651705196229250336/plans/012-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 11 ← S13+S14 (51,1-55,5 s) · 6 s de clip · garder 0.0-3.4 s (≈ 3.4 s au montage)
- **Source** : PE face puis PA. Façade gothique « AUTOBAHN ELITE ACADEMY », Honda en uniforme (pull marron, sac à dos) marche vers la caméra, élèves au fond.
- **Décor** : Cour d'entrée de l'Académie Autobahn Elite · lumière `jour`
- **Cadrage / angle / caméra** : `PE` · `face` · `fixe`
- **Personnages et placement** : le fils Honda : centre, avance vers la caméra
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 013-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Derrière lui, au-dessus du portail, l'inscription gravée est nette et lisible. Au fond, des élèves chromés en uniforme le dévisagent.
- **Action** : [0-6 s] le garçon au H rouge marche vers la caméra d'un pas décidé
- **Expression / jeu** : le fils Honda : marche d'un pas décidé, main crispée sur la bretelle du sac, mâchoire serrée, regard droit
- **Focus** : Honda qui marche vers la caméra, sac sur l'épaule, devant le portail gravé · **apport** : `transition`
- **Dialogues** (source → notre version) :
  - `0.3-1.5` **le fils Honda** (las, sarcastique) : « Premier jour en enfer. »  ←  r25 « Okay, first day of hell. »
  - `1.8-2.8` **le fils Honda** (souffle, déterminé) : « Qu'on en finisse. »  ←  r26 « Let's get this shit over with. »
- **Image de référence** : `analyses/7651705196229250336/plans/013-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 12 ← S15+S16+S17 (55,5-63,3 s) · 6 s de clip · garder 0.0-5.3 s (≈ 5.3 s au montage)
- **Source** : PM trois-quarts, GP profil (Honda muet), PM. Classe : fils Porsche, fille et garçon Mercedes rient ; S16 Honda baisse les yeux ; S17 Porsche pointe Honda du doigt, les autres se cachent la bouche.
- **Décor** : Salle de classe de l'Académie · lumière `jour`
- **Cadrage / angle / caméra** : `PM` · `trois_quarts` · `fixe`
- **Personnages et placement** : le fils Porsche : à gauche, de trois quarts, bouche visible ; le fils Honda : à droite, de trois quarts
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 017-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Derrière eux : une fille chromée aux longs cheveux de métal blond argenté et un garçon chromé, tous deux avec l'étoile Mercedes sur le front et le même uniforme, qui se cachent la bouche pour rire.
- **Action** : [0-3 s] le garçon au blason Porsche tend le bras et pointe le doigt vers le garçon au H rouge · [3-6 s] les élèves derrière se plient de rire
- **Expression / jeu** : le fils Porsche : bras tendu, index pointé vers le visage de Honda, sourire méprisant, sourcils levés ; le fils Honda : ne bouge pas, regard baissé sur le doigt pointé, mâchoire serrée, bouche fermée
- **Focus** : l'index du fils Porsche pointé à quelques centimètres du visage de Honda · **apport** : `escalade`
- **Dialogues** (source → notre version) :
  - `0.3-1.5` **le fils Porsche** (excité, moqueur) : « Regardez, une Honda ! »  ←  r27 « Holy shit, look! » / r28 « Is that a fucking Honda? »
  - `1.8-3.6` **le fils Porsche** (moqueur, ricanant) : « Frérot, la supérette, c'est pas ici. »  ←  r29 « Bro, did you get lost on your way to the grocery store? »
  - `3.9-4.7` **le fils Porsche** (mépris craché) : « Sale pauvre. »  ←  r30 « Fucking peasant. »
- **Image de référence** : `analyses/7651705196229250336/plans/017-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 13 ← S18 (63,3-70,4 s) · 10 s de clip · garder 0.0-8.2 s (≈ 8.2 s au montage)
- **Source** : AMORCE trois-quarts. Porsche au 1er plan gauche, Honda face à lui à droite ; Honda attrape l'index pointé et le serre.
- **Décor** : Salle de classe de l'Académie · lumière `jour`
- **Cadrage / angle / caméra** : `AMORCE` · `trois_quarts` · `travelling_avant`
- **Personnages et placement** : le fils Porsche : premier plan à gauche, de trois quarts, net ; le fils Honda : à droite, face à lui, visage de trois quarts bien visible
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 018-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Derrière eux, une élève Mercedes aux cheveux blond argenté regarde, bouche ouverte, figée.
- **Action** : [0-3 s] le garçon au H rouge saisit le poignet du bras pointé du garçon au blason Porsche · [3-8 s] il abaisse lentement ce bras, le garçon Porsche se fige
- **Expression / jeu** : le fils Porsche : bouche ouverte, yeux écarquillés de surprise, son bras tendu bloqué au poignet par la main de Honda, figé ; le fils Honda : tient fermement le poignet du garçon Porsche et abaisse son bras, regard glacial planté dans ses yeux
- **Focus** : la main de Honda refermée sur le poignet du fils Porsche, et le visage glacial de Honda · **apport** : `confrontation`
- **Dialogues** (source → notre version) :
  - `0.3-2.6` **le fils Honda** (menace froide, voix basse) : « Ta gueule, ou je t'envoie à la casse. »  ←  r31 « Shut the fuck up before I total your expensive ass. »
  - `2.9-4.3` **le fils Honda** (calme, glacial) : « Mon entretien coûte pas cher… »  ←  r32 « My maintenance costs are low, »
  - `4.6-7.6` **le fils Honda** (menaçant, détache chaque mot) : « mais ma patience pour tes conneries, elle est à zéro. »  ←  r33 « but my tolerance for your bullshit is zero. »
- **Image de référence** : `analyses/7651705196229250336/plans/018-b.jpg` (joindre dans ChatGPT avec les portraits)

### Plan 14 ← S19 (70,4-76,4 s) · 6 s de clip · garder 0.0-5.9 s (≈ 5.9 s au montage)
- **Source** : PE face. Sac en cuir renversé, copies et tablette par terre, poussière ; Porsche main sur la poitrine à gauche, garçon Mercedes au centre recule les mains levées.
- **Décor** : Salle de classe de l'Académie · lumière `jour`
- **Cadrage / angle / caméra** : `PE` · `face` · `fixe`
- **Personnages et placement** : le fils Porsche : centre, devant le tableau noir ; le fils Honda : premier plan à droite, de dos, flou
- **Composition (detail_image)** : Composition calquée sur l'image de référence jointe « 019-b.jpg » (cadrage, angle et placement seulement ; les visages viennent des portraits). Au sol devant lui : son sac en cuir renversé, une tablette et des copies éparpillées sur le parquet, un peu de poussière qui retombe. Derrière : une fille chromée aux longs cheveux de métal blond argenté et un garçon chromé, tous deux avec l'étoile Mercedes sur le front et le même uniforme, figés, une main sur la poitrine.
- **Action** : [0-3 s] le garçon au blason Porsche recule d'un pas, les mains levées · [3-6 s] il lâche un petit rire nerveux et baisse lentement les mains
- **Expression / jeu** : le fils Porsche : recule d'un pas, deux mains levées paumes en avant, sourire forcé et paniqué ; le fils Honda : immobile, épaules carrées, bouche fermée
- **Focus** : le fils Porsche qui recule les mains levées, son sac et ses copies par terre · **apport** : `consequence`
- **Dialogues** (source → notre version) :
  - `0.3-1.5` **le fils Porsche** (panique, rétropédale) : « Wow, calme-toi, frérot. »  ←  r34 « Whoa, bro, chill. »
  - `1.8-3.8` **le fils Porsche** (nerveux, voix qui grimpe) : « T'es pas obligé de faire le psychopathe. »  ←  r35 « You don't have to be so psycho. »
  - `4.1-5.3` **le fils Porsche** (rire jaune) : « On rigolait, c'est tout. »  ←  r36 « We were just joking around. »
- **Image de référence** : `analyses/7651705196229250336/plans/019-b.jpg` (joindre dans ChatGPT avec les portraits)


## 3. Personnages et références
6 personnages à portrait (limite technique du studio, contrôle `nb_persos_max`). Univers : `creatures` (humanoïdes chromés) · rendu `3d_realiste`. Portraits à générer une fois, à enregistrer sous `refs/` puis à joindre dans ChatGPT (prompts exacts dans `pack.html`, section Portraits).

| Personnage | Nature / âge | Rôle | Plans | Voix Grok (fixe) | Référence |
|---|---|---|---|---|---|
| le père BMW | homme de 45 ans en métal chromé | père riche et arrogant, obsédé par le prestige de sa marque, méprise tout ce qui est populaire | 1, 2, 3, 7 | voix d'homme de 45 ans, grave et sèche, accent parisien neutre, débit rapide et tranchant | `refs/bmw_pere.png` |
| la mère Audi | femme de 40 ans en métal chromé | épouse snob, soucieuse des apparences, aussi méprisante que son mari | 1, 4 | voix de femme de 40 ans, médium et pincée, ton snob, débit posé | `refs/audi_mere.png` |
| le grand frère BMW | garçon de 7 ans en métal chromé | enfant gâté qui répète le mépris de son père | 5, 6 | voix de garçon de 7 ans, aiguë et capricieuse, débit rapide | `refs/bmw_frere.png` |
| le grand-père Rolls-Royce | homme de 75 ans en métal chromé | patriarche de la famille, vieux luxe silencieux, le seul qui voit la valeur de Honda | 8, 9 | voix d'homme de 75 ans, très grave, chaude et rocailleuse, débit lent | `refs/rolls_papy.png` |
| le fils Honda | garçon de 13 ans en métal chromé | rejeté depuis sa naissance, encaisse en silence puis décide de ne plus pleurer ; calme et dangereux quand on le pousse | 7, 8, 9, 10, 11, 12, 13, 14 | voix de garçon de 13 ans, basse pour son âge et posée, débit lent | `refs/honda.png + refs/honda-sweat.png (tenue sweat)` |
| le fils Porsche | garçon de 14 ans en métal chromé | caïd de la classe, fils de riche qui humilie les nouveaux, lâche dès qu'on lui résiste | 12, 13, 14 | voix de garçon de 14 ans, nasillarde et moqueuse, débit rapide | `refs/porsche.png` |

Identité courte recopiée dans chaque image :
- **le père BMW** : Homme de 45 ans en métal chromé argenté poli, tête ovale très lisse et chauve un peu trop grosse pour le corps, logo BMW rond bleu et blanc en relief au milieu du front, sourcils métalliques épais toujours froncés, mâchoire carrée crispée. Tenue(s) : base = costume noir cintré, chemise blanche, cravate noire fine.
- **la mère Audi** : Femme de 40 ans en métal chromé argenté poli, carré plongeant ondulé sculpté dans le métal, logo Audi à quatre anneaux gravé sur le front, yeux en amande aux cils fins, pommettes hautes, lèvres pincées. Tenue(s) : base = chemise de nuit d'hôpital en satin argenté à col en V.
- **le grand frère BMW** : Garçon de 7 ans en métal chromé argenté poli, grosse tête ronde et chauve, logo BMW rond bleu et blanc sur le front, sourire narquois, blazer de velours bleu marine sur chemise blanche. Tenue(s) : base = blazer de velours bleu marine, chemise blanche, pantalon gris, mocassins noirs.
- **le grand-père Rolls-Royce** : Homme de 75 ans en métal chromé argenté patiné, crâne chauve, rides profondes gravées dans le métal, logo Rolls-Royce à double R encadré en relief sur le front, grandes oreilles, regard doux, smoking noir et nœud papillon. Tenue(s) : base = smoking noir à revers satinés, chemise blanche plissée, nœud papillon noir.
- **le fils Honda** : Garçon de 13 ans en métal chromé argenté poli, mince, crâne lisse et chauve, logo Honda en H rouge vif en relief au milieu du front, grands yeux clairs, sourcils droits, mâchoire fine. Tenue(s) : base = uniforme d'école privée : pull sans manches marron col en V brodé d'un écusson doré, chemise grise, cravate rayée bleu marine et argent, pantalon gris, chaussures noires, sac à dos kaki · sweat = sweat à capuche bleu marine uni, jean foncé.
- **le fils Porsche** : Garçon de 14 ans en métal chromé argenté poli, grand et dégingandé, crâne chauve un peu allongé, blason Porsche en couleurs (rouge, noir, or) en relief sur le front, grand sourire moqueur, oreilles décollées. Tenue(s) : base = uniforme d'école privée : pull sans manches marron foncé col en V, chemise gris clair, cravate rayée bleu marine et argent, pantalon gris anthracite, chaussures noires.

### Étapes d'âge et figurants (décrits dans les plans, sans portrait)
| Figurant | Apparence (texte recopié dans les prompts) | Plans |
|---|---|---|
| Honda nouveau-né | nouveau-né en métal chromé argenté emmailloté dans une couverture bleu ciel, logo Honda en H rouge vif en relief au milieu du front | 1, 2, 3 |
| Honda à 3 ans | petit garçon en métal chromé argenté, logo Honda en H rouge vif sur le front, sweat à capuche gris, jean, pieds nus | 5, 6 |
| Honda à 13 ans | personnage `honda` : tenue `sweat` (bureau, câlin, miroir) puis `base` = uniforme (Académie) | 7 à 14 |
| Petit frère Audi (3 ans) | petit garçon en métal chromé, logo Audi à quatre anneaux sur le front, pull crème à rayures bleu marine | 5 |
| Médecin Rolls-Royce | médecin en métal chromé en blouse blanche, logo Rolls-Royce à double R sur le front, tablette à la main | 1 |
| Élèves Mercedes | une fille aux longs cheveux de métal blond argenté et un garçon, chromés, étoile Mercedes sur le front, même uniforme | 12, 13, 14 |

Cohérence d'âge : le H rouge, le métal argenté poli et les grands yeux clairs sont communs aux trois âges de Honda ; la couleur de la tenue change (bleu ciel → gris → bleu marine → uniforme marron).

## 4. Écarts volontaires par rapport à la source
- **reproduction_fidele** : Demande explicite de l'utilisateur (2026-12-17) : reproduire la vidéo 7651705196229250336 plan par plan, mêmes marques et mêmes rôles. Les préférences de rythme du studio (clashs, ping-pong, retournement avant 35 s) cèdent devant la structure de la source.
- **monologues** : Le père parle seul aux plans 1 à 3, le grand-père aux plans 8-9, Porsche aux plans 12 et 14 : c'est la structure de la source (insultes en rafale, pas d'échange).
- **clashs_pingpong** : La source n'a aucun échange attaque → riposte avant le climax : le héros encaisse en silence jusqu'au plan 13. Ajouter des ripostes changerait le personnage.
- **personnages_6** : Limite technique de 6 personnages : bébé Honda, Honda à 3 ans, petit frère Audi, médecin Rolls-Royce et élèves Mercedes sont des figurants décrits dans detail_image (fiches dans REPRODUCTION.md).
- **honda_un_seul_age** : La source montre Honda enfant (~10 ans, bureau et câlin) puis ado (~14 ans, miroir et école) dans le même sweat. Fusionnés en un seul Honda de 13 ans pour tenir dans 6 personnages et garder un visage stable sur 8 plans.
- **repliques_reattribuees** : « Regardez » (élève Mercedes dans la source) et « Calme-toi… on rigolait » (élève Mercedes dans la source) passent au fils Porsche : 2 voix d'élèves en moins, et c'est le caïd lui-même qui recule après s'être fait attraper le doigt.
- **jurons** : Règle de conformité du studio (2 mots orange max, aucun au plan 1) : « putain » au plan 3 et « ta gueule » au plan 13. Les autres jurons de la source deviennent de l'argot non listé (camelote, ordure, gueuler, bourges, conneries, sale pauvre).
- **cameras** : 3 mouvements seulement (fixe, travelling avant, épaule) : la source est presque entièrement en plans fixes et Grok gère mieux une caméra simple.
- **moteur_sature** : revanche_humiliation est saturé dans bible/editorial.json, mais c'est le moteur de la vidéo reproduite (demande de l'utilisateur).
- **question_milieu** : Pas de question à l'écran au milieu : la source n'en a pas et l'utilisateur veut un montage sobre.
- **fusion_plans_15_17** : Plans source 15, 16 et 17 (repérage, réaction muette, moquerie) fusionnés en un plan 12 pour tenir 70 s.
- **mere_rejette** : La consigne de l'utilisateur décrivait une mère Audi qui soutient son fils ; la vidéo montre l'inverse (S6 : c'est elle qui dit « Get that disgusting thing away from me ») et c'est un vieil homme Rolls-Royce qui console (S10-S11). L'épisode suit la vidéo (priorité fidélité) : la mère rejette, le grand-père Rolls-Royce soutient.
- **conformite_marques_enfants** : Écarts assumés à bible/conformite.json, imposés par la reproduction demandée : vraies marques et vrais logos automobiles (risque de réclamation de marque ou de refus de ChatGPT de dessiner un logo), bébé et enfants dans des scènes d'humiliation verbale. Pas de violence montrée : Honda bloque un poignet, personne n'est frappé.
- **rendu_realiste** : Rendu 3D réaliste métallique au lieu du 3D cartoon par défaut : identité visuelle de la source, demandée par l'utilisateur (matériaux métalliques réalistes, rendu cinématographique).
- **poussee_front** : Plan 7 : le père pousse le front de Honda du doigt comme dans la source (31 s) ; geste simple gardé malgré la remarque du Script Doctor.
- **fin_sur_porsche** : Plan 14 : la dernière image reste le caïd qui recule (comme la source) ; pas de témoin admiratif ajouté.
- **garder_previsionnel** : Les fenêtres garder sont une prévision (≈3,4 mots/s). monter.py coupe exactement à ces fenêtres : les recaler sur les vrais clips Grok (ou les retirer pour laisser la coupe automatique) avant /monter.
- **Logo Honda rouge à tous les âges** : la source le montre argenté sur le bébé et le petit, rouge ensuite. Rouge partout pour que « logo de pauvre » se lise en une seconde dès le plan 2 et que le personnage reste reconnaissable.
- **Plans source S2, S4, S14 et S16** absorbés dans le plan voisin (même décor, même action) : coupes sans information nouvelle, seule façon de tenir 70 s sans couper une scène.
- **Réplique r6 « Are you shitting me right now? »** coupée (redite de la rage du plan 3) ; **r10 « It makes me sick to look at him »** coupée (redite du dégoût de la mère). r14 raccourcie (« worthless » tombe), r20 raccourcie (« T'es fiable. Pas comme eux. »).
- **Callback ajouté sans nouvelle réplique** : « Papa dit que ta place, c'est la casse » (plan 5) revient dans la menace de Honda « Ta gueule, ou je t'envoie à la casse » (plan 13), traduction de « before I total your expensive ass ».
- **Plan 13 : Honda bloque le poignet** du fils Porsche au lieu de lui tordre l'index (source S18) : doigts de métal en contact trop risqués pour Grok et violence montrée contraire à la conformité ; même sens (il arrête le doigt pointé).
- **Plan 4 : main sur la poitrine** au lieu de devant la bouche (sinon pas de synchro labiale pendant qu'elle parle).
- « Grocery store » → « la supérette, c'est pas ici » : même blague (le pauvre qui s'est trompé d'endroit), sans marque d'enseigne réelle.
- Aucun texte d'accroche ni effet ajouté à l'image (montage sobre demandé) ; le texte d'accroche du pack sert seulement à la couverture.

## 5. Timeline prévisionnelle (fenêtres `garder`, contrôle `duree_finale` de verifier.py)

| Plan | Source | Clip Grok | Gardé | Cumul |
|---|---|---|---|---|
| 01 | S1+S2 | 6 s | 2.0 s | 2.0 s |
| 02 | S3+S4 | 6 s | 3.8 s | 5.8 s |
| 03 | S5 | 6 s | 5.0 s | 10.8 s |
| 04 | S6 | 6 s | 4.9 s | 15.7 s |
| 05 | S7 | 6 s | 5.1 s | 20.8 s |
| 06 | S8 | 6 s | 2.2 s | 23.0 s |
| 07 | S9 | 10 s | 6.7 s | 29.7 s |
| 08 | S10 | 6 s | 4.3 s | 34.0 s |
| 09 | S11 | 10 s | 6.5 s | 40.5 s |
| 10 | S12 | 10 s | 6.2 s | 46.7 s |
| 11 | S13+S14 | 6 s | 3.4 s | 50.1 s |
| 12 | S15-S17 | 6 s | 5.3 s | 55.4 s |
| 13 | S18 | 10 s | 8.2 s | 63.6 s |
| 14 | S19 | 6 s | 5.9 s | 69.5 s |

**Total ≈ 69,5 s** (cible 65-70 s ; source 76,4 s). Rush Grok : 100 s (10 × 6 s + 4 × 10 s). Débit prévu ≈ 3,4 mots/s (≤ 3,8 conseillé, ≤ 4,2 bloquant).

Attention : `monter.py` coupe **exactement** aux fenêtres `garder`. Elles sont calculées sur un débit prévu. Après génération, réécouter chaque clip : si une réplique déborde, élargir sa fenêtre dans `episode.json` (ou supprimer `garder` du plan pour laisser la coupe automatique sur la parole, marge 0,3 s avant et 0,6 s après).

## 6. Procédure sur le PC
1. `git pull` (ou fusion de la branche) puis copier la vidéo source dans le dépôt : `python outils/adapter.py <chemin\snaptik_7651705196229250336_v3.mp4>` (elle est déjà analysée : l'outil ne refait que la copie).
2. Images de référence pleine résolution : `python outils/reproduire.py images 7651705196229250336` → `sources/videos/7651705196229250336/plans/`. Sinon, les copies 540 px de `analyses/7651705196229250336/plans/` suffisent pour la composition.
3. Ouvrir `projets/bmw-contre-honda/episodes/ep001/pack.html` (`Start-Process`).
4. ChatGPT : générer les 6 portraits + le portrait de tenue `honda-sweat` (à partir de `honda.png`), coller l'ouverture, puis Image 1 à 14, en joignant à chaque fois les portraits indiqués **et** l'image de référence du plan (nom dans « CE QU'ON VOIT »). Enregistrer `images/01.png` … `14.png`.
5. Grok : Vidéo 1 à 14 avec l'image du plan, voix natives. Réécouter : bonne bouche, mots exacts, une seule voix. Enregistrer `clips/01.mp4` … `14.mp4`.
6. Recaler les `garder` (section 5), puis `/monter bmw-contre-honda ep001` : sous-titres colorés par personnage, coupe des silences, 1080×1920, −14 LUFS, voix Grok conservées. Pas de zoom ni d'effet ajouté (rien n'est demandé dans l'épisode).
