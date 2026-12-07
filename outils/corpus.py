"""Catalogue central des vidéos des comptes étudiés et historique daté de leurs statistiques.

Inventaire seulement : métadonnées publiques, AUCUN fichier vidéo téléchargé (le téléchargement reste à analyse.py).

Usage :
  python outils/corpus.py ajouter <compte|lien> [...] [--niche NOM]   suivre un compte
  python outils/corpus.py importer [--niche NOM]         reprendre analyses/ et sources/liens.txt (hors ligne, rejouable)
  python outils/corpus.py actualiser [compte ...] [--niche NOM] [--max 500] [--force]     inventaire + relevé daté (PC)
  python outils/corpus.py completer [id ...] [--max 50]  relevé vidéo par vidéo : celles sans relevé daté (PC)
  python outils/corpus.py reprendre [--echecs] [--definitifs]    relancer ce qui n'est pas terminé (PC)
  python outils/corpus.py etat                           comptes, vidéos, champs disponibles, opérations
  python outils/corpus.py stats [compte] [--limite 20]   derniers relevés
  python outils/corpus.py sans-donnees                   vidéos sans relevé exploitable, et pourquoi
  python outils/corpus.py classer [compte ...] [--methode consensus|rang|mediane|ecart] [--categorie forte] [--detail]
  python outils/corpus.py evolution <id>                 tous les relevés d'une vidéo
  python outils/corpus.py comparer <compte> [--du AAAA-MM-JJ] [--au AAAA-MM-JJ]     deux dates de relevé
  python outils/corpus.py echantillon [--taille 30] [--niche NOM] [--comptes a,b] [--nouvelles] [--nom NOM] [--graine 1]
  python outils/corpus.py liens <echantillon>            liens pas encore analysés, pour analyse.py
  python outils/corpus.py journal [--limite 20]          dernières erreurs

Stockage (corpus/) :
  comptes.json               comptes suivis
  videos/@<compte>.json      fiche stable de chaque vidéo (jamais de statistiques dedans)
  releves/@<compte>.csv      un relevé par ligne, ajout seulement, jamais réécrit
  etats.json                 état de chaque opération (reprise)
  journal.jsonl              erreurs et anomalies
  echantillons/<nom>.json    sélections figées
Présence du fichier vidéo et état d'analyse : lus sur le disque (analyses/, sources/videos/), jamais recopiés.

Cellule d'un relevé : nombre (0 = vrai zéro) · ND = la source a répondu sans cette donnée · vide = jamais demandé ·
ERR = valeur reçue illisible. Date de relevé vide = date inconnue (anciennes analyses) : jamais devinée, jamais
utilisée pour classer ou mesurer une évolution.
"""
import argparse
import csv
import datetime as dt
import io
import json
import math
import os
import random
import re
import statistics as st
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import STUDIO, lire_json  # noqa: E402

STATS = ("vues", "likes", "commentaires", "partages", "favoris")
CLES_YTDLP = {"vues": "view_count", "likes": "like_count", "commentaires": "comment_count",
              "partages": "repost_count", "favoris": "save_count"}
COLONNES = ["id", "releve_le", *STATS, "source", "fiabilite"]
INDISPONIBLE, ERREUR = "ND", "ERR"
LIBELLE_CASE = {INDISPONIBLE: "indisponible", ERREUR: "erreur", None: "non récupéré"}
SANS_COMPTE = "_sans-compte"
STATUTS = {"a_traiter": "à traiter", "en_cours": "en cours", "termine": "terminé", "echec_temporaire": "échec temporaire",
           "echec_definitif": "échec définitif", "a_reessayer": "à réessayer"}
CATEGORIES = {"forte": "fortes", "intermediaire": "intermédiaires", "faible": "faibles", "non_evaluable": "non évaluables"}
PASSAGES_MAX = 3      # message ambigu (compte supprimé ou blocage ?) : définitif après 3 lancements séparés
ATTENTES = (15, 60)   # secondes avant les nouveaux essais d'une erreur temporaire
COUPE_CIRCUIT = 5     # échecs d'affilée avant d'arrêter le lot : la plateforme limite sans doute, on n'insiste pas
PARAMS = {"methode": "consensus", "age_min": 7.0, "fenetre": 45, "min_comparables": 8, "fraicheur": 14,
          "haut": 2.0, "bas": 0.5, "part": 1 / 3, "z": 1.0}


# ====================================================================== dates et nombres
def maintenant():
    return dt.datetime.now(dt.timezone.utc)


def iso(d):
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def depuis_epoch(x):
    return iso(dt.datetime.fromtimestamp(x, dt.timezone.utc)) if isinstance(x, (int, float)) and x > 0 else None


def lire_date(s):
    """'2026-12-03T10:00:00Z' ou '2026-12-03' (jour connu seulement : midi UTC) -> datetime UTC ; None si absent ou illisible."""
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except ValueError:
        return None
    if d is None:
        return None
    if len(s) == 10:
        d = d.replace(hour=12)
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def jours(a, b):
    return (b - a).total_seconds() / 86400


def pas_affichage(v):
    """TikTok arrondit : à la centaine dès 10 000, à 100 000 dès 1 M. 1 = valeur exacte."""
    pas = 100_000 if v >= 1_000_000 else 100 if v >= 10_000 else 1
    return pas if v % pas == 0 else 1


def nb(v):
    if not isinstance(v, (int, float)):
        return LIBELLE_CASE.get(v, "non récupéré")
    return f"{v:,.0f}".replace(",", " ")


def normaliser_compte(x):
    """'@Nom', 'nom', lien de compte ou de vidéo -> 'nom'."""
    m = re.search(r"tiktok\.com/@([\w.-]+)", x) or re.fullmatch(r"@?([\w.-]+)", x.strip())
    if not m:
        raise SystemExit(f"Compte illisible : {x} (attendu : @nom ou https://www.tiktok.com/@nom)")
    return m.group(1).lower()


# ====================================================================== source (yt-dlp, données publiques seulement)
class ErreurRecup(Exception):
    """nature : temporaire (réseau, limite), ambigue (supprimé OU bloqué, TikTok ne le dit pas), definitive."""

    def __init__(self, message, nature="temporaire"):
        super().__init__(message)
        self.nature = nature


def nature_erreur(msg):
    m = msg.lower()
    if any(x in m for x in ("account is private", "does not have any videos", "has been removed", "http error 404",
                            "unsupported url", "status code 10204", "status code 10216", "status code 10222")):
        return "definitive"
    if any(x in m for x in ("unable to extract secondary user id", "your ip address is blocked", "log into an account",
                            "login required", "requiring login", "video not available")):
        return "ambigue"
    return "temporaire"


