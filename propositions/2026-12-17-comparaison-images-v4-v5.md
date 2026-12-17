# Comparaison images : ancien prompt (v4) contre nouveau prompt (v5)

17/12/2026 · projet `la-meute-grise`, épisode ep001, plans 4, 5 et 13 (mêmes personnages, mêmes scènes).
Ce document sert à juger les images réelles. Les tests du code prouvent seulement que les prompts s'assemblent comme prévu ; ils ne disent rien de la qualité des images.

## Pourquoi ces trois plans
| Plan | Ce qu'il teste |
|---|---|
| 4 · PR en contre-plongée, Régis seul, il parle | identité (crinière, yeux, chevalière), plan serré qui doit rester serré malgré un décor riche |
| 5 · PA de profil, Sandrine à gauche, Régis à droite, les deux parlent | deux identités dans la même image, orientations contradictoires dans l'ancien prompt (angle « profil » contre « de trois quarts »), bouches visibles pour Grok |
| 13 · PR de profil, Régis ruiné dans un autre lieu | changement de tenue (« ruine ») sans portrait de tenue, retour du personnage après une absence (rappel de référence) |

## Protocole
1. Portraits : `refs/regis.png` et `refs/sandrine.png` existants (ne pas les régénérer).
2. **Conversation A (ancien système)** : nouvelle conversation ChatGPT, joindre les deux portraits, coller l'ouverture A, puis les prompts A4, A5, A13 dans cet ordre.
3. **Conversation B (nouveau système)** : nouvelle conversation ChatGPT, joindre les deux mêmes portraits, coller l'ouverture B, puis B4, B5, B13 dans cet ordre (pour B13, joindre de nouveau `regis.png`, comme le demande le rappel).
4. Enregistrer `A4.png`, `A5.png`, `A13.png`, `B4.png`, `B5.png`, `B13.png`. Une seule génération par prompt (pas de deuxième essai, sinon la comparaison est biaisée).
5. Jugement à l'aveugle : renommer les six fichiers au hasard (ou demander à quelqu'un d'autre), juger, puis seulement révéler A/B.
6. Facultatif (2 générations Grok) : clip du plan 5 à partir de A5 et de B5 avec le même prompt vidéo, pour juger la bouche des deux locuteurs.

Les deux versions de l'image 4 parlent de « l'image précédente » (le plan 3, hors test) : sans image avant elle, ChatGPT n'a rien à reprendre, pour A comme pour B.

Coût : 6 images (+2 clips facultatifs). Rien d'autre.

## Grille (0 = raté, 1 = moyen, 2 = bon), par image
| Critère | Question |
|---|---|
| Identité | Reconnaît-on Régis / Sandrine du portrait (crinière, yeux, pelage, mèche) sans hésiter ? |
| Accessoires | Chevalière à la patte droite ; foulard jaune de Sandrine ; rien d'ajouté ? |
| Tenue | La bonne tenue (base aux plans 4-5, « ruine » au 13) sans mélange ? |
| Cadrage | L'échelle demandée est-elle respectée (PR = tête-poitrine, PA = tête-genoux) ? |
| Variété | L'image diffère-t-elle nettement de la précédente (cadrage, angle, placement) tout en gardant le décor cohérent ? |
| Exploitable par Grok | Le visage et la bouche de chaque personnage qui parle sont-ils visibles et nets ? Mains et objets lisibles ? |
| Cinéma | Profondeur (net / flou), lumière du plan, composition qui guide l'œil ? |
| Erreurs | Membres en trop, texte faux, figurant humain, personnage en trop ? |

Conclusion seulement si B fait mieux sur au moins 2 des 3 plans et que l'identité n'est pas moins bonne. Une seule série de 3 images reste un indice, pas une preuve (variabilité de ChatGPT d'une génération à l'autre).

## Champs ajoutés pour le test (copie temporaire, projet non modifié)
Ces valeurs sont des propositions, utilisées seulement pour assembler les prompts B. Elles ne sont pas écrites dans `projets/la-meute-grise/`.

- `regis` · `identite` : « lion massif de 45 ans, immense crinière dorée bouclée en brushing, petits yeux ambrés hautains, mâchoire carrée » · `signature` : ['chevalière en or à la patte droite']
- `sandrine` · `identite` : « louve élancée de 38 ans, pelage gris argenté au ventre crème, grands yeux bleu clair, petite mèche blanche sur le front » · `signature` : ['foulard jaune miel noué au cou']
- lieu `salon_heritier` · `decor_court` : « rideaux dorés et statue de lion à crinière, marbre blanc veiné d'or »
- lieu `rucher` · `decor_court` : « ruches jaunes, bleues et roses, lavande, guirlandes de la fête au loin »
- La tenue « ruine » n'apparaît que dans 1 plan : pas de portrait de tenue (règle : 3 plans ou plus et nettement différente). Le prompt B annonce le changement de tenue et limite la référence au visage.

