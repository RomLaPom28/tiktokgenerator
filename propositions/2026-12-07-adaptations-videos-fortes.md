# Adapter les vidéos qui ont percé — audit, 5 dissections, 3 adaptations (07/12/2026)

Aucun outil créé, aucune analyse lancée : tout vient des fichiers déjà présents (`analyses/`, `bible/`, `corpus/`). Les répliques exactes des vidéos sources sont dans `analyses/<id>/transcript.json` ; ici elles sont résumées avec leur timecode.

---

## 1. Audit : ce que la bibliothèque sait vraiment faire

### Les chiffres réels

| Question | Réponse | Détail |
|---|---|---|
| Vidéos dans `analyses/` | **79** | 82 entrées = 79 dossiers vidéo + `blue-lock/` + 2 fichiers .md. Dont une trilogie (3 parties) et une série PSG (4 parties). |
| Analysées depuis le contenu audiovisuel (téléchargement, transcription, découpage des plans) | **75** | Les 4 parties PSG ont été lues sur des captures (planches + sous-titres), sans audio. |
| Transcription | **75 automatiques (Whisper), 0 relue** | Phrases timecodées, mais **aucune ne dit qui parle**. Erreurs visibles : « lierre » pour « lycée », « affouché », « suyez ». 72 ont au moins 8 phrases ; 3 vidéos quasi muettes. |
| Analyse narrative détaillée | **5** | 4 dissections complètes (trilogie « ouvrier honnête » + « Kiwi ») et 1 fiche v2 (cine_fruit1, 10 000 caractères). **58 fiches font moins de 800 caractères** : 4 lignes télégraphiques. |
| Hooks identifiés précisément | **≈ 5 vérifiés** | 75 fiches ont une ligne « Accroche », 44 citent des mots, mais seules les 5 analyses détaillées ont été relues sur la vidéo. |
| Dialogues attribués + timecodes exploitables | **4** | Les 4 dissections (répliques attribuées à un personnage). Pour les 71 autres, il faut deviner qui parle (je l'ai fait ci-dessous à l'aide des planches). |
| Mécaniques | **15 mécaniques distinctes, pas 241** | 193 étiquettes posées sur 72 vidéos. Le chiffre 241 ne correspond à aucun fichier. 12 « récurrentes », 3 « à tester », **0 « fortement documentée »**. |
| Mécaniques issues d'observations vérifiées | **17 étiquettes sur 193 (9 %)** | Seules celles-là ont une preuve et un timecode. Les 176 autres ont été **rétro-codées depuis les fiches v1, « sans revoir la vidéo »** (68 fichiers sur 72). |
| Hypothèses / interprétations | **176 étiquettes (91 %)** | Elles sont plausibles, mais ce sont des interprétations de résumés de 4 lignes. |
| Doublons ou trop vagues | **5 sur 15** | `humiliation_injuste` et `renversement_statut` sont codées ensemble 12 fois (même scène lue deux fois). `regle_du_monde` (variante chiffre_social) recoupe `chiffre_ecran` (déjà signalé dans la bible). `style_muet` n'a aucune variante. `temoin_reaction` et `compilation_film` reposent sur 1 seule vidéo. `suite_partie_n` décrit un format, pas une mécanique. |

### Exemple de fiche fausse
La fiche de la vidéo du QI (7689486330698517793) parle d'un « grand frère » qui triche. La planche montre **un père adulte** devant deux berceaux. Les fiches v1 ne sont donc pas fiables sur les rôles.

### Les performances sont-elles bien associées ?
- **Vues présentes** dans `meta.json` : 76 sur 79. Les 3 parties onlyfrubidi n'en ont pas (elles sont pourtant dans le corpus). Les 4 parties PSG portent « 200 000 », une approximation donnée de mémoire.
- **Classement relatif réel** (`corpus.py classer`, médiane du compte entier) : **63 fortes, 2 intermédiaires, 0 faible**, 10 non évaluables, 4 hors corpus.
- **Conséquence : la bibliothèque n'a étudié que des gagnants.** Elle ne peut pas dire ce qui distingue une vidéo forte d'une faible, puisqu'elle n'a aucune faible.
- **Erreur de calcul dans `dossier_editorial.md`** : les « ×N son compte » sont calculés contre la médiane des 5 vidéos analysées du compte (déjà toutes dans son top), pas contre la médiane du compte. Exemple : sans_pepin 7696553790274686241 est noté « ×2,94 », alors qu'il fait **×25** la médiane réelle de son compte. `MECANIQUES.md` l'avoue : « Médiane de compte réelle connue pour 0 compte(s) ». Les « effets sur les vues » des mécaniques comparent donc des gagnants entre eux.