class SourceYtdlp:
    """Ni cookies, ni proxy, ni connexion : ce qui n'est pas public reste indisponible."""
    nom = "yt-dlp"
    base = [sys.executable, "-m", "yt_dlp", "--no-warnings", "--ignore-config", "--socket-timeout", "30", "--retries", "2",
            "--extractor-retries", "2", "--sleep-requests", "1.5"]

    def _lignes(self, args, delai):
        """Rend les entrées au fil de l'eau : une coupure au milieu ne perd pas ce qui est déjà reçu."""
        p = subprocess.Popen(self.base + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8", errors="replace")
        err, expire = [], threading.Event()
        lecteur = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)
        lecteur.start()

        def tuer():
            expire.set()
            p.kill()
        minuteur = threading.Timer(delai, tuer)
        minuteur.start()
        try:
            for ligne in p.stdout:
                if ligne.strip():
                    try:
                        yield json.loads(ligne)
                    except ValueError:
                        yield {"_illisible": ligne[:200]}
            p.wait()
        finally:
            minuteur.cancel()
            if p.poll() is None:
                p.kill()
                p.wait()
            lecteur.join(5)
            p.stdout.close()
            p.stderr.close()
        if expire.is_set():
            raise ErreurRecup(f"délai de {delai} s dépassé")
        if p.returncode:
            msg = " ".join("".join(err).split())[-400:] or f"yt-dlp code {p.returncode}"
            raise ErreurRecup(msg, nature_erreur(msg))

    def lister(self, compte, maxi):
        return self._lignes(["--flat-playlist", "-j", "--playlist-end", str(maxi), f"https://www.tiktok.com/@{compte}"], 1200)

    def video(self, url):
        for e in self._lignes(["-j", "--skip-download", "--no-playlist", url], 180):
            return e
        raise ErreurRecup("réponse vide")


def lire_entree(e):
    """Entrée yt-dlp -> (fiche stable, statistiques). Absent ≠ zéro ; illisible ≠ absent."""
    vid = str(e.get("id") or "")
    if not re.fullmatch(r"\d{8,}", vid):
        raise ValueError(f"entrée sans identifiant de vidéo valide : {str(e.get('_illisible') or vid)[:80]}")
    stats = {}
    for k, cle in CLES_YTDLP.items():
        v = e.get(cle)
        if v is None:
            stats[k] = INDISPONIBLE
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
            stats[k] = int(v)
        else:
            stats[k] = ERREUR
    publie, precision = depuis_epoch(e.get("timestamp")), "seconde"
    if not publie and re.fullmatch(r"\d{8}", str(e.get("upload_date") or "")):
        d = e["upload_date"]
        publie, precision = f"{d[:4]}-{d[4:6]}-{d[6:]}", "jour"
    artistes = e.get("artists") or ([e["artist"]] if e.get("artist") else [])
    fiche = {
        "id": vid, "url": e.get("webpage_url") or e.get("url"),
        "compte_id": str(e["uploader_id"]) if e.get("uploader_id") else None,
        "compte_utilisateur": e.get("uploader"), "compte_nom": e.get("channel"),
        "description": e.get("description") or e.get("title"),
        "publie_le": publie, "publie_precision": precision if publie else None,
        "duree_s": e.get("duration") if isinstance(e.get("duration"), (int, float)) else None,
        "musique": e.get("track"), "musique_auteur": ", ".join(map(str, artistes)) or None,
    }
    return fiche, stats, depuis_epoch(e.get("epoch"))


CHAMPS_FICHE = ("url", "compte_id", "compte_utilisateur", "compte_nom", "description", "publie_le", "duree_s", "musique",
                "musique_auteur")


# ====================================================================== stockage
def ecrire_atomique(f, data):
    """Écrit à côté puis remplace : une coupure ne laisse jamais un fichier à moitié écrit."""
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for essai in range(5):
        try:
            os.replace(tmp, f)
            return
        except PermissionError:  # Windows : antivirus ou éditeur qui tient le fichier un instant
            if essai == 4:
                raise
            time.sleep(0.2)