Longueur des prompts : plan 4 2477 → 2388 caractères, plan 5 2982 → 3239, plan 13 2663 → 2831. Le nouveau prompt n'est pas plus court : il est ordonné, sans contradiction d'orientation, sans décor complet dans les plans serrés, et il ajoute composition, profondeur et continuité.

## Conversation A · ancien système

### Ouverture A
```
Tu vas générer les images d'une vidéo. Toutes les images : format vertical 9:16, même style, mêmes personnages avec EXACTEMENT les mêmes visages, couleurs et accessoires d'une image à l'autre. Aucun sous-titre ni bulle ; le seul texte autorisé est celui que je décris dans le décor (tableau d'affichage, banderole, maillot), écrit sans faute. Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains. Un personnage dit « sur l'écran » est une image vidéo affichée sur l'écran, jamais en vrai dans la pièce.

STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor.

PERSONNAGES DE CET ÉPISODE (looks fixes) :
- Régis, lion de 45 ans, grand et massif, immense crinière dorée bouclée et brillante coiffée comme un brushing, museau large, sourcils épais, petits yeux ambrés hautains, mâchoire carrée, chevalière en or à la patte droite. Tenues : costume trois pièces doré à revers noirs, chemise noire, cravate dorée, pochette brodée d'une crinière / le même costume doré déchiré et taché de boue, cravate desserrée, chemise noire sortie du pantalon, crinière terne et emmêlée pleine de brindilles.
- Sandrine, louve de 38 ans, élancée, pelage gris argenté avec le ventre crème, longues oreilles pointues, grands yeux bleu clair très expressifs, long museau fin à la truffe noire brillante, petite mèche blanche sur le front. Tenues : robe de maison lavande toute simple, gilet gris en laine, foulard jaune miel noué autour du cou, collier fin avec un pendentif en forme de goutte / robe de maison lavande toute simple, gilet gris en laine, foulard jaune miel noué autour du cou, écharpe de portage beige nouée sur la poitrine / robe longue en satin couleur miel doré, épaules couvertes d'une étole crème, collier de petites perles ambrées.
- Lucas nouveau-né, minuscule louveteau tout rond au pelage gris souris uniforme et duveteux, sans aucun poil doré, énormes yeux bleu clair brillants, oreille gauche qui retombe, oreille droite dressée, petite truffe noire, minuscules pattes roses. Tenue : emmailloté dans une couverture blanche en laine douce, tête et pattes avant dégagées.
- Lucas à un an, petit louveteau potelé au pelage gris souris uniforme et duveteux, sans aucun poil doré, énormes yeux bleu clair brillants, oreille gauche qui retombe, oreille droite dressée, petite truffe noire. Tenue : petite salopette jaune miel avec une abeille brodée sur la poche, t-shirt blanc, petit nœud papillon crème.
- Mathieu, ours brun de 40 ans, grand et rond, pelage brun chocolat doux, bonne tête ronde, petits yeux marron rieurs et bienveillants, petites oreilles rondes, barbe un peu plus claire autour du museau. Tenues : salopette en toile beige d'apiculteur sur une chemise à carreaux rouges retroussée, gants d'apiculteur glissés dans la poche / costume crème en lin, chemise blanche ouverte, petite abeille dorée épinglée au revers.

Si leurs portraits ont déjà été générés plus haut dans cette conversation, ou si je joins des images de référence, ce sont ces personnages : reprends exactement ces visages et ces couleurs.
Je vais t'envoyer "Image 1 : …", "Image 2 : …". Pour chaque message, génère uniquement l'image demandée, sans commentaire. Réponds juste OK à ce message.
```
### A4
```
Image 4 : plan rapproché, de la tête à la poitrine, caméra en contre-plongée, en dessous, qui rend le personnage imposant. Décor : grand salon doré d'un manoir, sol en marbre blanc veiné d'or, rideaux dorés, statues de lions à crinière de chaque côté d'une haute porte à double battant, berceau doré à baldaquin garni d'un coussin en forme de crinière, chevalet portant un grand cadre doré vide gravé « L'HÉRITIER », flacons de shampoing doré « CRINIÈRE » en pyramide sur une console. Lumière : lumière naturelle de jour, ombres nettes. Régis, lion de 45 ans, grand et massif, immense crinière dorée bouclée et brillante coiffée comme un brushing, museau large, sourcils épais, petits yeux ambrés hautains, mâchoire carrée, chevalière en or à la patte droite, costume trois pièces doré à revers noirs, chemise noire, cravate dorée, pochette brodée d'une crinière, au centre de l'image : patte encore ouverte en l'air et vide, sourire figé qui commence à se décomposer, regard vers le bas à droite. Derrière lui, le cadre doré vide « L'HÉRITIER » et une statue de lion à crinière ; contre-plongée qui le rend immense et froid. STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor. Qualité : image clé de long-métrage d'animation 3D cartoon haut de gamme, proportions cartoon (tête un peu grosse, grands yeux brillants, sourcils très mobiles), expressions EXAGÉRÉES lisibles en une demi-seconde sur un téléphone, poses dynamiques avec de l'élan, couleurs saturées et chaudes, contre-jour et lumière dorée dramatique, profondeur de champ, décor riche plein de figurants animaux. Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains.  Mêmes personnages, mêmes visages, mêmes couleurs et mêmes accessoires que les portraits de référence et les images précédentes. Format vertical 9:16. Seul texte visible, écrit lisiblement et sans faute dans le décor : « L'HÉRITIER » gravé sur le cadre doré. Aucun sous-titre, aucune bulle, aucun vrai logo.
```
### A5
```
Image 5 : plan américain, de la tête aux genoux, personnage de profil. Décor : grand salon doré d'un manoir, sol en marbre blanc veiné d'or, rideaux dorés, statues de lions à crinière de chaque côté d'une haute porte à double battant, berceau doré à baldaquin garni d'un coussin en forme de crinière, chevalet portant un grand cadre doré vide gravé « L'HÉRITIER », flacons de shampoing doré « CRINIÈRE » en pyramide sur une console. Lumière : lumière naturelle de jour, ombres nettes. Sandrine, louve de 38 ans, élancée, pelage gris argenté avec le ventre crème, longues oreilles pointues, grands yeux bleu clair très expressifs, long museau fin à la truffe noire brillante, petite mèche blanche sur le front, robe de maison lavande toute simple, gilet gris en laine, foulard jaune miel noué autour du cou, collier fin avec un pendentif en forme de goutte, à gauche de l'image : tourne l'épaule pour protéger contre sa poitrine une couverture blanche refermée, aucun bébé visible, regarde le lion droit dans les yeux, menton qui tremble. Régis, lion de 45 ans, grand et massif, immense crinière dorée bouclée et brillante coiffée comme un brushing, museau large, sourcils épais, petits yeux ambrés hautains, mâchoire carrée, chevalière en or à la patte droite, costume trois pièces doré à revers noirs, chemise noire, cravate dorée, pochette brodée d'une crinière, à droite de l'image : de trois quarts, détourne la tête d'elle, se recoiffe la crinière d'une patte, mâchoire serrée. La haute porte à double battant entre les statues de lions est visible au fond, à gauche. La couverture blanche est refermée : on ne voit pas le bébé. STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor. Qualité : image clé de long-métrage d'animation 3D cartoon haut de gamme, proportions cartoon (tête un peu grosse, grands yeux brillants, sourcils très mobiles), expressions EXAGÉRÉES lisibles en une demi-seconde sur un téléphone, poses dynamiques avec de l'élan, couleurs saturées et chaudes, contre-jour et lumière dorée dramatique, profondeur de champ, décor riche plein de figurants animaux. Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains.  Mêmes personnages, mêmes visages, mêmes couleurs et mêmes accessoires que les portraits de référence et les images précédentes. Format vertical 9:16. Seul texte visible, écrit lisiblement et sans faute dans le décor : aucun texte lisible dans ce cadrage. Aucun sous-titre, aucune bulle, aucun vrai logo.
```
### A13
```
Image 13 : plan rapproché, de la tête à la poitrine, personnage de profil. Décor : rangée de ruches peintes en jaune, bleu et rose au bord d'un champ de lavande au crépuscule, haie haute, guirlandes de la fête visibles au loin entre les feuilles, petites abeilles dorées qui volent. Lumière : lumière chaude et rasante de fin d'après-midi, longues ombres. Régis, lion de 45 ans, grand et massif, immense crinière dorée bouclée et brillante coiffée comme un brushing, museau large, sourcils épais, petits yeux ambrés hautains, mâchoire carrée, chevalière en or à la patte droite, le même costume doré déchiré et taché de boue, cravate desserrée, chemise noire sortie du pantalon, crinière terne et emmêlée pleine de brindilles, au centre de l'image : accroupi derrière la haie haute, juste à côté d'une ruche jaune, écarte les feuilles d'une patte et regarde la fête au loin ; visage abîmé, cernes, crinière terne grisonnante et emmêlée ; une bombe d'insecticide rouge tenue basse dans l'autre patte ; à ses pieds, un flacon de shampoing doré vide. À ses pieds, face caméra, un flacon de shampoing doré « CRINIÈRE » barré d'un tampon « FAILLITE » ; la haie à gauche, les ruches colorées à droite tout près de lui ; la bombe rouge tenue basse. STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor. Qualité : image clé de long-métrage d'animation 3D cartoon haut de gamme, proportions cartoon (tête un peu grosse, grands yeux brillants, sourcils très mobiles), expressions EXAGÉRÉES lisibles en une demi-seconde sur un téléphone, poses dynamiques avec de l'élan, couleurs saturées et chaudes, contre-jour et lumière dorée dramatique, profondeur de champ, décor riche plein de figurants animaux. Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains.  Mêmes personnages, mêmes visages, mêmes couleurs et mêmes accessoires que les portraits de référence et les images précédentes. Format vertical 9:16. Seul texte visible, écrit lisiblement et sans faute dans le décor : flacon « CRINIÈRE » barré d'un tampon « FAILLITE » à ses pieds, étiquette rouge « INSECTICIDE » sur la bombe. Aucun sous-titre, aucune bulle, aucun vrai logo.
```
## Conversation B · nouveau système

