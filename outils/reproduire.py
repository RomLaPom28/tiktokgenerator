"""Mode reproduction fidèle d'une vidéo de référence (commande /reproduire, en construction).

Usage :
    python3 outils/reproduire.py images <id> [--plans 4,9] [--seuil 10]

images : extrait les images de référence de chaque plan de analyses/<id>/plans.json (analyse.py), depuis la vidéo
         sources/videos/<id>/<id>.mp4 (PC : la vidéo n'est pas dans le dépôt).
  - par défaut UNE image représentative par plan : la plus nette de trois instants (40, 50, 60 % du plan) ;
  - TROIS images (début, milieu, fin) si un mouvement significatif est détecté (écart entre les images du plan
    au-dessus de --seuil) ou si le plan est demandé avec --plans (demande gardée pour les relances suivantes) ;
  - pleine résolution, sans redimensionnement : sources/videos/<id>/plans/007.png (ou 007-a/b/c.png), hors Git,
    à joindre dans ChatGPT ;
  - copie légère, 540 px de large, versionnée : analyses/<id>/plans/007.jpg (ou 007-a/b/c.jpg), pour l'analyse
    et pack.html ; plus analyses/<id>/plans/index.json (plan, instants, score de mouvement, mode, images).
Les planches de copier.py ne sont pas touchées. Une relance réécrit seulement les fichiers NNN(-a|-b|-c) de ces
deux dossiers.
"""
import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import ANALYSES, SOURCES, duree, ecrire_json, lire_json, run  # noqa: E402

EXT_VIDEO = (".mp4", ".mov", ".webm")
CANDIDATS = (0.4, 0.5, 0.6)      # instants (part du plan) parmi lesquels on prend l'image la plus nette
SEUIL_MOUVEMENT = 10.0           # écart moyen (0-255) entre deux images du plan, réduites en gris
DUREE_MIN_MOUVEMENT = 1.0        # sous 1 s, pas de détection automatique (trois images trop proches)
VIGNETTE = (36, 64)              # taille de comparaison du mouvement
LARGEUR_LEGERE = 540
NOM = re.compile(r"^\d{3}(-[abc])?\.(png|jpg)$")


# ====================================================================== mesures sur les images
def nettete(img):
    """Variance des contours d'une version réduite : plus c'est haut, plus l'image est nette."""
    from PIL import ImageFilter, ImageStat
    g = img.convert("L")
    g = g.resize((270, max(1, round(g.height * 270 / g.width))))
    return ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).var[0]


def ecart(a, b):
    """Écart moyen (0-255) entre deux images réduites en gris : 0 = identiques."""
    from PIL import ImageChops, ImageStat
    va, vb = (x.convert("L").resize(VIGNETTE) for x in (a, b))
    return ImageStat.Stat(ImageChops.difference(va, vb)).mean[0]


def mouvement(debut, milieu, fin):
    """Le plus grand écart entre début, milieu et fin : un geste qui revient à sa position reste visible au milieu."""
    return max(ecart(debut, milieu), ecart(milieu, fin), ecart(debut, fin))


# ====================================================================== vidéo et plans
def trouver_video(vid, sources=None):
    dos = Path(sources or SOURCES) / "videos" / vid
    videos = sorted(f for f in dos.glob("*") if f.suffix.lower() in EXT_VIDEO) if dos.exists() else []
    if not videos:
        raise SystemExit(f"Vidéo introuvable dans {dos} (elle reste sur le PC : lancer depuis le PC).")
    return videos[0]


def lire_plans(vid, analyses=None):
    f = Path(analyses or ANALYSES) / vid / "plans.json"
    if not f.exists():
        raise SystemExit(f"{f} introuvable : analyser d'abord la vidéo (adapter.py ou analyse.py).")
    return lire_json(f)["plans"]


def instants(p, total):
    """Début, candidats du milieu, fin, en restant dans le plan et avant la dernière image de la vidéo."""
    d = p["fin"] - p["debut"]
    marge = min(0.2, d * 0.1)
    dernier = max(0.0, total - 0.1)

    def borne(t):
        return round(min(max(t, p["debut"]), dernier), 3)
    return borne(p["debut"] + marge), [borne(p["debut"] + d * x) for x in CANDIDATS], borne(p["fin"] - marge)


def extraire(video, t, sortie):
    """Une image à l'instant t, à la résolution de la vidéo (aucun filtre d'échelle)."""
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video),
         "-frames:v", "1", str(sortie)])
    if not sortie.exists() or sortie.stat().st_size == 0:
        raise SystemExit(f"Aucune image extraite à {t:.2f} s de {video}")
    return sortie


def copie_legere(png, jpg):
    from PIL import Image
    with Image.open(png) as im:
        im = im.convert("RGB")
        if im.width > LARGEUR_LEGERE:  # jamais d'agrandissement
            im = im.resize((LARGEUR_LEGERE, round(im.height * LARGEUR_LEGERE / im.width)), Image.LANCZOS)
        im.save(jpg, quality=85)