class Corpus:
    def __init__(self, racine=None):
        racine = Path(racine or STUDIO)
        self.dos, self.analyses, self.mp4 = racine / "corpus", racine / "analyses", racine / "sources" / "videos"
        self.liens = racine / "sources" / "liens.txt"
        self.comptes = self._json("comptes.json", {})
        self.etats = self._json("etats.json", {})
        self.videos, self.ou = {}, {}   # id -> fiche ; id -> clé du fichier (compte)
        self.alertes = []
        for f in sorted((self.dos / "videos").glob("*.json")):
            cle = f.stem.lstrip("@")
            for vid, v in lire_json(f).items():
                if vid in self.videos:
                    self.alertes.append(f"vidéo {vid} présente dans deux fichiers : {self.ou[vid]} et {cle} (première gardée)")
                    continue
                self.videos[vid], self.ou[vid] = v, cle
        self.releves = defaultdict(list)
        for f in sorted((self.dos / "releves").glob("*.csv")):
            self._lire_releves(f)
        for rs in self.releves.values():
            rs.sort(key=lambda r: r["releve_le"] or "")

    def _json(self, nom, defaut):
        f = self.dos / nom
        return lire_json(f) if f.exists() else defaut

    @staticmethod
    def _nom(cle):
        return cle if cle.startswith("_") else f"@{cle}"

    def _lire_releves(self, f):
        for n, r in enumerate(csv.DictReader(io.StringIO(f.read_text(encoding="utf-8")), delimiter=";"), 2):
            try:
                if None in r or None in r.values() or not re.fullmatch(r"\d{8,}", r["id"]):
                    raise ValueError
                x = {k: r[k] or None for k in COLONNES}
                for k in STATS:
                    if x[k] not in (None, INDISPONIBLE, ERREUR):
                        x[k] = int(x[k])
                if x["releve_le"] and not lire_date(x["releve_le"]):
                    raise ValueError
            except (ValueError, KeyError):
                self.alertes.append(f"{f.name} ligne {n} illisible : ignorée")
                continue
            self.releves[x["id"]].append(x)

    def sauver_comptes(self):
        ecrire_atomique(self.dos / "comptes.json", self.comptes)

    def sauver_videos(self, *cles):
        for cle in set(cles):
            d = {i: self.videos[i] for i in sorted(self.videos) if self.ou[i] == cle}
            f = self.dos / "videos" / f"{self._nom(cle)}.json"
            if d or f.exists():
                ecrire_atomique(f, d)

    def ajouter_releves(self, cle, nouveaux):
        """Ajout seulement. Un relevé identique pris moins d'une heure avant (reprise après coupure) n'est pas répété."""
        garder = []
        for r in nouveaux:
            r = {k: r.get(k) for k in COLONNES}
            doublon = False
            for a in self.releves[r["id"]]:
                memes = a["source"] == r["source"] and all(a[k] == r[k] for k in STATS)
                if memes and (a["releve_le"] == r["releve_le"] or (a["releve_le"] and r["releve_le"] and abs(
                        jours(lire_date(a["releve_le"]), lire_date(r["releve_le"]))) < 1 / 24)):
                    doublon = True
                    break
            if not doublon:
                garder.append(r)
                self.releves[r["id"]].append(r)
                self.releves[r["id"]].sort(key=lambda x: x["releve_le"] or "")
        if not garder:
            return 0
        f = self.dos / "releves" / f"{self._nom(cle)}.csv"
        f.parent.mkdir(parents=True, exist_ok=True)
        neuf = not f.exists() or f.stat().st_size == 0
        couper = not neuf and not f.read_bytes().endswith(b"\n")  # ligne tronquée par une coupure : ne pas s'y coller
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=COLONNES, delimiter=";", lineterminator="\n")
        if neuf:
            w.writeheader()
        w.writerows({k: "" if v is None else v for k, v in r.items()} for r in garder)
        with open(f, "a", encoding="utf-8", newline="") as h:
            h.write(("\n" if couper else "") + buf.getvalue())
        return len(garder)

    def journal(self, operation, message, nature="anomalie"):
        self.dos.mkdir(parents=True, exist_ok=True)
        with open(self.dos / "journal.jsonl", "a", encoding="utf-8", newline="") as h:
            h.write(json.dumps({"le": iso(maintenant()), "operation": operation, "nature": nature, "message": message},
                               ensure_ascii=False) + "\n")

    def etat(self, op, statut, **champs):
        e = self.etats.setdefault(op, {"passages": 0})
        e.update(statut=statut, maj=iso(maintenant()), **champs)
        ecrire_atomique(self.dos / "etats.json", self.etats)
        return e

    # ------------------------------------------------------------------ fiches
    def fusionner(self, fiche, cle, source, le, via_source=True):
        """Crée ou complète une fiche. Un id n'existe qu'une fois. Une valeur connue n'est jamais remplacée par du vide."""
        vid = fiche["id"]
        neuve = vid not in self.videos
        v = self.videos.setdefault(vid, {"id": vid, "premiere_collecte": le, "champs_absents": []})
        touches = {cle, self.ou.get(vid, cle)}
        if neuve:
            self.ou[vid] = cle
        elif self.ou[vid] == SANS_COMPTE and cle != SANS_COMPTE:  # compte découvert après coup
            self.ou[vid] = cle
        for k in CHAMPS_FICHE:
            x = fiche.get(k)
            if x is None or x == "":
                v.setdefault(k, None)
            elif k == "publie_le" and v.get(k) and v.get("publie_precision") == "seconde" and fiche["publie_precision"] == "jour":
                continue
            else:
                v[k] = x
                if k == "publie_le":
                    v["publie_precision"] = fiche.get("publie_precision")
        if via_source:
            v["champs_absents"] = [k for k in CHAMPS_FICHE if v.get(k) is None]  # demandés à la source, pas fournis
            v["derniere_collecte"] = le
            v["source"] = source
        else:
            v.setdefault("derniere_collecte", None)
            v.setdefault("source", source)
        return neuve, touches

    def statut_local(self, vid):
        """Lu sur le disque à chaque fois : ne peut pas se périmer."""
        d = self.analyses / vid
        a = "aucune"
        for nom, fichier in (("métadonnées", "meta.json"), ("transcrite", "brut.json"), ("fiche", "fiche.md"),
                             ("codée", "mecaniques.json"), ("disséquée", "dissection.json")):
            if (d / fichier).exists():
                a = nom
        dv = self.mp4 / vid
        return {"analyse": a, "video_locale": dv.is_dir() and any(dv.glob("*.mp4"))}

    def dates(self, vid):
        return [r for r in self.releves.get(vid, []) if r["releve_le"]]

    def dernier(self, vid):
        """Dernier relevé DATÉ."""
        d = self.dates(vid)
        return d[-1] if d else None

    def recuperation(self, vid):
        """complète, partielle (champs précisés), non récupérée, erreur."""
        r = self.dernier(vid)
        if not r:
            e = self.etats.get(f"video:{vid}", {})
            if e.get("statut") in ("echec_temporaire", "a_reessayer", "echec_definitif"):
                return "erreur", e.get("erreur") or ""
            return "non récupérée", "aucun relevé daté"
        trous = [f"{k} {LIBELLE_CASE[r[k]]}" for k in STATS if not isinstance(r[k], int)]
        return ("partielle", ", ".join(trous)) if trous else ("complète", "")

    # ------------------------------------------------------------------ comptes et import de l'existant
    def ajouter_compte(self, nom, niche=None):
        cle = normaliser_compte(nom)
        neuf = cle not in self.comptes
        c = self.comptes.setdefault(cle, {
            "utilisateur": cle, "url": f"https://www.tiktok.com/@{cle}", "id": None, "nom": None, "niche": None,
            "ajoute_le": iso(maintenant()), "dernier_inventaire": None, "dernier_inventaire_complet": None})
        if niche:
            c["niche"] = niche
        return cle, neuf

    def importer(self, niche=None):
        """analyses/*/meta.json + comptes de sources/liens.txt. Ne modifie rien là-bas. Rejouable sans doublon."""
        n = Counter()
        if self.liens.exists():
            for ligne in self.liens.read_text(encoding="utf-8").splitlines():
                if not ligne.strip().startswith("#") and "tiktok.com/@" in ligne:
                    cle, neuf = self.ajouter_compte(ligne)
                    n["comptes"] += neuf
        touches, par_cle = set(), defaultdict(list)
        for f in sorted(self.analyses.glob("*/meta.json")):
            vid = f.parent.name
            try:
                m = lire_json(f)
            except ValueError:
                self.journal(f"import:{vid}", "meta.json illisible")
                n["illisibles"] += 1
                continue
            if not re.fullmatch(r"\d{8,}", vid):
                n["sans id TikTok"] += 1
                continue
            cle = SANS_COMPTE
            if m.get("compte"):
                cle, neuf = self.ajouter_compte(m["compte"])
                n["comptes"] += neuf
            if vid in self.videos and self.ou[vid] != SANS_COMPTE:
                cle = self.ou[vid]
            d = str(m.get("date") or "")
            jour = f"{d[:4]}-{d[4:6]}-{d[6:]}" if re.fullmatch(r"\d{8}", d) else None
            fiche = {"id": vid, "url": m.get("url"), "compte_utilisateur": m.get("compte"), "description": m.get("description"),
                     "publie_le": jour, "publie_precision": "jour" if jour else None, "duree_s": m.get("duree"),
                     "musique": m.get("musique")}
            if vid in self.videos:  # déjà inventoriée : l'ancienne analyse comble les trous, n'écrase rien
                fiche = {k: x for k, x in fiche.items() if k == "id" or self.videos[vid].get(k) is None}
                fiche.setdefault("publie_precision", None)
            neuve, t = self.fusionner(fiche, cle, "analyses", iso(maintenant()), via_source=False)
            touches |= t
            n["vidéos nouvelles" if neuve else "vidéos déjà connues"] += 1
            if any(m.get(k) is not None for k in STATS):
                le = m.get("releve_le")
                fiab = ("approximative" if m.get("vues_source") else fiabilite(m, le))
                par_cle[cle].append({"id": vid, "releve_le": le, "source": "analyses", "fiabilite": fiab,
                                     **{k: m.get(k) for k in STATS}})
        if niche:
            for c in self.comptes.values():
                c["niche"] = c["niche"] or niche
        self.sauver_comptes()
        self.sauver_videos(*touches)
        for cle, rs in par_cle.items():
            n["relevés repris"] += self.ajouter_releves(cle, rs)
        return n

    # ------------------------------------------------------------------ récupération
    def _recevoir(self, cle, entrees, source, op):
        """Enregistre un paquet d'entrées. Une entrée illisible est journalisée, les autres passent."""
        compte = self.comptes.get(cle)
        touches, releves, n = {cle}, [], Counter()
        for e in entrees:
            try:
                fiche, stats, le = lire_entree(e)
            except (ValueError, TypeError, AttributeError) as x:
                self.journal(op, str(x))
                n["illisibles"] += 1
                continue
            le = le or iso(maintenant())
            if compte is not None and fiche["compte_id"]:
                if compte["id"] is None:
                    autre = next((k for k, c in self.comptes.items() if c["id"] == fiche["compte_id"] and k != cle), None)
                    if autre:
                        raise ErreurRecup(f"même compte TikTok que @{autre} (renommé) : déjà suivi sous ce nom", "definitive")
                    compte["id"] = fiche["compte_id"]
                if compte["id"] != fiche["compte_id"]:
                    self.journal(op, f"vidéo {fiche['id']} publiée par un autre compte (@{fiche['compte_utilisateur']}) : ignorée")
                    n["autre compte"] += 1
                    continue
                compte["nom"] = fiche["compte_nom"] or compte["nom"]
                compte["utilisateur"] = fiche["compte_utilisateur"] or compte["utilisateur"]
            neuve, t = self.fusionner(fiche, cle, source, le)
            touches |= t
            n["nouvelles" if neuve else "connues"] += 1
            releves.append({"id": fiche["id"], "releve_le": le, "source": source, "fiabilite": fiabilite(stats, le), **stats})
        self.sauver_videos(*touches)
        n["releves"] = self.ajouter_releves(cle, releves)
        return n

    def inventaire(self, cle, source, maxi):
        op, total, vus, paquet = f"inventaire:{cle}", Counter(), set(), []

        def vider():
            if paquet:
                total.update(self._recevoir(cle, paquet, source.nom, op))
                paquet.clear()
        flux = iter(source.lister(self.comptes[cle]["utilisateur"], maxi))
        try:
            for e in flux:
                if e.get("id") and e["id"] in vus:
                    total["doublons"] += 1
                    continue
                vus.add(e.get("id"))
                paquet.append(e)
                if len(paquet) >= 50:
                    vider()
        finally:  # coupure, Ctrl+C ou erreur de la source : ce qui est reçu est gardé
            vider()
            if hasattr(flux, "close"):
                flux.close()
        if not vus:
            raise ErreurRecup("aucune vidéo renvoyée (compte vide, privé ou réponse incomplète)", "ambigue")
        le = iso(maintenant())
        total["recues"] = len(vus)
        c = self.comptes[cle]
        c["dernier_inventaire"] = le
        if len(vus) < maxi:
            c["dernier_inventaire_complet"] = le
        self.sauver_comptes()
        return total

    def relever_video(self, vid, source):
        v = self.videos[vid]
        url = v.get("url") or ""
        e = source.video(url if "/@" in url else f"https://www.tiktok.com/@_/video/{vid}")  # @_ : compte inconnu
        if str(e.get("id")) != vid:
            raise ErreurRecup(f"la source a répondu pour une autre vidéo ({e.get('id')})", "definitive")
        cle = self.ou[vid]
        if cle == SANS_COMPTE and e.get("uploader"):
            cle, _ = self.ajouter_compte(e["uploader"])
            self.sauver_comptes()
        n = self._recevoir(cle, [e], source.nom, f"video:{vid}")
        if not n["nouvelles"] + n["connues"]:
            raise ErreurRecup("réponse inutilisable (voir le journal)", "definitive")
        return n

    def a_reprendre(self, definitifs=False, echecs=False):
        ok = {"echec_temporaire", "a_reessayer"} | (set() if echecs else {"a_traiter", "en_cours"})
        if definitifs:
            ok.add("echec_definitif")
        return [op for op, e in self.etats.items() if e["statut"] in ok]

    def executer(self, ops, source, maxi=500, pause=4.0, dormir=time.sleep, dire=print):
        """Traite une liste d'opérations. Chaque échec est isolé ; l'état est écrit à chaque étape."""
        for op in ops:  # tout est inscrit avant de commencer : une coupure laisse la suite « à traiter »
            self.etats.setdefault(op, {"passages": 0}).update(statut="a_traiter", maj=iso(maintenant()))
        if ops:
            ecrire_atomique(self.dos / "etats.json", self.etats)
        bilan, suite = Counter(), 0
        for i, op in enumerate(ops):
            genre, _, cible = op.partition(":")
            self.etat(op, "en_cours", passages=self.etats[op]["passages"] + 1, erreur=None)
            essai = 0
            while True:
                try:
                    if genre == "inventaire":
                        n = self.inventaire(cible, source, self.etats[op].get("max") or maxi)
                    else:
                        n = self.relever_video(cible, source)
                    self.etat(op, "termine", erreur=None, ambigus=0, resultat=dict(n))
                    bilan["termine"] += 1
                    suite = 0
                    dire(f"✓ {op} : {n['nouvelles']} nouvelles, {n['connues']} connues, {n['releves']} relevés"
                         + (f", {n['illisibles']} illisibles" if n["illisibles"] else ""))
                    break
                except KeyboardInterrupt:
                    self.etat(op, "a_reessayer", erreur="interrompu par l'utilisateur")
                    raise
                except Exception as x:  # noqa: BLE001  une opération ne doit jamais arrêter les autres
                    nature = x.nature if isinstance(x, ErreurRecup) else "temporaire"
                    msg = str(x) if isinstance(x, ErreurRecup) else f"{type(x).__name__} : {x}"
                    self.journal(op, msg, nature)
                    if nature == "temporaire" and essai < len(ATTENTES):
                        self.etat(op, "echec_temporaire", erreur=msg)
                        dire(f"… {op} : {msg[:120]} (nouvel essai dans {ATTENTES[essai]} s)")
                        dormir(ATTENTES[essai])
                        essai += 1
                        continue
                    ambigus = self.etats[op].get("ambigus", 0) + (nature == "ambigue")
                    definitif = nature == "definitive" or ambigus >= PASSAGES_MAX
                    statut = "echec_definitif" if definitif else "a_reessayer"
                    self.etat(op, statut, erreur=msg, ambigus=ambigus)
                    bilan[statut] += 1
                    suite = 0 if nature == "definitive" else suite + 1
                    dire(f"✗ {op} : {STATUTS[statut]} — {msg[:160]}")
                    break
            reste = len(ops) - i - 1
            if suite >= COUPE_CIRCUIT and reste:
                dire(f"Arrêt : {suite} échecs d'affilée, la plateforme limite sans doute les requêtes. "
                     f"{reste} opération(s) restent à traiter : « reprendre » plus tard.")
                bilan["reportees"] = reste
                break
            if reste:
                dormir(pause + random.uniform(0, pause / 2))
        return bilan

    # ------------------------------------------------------------------ classement relatif au compte
    def classer(self, cle, **options):
        """{id: {categorie, raison, methodes, …}} pour un compte. Aucune comparaison entre comptes."""
        p = {**PARAMS, **options}
        res, ok = {}, []
        derniers = {i: self.dernier(i) for i in self.videos if self.ou[i] == cle}
        recent = max((r["releve_le"] for r in derniers.values() if r), default=None)

        def non(vid, raison):
            res[vid] = {"categorie": "non_evaluable", "raison": raison, "methodes": {}}
        for vid, r in derniers.items():
            v = self.videos[vid]
            pub = lire_date(v.get("publie_le"))
            if cle == SANS_COMPTE:
                non(vid, "compte inconnu")
            elif not r:
                non(vid, "aucun relevé daté")
            elif not isinstance(r["vues"], int):
                non(vid, f"vues : {LIBELLE_CASE[r['vues']]}")
            elif not pub:
                non(vid, "date de publication inconnue")
            elif v.get("duree_s") == 0:
                non(vid, "durée nulle (sans doute un diaporama)")
            elif (age := jours(pub, lire_date(r["releve_le"]))) < p["age_min"]:
                non(vid, f"trop récente au moment du relevé ({age:.1f} j, minimum {p['age_min']:g})")
            elif jours(lire_date(r["releve_le"]), lire_date(recent)) > p["fraicheur"]:
                non(vid, f"relevé trop ancien par rapport aux autres du compte (plus de {p['fraicheur']} j)")
            else:
                ok.append({"id": vid, "vues": r["vues"], "pub": pub, "age": age, "duree": v.get("duree_s")})
        for x in ok:
            proches = [y for y in ok if y is not x and abs(jours(x["pub"], y["pub"])) <= p["fenetre"]
                       and 0.5 <= y["age"] / x["age"] <= 2]
            memes = [y for y in proches if x["duree"] and y["duree"] and 0.5 <= y["duree"] / x["duree"] <= 2]
            filtre = len(memes) >= p["min_comparables"]
            comp = memes if filtre else proches
            if len(comp) < p["min_comparables"]:
                non(x["id"], f"{len(comp)} vidéo(s) comparable(s) (minimum {p['min_comparables']})")
                continue
            vues = [y["vues"] for y in comp]
            m = st.median(vues)
            rang = (sum(a < x["vues"] for a in vues) + 0.5 * sum(a == x["vues"] for a in vues)) / len(vues)
            logs = [math.log10(a + 1) for a in vues]
            ml = st.median(logs)
            mad = 1.4826 * st.median(abs(a - ml) for a in logs)
            z = (math.log10(x["vues"] + 1) - ml) / mad if mad else None

            def cat(val, haut, bas):
                return None if val is None else "forte" if val >= haut else "faible" if val <= bas else "intermediaire"
            ratio = x["vues"] / m if m else None
            meth = {"rang": cat(rang, 1 - p["part"], p["part"]), "mediane": cat(ratio, p["haut"], p["bas"]),
                    "ecart": cat(z, p["z"], -p["z"])}
            if p["methode"] == "consensus":
                c, n = Counter(v for v in meth.values() if v).most_common(1)[0]
                c = c if n >= 2 else "intermediaire"
            else:
                c, n = meth[p["methode"]], 1
            if c is None:
                non(x["id"], f"méthode {p['methode']} non calculable (vues des comparables identiques ou nulles)")
                continue
            res[x["id"]] = {"categorie": c, "raison": "", "methodes": meth, "accord": sum(v == c for v in meth.values()),
                            "vues": x["vues"], "mediane_comparables": m, "ratio": round(ratio, 2) if ratio is not None else None,
                            "rang": round(rang, 2), "z": round(z, 2) if z is not None else None, "age_j": round(x["age"], 1),
                            "comparables": len(comp), "duree_prise_en_compte": filtre, "releve_le": derniers[x["id"]]["releve_le"]}
        return res

    # ------------------------------------------------------------------ échantillon
    def echantillon(self, taille=30, niche=None, comptes=None, nouvelles=False, graine=1, **options):
        """Trios forte + intermédiaire + faible d'un même compte, publiées à des dates proches ; comptes servis à tour de rôle."""
        p, alea = {**PARAMS, **options}, random.Random(graine)
        cles = [c for c in sorted(self.comptes) if (not comptes or c in comptes) and (not niche or self.comptes[c]["niche"] == niche)]
        trios, dispo = {}, {}
        for cle in cles:
            res = self.classer(cle, **options)
            par = {k: [i for i, r in res.items() if r["categorie"] == k and
                       not (nouvelles and self.statut_local(i)["analyse"] not in ("aucune", "métadonnées"))]
                   for k in ("forte", "intermediaire", "faible")}
            dispo[cle] = {k: len(v) for k, v in par.items()}
            pivot = min(par, key=lambda k: len(par[k]))
            reste = {k: set(v) for k, v in par.items()}
            liste = []
            for i in alea.sample(sorted(par[pivot]), len(par[pivot])):
                trio = {pivot: i}
                pub = lire_date(self.videos[i]["publie_le"])
                for k in par:
                    if k != pivot:
                        cand = sorted((abs(jours(pub, lire_date(self.videos[j]["publie_le"]))), j) for j in reste[k])
                        if cand and cand[0][0] <= p["fenetre"]:
                            trio[k] = cand[0][1]
                if len(trio) == 3:
                    for k, j in trio.items():
                        reste[k].discard(j)
                    liste.append([dict(res[j], id=j, compte=cle) for j in trio.values()])
            trios[cle] = liste
        choisis = []
        while len(choisis) < taille // 3 and any(trios.values()):
            for cle in alea.sample(cles, len(cles)):
                if trios[cle] and len(choisis) < taille // 3:
                    choisis.append(trios[cle].pop())
        videos = []
        for t, trio in enumerate(choisis, 1):
            for r in trio:
                v = self.videos[r["id"]]
                videos.append({"trio": t, "id": r["id"], "compte": r["compte"], "url": v["url"], "publie_le": v["publie_le"],
                               "duree_s": v["duree_s"], **{k: r[k] for k in (
                                   "categorie", "accord", "methodes", "vues", "ratio", "rang", "comparables", "releve_le")}})
        return {"cree_le": iso(maintenant()), "parametres": {**p, "taille": taille, "niche": niche, "comptes": comptes,
                                                             "nouvelles": nouvelles, "graine": graine},
                "demande": taille, "obtenu": len(videos), "disponibles_par_compte": dispo, "videos": videos}


