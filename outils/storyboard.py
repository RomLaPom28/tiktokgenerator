"""Storyboard canonique d'un épisode : épisode → plan → personnages, lieu, dialogues, image de début, image de fin, clip.

Usage :
  python outils/storyboard.py <projet> [epNNN]          tableau des plans, erreurs de références, fichiers manquants
  python outils/storyboard.py <projet> [epNNN] --json   la vue complète (contrat : bible/storyboard.schema.json)

episode.json reste la seule source écrite : le storyboard est CALCULÉ à chaque lecture, jamais enregistré. Les anciens
formats (une seule replique/parle/mouvement par plan) donnent la même vue que les nouveaux.

Trois familles, jamais mélangées :
- technique : structure et références cassées (bloquant ; mêmes règles que verifier.py, qui appelle ce module) ;
- éditorial : pas ici, voir verifier.py et le Script Doctor ;
- fichiers  : images et clips pas encore faits ou mal nommés (avancement de la production, jamais bloquant).

Noms des fichiers, dans episodes/epNNN/ : images/01.png (début), images/01-fin.png (fin), clips/01.mp4.
Les autres images (01-milieu.png, essais…) sont ignorées.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import args_projet, bornes, dialogues, duree_plan, image_plan, lire_json, timeline  # noqa: E402

VERSION = 1
EXT_IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
EXT_CLIP = {".mp4", ".mov", ".webm", ".mkv"}


# ====================================================================== structure (avant toute lecture du contenu)
_TYPES = {str: "un texte", int: "un nombre entier", list: "une liste", dict: "un objet"}


def structure(ep):
    """(champs manquants, champs du mauvais type). Les deux listes vides = le reste du studio peut lire l'épisode."""
    manque, types = [], []

    def typer(ou, obj, attendus):
        for k, t in attendus.items():
            if obj.get(k) is not None and not isinstance(obj[k], t):
                types.append(f"{ou}{k} doit être {_TYPES[t]}")

    def objets(ou, liste):
        """Les éléments d'une liste qui sont bien des objets ; signale les autres."""
        for j, x in enumerate(liste if isinstance(liste, list) else []):
            if isinstance(x, dict):
                yield j, x
            else:
                types.append(f"{ou}[{j}] doit être un objet")

    def persos(ou, liste):
        for j, x in objets(ou, liste):
            if not x.get("id"):
                manque.append(f"{ou}[{j}].id")
            typer(f"{ou}[{j}].", x, {"id": str, "tenue": str, "place": str, "jeu": str})

    manque += [k for k in ("numero", "titre", "plans") if k not in ep]
    typer("", ep, {"numero": int, "titre": str, "plans": list, "moteur": dict, "choix_creatifs": dict, "hashtags": list,
                   "atelier_hooks": dict})
    if "plans" in ep and not ep["plans"]:
        manque.append("plans (liste vide)")
    for i, p in objets("plans", ep.get("plans")):
        ou = f"plan {p.get('n', i + 1)}"
        manque += [f"{ou}.{k}" for k in ("n", "lieu", "lumiere", "cadrage", "camera", "persos") if k not in p]
        typer(ou + ".", p, {"n": int, "role": str, "lieu": str, "lumiere": str, "cadrage": str, "angle": str, "camera": str,
                            "persos": list, "fin": dict, "dialogues": list, "timeline": list, "detail_image": str,
                            "garder": list, "texte_decor": str, "mouvement": str, "replique": str, "parle": str,
                            "focus": str, "apport": str, "continuite": str})
        if "persos" in p and p["persos"] is None:
            types.append(f"{ou}.persos doit être une liste")
        try:
            duree_plan(p)
        except (TypeError, ValueError):
            types.append(f"{ou}.duree doit être un nombre de secondes")
        persos(f"{ou} persos", p.get("persos"))
        for j, d in objets(f"{ou} dialogues", p.get("dialogues")):
            manque += [f"{ou} dialogues[{j}].{k}" for k in ("t", "parle", "texte") if not d.get(k)]
            typer(f"{ou} dialogues[{j}].", d, {"parle": str, "texte": str, "fonction": str, "prononcer": dict})
        for j, e in objets(f"{ou} timeline", p.get("timeline")):
            manque += [f"{ou} timeline[{j}].{k}" for k in ("t", "action") if not e.get(k)]
            typer(f"{ou} timeline[{j}].", e, {"action": str})
        fin = p.get("fin")
        if isinstance(fin, dict):
            typer(f"{ou} fin.", fin, {"cadrage": str, "angle": str, "persos": list, "detail_image": str, "texte_decor": str,
                                      "focus": str})
            if "persos" in fin and fin["persos"] is None:
                types.append(f"{ou} fin.persos doit être une liste (ou être absent : mêmes personnages qu'au début)")
            persos(f"{ou} fin.persos", fin.get("persos"))
    return manque, types


