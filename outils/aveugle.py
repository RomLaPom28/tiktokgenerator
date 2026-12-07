"""Analyse éditoriale À L'AVEUGLE (étape 2, phase A).

L'analyste (sous-agent Claude « analyste-aveugle ») ne reçoit qu'un paquet anonyme : images, transcription, plans,
grille. Aucune statistique, aucun classement, aucun nom de compte. Les performances restent dans aveugle/prive/ et
ne sont rapprochées qu'en phase B (grille.py exporter, puis étape 3).

    python outils/aveugle.py selection pilote --taille 24 [--graine 1] [--hors ID ...]   trios forte/inter/faible (corpus.py)
    python outils/aveugle.py remplacer ANCIEN NOUVEAU --raison "..."                     remplacement tracé
    python outils/aveugle.py manquantes                    vidéos de la sélection sans mp4 local (liste, rien n'est téléchargé)
    python outils/aveugle.py telecharger [ID ...]          télécharge les mp4 manquants (sans métadonnées) : accord préalable
    python outils/aveugle.py local FICHIER.mp4             ajoute une vidéo locale (tests)
    python outils/aveugle.py preparer [CODE|ID ...]        construit les paquets (transcription, plans, images, consigne)
    python outils/aveugle.py ouvrir CODE [CODE ...]        active le garde d'étanchéité pour ces paquets
    python outils/aveugle.py fermer                        désactive le garde
    python outils/aveugle.py cout CODE --tokens N [--duree S] [--modele M] [--outils N]
    python outils/aveugle.py etat                          un état par vidéo

Dossiers : aveugle/manifeste.json (code ↔ id, sans performance), aveugle/prive/ (sélection avec performances, jamais
dans un paquet), aveugle/paquets/<code>/ (seul dossier lisible par l'analyste), aveugle/etat.json, journal.jsonl, couts.csv.
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import BIBLE, SOURCES, STUDIO, a_un_son, duree, police, run  # noqa: E402

RACINE = STUDIO / "aveugle"
VIDEOS = SOURCES / "videos"
GRILLE = BIBLE / "grille.json"
MECANIQUES = BIBLE / "mecaniques.json"

STATUTS = ("selectionnee", "video_manquante", "pret", "en_analyse", "analysee", "controle_echec", "importee", "erreur", "exclue")
HOOK_PAS, HOOK_FIN = 0.5, 3.0
VIGNETTES_MAX = 96
HOOK_L_V2 = 405          # 405x720 : texte du décor encore lisible, ~2 fois moins de tokens que 540x960
PAS_V2 = 1.5             # une image toutes les 1,5 s dans un plan, + une au début de chaque phrase
SEUIL_DOUBLON = 5.0      # écart moyen (0-255) sous lequel une image muette répète la précédente du même plan
COLS, LIGNES, VIG_L = 3, 2, 320

# Ce qui permettrait de déduire la performance : chiffres d'audience, remerciements de palier, mentions de compte.
FUITES = [
    (re.compile(r"@[\w.\-]+"), "@compte"),
    (re.compile(r"https?://\S+"), "lien"),
    (re.compile(r"\b\d[\d\s.,]*\s*(k|m|md|mille|million|millions|vues?|views?|likes?|abonn\w*|followers?|j'aime|partages?)\b",
                re.I), "chiffre d'audience"),
    (re.compile(r"\b(merci pour|thanks for|on a atteint|we hit|viral|percé|top \d+|record)\b[^.!?\n#@]{0,40}", re.I),
     "allusion à l'audience"),
]
MOTS_PERF = re.compile(r"\b(vues|views|likes|abonnés|followers|corpus|comptes?|virale?s?|percée?s?|performances?)\b"
                       r"|%|\d\s*[kKM]\b(?!\s*€)")


def maintenant():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def lire(f, defaut=None):
    f = Path(f)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else defaut


def ecrire(f, data, compact=False):
    f = Path(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    texte = (json.dumps(data, ensure_ascii=False, separators=(",", ":")) if compact
             else json.dumps(data, ensure_ascii=False, indent=1))
    tmp.write_text(texte + "\n", encoding="utf-8")
    tmp.replace(f)


def filtrer_legende(texte):
    """Légende sans indice de performance. Renvoie (texte filtré, liste de ce qui a été retiré)."""
    if not texte:
        return "", []
    retire = []
    for motif, nature in FUITES:
        for m in motif.finditer(texte):
            retire.append({"nature": nature, "texte": m.group(0)})
        texte = motif.sub("[retiré]", texte)
    return " ".join(texte.split()), retire


def bibliotheque_aveugle(meca):
    """Extrait de bible/mecaniques.json sans preuves, sources, compteurs ni phrases qui parlent d'audience."""
    def propre(t):
        phrases = re.split(r"(?<=[.!?])\s+", t or "")
        return " ".join(p for p in phrases if not MOTS_PERF.search(p)).strip()
    out = []
    for m in meca.get("mecaniques", []):
        out.append({"id": m["id"], "nom": propre(m.get("nom")), "categorie": m.get("categorie"),
                    "description": propre(m.get("description")), "fonctionnement": propre(m.get("fonctionnement")),
                    "variantes": [{"id": v["id"], "nom": propre(v.get("nom"))} for v in m.get("variantes", [])]})
    return {"role": "Mécaniques déjà décrites, SANS exemples ni chiffres. Les citer seulement si un passage précis les "
                    "montre ; sinon proposer une nouvelle mécanique (id `proposition:<nom>`).", "mecaniques": out}