### Ce que la bibliothèque sait faire
- **Bien** : retrouver vite les vidéos qui ont percé et leurs transcriptions timecodées. Nommer une quinzaine de ressorts récurrents du genre (ironie dramatique, injustice, coupure avant la révélation…). Fournir 5 modèles disséqués à fond.
- **Mal** : dire qui dit quoi, sans relecture. Dire pourquoi une vidéo marche mieux qu'une autre (aucun contre-exemple). Garantir qu'une mécanique « marche » : tout reste corrélation, sur 9 % de codage vérifié.
- **Donc, pour la nouvelle stratégie** : partir d'une transcription + planche et refaire la dissection à la main (comme ci-dessous) vaut plus que les étiquettes de la bible. C'est ce que fait `/copier` : la bonne méthode existe déjà.

---

## 2. Les 5 vidéos retenues

Critères : performance relative au compte (corpus, médiane réelle), histoire comprise en 5 s, hook fort, dialogue porteur, fin qui relance. J'ai écarté deux modèles **déjà adaptés** (« Concours », ×199 → `concours-de-la-frappe` ; « Ouvrier honnête », ×69 → `bagagiste-honnete`) et la mariée gonflée (×174 : ressort corporel non transposable au foot).

| # | Vidéo | Compte | Vues | × médiane du compte | Durée | Moteur |
|---|---|---|---|---|---|---|
| 1 | 7633384322225016087 « La framboise » | 7vizory7 | 13,7 M | **×180** | 62 s | Le méchant avoue son secret au spectateur, accuse l'innocente et fait chanter sa famille |
| 2 | 7682147381017611552 « Kiwi avait honte de Fraise » | une.histoire.ia2 | 22,9 M | **×82** | 74 s | Fausse gentillesse qui sabote, découverte par un téléphone, promesse de revanche |
| 3 | 7689486330698517793 « Le QI sur le front » | fruitwist.tv | 2,4 M | **×44** | 67 s | Règle du monde visible, tricherie sur le chiffre, favoritisme, test qui révèle le vrai chiffre |
| 4 | 7700600747846749472 « Le nouveau et le caïd » | clip.drama.ia | 2,9 M | **×39** | 78 s | Affront public, répliques sèches, force cachée en un geste ; record d'engagement (17 % likes, 0,42 % com.) |
| 5 | 7707350401875594529 « La combinaison » | squishh92 | 3,2 M | **×98** | 62 s | Test amoureux déguisé, double retournement : le gentil était le menteur |

Ce ne sont pas les plus vues en absolu : la 3 et la 4 font 2-3 M, mais 40 fois leur compte.

---

## 3. Dissections