def fiabilite(stats, releve_le):
    """non_datee · arrondie (affichage TikTok : ±50 000 au-delà de 1 M) · exacte · sans_vues."""
    if not releve_le:
        return "non_datee"
    v = stats.get("vues")
    if not isinstance(v, int):
        return "sans_vues"
    return "arrondie" if pas_affichage(v) > 1 else "exacte"


# ====================================================================== affichage
def court(v, n=46):
    d = " ".join((v.get("description") or "(sans légende)").split())
    return d if len(d) <= n else d[:n - 1] + "…"


def age_txt(v, r):
    a, b = lire_date(v.get("publie_le")), lire_date(r["releve_le"])
    return f"J+{jours(a, b):.0f}" if a and b else "âge inconnu"


def compte_connu(c, nom):
    cle = normaliser_compte(nom)
    if cle not in c.comptes:
        raise SystemExit(f"Compte inconnu : {cle} (l'ajouter : python outils/corpus.py ajouter @{cle})")
    return cle


def afficher_etat(c):
    par = defaultdict(list)
    for i, k in c.ou.items():
        par[k].append(i)
    print(f"{len(c.comptes)} comptes · {len(c.videos)} vidéos · {sum(map(len, c.releves.values()))} relevés, "
          f"dont {sum(1 for rs in c.releves.values() for r in rs if r['releve_le'])} datés\n")
    print(f"{'compte':28}{'niche':14}{'vidéos':>7}{'avec relevé':>13}{'analysées':>11}  dernier inventaire")
    for k in sorted(c.comptes) + ([SANS_COMPTE] if par.get(SANS_COMPTE) else []):
        x, ids = c.comptes.get(k, {}), par.get(k, [])
        complet = "" if x.get("dernier_inventaire") == x.get("dernier_inventaire_complet") else " (limité par --max)"
        print(f"{k:28}{x.get('niche') or '—':14}{len(ids):>7}{sum(bool(c.dates(i)) for i in ids):>13}"
              f"{sum(c.statut_local(i)['analyse'] not in ('aucune', 'métadonnées') for i in ids):>11}  "
              f"{(x.get('dernier_inventaire') or 'jamais')[:16]}{complet}")
    if c.videos:
        print(f"\nChamps sur {len(c.videos)} vidéos (statistiques : dernier relevé daté) :")
        for k in STATS:
            n = Counter("disponible" if isinstance((c.dernier(i) or {}).get(k), int)
                        else LIBELLE_CASE[(c.dernier(i) or {}).get(k)] for i in c.videos)
            print(f"  {k:20}" + " · ".join(f"{a} {b}" for a, b in n.most_common()))
        for k in ("publie_le", "duree_s", "description", "musique"):
            n = Counter("disponible" if v.get(k) is not None else "indisponible" if k in v.get("champs_absents", [])
                        else "non récupéré" for v in c.videos.values())
            print(f"  {k:20}" + " · ".join(f"{a} {b}" for a, b in n.most_common()))
        print("  abonnés du compte   non fournis par la source\n  Fichier vidéo local : "
              f"{sum(c.statut_local(i)['video_locale'] for i in c.videos)}")
    ops = Counter(e["statut"] for e in c.etats.values())
    print("\nOpérations : " + (" · ".join(f"{STATUTS[k]} {n}" for k, n in ops.most_common()) or "aucune"))
    for op, e in c.etats.items():
        if e["statut"] != "termine":
            print(f"  {STATUTS[e['statut']]} : {op} — {(e.get('erreur') or '')[:130]}")