### Ouverture B
```
Tu vas générer les images d'une vidéo, comme les plans d'un film. Toutes les images : format vertical 9:16, même style. Aucun sous-titre ni bulle ; le seul texte autorisé est celui que je décris dans le décor, écrit sans faute. Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains. Un personnage dit « sur l'écran » est une image vidéo affichée sur l'écran, jamais en vrai dans la pièce.

MÉTHODE POUR CHAQUE IMAGE :
- Identité : les visages, couleurs, tenues et accessoires viennent des portraits joints, jamais réinventés.
- Ce qui persiste d'une image à l'autre reste identique : objets, accessoires, tenues, blessures ou saletés, état du décor, sauf si je décris un changement.
- La composition change à chaque plan : cadrage, angle et placement sont ceux que je donne, pas ceux de l'image précédente. Seule une image « FIN » reprend exactement le plan de son image de début.

STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor.

PERSONNAGES DE CET ÉPISODE (référence jointe entre guillemets) :
- Régis : lion massif de 45 ans, immense crinière dorée bouclée en brushing, petits yeux ambrés hautains, mâchoire carrée. Tenues : costume trois pièces doré à revers noirs, chemise noire, cravate dorée, pochette brodée d'une crinière (« regis.png ») / le même costume doré déchiré et taché de boue, cravate desserrée, chemise noire sortie du pantalon, crinière terne et emmêlée pleine de brindilles (« regis.png »). Toujours visible : chevalière en or à la patte droite.
- Sandrine : louve élancée de 38 ans, pelage gris argenté au ventre crème, grands yeux bleu clair, petite mèche blanche sur le front. Tenues : robe de maison lavande toute simple, gilet gris en laine, foulard jaune miel noué autour du cou, collier fin avec un pendentif en forme de goutte (« sandrine.png ») / robe de maison lavande toute simple, gilet gris en laine, foulard jaune miel noué autour du cou, écharpe de portage beige nouée sur la poitrine (« sandrine.png ») / robe longue en satin couleur miel doré, épaules couvertes d'une étole crème, collier de petites perles ambrées (« sandrine.png »). Toujours visible : foulard jaune miel noué au cou.
- Lucas : nouveau-né, minuscule louveteau tout rond au pelage gris souris uniforme et duveteux, sans aucun poil doré, énormes yeux bleu clair brillants, oreille gauche qui retombe, oreille droite dressée, petite truffe noire, minuscules pattes roses. Tenue : emmailloté dans une couverture blanche en laine douce, tête et pattes avant dégagées (« lucas_bebe.png »).
- Lucas : à un an, petit louveteau potelé au pelage gris souris uniforme et duveteux, sans aucun poil doré, énormes yeux bleu clair brillants, oreille gauche qui retombe, oreille droite dressée, petite truffe noire. Tenue : petite salopette jaune miel avec une abeille brodée sur la poche, t-shirt blanc, petit nœud papillon crème (« lucas.png »).
- Mathieu : ours brun de 40 ans, grand et rond, pelage brun chocolat doux, bonne tête ronde, petits yeux marron rieurs et bienveillants, petites oreilles rondes, barbe un peu plus claire autour du museau. Tenues : salopette en toile beige d'apiculteur sur une chemise à carreaux rouges retroussée, gants d'apiculteur glissés dans la poche (« mathieu.png ») / costume crème en lin, chemise blanche ouverte, petite abeille dorée épinglée au revers (« mathieu.png »).

Je vais t'envoyer "Image 1 : …", "Image 2 : …". Pour chaque message, génère uniquement l'image demandée, sans commentaire. Réponds juste OK à ce message.
```
### B4
```
Image 4 · format vertical 9:16.
CE QU'ON VOIT : Derrière lui, le cadre doré vide « L'HÉRITIER » et une statue de lion à crinière ; contre-plongée qui le rend immense et froid.
PERSONNAGES (identité = portraits de référence joints) :
- Régis (lion massif de 45 ans, immense crinière dorée bouclée en brushing, petits yeux ambrés hautains, mâchoire carrée ; tenue : costume trois pièces doré à revers noirs, chemise noire, cravate dorée, pochette brodée d'une crinière ; référence « regis.png ») au centre de l'image : patte encore ouverte en l'air et vide, sourire figé qui commence à se décomposer, regard vers le bas à droite. Toujours visible : chevalière en or à la patte droite.
COMPOSITION : Plan rapproché, de la tête à la poitrine, caméra en contre-plongée, en dessous, qui rend le personnage imposant. Régis : visage et bouche bien visibles et nets.
PROFONDEUR : visages nets, fond flou.
DÉCOR (derrière, flou) : rideaux dorés et statue de lion à crinière, marbre blanc veiné d'or.
LUMIÈRE (prime sur celle du style) : lumière naturelle de jour, ombres nettes.
STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor.
Rendu : image clé de long-métrage d'animation 3D cartoon haut de gamme, expressions EXAGÉRÉES lisibles en une demi-seconde sur un téléphone, poses avec de l'élan, mise en scène et profondeur de champ de cinéma.
Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains.
CONTINUITÉ : mêmes visages, couleurs, tenues et accessoires que les références ; même décor que l'image précédente, avec les objets et l'état qu'il avait (vu sous un autre point de vue). Composition nouvelle : ne reprends ni le cadrage, ni l'angle, ni le placement des personnages de l'image précédente.
Seul texte visible, écrit lisiblement et sans faute dans le décor : « L'HÉRITIER » gravé sur le cadre doré. Aucun sous-titre, aucune bulle, aucun vrai logo.
```
### B5
```
Image 5 · format vertical 9:16.
CE QU'ON VOIT : La haute porte à double battant entre les statues de lions est visible au fond, à gauche. La couverture blanche est refermée : on ne voit pas le bébé.
PERSONNAGES (identité = portraits de référence joints) :
- Sandrine (louve élancée de 38 ans, pelage gris argenté au ventre crème, grands yeux bleu clair, petite mèche blanche sur le front ; tenue : robe de maison lavande toute simple, gilet gris en laine, foulard jaune miel noué autour du cou, collier fin avec un pendentif en forme de goutte ; référence « sandrine.png ») à gauche de l'image : tourne l'épaule pour protéger contre sa poitrine une couverture blanche refermée, aucun bébé visible, regarde le lion droit dans les yeux, menton qui tremble. Toujours visible : foulard jaune miel noué au cou.
- Régis (lion massif de 45 ans, immense crinière dorée bouclée en brushing, petits yeux ambrés hautains, mâchoire carrée ; tenue : costume trois pièces doré à revers noirs, chemise noire, cravate dorée, pochette brodée d'une crinière ; référence « regis.png ») à droite de l'image : de trois quarts, détourne la tête d'elle, se recoiffe la crinière d'une patte, mâchoire serrée. Toujours visible : chevalière en or à la patte droite.
COMPOSITION : Plan américain, de la tête aux genoux, personnage de profil. L'orientation de chacun est celle de sa ligne ; aucun personnage n'en cache un autre. Sandrine et Régis : visages et bouches bien visibles et nets.
PROFONDEUR : personnages nets, fond légèrement flou qui reste lisible.
DÉCOR : grand salon doré d'un manoir, sol en marbre blanc veiné d'or, rideaux dorés, statues de lions à crinière de chaque côté d'une haute porte à double battant, berceau doré à baldaquin garni d'un coussin en forme de crinière, chevalet portant un grand cadre doré vide gravé « L'HÉRITIER », flacons de shampoing doré « CRINIÈRE » en pyramide sur une console, avec des figurants animaux à l'arrière-plan.
LUMIÈRE (prime sur celle du style) : lumière naturelle de jour, ombres nettes.
STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor.
Rendu : image clé de long-métrage d'animation 3D cartoon haut de gamme, expressions EXAGÉRÉES lisibles en une demi-seconde sur un téléphone, poses avec de l'élan, mise en scène et profondeur de champ de cinéma.
Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains.
CONTINUITÉ : mêmes visages, couleurs, tenues et accessoires que les références ; même décor que l'image précédente, avec les objets et l'état qu'il avait (vu sous un autre point de vue). Composition nouvelle : ne reprends ni le cadrage, ni l'angle, ni le placement des personnages de l'image précédente.
Aucun texte, aucun sous-titre, aucune bulle, aucun logo.
```
### B13
```
Image 13 · format vertical 9:16.
CE QU'ON VOIT : À ses pieds, face caméra, un flacon de shampoing doré « CRINIÈRE » barré d'un tampon « FAILLITE » ; la haie à gauche, les ruches colorées à droite tout près de lui ; la bombe rouge tenue basse.
RAPPEL : je joins à nouveau « regis.png » : reprends exactement ce visage et ces couleurs.
PERSONNAGES (identité = portraits de référence joints) :
- Régis (lion massif de 45 ans, immense crinière dorée bouclée en brushing, petits yeux ambrés hautains, mâchoire carrée ; tenue : le même costume doré déchiré et taché de boue, cravate desserrée, chemise noire sortie du pantalon, crinière terne et emmêlée pleine de brindilles ; référence « regis.png » pour le visage seulement) au centre de l'image : accroupi derrière la haie haute, juste à côté d'une ruche jaune, écarte les feuilles d'une patte et regarde la fête au loin ; visage abîmé, cernes, crinière terne grisonnante et emmêlée ; une bombe d'insecticide rouge tenue basse dans l'autre patte ; à ses pieds, un flacon de shampoing doré vide. Toujours visible : chevalière en or à la patte droite. Changement de tenue depuis l'image 5 : dessine celle-ci, pas celle des images précédentes.
COMPOSITION : Plan rapproché, de la tête à la poitrine, personnage de profil. Régis : visage et bouche bien visibles et nets.
PROFONDEUR : visages nets, fond flou.
DÉCOR (derrière, flou) : ruches jaunes, bleues et roses, lavande, guirlandes de la fête au loin.
LUMIÈRE (prime sur celle du style) : lumière chaude et rasante de fin d'après-midi, longues ombres.
STYLE : Animation 3D cartoon stylisée façon long-métrage d'animation premium (pas photoréaliste) : animaux anthropomorphes aux proportions cartoon, tête un peu grosse, grands yeux brillants et expressifs, sourcils très mobiles, expressions et poses exagérées, fourrure douce stylisée, vêtements stylisés. Couleurs saturées et chaudes, lumière dorée de miel, contre-jours dramatiques. Décors d'une ville fictive et d'une campagne fleurie remplis de figurants animaux, textes et chiffres fictifs lisibles dans le décor.
Rendu : image clé de long-métrage d'animation 3D cartoon haut de gamme, expressions EXAGÉRÉES lisibles en une demi-seconde sur un téléphone, poses avec de l'élan, mise en scène et profondeur de champ de cinéma.
Aucun humain nulle part : tous les personnages et tous les figurants sont des animaux anthropomorphes habillés comme des humains.
CONTINUITÉ : mêmes visages, couleurs, tenues et accessoires que les références. Composition nouvelle : ne reprends ni le cadrage, ni l'angle, ni le placement des personnages de l'image précédente.
Seul texte visible, écrit lisiblement et sans faute dans le décor : flacon « CRINIÈRE » barré d'un tampon « FAILLITE » à ses pieds, étiquette rouge « INSECTICIDE » sur la bombe. Aucun sous-titre, aucune bulle, aucun vrai logo.
```
