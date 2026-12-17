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
from commun import BIBLE, PROJETS, image_plan, lire_json  # noqa: E402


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
    reels = bool(b and b.projet.get("maillots_reels"))  # projet.json : vrais maillots/écussons validés par l'utilisateur
    logos = ("seuls logos autorisés : ceux des vrais maillots et du club décrits ci-dessus." if reels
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


def prompt_image(b, plan, fin=False, ep=None):
    """Image de début du plan (ou image de fin si fin=True et plan['fin'] existe)."""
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
            + (f"MAILLOTS : {b.projet['maillots_reels']}\n\n" if b.projet.get("maillots_reels") else "")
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
            + (" en dehors des écussons et sponsors des vrais maillots." if b.projet.get("maillots_reels")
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
