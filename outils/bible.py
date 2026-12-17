"""Charge un projet (projets/<id>) et assemble les prompts ChatGPT / Grok à partir des codes d'un épisode.

Projet = projet.json (type unique|serie), personnages.json, lieux.json, saison.json (série), episodes/.
Commun à tous les projets (bible/) : realisation.json, conformite.json, univers.json.
L'univers (qui peuple le monde : animaux, humains, créatures, objets, mixte ; et le rendu : 3D cartoon, squishy, 2D,
réaliste…) se choisit par projet dans personnages.json "univers" ; sans ce bloc, défaut de bible/univers.json.

Les descriptions des personnages (ADN, tenue, voix) et des lieux sont recopiées MOT POUR MOT
depuis la bible : c'est ce qui garde les personnages identiques d'un plan et d'un épisode à l'autre.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import BIBLE, PROJETS, dialogues, image_plan, lire_json  # noqa: E402


class Bible:
    def __init__(self, projet):
        d = PROJETS / projet
        if not (d / "projet.json").exists():
            dispo = ", ".join(sorted(x.name for x in PROJETS.iterdir() if x.is_dir())) if PROJETS.exists() else "aucun"
            raise SystemExit(f"Projet inconnu : {projet} (projets : {dispo})")
        self.id = projet
        self.dossier = d
        self.episodes = d / "episodes"
        self.projet = lire_json(d / "projet.json")
        self.serie = self.projet.get("type") == "serie"
        p = lire_json(d / "personnages.json")
        self.style = p["style"]
        self.persos = {x["id"]: x for x in p["personnages"]}
        self.ordre = [x["id"] for x in p["personnages"]]
        self.lieux = {x["id"]: x for x in lire_json(d / "lieux.json")["lieux"]}
        f = d / "saison.json"
        self.saison = lire_json(f) if f.exists() else {"fils": []}
        self.real = lire_json(BIBLE / "realisation.json")
        f = BIBLE / "conformite.json"
        self.conf = lire_json(f) if f.exists() else {"rouge": {}, "orange": [], "max_orange": 2, "appats_interdits": []}
        self.univers, self.univers_erreurs = _univers(p.get("univers") or {})

    def nom(self, pid):
        return self.persos[pid]["nom"]

    def tenue(self, pid, t):
        return self.persos[pid]["tenues"].get(t or "base", self.persos[pid]["tenues"]["base"])


def _phrase(s):
    s = (s or "").strip()
    return s[0].upper() + s[1:] if s else s


# Règles d'image du clip Grok. L'audio a son propre bloc (prompt_grok) : voix, ordre de parole, silence des autres.
REGLES_GROK = ("RÈGLES IMAGE : on reste DANS l'image jointe, plan unique sans coupe : même décor, mêmes personnages à la "
               "même place, mêmes couleurs. Aucun nouveau personnage, aucun nouvel objet, aucun texte n'apparaît. Gestes "
               "simples et lents, {jeu}. Aucune déformation du visage ni des mains, aucun sous-titre.")

# Caméras que Grok tient sans inventer de décor ni de personnage (les coups de fouet se font au montage).
CAMERAS_GROK = {"fixe", "travelling_avant", "travelling_lateral", "panoramique", "zoom_dramatique", "crash_zoom",
                "ralenti", "secousse", "choc", "epaule"}

PLACES = {"gauche": "à gauche de l'image", "droite": "à droite de l'image", "centre": "au centre de l'image",
          "premier_plan": "au premier plan, de dos, flou", "fond": "à l'arrière-plan",
          "ecran": "affiché en vidéo sur l'écran (il n'est PAS physiquement dans la pièce)"}

def _univers(u):
    """Préréglages de bible/univers.json fusionnés avec le bloc "univers" du projet → (textes, erreurs)."""
    f = BIBLE / "univers.json"
    ref = lire_json(f) if f.exists() else {}
    d = ref.get("defaut", {})
    erreurs = []
    out = {}
    for cle, table in (("casting", "castings"), ("rendu", "rendus")):
        choix = u.get(cle) or d.get(cle)
        dispo = ref.get(table, {})
        if choix not in dispo:
            erreurs.append(f"{cle} « {choix} » inconnu (choix : {', '.join(dispo)})")
            choix = d.get(cle)
        out[cle] = choix
        out.update(dispo.get(choix, {}) if cle == "rendu" else {"regle": dispo.get(choix, {}).get("regle", ""),
                                                                "figurants": dispo.get(choix, {}).get("figurants", "figurants")})
    for k in ("regle", "figurants"):  # précisions propres au projet
        if u.get(k):
            out[k] = u[k]
    return out, erreurs


def nature(x):
    """Ce qu'est le personnage (« guépard », « femme de 45 ans », « dragon ») : champ nature, sinon l'ancien champ animal."""
    return x.get("nature") or x.get("animal") or ""


def qualite_image(b):
    return b.univers.get("image", "").replace("{figurants}", b.univers.get("figurants", "figurants"))


def regles_grok(b):
    return REGLES_GROK.replace("{jeu}", b.univers.get("jeu", "expressions du visage exagérées"))


def _place(p):
    pl = p.get("place")
    return PLACES.get(pl, pl) if pl else ""


def _etiquette(b, p):
    """Comment Grok reconnaît un personnage : son apparence + sa place dans l'image (Grok ne connaît pas les prénoms).
    Champ `etiquette` de personnages.json (ex. « le renard roux »), sinon sa nature."""
    x = b.persos[p["id"]]
    e = x.get("etiquette") or f"le personnage {nature(x)}"
    pl = _place(p)
    return f"{e} {pl}" if pl else e


def _texte(plan, b=None):
    reels = bool(b and b.projet.get("maillots_reels"))  # projet.json : vrais logos (maillots, écussons, marques) validés par l'utilisateur
    logos = ("seuls vrais logos autorisés : ceux décrits ci-dessus (personnages, tenues, décor)." if reels
             else "aucun vrai logo.")
    if plan.get("texte_decor"):
        return (f"Seul texte visible, écrit lisiblement et sans faute dans le décor : {plan['texte_decor']}. "
                f"Aucun sous-titre, aucune bulle, {logos}")
    return f"Aucun texte, aucun sous-titre, aucune bulle, {logos if reels else 'aucun logo.'}"


def _persos(b, persos):
    return [f"{b.persos[p['id']]['adn']}, {b.tenue(p['id'], p.get('tenue'))}" + (f", {_place(p)}" if p.get("place") else "")
            + f" : {p['jeu']}." for p in persos]


def absents(b, ep):
    """Personnages déjà vus dans la série mais absents de cet épisode : on interdit de les dessiner
    (sinon ChatGPT les ressort de la conversation précédente, ex. le lion éliminé)."""
    if not ep:
        return ""
    ici = {p["id"] for pl in ep["plans"] for p in pl["persos"] + (pl.get("fin") or {}).get("persos", [])}
    vus = [x for x in b.persos.values() if x["id"] not in ici and int(x.get("arrive", 99)) < int(ep.get("numero", 1))]
    if not vus:
        return ""
    return ("Ces personnages ne sont PAS dans cet épisode, ne les dessine jamais, même en figurant : "
            + ", ".join(x.get("etiquette") or nature(x) for x in vus) + ".")


def v5(ep):
    """Épisode écrit pour le prompt image structuré (controle 5). Les autres gardent leurs prompts mot pour mot."""
    return bool(ep) and (ep.get("controle") or 0) >= 5


def prompt_image(b, plan, fin=False, ep=None):
    """Image de début du plan (ou image de fin si fin=True et plan['fin'] existe)."""
    if v5(ep):
        return prompt_image_v5(b, plan, fin, ep)
    r = b.real
    lieu = b.lieux[plan["lieu"]]
    img = image_plan(plan, fin)
    titre = f"Image {plan['n']}{' FIN (dernière image du plan, quelques secondes plus tard)' if fin else ''}"
    morceaux = [
        f"{titre} : {r['cadrages'][img['cadrage']]}, {r['angles'][img['angle']]}.",
        f"Décor : {lieu['desc']}.",
        f"Lumière : {r['lumieres'][plan['lumiere']]}.",
        *_persos(b, img["persos"]),
    ]
    focus = (plan.get("fin") or {}).get("focus") if fin else plan.get("focus")
    if focus:  # controle 4 : ce que le spectateur doit regarder (net, lisible, au bon endroit du cadre)
        morceaux.append(f"Sujet principal, net et bien lisible : {_sans_prenoms(b, focus).rstrip('.')}.")
    if img["detail_image"]:
        morceaux.append(_phrase(img["detail_image"]).rstrip(".") + ".")
    morceaux += [f"STYLE : {b.style}", qualite_image(b), b.univers["regle"], absents(b, ep),
                 "Mêmes personnages, mêmes visages, mêmes couleurs et mêmes accessoires que les portraits de "
                 "référence et les images précédentes. Format vertical 9:16.",
                 # l'image de fin peut avoir son propre texte (résultat révélé) : il n'apparaît jamais dans l'image de début
                 _texte(img, b)]
    return " ".join(morceaux)



# ====================================================================== prompt image structuré (controle 5)
def ref_tenue(b, pid, tenue):
    """Fichier de référence d'un personnage dans une tenue : refs_tenues[tenue] s'il existe, sinon le portrait de base."""
    x = b.persos[pid]
    return (x.get("refs_tenues") or {}).get(tenue or "base") or x.get("ref", f"refs/{pid}.png")


def _nom_ref(chemin):
    return Path(chemin).name


def _texte_reel(t):
    """texte_decor qui décrit vraiment un texte (« aucun texte lisible… » n'en est pas un)."""
    return t if t and not re.match(r"\s*(aucun|pas de|sans)\b", t, re.I) else None


def _avant(ep, plan, pid):
    """(n, tenue) de la dernière apparition du personnage avant ce plan dans l'épisode, ou None."""
    der = None
    for q in ep["plans"]:
        if q["n"] >= plan["n"]:
            break
        for x in q["persos"]:
            if x["id"] == pid:
                der = (q["n"], x.get("tenue") or "base")
    return der


def _ligne_perso(b, plan, x, ep, fin):
    pid = x["id"]
    f = b.persos[pid]
    tenue = x.get("tenue") or "base"
    ident = (f.get("identite") or f["adn"]).strip()
    if ident.lower().startswith(f["nom"].lower()):  # l'adn commence souvent par « Régis, … »
        ident = ident[len(f["nom"]):].lstrip(" ,:")
    # sans portrait de cette tenue, le portrait de base ne vaut que pour le visage (il montre une autre tenue)
    seul_visage = tenue != "base" and tenue not in (f.get("refs_tenues") or {})
    ligne = (f"- {f['nom']} ({ident} ; tenue : {b.tenue(pid, tenue)} ; "
             f"référence « {_nom_ref(ref_tenue(b, pid, tenue))} »{' pour le visage seulement' if seul_visage else ''})")
    if x.get("place"):
        ligne += f" {_place(x)}"
    ligne += f" : {x['jeu'].rstrip('.')}."
    if f.get("signature"):
        ligne += f" Toujours visible : {_liste(f['signature'])}."
    av = None if fin else _avant(ep, plan, pid)
    if av and av[1] != tenue:
        ligne += f" Changement de tenue depuis l'image {av[0]} : dessine celle-ci, pas celle des images précédentes."
    return ligne


def prompt_image_v5(b, plan, fin=False, ep=None):
    """Prompt image en blocs courts (épisodes controle 5) : ce qu'on voit, personnages (identité courte + référence
    jointe, place, jeu, accessoires signature), composition, profondeur, décor selon le cadrage, lumière, rendu,
    continuité. Continuité NARRATIVE (ce qui persiste : objets, tenues, positions, décor) gardée ; continuité de
    COMPOSITION (même cadrage, même angle, même placement que l'image précédente) écartée, sauf image de fin."""
    r = b.real
    lieu = b.lieux[plan["lieu"]]
    img = image_plan(plan, fin)
    src = (plan.get("fin") or {}) if fin else plan
    titre = f"Image {plan['n']}{' FIN' if fin else ''}"
    L = [f"{titre} · format vertical 9:16."]
    voir = [_sans_prenoms(b, src["focus"]).rstrip(".") if src.get("focus") else "",
            _phrase(img["detail_image"]).rstrip(".") if img["detail_image"] else ""]
    voir = [v for v in voir if v]
    if voir:
        L.append("CE QU'ON VOIT : " + ". ".join(_phrase(v) for v in voir) + ".")
    joints = [] if fin else rappels(b, ep).get(plan["n"], [])
    if joints:
        L.append(f"RAPPEL : je joins à nouveau {_liste([f'« {_nom_ref(x)} »' for x in joints])} : reprends exactement "
                 f"ce{'s' if len(joints) > 1 else ''} visage{'s' if len(joints) > 1 else ''} et ces couleurs.")
    L.append("PERSONNAGES (identité = portraits de référence joints) :")
    L += [_ligne_perso(b, plan, x, ep, fin) for x in img["persos"]]
    compo = [f"{_phrase(r['cadrages'][img['cadrage']])}, {r['angles'][img['angle']]}."]
    if len(img["persos"]) >= 2:
        compo.append("L'orientation de chacun est celle de sa ligne ; aucun personnage n'en cache un autre.")
    parlent = []
    for d in dialogues(plan):
        if not d.get("hors_champ") and d["parle"] in {x["id"] for x in img["persos"]} and d["parle"] not in parlent:
            parlent.append(d["parle"])
    if parlent and not fin:
        compo.append(f"{_liste([b.nom(p) for p in parlent])} : visage{'s' if len(parlent) > 1 else ''} et bouche"
                     f"{'s' if len(parlent) > 1 else ''} bien visibles et nets.")
    L.append("COMPOSITION : " + " ".join(compo))
    prof = r.get("profondeur", {}).get(img["cadrage"])
    if prof:
        L.append(f"PROFONDEUR : {prof}.")
    if r.get("decor_cadrage", {}).get(img["cadrage"], "complet") == "court":
        L.append(f"DÉCOR (derrière, flou) : {lieu.get('decor_court') or lieu['desc']}.")
    else:
        L.append(f"DÉCOR : {lieu['desc']}, avec des {b.univers.get('figurants', 'figurants')} à l'arrière-plan.")
    L.append(f"LUMIÈRE (prime sur celle du style) : {r['lumieres'][plan['lumiere']]}.")
    L.append(f"STYLE : {b.style}")
    L.append(b.univers.get("cinema") or qualite_image(b))
    regle = " ".join(x for x in (b.univers["regle"], absents(b, ep)) if x)
    if regle:
        L.append(regle)
    L.append("CONTINUITÉ : " + _continuite(b, plan, ep, fin))
    texte = _texte_reel(img["texte_decor"])
    L.append(_texte(dict(img, texte_decor=texte), b))
    return "\n".join(L)



# Rappel de référence (aucune génération en plus : l'utilisateur rejoint un portrait déjà fait) quand un personnage
# revient après RAPPEL_ABSENCE plans sans lui, ou quand sa référence a été jointe il y a RAPPEL_IMAGES images ou plus.
RAPPEL_ABSENCE = 4
RAPPEL_IMAGES = 8


def rappels(b, ep):
    """{n: [fichiers de référence à joindre à nouveau avec l'image de début du plan n]} (épisodes controle 5)."""
    if not v5(ep):
        return {}
    joint, vu, out, k = {}, {}, {}, 0  # joint[ref] = n° d'image où il a été joint (0 = ouverture)
    for i, p in enumerate(ep["plans"]):
        k += 1
        for x in p["persos"]:
            ref = ref_tenue(b, x["id"], x.get("tenue"))
            absent = x["id"] in vu and i - vu[x["id"]] > RAPPEL_ABSENCE
            if absent or k - joint.get(ref, 0) >= RAPPEL_IMAGES:
                out.setdefault(p["n"], [])
                if ref not in out[p["n"]]:
                    out[p["n"]].append(ref)
                joint[ref] = k
            vu[x["id"]] = i
        if p.get("fin"):
            k += 1
    return out


def tenues_avec_ref(b, ep):
    """[(id, tenue)] des tenues de l'épisode qui ont leur propre portrait (personnages.json refs_tenues), dans l'ordre
    du casting. Jamais automatique : seules les tenues récurrentes et visuellement différentes y sont déclarées."""
    vues = {(x["id"], x.get("tenue") or "base") for p in ep["plans"] for x in p["persos"]}
    return [(pid, t) for pid in b.ordre for t in (b.persos[pid].get("refs_tenues") or {})
            if (pid, t) in vues and t != "base"]


def prompt_portrait_tenue(b, pid, tenue):
    """Portrait d'un personnage dans une autre tenue, fait À PARTIR de son portrait de base (joint) pour garder l'identité."""
    x = b.persos[pid]
    sig = f", mêmes accessoires ({_liste(x['signature'])})" if x.get("signature") else ", mêmes accessoires"
    return (f"Fiche de référence de {x['nom']}, tenue « {tenue} ». Pars du portrait de référence joint "
            f"« {_nom_ref(x.get('ref', f'refs/{pid}.png'))} » : même personnage, même visage, mêmes proportions, "
            f"mêmes couleurs{sig}. Change seulement ce que décrit cette tenue : {b.tenue(pid, tenue)}. "
            f"Même pose en pied de trois quarts face, même fond uni dégradé chaud, même lumière studio douce. "
            f"{b.univers.get('portrait', '')} STYLE : {b.style} Vertical 9:16, aucun texte"
            + (" en dehors des vrais logos, écussons et sponsors décrits." if b.projet.get("maillots_reels")
               else " ni vrai logo en dehors de ce que décrit la fiche."))


def ouverture_v5(b, ep):
    """Ouverture ChatGPT des épisodes controle 5 : références par tenue, et la méthode (ce qui persiste, ce qui change)."""
    tenues = {}
    for pl in ep["plans"]:
        for p in pl["persos"]:
            t = p.get("tenue") or "base"
            tenues.setdefault(p["id"], [])
            if t not in tenues[p["id"]]:
                tenues[p["id"]].append(t)
    ordre = sorted(tenues, key=b.ordre.index)
    fiches = []
    refs = []
    for pid in ordre:
        x = b.persos[pid]
        ident = (x.get("identite") or x["adn"]).strip()
        if ident.lower().startswith(x["nom"].lower()):
            ident = ident[len(x["nom"]):].lstrip(" ,:")
        tl = " / ".join(f"{b.tenue(pid, t)} (« {_nom_ref(ref_tenue(b, pid, t))} »)" for t in tenues[pid])
        sig = f" Toujours visible : {_liste(x['signature'])}." if x.get("signature") else ""
        fiches.append(f"- {x['nom']} : {ident}. Tenue{'s' if len(tenues[pid]) > 1 else ''} : {tl}.{sig}")
        for t in tenues[pid]:
            r = ref_tenue(b, pid, t)
            if r not in refs:
                refs.append(r)
    ab = absents(b, ep)
    return ("Tu vas générer les images d'une vidéo, comme les plans d'un film. Toutes les images : format vertical 9:16, "
            "même style. Aucun sous-titre ni bulle ; le seul texte autorisé est celui que je décris dans le décor, "
            "écrit sans faute. " + b.univers["regle"] + " Un personnage dit « sur l'écran » est une image vidéo "
            "affichée sur l'écran, jamais en vrai dans la pièce.\n\n"
            "MÉTHODE POUR CHAQUE IMAGE :\n"
            "- Identité : les visages, couleurs, tenues et accessoires viennent des portraits joints, jamais réinventés.\n"
            "- Ce qui persiste d'une image à l'autre reste identique : objets, accessoires, tenues, blessures ou saletés, "
            "état du décor, sauf si je décris un changement.\n"
            "- La composition change à chaque plan : cadrage, angle et placement sont ceux que je donne, pas ceux de "
            "l'image précédente. Seule une image « FIN » reprend exactement le plan de son image de début.\n\n"
            f"STYLE : {b.style}\n\n"
            + (f"VRAIS LOGOS ET MAILLOTS : {b.projet['maillots_reels']}\n\n" if b.projet.get("maillots_reels") else "")
            + "PERSONNAGES DE CET ÉPISODE (référence jointe entre guillemets) :\n" + "\n".join(fiches) + "\n\n"
            + (ab + " Oublie les images des épisodes précédents.\n\n" if ab else "")
            + "Je vais t'envoyer \"Image 1 : …\", \"Image 2 : …\". Pour chaque message, génère uniquement l'image "
            "demandée, sans commentaire. Réponds juste OK à ce message."), refs


def _continuite(b, plan, ep, fin):
    """Ce qui persiste (narratif) et ce qui change (composition)."""
    if fin:
        return (f"même plan que l'image {plan['n']}, quelques secondes plus tard : même cadrage, même angle, même décor, "
                f"mêmes personnages aux mêmes places ; seul change ce qui est décrit ci-dessus.")
    morceaux = ["mêmes visages, couleurs, tenues et accessoires que les références"]
    prec = next((q for q in ep["plans"] if q["n"] == plan["n"] - 1), None)
    if prec and prec["lieu"] == plan["lieu"]:
        morceaux.append("même décor que l'image précédente, avec les objets et l'état qu'il avait (vu sous un autre "
                        "point de vue)")
    if plan.get("continuite"):
        morceaux.append(f"garde aussi : {_sans_prenoms(b, plan['continuite']).rstrip('.')}")
    texte = " ; ".join(morceaux) + "."
    if prec:
        texte += (" Composition nouvelle : ne reprends ni le cadrage, ni l'angle, ni le placement des personnages "
                  "de l'image précédente.")
    return texte


def _debut(t):
    try:
        return float(str(t).split("-")[0])
    except ValueError:
        return 0.0


def _tc(t):
    a, _, z = str(t).partition("-")
    return f"[{a}-{z}s]" if z else f"[{a}s]"


def _sans_prenoms(b, texte):
    """Remplace les prénoms par l'apparence (« Léo » → « le renard roux ») : Grok ne connaît pas les prénoms."""
    for x in b.persos.values():
        e = x.get("etiquette")
        if e:
            nom = re.escape(x["nom"])
            # contractions : « de Régis » → « du lion », « à Régis » → « au lion » (seulement devant l'étiquette insérée)
            for art, de, a in (("le ", "du ", "au "), ("les ", "des ", "aux ")):
                if e.startswith(art):
                    texte = re.sub(rf"\bde {nom}\b", de + e[len(art):], texte)
                    texte = re.sub(rf"\bà {nom}\b", a + e[len(art):], texte)
            texte = re.sub(rf"\b{nom}\b", e, texte)
    return texte


# Verbes de parole dans une action de timeline : la réplique est déjà dans le bloc DIALOGUES ; la répéter dans le
# déroulé fait croire à Grok qu'il y a une deuxième prise de parole (mots ajoutés, réplique dite deux fois).
_VERBES_PAROLE = r"(?:parle|parlent|répond|repond|répondent|dit|disent|demande|lance|murmure|crie|hurle|chuchote|souffle|ajoute|annonce|réplique)"
_PAROLE_LIEE = re.compile(rf"\s*,?\s*(?:et|puis)\s+(?:lui\s+|leur\s+)?{_VERBES_PAROLE}\b(?:\s+(?:tout bas|doucement|à voix basse|à (?:la|le|l'|les|son|sa|ses)\s?[^,.;]*))?", re.I)
_PAROLE_SEULE = re.compile(r"\b(?:parle|parlent|répond|repond|répondent)\b(?:\s+(?:tout bas|doucement|à voix basse|à (?:la|le|l'|les|son|sa|ses)\s?[^,.;]*))?", re.I)
# Ambiances où Grok invente volontiers des paroles (foule, public, rires…).
_FOULE = re.compile(r"\b(foule|public|clients?|invités?|applaudi\w*|brouhaha|murmures?|conversations?|rires?|supporters?|"
                    r"spectateurs?|élèves|eleves|fête|fete|marché|marche|chants?|acclamations?|huées?|cris)\b", re.I)
SANS_PAROLES = "sans paroles distinctes ni dialogue intelligible"


def parole_dans_action(action):
    """L'action contient-elle un verbe de parole (« et parle », « répond tout bas ») ?"""
    return bool(_PAROLE_LIEE.search(action or "") or _PAROLE_SEULE.search(action or ""))


def sans_parole(action):
    """Retire la parole d'une action (« Il pose la patte et parle, ravi. » → « Il pose la patte, ravi. »)."""
    t = _PAROLE_LIEE.sub("", action or "")
    t = _PAROLE_SEULE.sub("", t)
    t = re.sub(r"\s+([,.;!?])", r"\1", re.sub(r"\s{2,}", " ", t))
    t = re.sub(r",\s*([.;!?]|$)", r"\1", t).strip(" ,")
    return t


def ambiance(son):
    """Ambiance sonore, avec « sans paroles distinctes » dès qu'il y a une foule ou un public."""
    son = (son or "").strip().rstrip(".")
    return f"{son}, {SANS_PAROLES}" if son and _FOULE.search(son) and SANS_PAROLES not in son else son


def _de(x):
    """« de » + groupe nominal, avec contraction (« de le lion » → « du lion »)."""
    for art, contr in (("le ", "du "), ("les ", "des ")):
        if x.startswith(art):
            return contr + x[len(art):]
    return "de " + x


def _liste(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " et " + xs[-1]


def _camera(r, cam):
    """Description d'une caméra pour Grok, sans les consignes internes entre parenthèses."""
    return re.sub(r"\s*\([^)]*\)", "", r["cameras"].get(cam, cam)).strip()


def prompt_grok(b, plan):
    """Prompt vidéo : Grok ne voit que l'image et ne connaît pas les prénoms. Quatre blocs distincts :
    1. personnages à l'image (qui parle, qui reste silencieux), 2. voix des seuls locuteurs (identité fixe),
    3. déroulé des gestes (sans parole), 4. dialogues exacts dans l'ordre, puis règles audio et image.
    Les personnages sont désignés par leur étiquette + leur place (jamais par leur prénom)."""
    from commun import dialogues, duree_plan, timeline
    r = b.real
    lieu = b.lieux[plan["lieu"]]
    d = duree_plan(plan)
    visibles = plan.get("persos", [])
    ids = {p["id"]: p for p in visibles}
    ds = dialogues(plan)
    en_champ = lambda di: di["parle"] in ids and not di.get("hors_champ")  # noqa: E731
    locuteurs = list(dict.fromkeys(di["parle"] for di in ds if en_champ(di)))
    hors = [di for di in ds if not en_champ(di)]

    def nom(pid, place=True):
        x = b.persos[pid]
        return _etiquette(b, ids[pid]) if place else (x.get("etiquette") or f"le personnage {nature(x)}")

    lignes = [f"Vidéo verticale 9:16 de {d} secondes qui anime l'image jointe"
              + (", et qui se termine sur l'image de fin jointe (même plan, quelques secondes plus tard)" if plan.get("fin") else "")
              + f". {b.univers.get('grok', '')} Un seul plan continu, sans coupe."
              + (" Silence volontaire et tendu : " + _phrase(plan["muet"]).rstrip(".") + "." if plan.get("muet") else "")]
    lignes.append(f"Caméra : {_camera(r, plan.get('camera', 'fixe'))}. Un seul mouvement de caméra.")
    if plan.get("focus"):
        lignes.append(f"Point d'attention du plan : {_sans_prenoms(b, plan['focus']).rstrip('.')}.")

    # 1. personnages
    if visibles:
        lignes += ["", "PERSONNAGES À L'IMAGE (personne d'autre) :"]
        for p in visibles:
            role = "parle dans ce plan" if p["id"] in locuteurs else "silencieux, bouche fermée pendant tout le plan"
            lignes.append(f"- {_etiquette(b, p)} : {role}.")
    # 2. voix : seulement ceux qui parlent (une voix donnée à un muet l'invite à parler)
    if locuteurs or hors:
        lignes += ["", "VOIX (identité fixe ; l'émotion change le ton, jamais la voix) :"]
        lignes += [f"- {nom(pid, False)} : {b.persos[pid]['voix']}." for pid in locuteurs]
        for pid in dict.fromkeys(di["parle"] for di in hors):
            lignes.append(f"- voix hors champ, de quelqu'un qu'on ne voit pas : {b.persos[pid]['voix']}.")
    # 3. gestes, sans parole
    gestes = []
    for e in timeline(plan):
        a = sans_parole(_sans_prenoms(b, e.get("action", "")))
        if len(a.split()) >= 2:
            son = e.get("son")
            gestes.append((_debut(e["t"]), f"{_tc(e['t'])} {_phrase(a).rstrip('.')}."
                           + (f" Bruitage : {ambiance(son)}." if son else "")))
    if gestes:
        lignes += ["", "DÉROULÉ (gestes et réactions, sans parole) :"] + [x for _, x in sorted(gestes)]
    # 4. dialogues exacts
    if ds:
        lignes += ["", "DIALOGUES EXACTS, dans cet ordre, sans chevauchement :"]
        for i, di in enumerate(ds):
            emo = di.get("emotion") or "naturel"
            if en_champ(di):
                qui = nom(di["parle"])
                autres = [nom(p["id"], False) for p in visibles if p["id"] != di["parle"]]
                prec = ds[i - 1]["parle"] if i else None
                tete = (f"{nom(di['parle'], False)} enchaîne" if prec == di["parle"] and en_champ(ds[i - 1])
                        else f"QUI PARLE : {qui}")
            else:
                tete = "QUI PARLE : une voix hors champ ; personne à l'image ne bouge les lèvres"
                autres = []
            ligne = f"{i + 1}. {_tc(di['t'])} {tete}. Émotion : {emo}. Réplique exacte, en français : « {di['texte']} »"
            aide = di.get("prononcer") or {}
            if aide:
                ligne += " (" + " ; ".join(f"« {m} » se dit « {v} »" for m, v in aide.items()) + ")"
            if autres:
                ligne += f" Pendant ce temps, {_liste(autres)} {'écoute' if len(autres) == 1 else 'écoutent'}, bouche fermée."
            suiv = ds[i + 1] if i + 1 < len(ds) else None
            if suiv and suiv["parle"] != di["parle"]:
                ligne += f" {_phrase(nom(di['parle'], False) if en_champ(di) else 'la voix hors champ')} termine sa phrase avant la réplique suivante."
            lignes.append(ligne)
    # règles audio
    lignes += ["", "RÈGLES AUDIO :"]
    son = ambiance(lieu["son"] + (f", {plan['son']}" if plan.get("son") else ""))
    if ds:
        voix = [nom(pid, False) for pid in locuteurs] + (["la voix hors champ"] if hors else [])
        if len(voix) == 1:
            lignes.append(f"- Une seule voix audible : celle {_de(voix[0])}.")
        else:
            lignes.append(f"- {len(voix)} voix seulement, chacune à son tour : {', puis '.join(voix)}. "
                          "Une seule personne parle à la fois, aucun chevauchement.")
        lignes.append("- Dire les répliques entre guillemets mot pour mot, en français : ne rien ajouter, ne rien "
                      "modifier, ne rien traduire, aucune autre parole.")
        if any(p["id"] not in locuteurs for p in visibles):
            lignes.append("- Les personnages silencieux ne parlent pas et ne bougent pas les lèvres.")
        if not hors:
            lignes.append("- Aucune voix hors champ, aucun narrateur.")
    else:
        lignes.append("- Personne ne parle : aucune voix, aucunes lèvres qui bougent ; seulement des réactions, des "
                      "souffles et des bruitages.")
    # le décor peut contenir une musique (fête) : on ne la contredit pas, on interdit seulement d'en ajouter une autre
    lignes.append(f"- Ambiance sonore : {son}. " + ("Aucune autre musique, aucune chanson." if re.search(r"musique", son, re.I)
                                                    else "Aucune musique."))
    lignes += ["", regles_grok(b)]
    return "\n".join(lignes)


def ouverture_chatgpt(b, ep):
    if v5(ep):
        return ouverture_v5(b, ep)
    # tenues utilisées par personnage dans l'épisode
    tenues = {}
    for pl in ep["plans"]:
        for p in pl["persos"]:
            tenues.setdefault(p["id"], [])
            t = b.tenue(p["id"], p.get("tenue"))
            if t not in tenues[p["id"]]:
                tenues[p["id"]].append(t)
    fiches = "\n".join(f"- {b.persos[pid]['adn']}. Tenue{'s' if len(t) > 1 else ''} : {' / '.join(t)}."
                       for pid, t in sorted(tenues.items(), key=lambda kv: b.ordre.index(kv[0])))
    refs = [b.persos[pid].get("ref", f"refs/{pid}.png") for pid in tenues]
    return ("Tu vas générer les images d'une vidéo. Toutes les images : format vertical 9:16, même style, "
            "mêmes personnages avec EXACTEMENT les mêmes visages, couleurs et accessoires d'une image à l'autre. "
            "Aucun sous-titre ni bulle ; le seul texte autorisé est celui que je décris dans le décor "
            "(tableau d'affichage, banderole, maillot), écrit sans faute. " + b.univers["regle"] + " Un personnage dit "
            "« sur l'écran » est une image vidéo affichée sur l'écran, jamais en vrai dans la pièce.\n\n"
            f"STYLE : {b.style}\n\n"
            + (f"VRAIS LOGOS ET MAILLOTS : {b.projet['maillots_reels']}\n\n" if b.projet.get("maillots_reels") else "")
            + f"PERSONNAGES DE CET ÉPISODE (looks fixes) :\n{fiches}\n\n"
            + (absents(b, ep) + " Oublie les images des épisodes précédents.\n\n" if absents(b, ep) else "") +
            "Si leurs portraits ont déjà été générés plus haut dans cette conversation, ou si je joins des images de "
            "référence, ce sont ces personnages : reprends exactement ces visages et ces couleurs.\n"
            "Je vais t'envoyer \"Image 1 : …\", \"Image 2 : …\". Pour chaque message, génère uniquement l'image "
            "demandée, sans commentaire. Réponds juste OK à ce message."), refs


def prompt_portrait(b, pid):
    """Fiche de référence d'un personnage, à générer une fois et à joindre à l'ouverture ChatGPT."""
    x = b.persos[pid]
    return (f"Fiche de référence personnage : {x['adn']}, {b.tenue(pid, 'base')}. "
            f"Plan en pied de trois quarts face, pose de personnage de film d'animation pleine d'attitude, "
            f"expression typique de son caractère ({x.get('caractere', '')}), fond uni dégradé chaud, lumière studio douce. "
            f"{b.univers.get('portrait', '')} "
            f"STYLE : {b.style} Vertical 9:16, aucun texte"
            + (" en dehors des vrais logos, écussons et sponsors décrits." if b.projet.get("maillots_reels")
               else " ni vrai logo en dehors de ce que décrit la fiche."))


# ====================================================================== synchronisation depuis la page téléphone
def fusionner_realisation(local, page):
    """bible/realisation.json + doc `realisation` de la page téléphone → realisation fusionnée.
    La page l'emporte sur les codes qu'elle connaît ; ce qu'elle ne connaît pas (codes ajoutés au studio après elle :
    apports, angle trois_quarts, cadrage PM…) est GARDÉ. Sections objets fusionnées clé par clé, listes réunies."""
    out = dict(local)
    for k, v in (page or {}).items():
        avant = local.get(k)
        if isinstance(avant, dict) and isinstance(v, dict):
            out[k] = {**avant, **v}
        elif isinstance(avant, list) and isinstance(v, list):
            out[k] = avant + [x for x in v if x not in avant]
        else:
            out[k] = v
    return out


def main():
    """python3 outils/bible.py fusionner-realisation <doc_page.json> : écrit bible/realisation.json fusionné (/episode, étape 0)."""
    from commun import ecrire_json
    if len(sys.argv) != 3 or sys.argv[1] != "fusionner-realisation":
        raise SystemExit("Usage : python3 outils/bible.py fusionner-realisation <doc realisation de la page (.json)>")
    f = BIBLE / "realisation.json"
    local, page = lire_json(f), lire_json(sys.argv[2])
    ecrire_json(f, fusionner_realisation(local, page))
    gardes = [k for k in local if k not in page]
    gardes += [f"{k}.{x}" for k, v in local.items() if isinstance(v, dict) and isinstance(page.get(k), dict)
               for x in v if x not in page[k]]
    print(f"OK : {f.as_posix()} fusionné" + (f" ; gardés car absents de la page : {', '.join(gardes)}" if gardes else ""))

if __name__ == "__main__":
    main()