### 3.1 « La framboise » (×180)
- **Hook (0-3,7 s)** : un homme-orange se regarde dans le miroir de la salle de bain et décolle le masque d'orange de son visage : dessous, une framboise. En voix, il dit que personne ne le saura jamais. Le spectateur reçoit le secret avant tout le monde.
- **Conflit initial (3,7 s)** : à la maternité, sa femme-fraise tient un bébé framboise. Il fait le « calcul » à voix haute (orange + fraise ≠ framboise) et l'accuse de l'avoir trompé. C'est faux, et nous le savons.
- **Personnages** : le mari (menteur, manipulateur), la femme (innocente, en larmes), le médecin (porte la preuve), les parents de la femme (riches, naïfs).
- **Déroulement** : 13 s, le test de paternité dit qu'il est bien le père → 17-28 s, il refuse la preuve (« un vieux papier ») et répète le calcul → 30 s, il l'humilie en public, dans la rue → 37 s, il exige d'appeler les parents et menace de partir → 46 s, il pose son prix (l'entreprise familiale + la moitié de leur salaire à vie) ; les parents cèdent → 51 s, seul au miroir, il se moque de leur naïveté → 57 s, la femme est derrière lui, téléphone levé : elle a tout entendu.
- **Répliques clés** (`transcript.json`) : le secret au miroir (0 s) ; le calcul de génétique (3,7 s, répété à 24,5 s) ; le refus de la preuve (20,8 s) ; le prix du chantage (46,2 s) ; « j'ai tout entendu » (57,1 s).
- **Mécanismes émotionnels** : ironie dramatique totale (on sait dès 0 s) ; injustice contre une innocente ; colère qui monte à chaque refus de la vérité ; satisfaction finale du piège retourné.
- **Retournements** : 1 seul, à la fin (le menteur est pris). Le test ADN n'en est pas un : il confirme ce qu'on sait, et le menteur passe en force.
- **Structure** : secret → accusation → preuve ignorée → escalade (public, famille, argent) → triomphe solitaire → pris au piège. 8 plans, 62 s.
- **Fin** : coupure sur « tu vas t'expliquer devant mes parents » → partie 2 (4,9 M).
- **Pourquoi ça marche (hypothèses)** : blague de génétique comprise en 1 s ; on déteste le menteur dès la première image ; chaque scène monte d'un cran (couple → public → argent) ; la fin récompense l'attente.

### 3.2 « Kiwi avait honte de Fraise » (×82, dissection complète dans `analyses/7682147381017611552/dissection.md`)
- **Hook (0 s)** : elle veut faire du sport ; il l'en dissuade avec des compliments exagérés. Gentillesse louche.
- **Conflit (8 s)** : on le voit se moquer d'elle avec ses potes. Le spectateur sait, elle non.
- **Personnages** : elle (héroïne fragile), lui (bodybuilder, faux gentil), 2 potes témoins.
- **Déroulement** : 19 s, il lui refuse une bouchée de son assiette tout en répétant qu'elle est parfaite (geste mesquin concret) → 26 s, il oublie son téléphone, elle lit le groupe → 40 s, confrontation : il assume → 49 s, aveu-choc de 3 mots → 53-74 s, montage de transformation en voix off → « l'heure de ma revanche ».
- **Mécanismes** : ironie dramatique, méchant détestable par un petit geste, preuve lisible à l'écran, réplique-choc courte, bascule positive.
- **Retournement** : l'objet-preuve (téléphone) fait passer l'information de notre côté au sien.
- **Fin** : promesse de revanche, pas encore tenue → parties 2, 3 et 4 (8,2 M, 2,7 M, 5,7 M).
- **Pourquoi** : on attend la revanche ; la colère contre le faux gentil fait commenter. Faiblesse : thème maigreur, sensible sur TikTok.