# ====================================================================== références
def references(b, ep):
    """{id de règle technique (bible/controles.json): [références cassées]}. Toutes les clés sont présentes."""
    r = b.real
    err = {k: [] for k in ("ids_uniques", "codes_realisation", "lieux_existants", "persos_existants", "tenues_existantes",
                           "jeu_present", "parleur_present", "mouvement_present")}
    # Bible range par id : un doublon écraserait l'autre fiche sans rien dire
    for fichier, ids in (("personnages.json", b.ordre),
                         ("lieux.json", [x["id"] for x in lire_json(b.dossier / "lieux.json")["lieux"]])):
        err["ids_uniques"] += [f"{fichier} : « {i} » déclaré {n} fois" for i, n in Counter(ids).items() if n > 1]
    for p in ep["plans"]:
        n = p["n"]
        if p["lieu"] not in b.lieux:
            err["lieux_existants"].append(f"plan {n} lieu={p['lieu']}")
        for champ, table in (("lumiere", r["lumieres"]), ("cadrage", r["cadrages"]), ("angle", r["angles"]), ("camera", r["cameras"])):
            if p.get(champ, "face" if champ == "angle" else None) not in table:
                err["codes_realisation"].append(f"plan {n} {champ}={p.get(champ)}")
        fin = p.get("fin") or {}
        for champ, table in (("cadrage", r["cadrages"]), ("angle", r["angles"])):
            if champ in fin and fin[champ] not in table:
                err["codes_realisation"].append(f"plan {n} fin.{champ}={fin[champ]}")
        visibles = p["persos"] + fin.get("persos", [])
        for pe in visibles:
            if pe["id"] not in b.persos:
                err["persos_existants"].append(f"plan {n} {pe['id']}")
            elif pe.get("tenue", "base") not in b.persos[pe["id"]]["tenues"]:
                err["tenues_existantes"].append(f"plan {n} {pe['id']}.{pe.get('tenue')}")
            if not pe.get("jeu"):
                err["jeu_present"].append(f"plan {n} {pe['id']}")
        presents = {x["id"] for x in visibles}
        for d in dialogues(p):
            if d.get("parle") not in b.persos:
                err["persos_existants"].append(f"plan {n} parle={d.get('parle')}")
            elif d["parle"] not in presents and not d.get("hors_champ"):
                err["parleur_present"].append(f"plan {n} {d['parle']}")
        if not p.get("mouvement") and not p.get("timeline"):
            err["mouvement_present"].append(f"plan {n}")
    return err


# ====================================================================== fichiers (images, clips)
def numero_fichier(f):
    """« 03.mp4 » ou « 3-essai.mp4 » → 3 ; None si le nom ne commence pas par un numéro."""
    m = re.match(r"(\d+)", Path(f).stem)
    return int(m.group(1)) if m else None


def associer_clips(clips, numeros):
    """{n du plan: clip} d'après le numéro en tête du nom de fichier, même s'il manque des clips.
    None si les noms ne permettent pas de trancher (sans numéro, deux fois le même, numéro sans plan)."""
    nums = [numero_fichier(c) for c in clips]
    if None in nums or len(set(nums)) != len(nums) or not set(nums) <= set(numeros):
        return None
    return dict(zip(nums, clips))