def afficher_stats(c, cle, limite):
    ids = [i for i in c.videos if (not cle or c.ou[i] == cle) and c.dernier(i)]
    ids.sort(key=lambda i: c.videos[i].get("publie_le") or "", reverse=True)
    for i in ids[:limite]:
        v, r = c.videos[i], c.dernier(i)
        print(f"{i} @{c.ou[i]} · {age_txt(v, r)} · relevé {r['releve_le'][:16]} ({r['fiabilite']}) · {court(v)}\n    "
              + " · ".join(f"{k} {nb(r[k])}" for k in STATS))
    print(f"{min(limite, len(ids))} vidéo(s) sur {len(ids)} avec un relevé daté (les plus récentes d'abord).")


def afficher_sans(c):
    n = 0
    for i in sorted(c.videos):
        etat, detail = c.recuperation(i)
        if etat != "complète":
            n += 1
            vieux = [r for r in c.releves.get(i, []) if not r["releve_le"]]
            print(f"{i} @{c.ou[i]} · {etat} : {detail}" + (f" · ancien chiffre non daté : {nb(vieux[0]['vues'])} vues" if vieux else ""))
    print(f"{n} vidéo(s) sans relevé complet sur {len(c.videos)}." + (" Pour compléter : python outils/corpus.py completer" if n else ""))


