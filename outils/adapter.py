"""Prépare une vidéo TikTok téléchargée pour son adaptation (commande /adapter-video).

Usage :
    python outils/adapter.py                          # le .mp4 le plus récent de Téléchargements dont le nom porte un id TikTok
    python outils/adapter.py fichier.mp4              # ce fichier
    python outils/adapter.py fichier.mp4 --lien URL   # + statistiques publiques lues sur le lien (sans retélécharger)

1. Copie le fichier (sans le déplacer ni le supprimer) dans sources/videos/<id>/<id>.mp4.
   id = numéro TikTok trouvé dans le nom du fichier (snaptik_7690…_v3.mp4), sinon local-AAAAMMJJ-<nom>.
2. Analyse (analyse.py : transcription, plans) si ce n'est pas déjà fait.
3. Statistiques : relevées sur le lien s'il est donné, sinon reprises d'un meta.json déjà présent,
   sinon INCONNUES (null). Jamais déduites. meta.stats dit d'où elles viennent.
4. Découpage (copier.py, inchangé) : analyses/<id>/decoupage.md + planches.
Ensuite Claude suit .claude/skills/adapter-video/SKILL.md.
"""
import argparse
import json
import re
import shutil
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import ANALYSES, SOURCES, ecrire_json, lire_json, run  # noqa: E402

TELECHARGEMENTS = Path.home() / "Downloads"
EXTENSIONS = (".mp4", ".mov", ".webm")
ID_TIKTOK = re.compile(r"(?<!\d)(\d{19})(?!\d)")
STATS = ("vues", "likes", "commentaires", "partages", "favoris", "abonnes", "compte", "date")


def id_tiktok(nom):
    m = ID_TIKTOK.search(nom)
    return m.group(1) if m else None


def identifiant(fichier, jour=None):
    """Id TikTok du nom de fichier, sinon local-AAAAMMJJ-<nom simplifié>."""
    vid = id_tiktok(Path(fichier).name)
    if vid:
        return vid
    nom = unicodedata.normalize("NFKD", Path(fichier).stem).encode("ascii", "ignore").decode().lower()
    nom = re.sub(r"[^a-z0-9]+", "-", nom).strip("-")[:40] or "video"
    return f"local-{(jour or date.today()):%Y%m%d}-{nom}"


def choisir_fichier(arg=None, dossier=None):
    """Le fichier donné, sinon la vidéo la plus récente de Téléchargements dont le nom porte un id TikTok
    (les autres .mp4 de Téléchargements sont souvent nos propres clips Grok : jamais pris par défaut)."""
    if arg:
        f = Path(arg)
        if not f.is_file() or f.suffix.lower() not in EXTENSIONS:
            raise SystemExit(f"Fichier vidéo introuvable : {arg}")
        return f
    dossier = Path(dossier or TELECHARGEMENTS)
    videos = sorted((f for f in dossier.glob("*") if f.suffix.lower() in EXTENSIONS),
                    key=lambda f: f.stat().st_mtime, reverse=True)
    tiktok = [f for f in videos if id_tiktok(f.name)]
    if tiktok:
        return tiktok[0]
    recents = "\n".join(f"  {f}" for f in videos[:5]) or "  (aucune vidéo)"
    raise SystemExit(f"Aucune vidéo TikTok (nom avec un id) dans {dossier}. Donner le chemin du fichier :\n{recents}")


def importer(src, vid):
    """Copie src dans sources/videos/<id>/<id><ext> ; ne touche jamais à l'original."""
    dest = SOURCES / "videos" / vid / f"{vid}{src.suffix.lower()}"
    if src.resolve() != dest.resolve() and not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    return dest


def stats_du_lien(lien):
    """Statistiques publiques du lien via yt-dlp, sans télécharger la vidéo. {} si impossible."""
    from analyse import YTDLP
    from corpus import depuis_epoch
    try:
        out = run(YTDLP + ["--skip-download", "-J", lien])
        info = json.loads(out[out.index("{"):])
    except (SystemExit, ValueError, OSError):
        return {}
    return {"vues": info.get("view_count"), "likes": info.get("like_count"),
            "commentaires": info.get("comment_count"), "partages": info.get("repost_count"),
            "favoris": info.get("save_count"), "abonnes": info.get("channel_follower_count"),
            "compte": info.get("uploader") or info.get("channel"), "date": info.get("upload_date"),
            "releve_le": depuis_epoch(info.get("epoch")),
            "description": info.get("description") or info.get("title")}


def fusionner_meta(meta, ancien=None, du_lien=None, lien=None, fichier=None):
    """Meta finale. Priorité : lien (relevé frais) > meta.json déjà présent > rien.
    Une stat absente reste null : jamais estimée."""
    m = dict(meta)
    for k in ("vues", "likes", "commentaires", "partages", "favoris", "abonnes"):
        m.pop(f"taux_{k}", None)
    origine = "inconnues"
    if ancien and any(ancien.get(k) is not None for k in STATS):
        for k, v in ancien.items():
            if v is not None and (k in STATS or m.get(k) is None) and not k.startswith("taux_"):
                m[k] = v
        origine = "reprises d'une analyse précédente"
    if du_lien and du_lien.get("vues") is not None:
        m.update({k: v for k, v in du_lien.items() if v is not None})
        origine = "relevées sur le lien"
    m["url"] = lien or (ancien or {}).get("url") or (f"https://www.tiktok.com/video/{m['id']}" if id_tiktok(str(m.get("id"))) else None)
    if fichier:
        m["fichier"] = fichier
    m["stats"] = origine
    if m.get("vues"):
        for k in ("likes", "commentaires", "partages", "favoris"):
            if m.get(k) is not None:
                m[f"taux_{k}"] = round(m[k] / m["vues"] * 100, 2 if k == "likes" else 3)
    return m


def ligne_stats(m):
    if m.get("vues") is None:
        return "statistiques de la source : INCONNUES (ni lien ni relevé) : ne rien en déduire"
    autres = ", ".join(f"{k} {m[k]}" for k in ("likes", "commentaires", "partages") if m.get(k) is not None)
    return f"statistiques ({m['stats']}) : {m['vues']} vues" + (f", {autres}" if autres else "")


def preparer(arg=None, lien=None):
    src = choisir_fichier(arg)
    vid = identifiant(src)
    mp4 = importer(src, vid)
    dos = ANALYSES / vid
    ancien = lire_json(dos / "meta.json") if (dos / "meta.json").exists() else None
    from analyse import analyser
    analyser(str(mp4))  # ne refait rien si brut.json existe déjà
    if not (dos / "brut.json").exists():
        raise SystemExit(f"Analyse impossible pour {mp4}")
    brut = lire_json(dos / "brut.json")
    meta = fusionner_meta(brut["meta"], ancien, stats_du_lien(lien) if lien else None, lien, src.name)
    brut["meta"] = meta
    ecrire_json(dos / "meta.json", meta)
    ecrire_json(dos / "brut.json", brut)
    from copier import traiter
    traiter(str(mp4))
    print(f"source : {src}\nid : {vid}\n{ligne_stats(meta)}")
    return vid


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("fichier", nargs="?")
    ap.add_argument("--lien")
    a = ap.parse_args()
    preparer(a.fichier, a.lien)


if __name__ == "__main__":
    main()