def _lister(dos, ext):
    return sorted(f for f in dos.iterdir() if f.suffix.lower() in ext) if dos.is_dir() else []


def nom_image(n, fin=False):
    """Nom attendu de l'image d'un plan (affiché par pack.py, retrouvé ici)."""
    return f"images/{n:02d}{'-fin' if fin else ''}.png"


# ====================================================================== vue canonique
def construire(b, nom, ep):
    """Le storyboard (bible/storyboard.schema.json). `ep` doit passer structure() ; une référence inconnue ne plante
    pas (nom null), c'est references() qui la signale."""
    dos = b.episodes / nom
    images = _lister(dos / "images", EXT_IMAGE)
    clips = _lister(dos / "clips", EXT_CLIP)
    numeros = [p["n"] for p in ep["plans"]]
    par_plan = associer_clips(clips, numeros)
    alertes = []
    if par_plan is None:
        alertes.append("clips/ : noms ambigus (sans numéro, numéro en double ou sans plan) : " + ", ".join(c.name for c in clips)
                       + ". monter.py les prendra dans l'ordre ; les renommer 01.mp4, 02.mp4…")

    def image(p, fin):
        n, img = p["n"], image_plan(p, fin)
        trouvees = [f for f in images if re.fullmatch(rf"0*{n}{'-fin' if fin else ''}", f.stem)]
        if len(trouvees) > 1:
            alertes.append(f"plan {n} : plusieurs images {'de fin' if fin else 'de début'} ({', '.join(f.name for f in trouvees)})")
        return {"id": f"p{n:02d}-{'fin' if fin else 'debut'}",
                "fichier": f"images/{trouvees[0].name}" if trouvees else nom_image(n, fin), "present": bool(trouvees),
                "cadrage": img["cadrage"], "angle": img["angle"],
                "personnages": [{"id": x["id"], "tenue": x.get("tenue") or "base", "place": x.get("place"), "jeu": x.get("jeu")}
                                for x in img["persos"]],
                "detail": img["detail_image"], "texte_decor": img["texte_decor"]}

    avec_fin = {p["n"] for p in ep["plans"] if p.get("fin")}
    for f in images:
        m = re.fullmatch(r"(\d+)(-fin)?", f.stem)
        if m and int(m[1]) not in numeros:
            alertes.append(f"images/{f.name} : aucun plan {int(m[1])} dans l'épisode")
        elif m and m[2] and int(m[1]) not in avec_fin:
            alertes.append(f"images/{f.name} : le plan {int(m[1])} n'a pas d'image de fin prévue (champ fin absent)")

    plans = []
    for p in ep["plans"]:
        n = p["n"]
        pid = f"p{n:02d}"
        debut, fin = image(p, False), image(p, True) if p.get("fin") else None
        dits = []
        for i, d in enumerate(dialogues(p), 1):
            a, z = bornes(d["t"])
            dits.append({"id": f"{pid}-d{i}", "debut": a, "fin": z, "parle": d.get("parle"), "hors_champ": bool(d.get("hors_champ")),
                         "emotion": d.get("emotion") or None, "fonction": d.get("fonction"), "texte": d["texte"]})
        actions = []
        for e in timeline(p):
            if e.get("action"):
                a, z = bornes(e["t"])
                actions.append({"debut": a, "fin": z, "action": e["action"], "son": e.get("son")})
        ids = [x["id"] for x in debut["personnages"] + (fin["personnages"] if fin else [])] + [d["parle"] for d in dits]
        clip = (par_plan or {}).get(n)
        plans.append({
            "id": pid, "n": n, "role": p.get("role"), "duree": duree_plan(p), "lieu": p["lieu"], "lumiere": p["lumiere"],
            "camera": p["camera"], "comprendre": p.get("comprendre"), "muet": p.get("muet"), "texte_ecran": p.get("texte_ecran") or None,
            "personnages": [i for i in dict.fromkeys(ids) if i], "image_debut": debut, "image_fin": fin,
            "dialogues": dits, "timeline": actions,
            "clip": {"id": f"{pid}-clip", "fichier": f"clips/{clip.name if clip else f'{n:02d}.mp4'}", "present": bool(clip),
                     "image_debut": debut["id"], "image_fin": fin["id"] if fin else None,
                     "garder": p.get("garder")}})

    utilises = dict.fromkeys(i for p in plans for i in p["personnages"])

    def portrait(pid):
        ref = b.persos.get(pid, {}).get("ref") or f"refs/{pid}.png"
        return {"fichier": ref, "present": (b.dossier / ref).is_file()}

    return {
        "schema": VERSION, "id": f"{b.id}/{nom}", "projet": b.id, "episode": nom, "numero": ep["numero"], "titre": ep["titre"],
        "type": b.projet.get("type", "unique"), "duree_rush": sum(p["duree"] for p in plans),
        "personnages": [{"id": i, "nom": b.persos.get(i, {}).get("nom"), "portrait": portrait(i),
                         "plans": [p["id"] for p in plans if i in p["personnages"]]} for i in utilises],
        "lieux": [{"id": i, "nom": b.lieux.get(i, {}).get("nom"), "plans": [p["id"] for p in plans if p["lieu"] == i]}
                  for i in dict.fromkeys(p["lieu"] for p in plans)],
        "plans": plans, "alertes_fichiers": alertes}