def nettoyer(dos):
    for f in dos.glob("*"):
        if NOM.match(f.name):
            f.unlink()


# ====================================================================== commande images
def images(vid, plans_demandes=(), seuil=SEUIL_MOUVEMENT, sources=None, analyses=None):
    """Extrait les images de référence ; renvoie l'index écrit dans analyses/<id>/plans/index.json."""
    from PIL import Image
    sources, analyses = Path(sources or SOURCES), Path(analyses or ANALYSES)
    video = trouver_video(vid, sources)
    plans = lire_plans(vid, analyses)
    numeros = {p["n"] for p in plans}
    inconnus = sorted(set(plans_demandes) - numeros)
    if inconnus:
        raise SystemExit(f"Plans inconnus : {', '.join(map(str, inconnus))} (plans 1 à {max(numeros)})")
    plein, leger = sources / "videos" / vid / "plans", analyses / vid / "plans"
    index_f = leger / "index.json"
    deja = {x["n"] for x in lire_json(index_f).get("plans", []) if x.get("mode") == "demande"} if index_f.exists() else set()
    demandes = (deja | set(plans_demandes)) & numeros
    total = duree(video)
    plein.mkdir(parents=True, exist_ok=True)
    leger.mkdir(parents=True, exist_ok=True)
    nettoyer(plein)
    nettoyer(leger)
    entrees, resolution = [], None
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for p in plans:
            t_a, t_mil, t_c = instants(p, total)
            cand = [extraire(video, t, tmp / f"m{i}.png") for i, t in enumerate(t_mil)]
            ims = [Image.open(f) for f in cand]
            k = max(range(len(ims)), key=lambda i: (nettete(ims[i]), -abs(i - 1)))  # à égalité : le milieu
            a, c = extraire(video, t_a, tmp / "a.png"), extraire(video, t_c, tmp / "c.png")
            with Image.open(a) as ia, Image.open(c) as ic:
                score = round(mouvement(ia, ims[1], ic), 2)
                resolution = resolution or [ia.width, ia.height]
            for im in ims:
                im.close()
            d = p["fin"] - p["debut"]
            mode = ("demande" if p["n"] in demandes
                    else "mouvement" if score >= seuil and d >= DUREE_MIN_MOUVEMENT else "une")
            choisis = ([(f"{p['n']:03d}-a", a, t_a), (f"{p['n']:03d}-b", cand[k], t_mil[k]),
                        (f"{p['n']:03d}-c", c, t_c)] if mode != "une"
                       else [(f"{p['n']:03d}", cand[k], t_mil[k])])
            for nom, src, _ in choisis:
                shutil.copyfile(src, plein / f"{nom}.png")
                copie_legere(src, leger / f"{nom}.jpg")
            entrees.append({"n": p["n"], "debut": p["debut"], "fin": p["fin"], "mode": mode, "mouvement": score,
                            "images": [{"nom": nom, "t": t} for nom, _, t in choisis]})
    index = {"source": vid, "video": video.name, "resolution": resolution, "seuil": seuil,
             "plein": f"sources/videos/{vid}/plans/<nom>.png (hors Git)", "leger": f"analyses/{vid}/plans/<nom>.jpg",
             "plans": entrees}
    ecrire_json(index_f, index)
    return index


def afficher(index):
    print(f"{index['source']} · {index['resolution'][0]}x{index['resolution'][1]} · seuil de mouvement {index['seuil']}")
    print(" plan  durée  mouvement  mode       images")
    for x in index["plans"]:
        print(f" {x['n']:>4}  {x['fin'] - x['debut']:5.1f}  {x['mouvement']:9.1f}  {x['mode']:<9}  "
              + " ".join(i["nom"] for i in x["images"]))
    n = sum(len(x["images"]) for x in index["plans"])
    trois = sum(1 for x in index["plans"] if x["mode"] != "une")
    print(f"{len(index['plans'])} plans, {trois} en trois images, {n} images\n"
          f"  pleine résolution : {index['plein']}\n  copies légères : {index['leger']}")


def liste_plans(txt):
    try:
        return {int(x) for x in str(txt).replace(" ", "").split(",") if x}
    except ValueError:
        raise argparse.ArgumentTypeError(f"--plans attend des numéros séparés par des virgules : {txt}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sous = ap.add_subparsers(dest="commande", required=True)
    im = sous.add_parser("images", help="images de référence de chaque plan")
    im.add_argument("id")
    im.add_argument("--plans", type=liste_plans, default=set(), help="plans en trois images, ex. 4,9")
    im.add_argument("--seuil", type=float, default=SEUIL_MOUVEMENT, help="seuil de mouvement (0-255)")
    a = ap.parse_args(argv)
    if a.commande == "images":
        afficher(images(a.id, a.plans, a.seuil))


if __name__ == "__main__":
    main()