def afficher_classement(c, cles, categorie, detail, options):
    total = Counter()
    for cle in cles:
        res = c.classer(cle, **options)
        n = Counter(r["categorie"] for r in res.values())
        total.update(n)
        print(f"@{cle} : " + " · ".join(f"{n[k]} {lib}" for k, lib in CATEGORIES.items()))
        if not (detail or categorie):
            continue
        for i, r in sorted(res.items(), key=lambda x: -(x[1].get("ratio") or -1)):
            if categorie and r["categorie"] != categorie:
                continue
            if r["categorie"] == "non_evaluable":
                print(f"  non évaluable  {i}  {r['raison']}")
            else:
                print(f"  {r['categorie']:13}  {i}  {nb(r['vues'])} vues, ×{r['ratio']} la médiane de {r['comparables']} comparables"
                      f"{'' if r['duree_prise_en_compte'] else ' (durées différentes)'}, {r['accord']}/3 méthodes · {court(c.videos[i], 34)}")
    print("\nTotal : " + " · ".join(f"{total[k]} {lib}" for k, lib in CATEGORIES.items()))
    print(f"Méthode : {options.get('methode', PARAMS['methode'])}. Classement dans le compte, à période et âge proches : "
          "une position relative, pas une note de qualité.")


def afficher_evolution(c, vid):
    if vid not in c.videos:
        raise SystemExit(f"Vidéo inconnue du catalogue : {vid}")
    v, prec = c.videos[vid], None
    loc = c.statut_local(vid)
    print(f"{vid} @{c.ou[vid]} · publiée le {v.get('publie_le') or 'date inconnue'} · analyse : {loc['analyse']} · "
          f"fichier local : {'oui' if loc['video_locale'] else 'non'}\n{v.get('url')}\n{court(v, 110)}\n")
    for r in c.releves.get(vid, []):
        if not r["releve_le"]:
            print(f"date inconnue : {nb(r['vues'])} vues (source {r['source']}, {r['fiabilite']}) — hors évolution")
            continue
        t = f"{age_txt(v, r)} ({r['releve_le'][:16]}) : " + " · ".join(f"{k} {nb(r[k])}" for k in STATS) + f" · {r['fiabilite']}"
        print(t + (f"\n    {ecart_txt(prec, r)}" if prec else ""))
        prec = r
    if len(c.dates(vid)) < 2:
        print("\nMoins de deux relevés datés : pas d'évolution mesurable pour l'instant.")