# ====================================================================== affichage
def afficher(sb, erreurs):
    print(f"══ Storyboard · {sb['id']} · {sb['titre']} ({len(sb['plans'])} plans, {sb['duree_rush']} s de rush)\n")

    def etat(x):
        return "—" if x is None else ("✓ " if x["present"] else "· ") + x["fichier"].split("/")[-1]

    print(f"{'plan':5}{'durée':7}{'lieu':22}{'image début':16}{'image fin':16}{'clip':14}personnages (parle*)")
    for p in sb["plans"]:
        voix = {d["parle"] for d in p["dialogues"]}
        print(f"{p['id']:5}{str(p['duree']) + ' s':7}{p['lieu'][:20]:22}{etat(p['image_debut']):16}{etat(p['image_fin']):16}"
              f"{etat(p['clip']):14}" + ", ".join(i + ("*" if i in voix else "") for i in p["personnages"]))

    print("\nERREURS TECHNIQUES (références, bloquantes)")
    print("\n".join(f"  - {m}" for liste in erreurs.values() for m in liste) or "  aucune")

    print("\nFICHIERS (avancement, jamais bloquant ; ✓ présent, · à faire)")
    for quoi, xs in (("portraits", [x["portrait"] for x in sb["personnages"]]),
                     ("images de début", [p["image_debut"] for p in sb["plans"]]),
                     ("images de fin", [p["image_fin"] for p in sb["plans"] if p["image_fin"]]),
                     ("clips", [p["clip"] for p in sb["plans"]])):
        print(f"  {quoi} : {sum(x['present'] for x in xs)}/{len(xs)}")
    for a in sb["alertes_fichiers"]:
        print(f"  ⚠ {a}")
    print("\nContrôle complet (timecodes, conformité) et avis éditorial : python outils/verifier.py "
          + sb["id"].replace("/", " "))


def main():
    from verifier import charger  # même chargement que le contrôle qualité : JSON illisible et champs manquants compris
    projet, nom = args_projet(sys.argv[1:])
    b, ep, rap = charger(projet, nom)
    if ep is None:
        print("ERREURS TECHNIQUES (épisode illisible)")
        for x in rap.res:
            if x["niveau"] == "ÉCHEC":
                print(f"  - {x['regle']} — {x['mesure']}")
        sys.exit(1)
    sb, erreurs = construire(b, nom, ep), references(b, ep)
    if "--json" in sys.argv:
        print(json.dumps(sb, ensure_ascii=False, indent=2))
        for m in (m for liste in erreurs.values() for m in liste):
            print(f"ERREUR TECHNIQUE : {m}", file=sys.stderr)
    else:
        afficher(sb, erreurs)
    sys.exit(1 if any(erreurs.values()) else 0)


if __name__ == "__main__":
    main()