### 3.3 « Le QI sur le front » (×44)
- **Hook (0,3 s)** : un adulte découvre que le bébé affiche un QI plus haut que celui qu'il préfère. Le chiffre est **collé sur le front** : on comprend la règle du monde sans explication.
- **Conflit (6 s)** : il échange les étiquettes : le génie devient « 20 », le favori devient « 40 ».
- **Personnages** (rôles déduits de la planche, la transcription n'attribue rien) : le père tricheur, une seconde voix d'adulte qui défend l'égalité, deux bébés, un professeur-ananas (« 5000 QI » sur le front).
- **Déroulement** : 13 s, il couvre le faux « 40 » d'affection → 17 s, l'autre adulte jure qu'aucun chiffre ne décidera → 25 s, le favori va dans l'école privée, l'autre « ailleurs » → 37 s, refus : les deux iront dans la même école → 44 s, examen, le score fixe le rang → 59 s, le professeur voit que le « 20 » a tout juste, dénonce une triche et révèle le vrai chiffre : 167.
- **Mécanismes** : règle du monde visible, injustice contre un enfant, hypocrisie (« je vous aime pareil »), épreuve officielle, chiffre géant au payoff.
- **Retournement** : la révélation finale du vrai chiffre, publique.
- **Structure** : seulement 2 plans de 30 s (voix sur image fixe). Toute la force est dans l'idée.
- **Fin** : révélation, mais le tricheur n'est pas encore démasqué → partie 2.
- **Pourquoi** : on comprend tout en 3 s, l'injustice est chiffrée, la fin donne le chiffre qu'on attend.

### 3.4 « Le nouveau et le caïd » (×39, engagement record)
- **Hook (0-6 s)** : cantine silencieuse, le caïd marche vers le nouveau. Première réplique à 6 s : le silence est le hook.
- **Conflit** : le nouveau est assis à « sa » place.
- **Personnages** : le caïd, le nouveau (calme, insolent), la foule d'élèves (témoins), un larbin.
- **Déroulement** : 12 s, répartie sèche → 15-19 s, témoins choqués → 23 s, menace → 31 s, deuxième pique → 37-46 s, le caïd frappe ; le nouveau bloque d'un doigt → 52 s, foule sidérée → 60 s, le caïd sauve la face → 66 s, pique finale → 71 s, il ordonne de le suivre.
- **Mécanismes** : renversement du rapport de force, répliques courtes et drôles, témoins qui valident, geste impossible.
- **Fin** : « je veux savoir qui il est » → mystère, partie 2.
- **Pourquoi** : plaisir de voir le fort humilié sans effort ; 24 plans de 3 s.
- **Non adapté** : la force cachée est déjà le moteur du Bunker, du Concours de la frappe et du Club à 100 €.

### 3.5 « La combinaison » (×98)
- **Hook (0 s)** : une mannequin fait croire à son fiancé qu'elle pèse 150 kg, pour tester son amour.
- **Conflit** : la belle-famille l'humilie ; lui la défend.
- **Déroulement** : 6-24 s, moqueries du frère et de la mère, il la défend → 27 s, elle croit au vrai amour et veut arrêter le test → 35-44 s, essayage, « ce soir j'enlève tout » → 49 s, lui, à son frère : il est là pour l'argent du père et partira après le mariage.
- **Mécanismes** : test amoureux, humiliation, faux héros, double retournement (le spectateur est piégé avec elle).
- **Fin** : la révélation du menteur, elle ne la connaît pas encore.
- **Non adapté** : le test amoureux est « saturé » dans nos règles (2 concepts max) et déjà utilisé dans `faux-joueur-district`.

---

## 4-5. Les 3 adaptations retenues

### Adaptation A — « Le fils rayé » (modèle : La framboise, ×180)

**A. Construction de l'original** : secret avoué au miroir à 0 s → accusation fausse par la logique « génétique » → preuve officielle ignorée → humiliation publique → chantage à la famille riche → triomphe seul au miroir → pris en flagrant délit.

**B. Nouvelle histoire** : Bruno, tigre, buteur vedette de l'AS Savane, cache depuis dix ans ses rayures sous une teinture de lion. Il a épousé Chloé, lionne, fille du président du club. Leur fils naît **rayé**. Pour que personne ne remonte à lui, Bruno accuse Chloé de l'avoir trompé, refuse le test du médecin du club, l'humilie devant les supporters au centre d'entraînement, puis menace de partir et de tout raconter à la presse si le président ne lui cède pas la moitié du club et le brassard à vie. Le président signe. Seul au miroir du vestiaire, éponge à la main, Bruno savoure. Derrière lui, Chloé filme.

**C. Conservé / transformé**

| Élément | Original | Adaptation |
|---|---|---|
| Hook | secret avoué au miroir, masque qui tombe | **conservé** : secret au miroir, teinture à moitié lavée |
| Logique comprise en 1 s | orange + fraise ≠ framboise | **conservé** : lion + lionne ≠ petit rayé |
| Conflit central | le menteur accuse l'innocente | **conservé** |
| Preuve ignorée | test de paternité | **conservé**, transformé : test du médecin du club |
| Escalade | rue → parents → argent | **conservé** : supporters → président → parts du club |
| Enjeu | entreprise familiale + salaire | **transformé** : moitié du club + brassard à vie |
| Fin | « j'ai tout entendu » | **transformé** : elle a tout **filmé** (preuve pour la partie 2) |
| Univers | couple de fruits, appartement | **transformé** : club de foot, maternité, centre d'entraînement, bureau du président, vestiaire |
| Personnages, répliques | — | **tous nouveaux** |

**D. Hook exact** (0 s, vestiaire, Bruno au miroir, une moitié du visage encore teinte, l'autre rayée) :
> « Dix ans de teinture… et tout le club croit encore que je suis un lion. »

**E. Découpage (64 s, 9 plans)**

| Plan | Durée | Lieu | Action / dialogue |
|---|---|---|---|
| 1 | 6 s | Vestiaire, miroir | Hook. Il repasse l'éponge sur ses rayures. |
| 2 | 6 s | Maternité | Bruno : « Je suis un lion, tu es une lionne. Alors pourquoi mon fils a des rayures ? » Chloé : « Je te jure qu'il est de toi. » |
| 3 | 10 s | Infirmerie du club | Le médecin (hibou) : « Le test est formel, Bruno, c'est votre fils. » Bruno : « Ton labo est payé par son père. Je n'y crois pas une seconde. » Image de fin : il déchire la feuille. |
| 4 | 6 s | Infirmerie | Chloé : « Qu'est-ce que je dois faire pour que tu me croies ? » Bruno : « Un lion et une lionne, ça ne fait pas un zèbre. » |
| 5 | 10 s | Centre d'entraînement, supporters derrière la grille | Bruno, montrant le bébé : « Regardez bien. Ma femme m'a trahi, et vous le saurez tous. » Les supporters chuchotent ; Chloé baisse la tête. |
| 6 | 6 s | Bureau du président (trophées) | Bruno : « Je pars ce soir, et la presse saura tout. » Le président (vieux lion) : « Pense au titre, pense à ton fils… » |
| 7 | 10 s | Bureau | Bruno : « Je reste. Contre la moitié du club et le brassard à vie. » La mère de Chloé : « Signe, Gérard. Pour notre fille. » Image de fin : le stylo sur le contrat, « 50 % » en gros dans le décor. |
| 8 | 6 s | Vestiaire, miroir | Bruno, seul, frotte sa teinture : « Ils ont signé sans lire. Dans un an, le stade portera mon nom. » |
| 9 | 6 s | Vestiaire | Chloé dans l'encadrement, téléphone levé : « J'ai tout filmé, Bruno. Rayure par rayure. Demain, tu expliques ça à mon père. » Coupure. |

Commentaire épinglé : « Elle montre la vidéo au président 📱 / Elle le fait tomber devant tout le stade 🏟️ ».

---

### Adaptation B — « La note sur le front » (modèle : Le QI sur le front, ×44)

**A. Construction de l'original** : règle du monde visible (chiffre sur le front) → un adulte échange les chiffres par favoritisme → hypocrisie « je vous aime pareil » → l'autre adulte impose l'égalité → épreuve officielle qui fixe le rang → l'examinateur découvre la triche et révèle le vrai chiffre.

**B. Nouvelle histoire** : Dans ce monde, chaque enfant porte dès la naissance sa **note de footballeur** (0 à 99) sur un badge collé au front. Thierry, ours, ancien pro raté, vit avec Manon, renarde. Il a un fils, Hugo (ourson, badge « 41 ») ; elle a un fils, Nathan (renardeau, badge « 94 »). Le matin de la détection au centre de formation, Thierry échange les badges : son fils devient 94, Nathan devient 41. Il jure qu'il les aime pareil, puis veut inscrire Hugo seul. Manon impose que les deux passent la détection. Sur le terrain, le « 41 » réussit tout ; le recruteur gratte le badge.

**C. Conservé / transformé**

| Élément | Original | Adaptation |
|---|---|---|
| Règle du monde | QI sur le front | **conservé**, transformé : note de footballeur sur le front |
| Tricherie | échange des étiquettes | **conservé** |
| Mobile | préférer l'enfant « supérieur » | **transformé** : un père qui favorise **son** fils contre le fils de sa compagne (injustice plus forte) |
| Hypocrisie | « je vous aime pareil » | **conservé**, autres mots |
| Contre-pouvoir | une voix impose la même école | **conservé** : Manon impose la même détection |
| Épreuve | examen en classe | **transformé** : détection au centre de formation |
| Payoff | vrai chiffre révélé (167) | **conservé** : vrai badge révélé (94), en gros |
| Fin | révélation, tricheur pas encore démasqué | **renforcé** : le badge d'Hugo tombe aussi, Manon se tourne vers Thierry |
| Réalisation | 2 plans de 30 s | **transformé** : 9 plans de 6-10 s (notre format) |

**D. Hook exact** (0 s, chambre des enfants au petit matin, Thierry penché sur Nathan endormi, badge « 94 » bien visible) :
> « 94 ?! Le fils de Manon a 94… et le mien a 41. »

**E. Découpage (66 s, 9 plans)**

| Plan | Durée | Lieu | Action / dialogue |
|---|---|---|---|
| 1 | 6 s | Chambre des enfants | Hook. Thierry regarde les deux badges. |
| 2 | 10 s | Chambre | Thierry, à voix basse : « Si le recruteur voit ça, c'est lui qui entre au centre. Pas mon fils. » Il décolle les deux badges. Image de fin : Hugo porte « 94 », Nathan « 41 ». |
| 3 | 6 s | Cuisine | Manon : « Les notes, je m'en fiche. Ce sont nos deux garçons. » Thierry, sourire forcé : « Moi aussi. Je les aime pareil. » |
| 4 | 10 s | Cuisine | Thierry : « Je n'inscris que le 94 à la détection. Le 41 ira au club du quartier. » Manon : « Non. Les deux y vont. Ensemble. » |
| 5 | 6 s | Bord du terrain du centre de formation | Le recruteur (aigle, badge « 99 ») : « Un test. Une note. Et la note décide qui reste. » |
| 6 | 10 s | Terrain | Nathan (« 41 ») dribble trois plots et frappe ; Hugo (« 94 ») rate son contrôle. Les autres parents murmurent. |
| 7 | 6 s | Terrain | Le recruteur : « Un 41 ne fait pas ça. Quelqu'un a touché à son badge. » |
| 8 | 6 s | Terrain | Il retire le badge de Nathan : dessous, « 94 » gravé. Image de fin : « 94 » géant. |
| 9 | 6 s | Bord du terrain | Manon, lentement vers Thierry : « Thierry… qui a collé ces badges ce matin ? » Coupure. |

Commentaire épinglé : « Manon le quitte 💔 / Nathan lui pardonne ⚽ ».

---

### Adaptation C — « Ne change rien » (modèle : Kiwi avait honte de Fraise, ×82)

**A. Construction de l'original** : héros qui veut progresser → faux ami qui l'en dissuade par des compliments → on voit le faux ami se moquer en groupe (ironie dramatique à 8 s) → geste mesquin concret → téléphone oublié, preuve lisible → confrontation et aveu-choc court → transformation en voix off → promesse de revanche.

**B. Nouvelle histoire** : Lucas, lapin, 17 ans, ailier remplaçant au centre de formation, veut rester s'entraîner le soir. Maxime, renard, son meilleur ami et titulaire **au même poste**, l'en dissuade : « t'es déjà le meilleur, ne change rien ». Dans le vestiaire, Maxime montre aux autres une vidéo de Lucas qui rate un contrôle : tant que Lucas se croit prêt, il ne travaille pas, et la place reste à Maxime. Lucas tombe sur le téléphone oublié.

**C. Conservé / transformé**

| Élément | Original | Adaptation |
|---|---|---|
| Désir du héros | faire du sport | **conservé**, transformé : s'entraîner pour devenir titulaire |
| Faux gentil | le copain | **transformé** : le meilleur ami, rival au même poste (mobile plus clair) |
| Ironie dramatique à 8 s | moquerie entre potes | **conservé** |
| Geste mesquin | refuse une bouchée | **transformé** : refuse de prêter ses crampons pour la séance sous la pluie |
| Preuve | téléphone oublié | **conservé**, avec un compteur « 38 😂 » à l'écran (amélioration de la dissection) |
| Aveu-choc court | 3 mots | **conservé**, autres mots |
| Défaut visé | le corps (sujet sensible) | **transformé** : le niveau de foot (sans risque de modération) |
| Dernier tiers | voix off sans méchant | **amélioré** : le méchant revient (« il tiendra trois jours ») |
| Fin | promesse de revanche | **conservé**, chiffrée : la feuille de match de samedi |

**D. Hook exact** (0 s, terrain du centre au crépuscule, Lucas ballon sous le bras, Maxime le tire par l'épaule) :
> Lucas : « Je reste une heure de plus. Samedi, je veux être titulaire. »
> Maxime : « Arrête, t'es déjà le meilleur ailier du centre. Ne change rien. »

**E. Découpage (70 s, 10 plans)**

| Plan | Durée | Lieu | Action / dialogue |
|---|---|---|---|
| 1 | 6 s | Terrain au crépuscule | Hook. |
| 2 | 10 s | Vestiaire | Maxime montre son téléphone à Théo (castor) et Enzo (hérisson) : « Regardez-le rater ça. Et il se croit rapide. » Théo : « Plus lent que le minibus du club ! » Maxime : « Tant qu'il se croit prêt, il ne bosse pas. Et le 11 reste à moi. » |
| 3 | 6 s | Cantine du centre | Lucas : « Tu me prêtes tes crampons vissés pour la séance sous la pluie ? » Maxime : « Non, j'en ai besoin. Mais t'inquiète, t'es parfait comme ça. » |
| 4 | 6 s | Banc du vestiaire | Le téléphone de Maxime oublié, écran allumé. Lucas le prend. |
| 5 | 10 s | Banc | Écran lisible : groupe « Les titulaires », sa vidéo, « 38 😂 ». Lucas : « Toute l'équipe rit de moi. Et lui me dit de ne rien changer. » Image de fin : gros plan sur « 38 😂 ». |
| 6 | 6 s | Couloir | Lucas : « C'est quoi, cette vidéo ? » Maxime : « Rends ça. Sois lucide, t'es pas au niveau. » |
| 7 | 6 s | Couloir | Lucas : « Tu disais que j'étais le meilleur. » Maxime : « Et t'y as cru ? » Il reprend son téléphone et part. |
| 8 | 10 s | Terrain sous la pluie, 6 h du matin | Lucas sprinte seul. Voix off : « Il voulait que je reste le même. D'accord. Je vais changer, mais pas pour lui. » |
| 9 | 6 s | Fenêtre du vestiaire | Maxime, à Théo, en regardant Lucas courir : « Il tiendra trois jours. » |
| 10 | 6 s | Panneau d'affichage, feuille de match | Lucas pose le doigt sur le « 11 – Maxime » : « Samedi, ce numéro, il sera à moi. » Coupure. |

Commentaire épinglé : « Lucas prend sa place samedi 🔥 / Maxime le sabote encore 😈 ».

---

## 6. Ma sélection : les 3 à produire, dans l'ordre

1. **« Le fils rayé »** : modèle le plus fort (×180), logique comprise en 1 s, nouveau moteur pour nous (le menteur qu'on voit mentir), suite évidente.
2. **« La note sur le front »** : règle du monde idéale pour le foot (la note de jeu vidéo que tout le monde connaît), chiffre géant au payoff, injustice familiale.
3. **« Ne change rien »** : le modèle à 22,9 M vues, transposé sans le thème sensible ; ouvre une série de revanche.

Moteurs différents (secret + chantage / tricherie + injustice / trahison + revanche) et différents de nos projets existants (force cachée, outsider).

**Après validation** : pour chaque épisode, workflow habituel (`/copier` sur la vidéo source pour fixer l'histoire réplique par réplique → personnages, décors, plans, prompts ChatGPT + Grok → `verifier.py` → Script Doctor → `pack.py`). Les répliques ci-dessus sont des propositions : le vérificateur de ressemblance (70 %) passera dessus.

**Points à confirmer** :
- Les rôles du QI et de la framboise sont déduits des planches et de la partie 2 (aucune transcription n'attribue les répliques).
- « Le fils rayé » touche à l'accusation d'infidélité et au chantage : ton à garder cartoon, sans violence.