def ecart(a, b):
    """(gain de vues, jours, net ?) ; net = plus grand que l'arrondi d'affichage de TikTok."""
    if not (isinstance(a["vues"], int) and isinstance(b["vues"], int)):
        return None
    d = b["vues"] - a["vues"]
    marge = sum(pas_affichage(x["vues"]) / 2 for x in (a, b) if pas_affichage(x["vues"]) > 1)
    return d, jours(lire_date(a["releve_le"]), lire_date(b["releve_le"])), abs(d) > marge


def ecart_txt(a, b):
    e = ecart(a, b)
    if e is None:
        return "évolution des vues non mesurable (donnée manquante)"
    d, j, net = e
    if d and not net:
        return f"{'+' if d > 0 else '−'}{nb(abs(d))} vues en {j:.1f} j : dans la marge d'arrondi de TikTok"
    return (f"{'+' if d >= 0 else '−'}{nb(abs(d))} vues en {j:.1f} j"
            + (f" ({nb(d / j)} par jour)" if d > 0 and j >= 1 else "") + (" ⚠ baisse" if d < 0 else ""))


def paires(c, cle, du=None, au=None, tolerance=1.5):
    """[(id, relevé A, relevé B)] ; avec des dates : le relevé le plus proche (± 1,5 jour), sinon le premier et le dernier."""
    def pres(rs, d):
        cible = lire_date(d)
        if not cible:
            raise SystemExit(f"Date illisible : {d} (AAAA-MM-JJ)")
        r = min(rs, key=lambda r: abs(jours(cible, lire_date(r["releve_le"]))), default=None)
        return r if r and abs(jours(cible, lire_date(r["releve_le"]))) <= tolerance else None
    out, sans = [], 0
    for i in (i for i in c.videos if c.ou[i] == cle):
        rs = c.dates(i)
        a = pres(rs, du) if du else (rs[0] if rs else None)
        b = pres(rs, au) if au else (rs[-1] if rs else None)
        if a and b and a["releve_le"] < b["releve_le"]:
            out.append((i, a, b))
        else:
            sans += 1
    return out, sans


def afficher_comparaison(c, cle, du, au, limite):
    ps, sans = paires(c, cle, du, au)
    ps.sort(key=lambda x: -((ecart(x[1], x[2]) or (-1,))[0]))
    for i, a, b in ps[:limite]:
        print(f"{i} · {a['releve_le'][:10]} {nb(a['vues'])} → {b['releve_le'][:10]} {nb(b['vues'])} · {ecart_txt(a, b)} · {court(c.videos[i], 34)}")
    print(f"{len(ps)} vidéo(s) comparables, {sans} sans deux relevés datés à ces dates.")