class Aveugle:
    def __init__(self, racine=RACINE, videos=VIDEOS, corpus=None):
        self.r = Path(racine)
        self.videos = Path(videos)
        self._corpus = corpus
        self.f_manifeste = self.r / "manifeste.json"
        self.f_etat = self.r / "etat.json"
        self.f_journal = self.r / "journal.jsonl"
        self.f_couts = self.r / "couts.csv"
        self.prive = self.r / "prive"
        self.paquets = self.r / "paquets"
        self.verrou = self.r / "ACTIF"
        self.manifeste = lire(self.f_manifeste, {"grille": None, "videos": []})
        self.etat = lire(self.f_etat, {})

    # ------------------------------------------------------------------ registre
    @property
    def corpus(self):
        if self._corpus is None:
            from corpus import Corpus
            self._corpus = Corpus()
        return self._corpus

    def sauver(self):
        ecrire(self.f_manifeste, self.manifeste)
        ecrire(self.f_etat, self.etat)

    def journal(self, evenement, **details):
        self.r.mkdir(parents=True, exist_ok=True)
        with self.f_journal.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": maintenant(), "evenement": evenement, **details}, ensure_ascii=False) + "\n")

    def statut(self, code, statut, **details):
        assert statut in STATUTS, statut
        self.etat[code] = {**self.etat.get(code, {}), "statut": statut, "maj": maintenant(), **details}
        self.journal("statut", code=code, statut=statut, **details)

    def entree(self, cle):
        """Entrée du manifeste par code (V01) ou par id."""
        for v in self.manifeste["videos"]:
            if cle in (v["code"], v["id"]):
                return v
        raise SystemExit(f"inconnu dans le manifeste : {cle}")

    def nouveau_code(self):
        n = max([int(v["code"][1:]) for v in self.manifeste["videos"]] + [0]) + 1
        return f"V{n:02d}"

    def inscrire(self, vid, origine, fichier=None):
        """Ajoute une vidéo au manifeste (identifiants seulement, aucune performance)."""
        if any(v["id"] == vid for v in self.manifeste["videos"]):
            return self.entree(vid)
        e = {"code": self.nouveau_code(), "id": vid, "origine": origine, "inscrite_le": maintenant()}
        if fichier:
            e["fichier"] = str(Path(fichier).resolve())
        self.manifeste["videos"].append(e)
        self.statut(e["code"], "selectionnee")
        return e

    # ------------------------------------------------------------------ sélection (phase B : privée)
    def selectionner(self, nom, taille=24, graine=1, hors=(), comptes=None):
        f = self.prive / f"selection-{nom}.json"
        if f.exists():
            raise SystemExit(f"la sélection « {nom} » existe déjà ({f}) : choisir un autre nom ou utiliser remplacer")
        ech = self.corpus.echantillon(taille=taille, comptes=comptes, graine=graine)
        for vid in hors:
            v = self.corpus.videos.get(vid)
            if not v:
                raise SystemExit(f"vidéo hors comparaison inconnue du corpus : {vid}")
            ech["videos"].append({"trio": None, "id": vid, "compte": self.corpus.ou.get(vid), "url": v["url"],
                                  "publie_le": v["publie_le"], "duree_s": v["duree_s"], "categorie": "hors_comparaison"})
        ech["nom"], ech["remplacements"] = nom, []
        ecrire(f, ech)
        for v in ech["videos"]:
            self.inscrire(v["id"], f"selection:{nom}")
        self.sauver()
        self.journal("selection", nom=nom, videos=len(ech["videos"]))
        return ech

    def remplacer(self, ancien, nouveau, raison, nom=None):
        if not raison:
            raise SystemExit("un remplacement exige une raison (--raison)")
        for f in sorted(self.prive.glob("selection-*.json")):
            sel = lire(f)
            if nom and sel["nom"] != nom:
                continue
            for v in sel["videos"]:
                if v["id"] == ancien:
                    nv = self.corpus.videos.get(nouveau)
                    if not nv:
                        raise SystemExit(f"remplaçante inconnue du corpus : {nouveau}")
                    sel["remplacements"].append({"le": maintenant(), "ancien": dict(v), "nouveau": nouveau, "raison": raison})
                    v.update({"id": nouveau, "url": nv["url"], "publie_le": nv["publie_le"], "duree_s": nv["duree_s"],
                              "remplace": ancien})
                    ecrire(f, sel)
                    e = self.entree(ancien)
                    e["exclue"] = raison
                    self.statut(e["code"], "exclue", raison=f"remplacée : {raison}")
                    self.inscrire(nouveau, f"remplacement:{ancien}")
                    self.sauver()
                    return
        raise SystemExit(f"{ancien} n'est dans aucune sélection")

    # ------------------------------------------------------------------ vidéos
    def mp4(self, e):
        if e.get("fichier"):
            return Path(e["fichier"]) if Path(e["fichier"]).exists() else None
        return next((self.videos / e["id"]).glob("*.mp4"), None) if (self.videos / e["id"]).exists() else None

    def manquantes(self):
        return [e for e in self.manifeste["videos"] if not e.get("exclue") and not self.mp4(e)]

    def url(self, e):
        v = self.corpus.videos.get(e["id"]) or {}
        return v.get("url") or f"https://www.tiktok.com/@_/video/{e['id']}"

    def telecharger(self, ids=None):
        """mp4 seul : ni --write-info-json ni métadonnées (les statistiques ne descendent jamais sur le disque ici)."""
        for e in self.manquantes():
            if ids and e["id"] not in ids and e["code"] not in ids:
                continue
            dos = self.videos / e["id"]
            dos.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-warnings", "--quiet", "-f", "mp4/best",
                                "-o", str(dos / "%(id)s.%(ext)s"), self.url(e)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            if r.returncode or not self.mp4(e):
                self.statut(e["code"], "video_manquante", erreur=(r.stderr or "")[-300:].strip())
                print(f"{e['code']} : échec ({(r.stderr or '').strip()[-120:]})")
            else:
                self.journal("telechargee", code=e["code"])
                print(f"{e['code']} : téléchargée")
            self.sauver()

    # ------------------------------------------------------------------ paquet
    def preparer(self, cle, transcrire=None, detecter=None, extraire=None, methode="v2"):
        e = self.entree(cle)
        code, mp4 = e["code"], self.mp4(e)
        if not mp4:
            self.statut(code, "video_manquante")
            self.sauver()
            raise SystemExit(f"{code} : pas de mp4 local (python outils/aveugle.py manquantes)")
        if transcrire is None:
            from commun import whisper as transcrire
        if detecter is None:
            from analyse import detecter_plans as detecter
        extraire = extraire or extraire_image
        p = self.paquets / code
        if p.exists():
            shutil.rmtree(p)
        (p / "hook").mkdir(parents=True)
        (p / "planches").mkdir()
        (p / "sortie").mkdir()
        try:
            total = duree(mp4)
            son = a_un_son(mp4)
            tr = {"langue": None, "phrases": [], "mots": []}
            audio = {"son": son}
            if son:
                wav = p / "_audio.wav"
                run(["ffmpeg", "-hide_banner", "-y", "-i", str(mp4), "-ac", "1", "-ar", "16000", str(wav)])
                tr = transcrire(wav)
                audio.update(mesures_audio(wav))
                wav.unlink(missing_ok=True)
            plans = detecter(mp4, total)
            hook = []
            t = 0.0
            while t <= min(HOOK_FIN, total - 0.05) + 1e-9:
                f = p / "hook" / f"h{t:04.1f}s.jpg"
                extraire(mp4, t, f, 540 if methode == "v1" else HOOK_L_V2)
                hook.append({"fichier": f"hook/{f.name}", "t": round(t, 2)})
                t += HOOK_PAS
            if methode == "v1":
                instants = instants_planches(plans, total)
            else:
                instants = instants_v2(plans, total, tr["phrases"])
            planches = construire_planches(mp4, instants, p / "planches", extraire, dedoublonner=methode != "v1")
            seuil = lire(GRILLE)["seuils"]["mot_incertain"]
            phrases = []
            for ph in tr["phrases"]:
                mots = [m for m in tr["mots"] if ph["debut"] - 0.05 <= m["debut"] < ph["fin"] + 0.05]
                phrases.append({**ph, "incertains": [m["mot"] for m in mots if m.get("p") is not None and m["p"] < seuil]})
            legende, retire = filtrer_legende((self.corpus.videos.get(e["id"]) or {}).get("description")
                                              if not e.get("fichier") else None)
            mots = tr["mots"]
            contenu = {
                "code": code, "grille": lire(GRILLE)["version"], "methode": methode, "duree_s": round(total, 2), "langue": tr["langue"],
                "legende": legende or None,
                "legende_note": "légende du créateur, filtrée (mentions, liens et chiffres d'audience retirés)" if retire else None,
                "plans": [{"n": x["n"], "debut": x["debut"], "fin": x["fin"]} for x in plans],
                "plans_note": "coupes détectées automatiquement : un fondu ou un plan très court peut manquer",
                "transcription_note": "transcription automatique (Whisper) : à recouper avec l'image ; `incertains` = mots à "
                                      f"fiabilité < {seuil} ; une phrase peut être attribuée à tort ou manquer (musique, cris)",
                "phrases": phrases,
                "mots": [{"t": m["debut"], "mot": m["mot"], **({"p": m["p"]} if "p" in m else {})} for m in mots],
                "audio": audio,
                "mesures": {"plans_par_minute": round(len(plans) / total * 60, 1) if total else None,
                            "mots_par_seconde": round(len(mots) / total, 2) if total else None,
                            "premier_mot_s": mots[0]["debut"] if mots else None},
                "images_hook": hook,
                "planches": planches,
            }
            if methode != "v1":  # mots horodatés inutiles à l'analyste (phrases + incertains suffisent) : gardés pour le contrôle
                ecrire(p / "_mots.json", contenu.pop("mots"))
                ecrire(p / "contenu.json", contenu, compact=True)
            else:
                ecrire(p / "contenu.json", contenu)
            shutil.copy(GRILLE, p / "grille.json")
            ecrire(p / "bibliotheque.json", bibliotheque_aveugle(lire(MECANIQUES, {})))
            (p / "CONSIGNE.md").write_text(consigne(code, p, contenu) if methode == "v1" else consigne_v2(code, p, contenu),
                                          encoding="utf-8")
            if retire:
                ecrire(self.prive / "legendes_filtrees" / f"{code}.json", retire)
            fuite = verifier_paquet(p)
            if fuite:
                raise RuntimeError(f"fuite détectée dans le paquet : {fuite}")
            self.statut(code, "pret", vignettes=sum(len(x["vignettes"]) for x in planches), duree_s=round(total, 1))
        except (Exception, SystemExit) as err:  # noqa: BLE001 : une vidéo en échec n'arrête pas les autres
            self.statut(code, "erreur", erreur=str(err)[:300])
            self.sauver()
            raise
        self.sauver()
        return p

    # ------------------------------------------------------------------ garde
    def ouvrir(self, codes):
        for c in codes:
            if self.etat.get(c, {}).get("statut") not in ("pret", "en_analyse", "analysee", "controle_echec"):
                raise SystemExit(f"{c} : paquet pas prêt (python outils/aveugle.py preparer {c})")
        ecrire(self.verrou, {"codes": list(codes), "ouvert_le": maintenant()})
        for c in codes:
            self.statut(c, "en_analyse")
        self.sauver()

    def fermer(self):
        if self.verrou.exists():
            codes = (lire(self.verrou) or {}).get("codes", [])
            self.verrou.unlink()
            for c in [c for c in codes if c in self.etat]:
                sortie = self.paquets / c / "sortie" / "analyse.json"
                self.statut(c, "analysee" if sortie.exists() else "pret")
            self.sauver()
            return codes
        return []

    def cout(self, code, tokens, duree_s=None, modele=None, outils=None):
        neuf = not self.f_couts.exists()
        with self.f_couts.open("a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if neuf:
                w.writerow(["le", "code", "modele", "tokens", "duree_s", "appels_outils"])
            w.writerow([maintenant(), code, modele or "", tokens, duree_s or "", outils or ""])
        self.journal("cout", code=code, tokens=tokens, modele=modele)


# ====================================================================== images
def extraire_image(mp4, t, sortie, largeur):
    run(["ffmpeg", "-hide_banner", "-y", "-ss", f"{max(0.0, t):.2f}", "-i", str(mp4), "-frames:v", "1",
         "-vf", f"scale={largeur}:-2", "-q:v", "3", str(sortie)])


def instants_planches(plans, total):
    """Début, milieu et fin de chaque plan (+1 image toutes les 2 s dans un plan de plus de 4 s), au plus VIGNETTES_MAX."""
    out = []
    for x in plans or [{"n": 1, "debut": 0.0, "fin": total}]:
        a, b = x["debut"], x["fin"]
        pts = {round(min(a + 0.15, b), 2), round((a + b) / 2, 2), round(max(b - 0.15, a), 2)}
        if b - a > 4:
            k = a + 2
            while k < b - 1:
                pts.add(round(k, 2))
                k += 2
        out += [{"t": t, "plan": x["n"]} for t in sorted(pts) if t < total]
    if len(out) > VIGNETTES_MAX:
        pas = len(out) / VIGNETTES_MAX
        out = [out[int(i * pas)] for i in range(VIGNETTES_MAX)]
    return out


def instants_v2(plans, total, phrases):
    """Début et fin de chaque plan, une image toutes les PAS_V2 s, et une au début de chaque phrase (qui parle ?)."""
    plans = plans or [{"n": 1, "debut": 0.0, "fin": total}]
    def plan_de(t):
        return next((x["n"] for x in plans if x["debut"] <= t < x["fin"]), plans[-1]["n"])
    pts = {}
    for x in plans:
        a, b = x["debut"], x["fin"]
        for t in [a + 0.15, b - 0.15] + [a + k * PAS_V2 for k in range(1, int((b - a) / PAS_V2) + 1) if a + k * PAS_V2 < b - 0.5]:
            if 0 <= t < total:
                pts.setdefault(round(t, 1), False)
    for ph in phrases or []:
        t = round(min(ph["debut"] + 0.25, ph["fin"]), 1)
        if t < total:
            pts[t] = True
    out = [{"t": t, "plan": plan_de(t), "parole": parole} for t, parole in sorted(pts.items())]
    if len(out) > VIGNETTES_MAX:
        pas = len(out) / VIGNETTES_MAX
        out = [out[int(i * pas)] for i in range(VIGNETTES_MAX)]
    return out


def ecart(a, b):
    """Écart moyen entre deux images réduites en gris (0-255)."""
    from PIL import ImageChops, ImageStat
    pa, pb = (x.convert("L").resize((36, 64)) for x in (a, b))
    return ImageStat.Stat(ImageChops.difference(pa, pb)).mean[0]


def construire_planches(mp4, instants, dossier, extraire, dedoublonner=False):
    from PIL import Image, ImageDraw
    bandeau, par = 30, COLS * LIGNES
    font = police(18)
    tmp = dossier / "_v"
    tmp.mkdir(exist_ok=True)
    planches = []
    if dedoublonner:  # images muettes quasi identiques à la précédente du même plan : retirées (rien de nouveau à voir)
        gardes, prec = [], None
        for k, x in enumerate(instants):
            f = tmp / f"c{k:03d}.jpg"
            extraire(mp4, x["t"], f, VIG_L)
            im = Image.open(f).convert("RGB")
            if prec and not x.get("parole") and prec[0]["plan"] == x["plan"] and ecart(prec[1], im) < SEUIL_DOUBLON:
                continue
            gardes.append(x)
            prec = (x, im)
        instants = gardes
    for n, i in enumerate(range(0, len(instants), par), 1):
        lot = instants[i:i + par]
        vigs = []
        for j, x in enumerate(lot):
            f = tmp / f"{i + j:03d}.jpg"
            extraire(mp4, x["t"], f, VIG_L)
            vigs.append(Image.open(f).convert("RGB"))
        h = max(v.size[1] for v in vigs)
        img = Image.new("RGB", (COLS * VIG_L, LIGNES * (h + bandeau)), "white")
        d = ImageDraw.Draw(img)
        for j, (x, v) in enumerate(zip(lot, vigs)):
            cx, cy = (j % COLS) * VIG_L, (j // COLS) * (h + bandeau)
            img.paste(v, (cx, cy + bandeau))
            d.text((cx + 6, cy + 5), f"{j + 1}  t={x['t']:.1f}s  plan {x['plan']}", fill="black", font=font)
        nom = f"p{n:02d}.jpg"
        img.save(dossier / nom, quality=85)
        planches.append({"fichier": f"planches/{nom}", "vignettes": [{"case": j + 1, **x} for j, x in enumerate(lot)]})
    shutil.rmtree(tmp)
    return planches


def mesures_audio(wav):
    """Silences (> 0,6 s) et pics sonores : seuls indices du son pour un analyste qui n'entend pas."""
    out = run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", "silencedetect=noise=-35dB:d=0.6", "-f", "null", "-"])
    deb = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    fin = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    silences = [{"debut": round(a, 2), "fin": round(b, 2)} for a, b in zip(deb, fin)]
    pics = []
    try:
        import wave
        import numpy as np
        with wave.open(str(wav), "rb") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768.0
            sr = w.getframerate()
        pas = sr // 4
        rms = np.array([np.sqrt(np.mean(x[i:i + pas] ** 2) + 1e-12) for i in range(0, len(x) - pas, pas)])
        if len(rms):
            db = 20 * np.log10(rms)
            ref = np.median(db)
            pics = [round(i / 4, 2) for i in range(1, len(db) - 1)
                    if db[i] > ref + 10 and db[i] >= db[i - 1] and db[i] >= db[i + 1]]
    except Exception:  # noqa: BLE001 : mesure facultative
        pass
    return {"silences": silences, "pics_sonores_s": pics,
            "note": "pics = moments nettement plus forts que la moyenne (cri, bruitage, musique) ; nature inconnue"}


# ====================================================================== contrôle du paquet
INTERDITS_PAQUET = re.compile(r"\b(view_count|like_count|comment_count|repost_count|save_count|vues|likes|abonnés|"
                              r"followers|classe_perf|forte|faible|intermediaire|classement|uploader|channel)\b", re.I)


def verifier_paquet(p):
    """Aucun champ de performance ni nom de compte dans les fichiers texte produits par script (hors grille et consigne)."""
    for f in ("contenu.json", "bibliotheque.json"):
        d = lire(Path(p) / f)
        for k, v in parcourir(d):
            if INTERDITS_PAQUET.search(k):
                return f"{f}: clé {k}"
            if k.endswith("legende") and isinstance(v, str) and re.search(r"@\w", v):
                return f"{f}: mention de compte dans la légende"
    return None


def parcourir(d, chemin=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield f"{chemin}.{k}", v
            yield from parcourir(v, f"{chemin}.{k}")
    elif isinstance(d, list):
        for x in d:
            yield from parcourir(x, chemin)


def consigne(code, p, contenu):
    g = lire(GRILLE)
    vagues = ", ".join(f"« {x} »" for x in g["formulations_vagues"])
    return f"""# Analyse à l'aveugle — vidéo {code}

Tu analyses UNE vidéo verticale courte avec le seul contenu de ce dossier :
`{p.resolve()}`

Tu ne connais pas ses statistiques (vues, likes, commentaires, partages, favoris, abonnés), ni son classement, ni son
compte, et tu ne les cherches pas. Ne lis aucun fichier hors de ce dossier : un garde-fou bloque et journalise toute
tentative. Si une information te manque, écris-le dans `limites`.

## Ce que contient le dossier
- `contenu.json` : durée ({contenu['duree_s']} s), plans détectés automatiquement, transcription automatique (phrases
  et mots horodatés, `incertains` = mots peu fiables), indices audio (silences, pics sonores), légende filtrée,
  liste des images avec leur instant exact.
- `hook/` : {len(contenu['images_hook'])} images de 0 à 3 s, toutes les 0,5 s (le nom du fichier donne l'instant).
- `planches/` : {len(contenu['planches'])} planches de 6 vignettes horodatées (t=… et n° de plan écrits au-dessus de chaque case).
- `grille.json` : grille v{g['version']} (principes, dimensions A à I, vocabulaires contrôlés, format de sortie).
- `bibliotheque.json` : mécaniques narratives déjà décrites, sans exemples.

## Limites à garder en tête
- Tu ne vois que des images fixes et tu n'entends pas le son : ton de voix, musique, bruitages et ce qui se passe
  entre deux vignettes sont inconnus. Ne les décris pas comme certains ; signale-les dans `limites`.
- La transcription peut se tromper de mots ou de locuteur : l'attribution d'une réplique se déduit de l'image (bouche
  ouverte, cadrage) et se note avec sa confiance.

## Méthode, dans l'ordre
1. Lire `contenu.json`, puis `grille.json` en entier, puis `bibliotheque.json`.
2. Regarder TOUTES les images de `hook/`, puis TOUTES les planches dans l'ordre. Noter dans `sources_lues` chaque
   fichier lu.
3. Écrire `sortie/analyse.json` (UTF-8, JSON valide) avec exactement les clés racine de `grille.format_sortie.racine` :
   - `grille` = "{g['version']}", `code` = "{code}", `analyste` = ton nom de modèle, `resume` = 2 phrases factuelles ;
   - `sequences` : découpage continu de 0 à {contenu['duree_s']} s, chaque séquence avec les champs de `grille.sequence` ;
   - `hook`, `attention`, `personnages`, `relations`, `dialogues`, `langage`, `structure`, `emotions`, `visuel`,
     `rythme`, `fin` : champs obligatoires de chaque dimension, valeurs prises dans les vocabulaires quand il y en a ;
   - `mecaniques` : seulement celles qu'un passage précis montre (champs de `grille.mecanique_citee`) ;
   - timecodes en secondes (nombre, ex. 12.4) ; un intervalle s'écrit [debut, fin].
4. Relire avant de finir : timecodes dans [0, {contenu['duree_s']}], séquences sans trou ni chevauchement, chaque
   `citation` identique au texte de la transcription (ou `source` = corrigee / sous_titre_incruste / inaudible avec
   explication), aucun personnage sans `ref`, chaque affirmation rattachée à un instant ou une image.
   Formulations interdites car vagues (dire plutôt ce qui se passe et pourquoi) : {vagues}.

Sépare toujours ce qui se voit (observation) de ce que tu en déduis (interpretation) et de ce que tu supposes
(hypothese). Aucune note, aucun score, aucune prédiction d'audience.

## Réponse finale
Une seule ligne : « écrit : N séquences, M dialogues, K mécaniques ; limites : … ». Ne recopie pas l'analyse.
"""


AGENT = STUDIO / ".claude" / "agents" / "analyste-aveugle.md"
VERIFS = """- timecodes en secondes, dans [0, durée] ; un intervalle s'écrit [debut, fin] ;
- `sequences` continues de 0 à la durée, sans trou de plus de 1,5 s ; `dialogue` d'une séquence = liste des indices
  de ses répliques dans `dialogues` (ex. [0, 1]) ou [] s'il n'y a pas de parole ;
- chaque `ref` utilisée (visibles, locuteur, relations a/b, emotions.par) est déclarée dans `personnages`, y compris
  un personnage seulement cité ou hors champ (`apparence` = « non montré ») ; `locuteur` = une ref (ou inconnu /
  hors_champ / voix_off), jamais une phrase : le doute va dans `confiance` et `note` ;
- `citation` = texte exact d'une phrase transcrite (ou un morceau exact) ; sinon `source` = corrigee /
  sous_titre_incruste (avec `note`) ou inaudible ;
- toutes les valeurs à vocabulaire contrôlé prises dans `vocabulaires` (hook.types, roles, relations, fonctions,
  etapes, structure.type, emotions, fins, sources, confiance) ;
- chaque mécanique : `id` de la bibliothèque (ou `proposition:<nom>` avec description, declencheur, deroulement),
  `t`, `preuve` observable d'au moins une phrase, `role`, `confiance` ;
- `nature` d'une affirmation : observation, interpretation ou hypothese ; aucune formulation de `formulations_vagues`."""


def agent_md():
    """Définition de l'agent : grille et bibliothèque dans le prompt système, identique d'une vidéo à l'autre
    (mis en cache par l'API) ; le paquet ne contient plus que la vidéo."""
    g = lire(GRILLE)
    b = bibliotheque_aveugle(lire(MECANIQUES, {}))
    return f"""---
name: analyste-aveugle
description: Analyste éditorial À L'AVEUGLE du studio (étape 2, phase A). Analyse UNE vidéo à partir d'un paquet anonyme aveugle/paquets/<code>/ (images, transcription, plans) et écrit sortie/analyse.json. Ne connaît aucune statistique. Lancé par l'orchestrateur après `python outils/aveugle.py ouvrir <code>`. Fichier généré par `python outils/aveugle.py agent` : ne pas modifier à la main.
tools: Read, Write, Glob
---
Tu es un analyste éditorial de vidéos courtes. Tu travailles À L'AVEUGLE : tu ne connais ni les vues, ni les likes,
ni les commentaires, ni les partages, ni les favoris, ni le compte, ni le classement de la vidéo, et tu ne cherches
pas à les connaître. Ne lis rien hors du dossier de paquet indiqué ; n'écris que dans son sous-dossier sortie/. Si un
outil est refusé, ne le contourne pas : note-le dans `limites`. Priorité absolue : la précision. Mieux vaut « inconnu »
ou « confiance basse » qu'une affirmation inventée.

## Méthode (le moins d'allers-retours possible)
1. Un seul tour de lecture, tout en parallèle : `contenu.json`, toutes les images `hook/*`, toutes les planches.
   (La grille et la bibliothèque sont ci-dessous : ne pas relire les fichiers grille.json et bibliotheque.json.)
2. Écrire `sortie/analyse.json` en une fois (outil Write), JSON compact sans indentation, clés racine de
   `format_sortie.racine`, `grille` = "{g['version']}". Ne pas répéter dans un champ ce qu'un autre contient déjà.
3. Répondre en une ligne : « écrit : N séquences, M dialogues, K mécaniques ; limites : … ».

## Ce que contient un paquet
- `contenu.json` : durée, plans détectés (un fondu peut manquer), phrases transcrites par Whisper avec `incertains`
  (mots peu fiables), indices audio (silences, pics sonores), légende filtrée, liste des images avec leur instant.
- `hook/` : une image toutes les 0,5 s de 0 à 3 s (nom = instant). `planches/` : vignettes horodatées (t=… et plan
  écrits au-dessus de chaque case) au début et à la fin de chaque plan, toutes les 1,5 s, et au début de chaque
  phrase ; une image muette identique à la précédente du même plan a été retirée.
- Tu n'entends pas le son et ne vois pas le mouvement entre deux vignettes : le signaler dans `limites`.

## Vérifications avant d'écrire (le contrôle automatique bloque sinon)
{VERIFS}

## Grille v{g['version']}
{json.dumps(g, ensure_ascii=False, separators=(",", ":"))}

## Bibliothèque de mécaniques (sans exemples)
{json.dumps(b, ensure_ascii=False, separators=(",", ":"))}
"""


def consigne_v2(code, p, contenu):
    """Message de lancement de l'agent (court : le reste est dans son prompt système)."""
    return (f"Paquet : {p.resolve()}\nVidéo {code}, durée {contenu['duree_s']} s, {len(contenu['plans'])} plans détectés, "
            f"{len(contenu['phrases'])} phrases transcrites, {len(contenu['images_hook'])} images hook, "
            f"{len(contenu['planches'])} planches ({', '.join(x['fichier'] for x in contenu['planches'])}).\n"
            "Suis ta méthode : un tour de lecture, une écriture de sortie/analyse.json, une ligne de réponse.\n")


# ====================================================================== commande
def afficher_etat(a):
    par = {}
    for e in a.manifeste["videos"]:
        s = a.etat.get(e["code"], {}).get("statut", "?")
        par[s] = par.get(s, 0) + 1
        print(f"{e['code']:5} {s:16} {'mp4' if a.mp4(e) else '---':4} {e.get('exclue') or ''}")
    print("\n" + " · ".join(f"{k} {v}" for k, v in sorted(par.items())))
    if a.verrou.exists():
        print(f"GARDE ACTIF : {lire(a.verrou)}")


def main(argv=None, a=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("selection")
    s.add_argument("nom")
    s.add_argument("--taille", type=int, default=24)
    s.add_argument("--graine", type=int, default=1)
    s.add_argument("--hors", nargs="*", default=[])
    s.add_argument("--comptes", nargs="*")
    s = sp.add_parser("remplacer")
    s.add_argument("ancien")
    s.add_argument("nouveau")
    s.add_argument("--raison", required=True)
    sp.add_parser("manquantes")
    s = sp.add_parser("telecharger")
    s.add_argument("ids", nargs="*")
    s = sp.add_parser("local")
    s.add_argument("fichier")
    s = sp.add_parser("preparer")
    s.add_argument("cles", nargs="*")
    s.add_argument("--methode", choices=("v1", "v2"), default="v2", help="v1 = méthode du premier test (comparaison)")
    s = sp.add_parser("prompt")
    s.add_argument("code")
    sp.add_parser("agent")
    s = sp.add_parser("ouvrir")
    s.add_argument("codes", nargs="+")
    sp.add_parser("fermer")
    s = sp.add_parser("cout")
    s.add_argument("code")
    s.add_argument("--tokens", type=int, required=True)
    s.add_argument("--duree", type=float)
    s.add_argument("--modele")
    s.add_argument("--outils", type=int)
    sp.add_parser("etat")
    x = ap.parse_args(argv)
    a = a or Aveugle()

    if x.cmd == "selection":
        ech = a.selectionner(x.nom, x.taille, x.graine, x.hors, x.comptes)
        print(f"sélection « {x.nom} » : {ech['obtenu']} vidéos en trios + {len(x.hors)} hors comparaison "
              f"(détail avec performances : aveugle/prive/selection-{x.nom}.json)")
        print(f"sans mp4 local : {len(a.manquantes())} (python outils/aveugle.py manquantes)")
    elif x.cmd == "remplacer":
        a.remplacer(x.ancien, x.nouveau, x.raison)
        print(f"{x.ancien} → {x.nouveau} (tracé dans la sélection et le journal)")
    elif x.cmd == "manquantes":
        for e in a.manquantes():
            print(f"{e['code']}  {a.url(e)}")
    elif x.cmd == "telecharger":
        a.telecharger(x.ids)
    elif x.cmd == "local":
        e = a.inscrire(f"local-{Path(x.fichier).stem}", "local", x.fichier)
        a.sauver()
        print(f"{e['code']} ← {x.fichier}")
    elif x.cmd == "preparer":
        cles = x.cles or [e["code"] for e in a.manifeste["videos"] if not e.get("exclue")
                          and a.etat.get(e["code"], {}).get("statut") in ("selectionnee", "video_manquante", "erreur")]
        for c in cles:
            try:
                p = a.preparer(c, methode=x.methode)
                print(f"{a.entree(c)['code']} : paquet prêt ({p})")
            except (Exception, SystemExit) as err:  # noqa: BLE001
                print(f"{c} : échec ({str(err)[:200]})")
    elif x.cmd == "prompt":
        print((a.paquets / x.code / "CONSIGNE.md").read_text(encoding="utf-8"))
    elif x.cmd == "agent":
        AGENT.write_text(agent_md(), encoding="utf-8")
        print(f"agent régénéré : {AGENT}")
    elif x.cmd == "ouvrir":
        a.ouvrir(x.codes)
        print(f"garde actif pour {', '.join(x.codes)} : seul aveugle/paquets/<code>/ est lisible")
    elif x.cmd == "fermer":
        print(f"garde désactivé ({', '.join(a.fermer()) or 'il ne l’était pas'})")
    elif x.cmd == "cout":
        a.cout(x.code, x.tokens, x.duree, x.modele, x.outils)
    elif x.cmd == "etat":
        afficher_etat(a)


if __name__ == "__main__":
    main()
