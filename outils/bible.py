"""Charge un projet (projets/<id>) et assemble les prompts ChatGPT / Grok à partir des codes d'un épisode.

Projet = projet.json (type unique|serie), personnages.json, lieux.json, saison.json (série), episodes/.
Commun à tous les projets (bible/) : realisation.json, conformite.json, univers.json.
L'univers (qui peuple le monde : animaux, humains, créatures, objets, mixte ; et le rendu : 3D cartoon, squishy, 2D,
réaliste…) se choisit par projet dans personnages.json "univers" ; sans ce bloc, défaut de bible/univers.json.

Les descriptions des personnages (ADN, tenue, voix) et des lieux sont recopiées MOT POUR MOT
depuis la bible : c'est ce qui garde les personnages identiques d'un plan et d'un épisode à l'autre.
"""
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


REGLES_GROK = ("Règles : on reste DANS l'image jointe, plan unique sans coupe : même décor, mêmes personnages à la même place, "
               "mêmes couleurs. Aucun nouveau personnage, aucun nouvel objet, aucun texte n'apparaît. Gestes simples et lents, "
               "{jeu}. Une seule personne parle à la fois, lèvres synchronisées "
               "en français ; pendant qu'elle parle, tous les autres gardent la bouche fermée. Aucune déformation du visage "
               "ni des mains, aucun sous-titre, aucune musique.")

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
    import re
    for x in b.persos.values():
        if x.get("etiquette"):
            texte = re.sub(rf"\b{re.escape(x['nom'])}\b", x["etiquette"], texte)
    return texte


def prompt_grok(b, plan):
    """Prompt vidéo : Grok ne voit que l'image et ne connaît pas les prénoms. On décrit donc qui est où, qui parle
    (par son apparence et sa place), un seul mouvement de caméra, et peu d'actions simples."""
    from commun import dialogues, duree_plan, timeline
    r = b.real
    lieu = b.lieux[plan["lieu"]]
    d = duree_plan(plan)
    visibles = plan.get("persos", [])
    lignes = [f"Vidéo verticale 9:16 de {d} secondes qui anime l'image jointe"
              + (", et qui se termine sur l'image de fin jointe (même plan, quelques secondes plus tard)" if plan.get("fin") else "")
              + f". {b.univers.get('grok', '')} Un seul plan continu, sans coupe."
              + (" Silence volontaire et tendu : " + _phrase(plan["muet"]).rstrip(".") + "." if plan.get("muet") else "")]
    if visibles:
        lignes.append("À l'image, et personne d'autre :")
        for p in visibles:
            x = b.persos[p["id"]]
            lignes.append(f"- {_etiquette(b, p)} — voix : {x['voix']}.")
    ordre = []
    for di in dialogues(plan):
        qui = ("une voix hors champ, de quelqu'un qu'on ne voit pas" if di["parle"] not in {p["id"] for p in visibles}
               or di.get("hors_champ") else _etiquette(b, next(p for p in visibles if p["id"] == di["parle"])))
        if not ordre or ordre[-1] != qui:
            ordre.append(qui)
    if ordre:
        lignes.append("Qui parle, dans l'ordre : " + ", puis ".join(ordre) + ". Personne d'autre n'ouvre la bouche.")
    cam = plan.get("camera", "fixe")
    lignes.append(f"Caméra : {r['cameras'].get(cam, cam)}, un seul mouvement, lent et continu.")
    evts = []
    for e in timeline(plan):
        if e.get("action"):
            evts.append((_debut(e["t"]), 0, f"{_tc(e['t'])} {_phrase(_sans_prenoms(b, e['action'])).rstrip('.')}."
                                            + (f" Bruitage : {e['son']}." if e.get("son") else "")))
    ids = {p["id"]: p for p in visibles}
    for di in dialogues(plan):
        x = b.persos[di["parle"]]
        emo = di.get("emotion") or "naturel"
        if di["parle"] in ids and not di.get("hors_champ"):
            evts.append((_debut(di["t"]), 1, f"{_tc(di['t'])} {_phrase(_etiquette(b, ids[di['parle']]))} parle, {emo} : "
                                             f"« {di['texte']} »"))
        else:
            evts.append((_debut(di["t"]), 1, f"{_tc(di['t'])} Voix hors champ ({x['voix']}, {emo}) : "
                                             f"« {di['texte']} » Personne à l'image ne bouge les lèvres."))
    lignes.append("Déroulé :")
    lignes += [x for _, _, x in sorted(evts)]
    if not dialogues(plan):
        lignes.append("Personne ne parle : seulement des réactions, des souffles et des bruitages.")
    son = lieu["son"] + (f", {plan['son']}" if plan.get("son") else "")
    lignes.append(f"Ambiance sonore : {son}.")
    lignes.append(regles_grok(b))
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