# ====================================================================== commande
def main(argv=None, corpus=None, source=None):
    ap = argparse.ArgumentParser(description="Catalogue des vidéos et relevés datés (voir l'en-tête du fichier)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    def cmd(commande, /, **args):
        p = sp.add_parser(commande)
        for k, v in args.items():
            p.add_argument(k if k in ("comptes", "ids", "compte", "id", "nom") else "--" + k.replace("_", "-"), **v)
        return p
    n_ = {"default": None}
    ent = lambda d: {"type": int, "default": d}  # noqa: E731
    oui = {"action": "store_true"}
    cmd("ajouter", comptes={"nargs": "+"}, niche=n_)
    cmd("importer", niche=n_)
    reseau = {"max": ent(500), "pause": {"type": float, "default": 4.0}}
    cmd("actualiser", comptes={"nargs": "*"}, niche=n_, force=oui, **reseau)
    cmd("completer", ids={"nargs": "*"}, **{**reseau, "max": ent(50)})
    cmd("reprendre", echecs=oui, definitifs=oui, **reseau)
    cmd("etat")
    cmd("stats", compte={"nargs": "?"}, limite=ent(20))
    cmd("sans-donnees")
    classement = {"methode": {"choices": ["consensus", "rang", "mediane", "ecart"], "default": PARAMS["methode"]},
                  **{k: {"type": type(PARAMS[k]), "default": PARAMS[k]} for k in PARAMS if k != "methode"}}
    cmd("classer", comptes={"nargs": "*"}, categorie={"choices": list(CATEGORIES)}, detail=oui, **classement)
    cmd("evolution", id={})
    cmd("comparer", compte={}, du=n_, au=n_, limite=ent(30))
    p = cmd("echantillon", taille=ent(30), niche=n_, nouvelles=oui, graine=ent(1), **classement)
    p.add_argument("--comptes")
    p.add_argument("--nom")
    cmd("liens", nom={})
    cmd("journal", limite=ent(20))
    a = ap.parse_args(argv)
    c = corpus or Corpus()
    for x in c.alertes:
        print("attention :", x)
    opts = {k: getattr(a, k) for k in PARAMS if hasattr(a, k)}

    def lancer(ops):
        if not ops:
            print("Rien à faire.")
            return 0
        try:
            b = c.executer(ops, source or SourceYtdlp(), a.max, a.pause)
        except KeyboardInterrupt:
            print("\nInterrompu : ce qui a été reçu est enregistré. Suite : python outils/corpus.py reprendre")
            return 130
        print("Bilan : " + " · ".join(f"{STATUTS.get(k, 'reportées')} {n}" for k, n in b.items()))
        return 0 if set(b) <= {"termine"} else 1

    if a.cmd == "ajouter":
        for x in a.comptes:
            cle, neuf = c.ajouter_compte(x, a.niche)
            print(f"@{cle} : {'ajouté' if neuf else 'déjà suivi'}")
        c.sauver_comptes()
    elif a.cmd == "importer":
        print(" · ".join(f"{k} {n}" for k, n in c.importer(a.niche).items()) or "rien à importer")
    elif a.cmd == "actualiser":
        cles = [compte_connu(c, x) for x in a.comptes] or sorted(c.comptes)
        cles = [k for k in cles if not a.niche or c.comptes[k]["niche"] == a.niche]
        frais = [] if a.force or a.comptes else [
            k for k in cles if (e := c.etats.get(f"inventaire:{k}")) and e["statut"] == "termine"
            and jours(lire_date(e["maj"]), maintenant()) < 0.5]
        if frais:
            print(f"{len(frais)} compte(s) déjà relevé(s) il y a moins de 12 h : passés (--force pour les refaire)")
        morts = [] if a.force or a.comptes else [
            k for k in cles if c.etats.get(f"inventaire:{k}", {}).get("statut") == "echec_definitif"]
        if morts:
            print("En échec définitif, passés : " + ", ".join(morts) + " (reprendre --definitifs pour insister)")
        ops = [f"inventaire:{k}" for k in cles if k not in frais and k not in morts]
        for op in ops:
            c.etats.setdefault(op, {"passages": 0})["max"] = a.max
        return lancer(ops)
    elif a.cmd == "completer":
        inconnus = [i for i in a.ids if i not in c.videos]
        if inconnus:
            raise SystemExit("Vidéo(s) inconnue(s) du catalogue : " + ", ".join(inconnus))
        ids = a.ids or [i for i in sorted(c.videos) if not c.dernier(i)
                        and c.etats.get(f"video:{i}", {}).get("statut") != "echec_definitif"]
        if len(ids) > a.max:
            print(f"{len(ids)} vidéos à compléter, {a.max} traitées cette fois (--max)")
        return lancer([f"video:{i}" for i in ids[:a.max]])
    elif a.cmd == "reprendre":
        return lancer(c.a_reprendre(a.definitifs, a.echecs))
    elif a.cmd == "etat":
        afficher_etat(c)
    elif a.cmd == "stats":
        afficher_stats(c, compte_connu(c, a.compte) if a.compte else None, a.limite)
    elif a.cmd == "sans-donnees":
        afficher_sans(c)
    elif a.cmd == "classer":
        afficher_classement(c, [compte_connu(c, x) for x in a.comptes] or sorted(c.comptes), a.categorie, a.detail, opts)
    elif a.cmd == "evolution":
        m = re.search(r"(\d{8,})", a.id)
        afficher_evolution(c, m.group(1) if m else a.id)
    elif a.cmd == "comparer":
        afficher_comparaison(c, compte_connu(c, a.compte), a.du, a.au, a.limite)
    elif a.cmd == "echantillon":
        comptes = [compte_connu(c, x) for x in a.comptes.split(",")] if a.comptes else None
        e = c.echantillon(a.taille, a.niche, comptes, a.nouvelles, a.graine, **opts)
        if not e["videos"]:
            raise SystemExit("Aucun trio forte / intermédiaire / faible disponible : voir « classer ».")
        nom = a.nom or f"{maintenant():%Y-%m-%d}-{len(list((c.dos / 'echantillons').glob('*.json'))) + 1}"
        if not re.fullmatch(r"[\w-]+", nom):
            raise SystemExit("Nom d'échantillon : lettres, chiffres, _ et - seulement.")
        f = c.dos / "echantillons" / f"{nom}.json"
        if f.exists():
            raise SystemExit(f"L'échantillon « {nom} » existe déjà : choisir un autre --nom (une sélection ne se réécrit pas).")
        ecrire_atomique(f, {"nom": nom, **e})
        n, k = Counter(v["categorie"] for v in e["videos"]), Counter(v["compte"] for v in e["videos"])
        deja = sum(c.statut_local(v["id"])["analyse"] not in ("aucune", "métadonnées") for v in e["videos"])
        print(f"{f.relative_to(c.dos.parent)} : {e['obtenu']} vidéos ({', '.join(f'{n[x]} {CATEGORIES[x]}' for x in n)}), "
              f"{len(k)} comptes, {deja} déjà analysées")
        if e["obtenu"] < a.taille:
            print(f"Demandé {a.taille}, obtenu {e['obtenu']} : pas assez de trios équilibrés (rien n'est complété de force).")
        print("Par compte : " + ", ".join(f"{x} {y}" for x, y in k.most_common()))
    elif a.cmd == "liens":
        f = c.dos / "echantillons" / f"{a.nom}.json"
        if not f.exists():
            raise SystemExit(f"Échantillon inconnu : {a.nom}")
        for v in lire_json(f)["videos"]:
            if c.statut_local(v["id"])["analyse"] in ("aucune", "métadonnées"):
                print(v["url"])
    elif a.cmd == "journal":
        f = c.dos / "journal.jsonl"
        for ligne in (f.read_text(encoding="utf-8").splitlines()[-a.limite:] if f.exists() else []):
            try:
                j = json.loads(ligne)
                print(f"{j['le'][:16]} [{j['nature']}] {j['operation']} : {j['message'][:200]}")
            except ValueError:
                continue
    return 0


if __name__ == "__main__":
    sys.exit(main())
