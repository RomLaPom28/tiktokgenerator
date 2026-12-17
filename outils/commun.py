"""Outils communs du studio : chemins, ffmpeg, whisper."""
import json
import subprocess
import sys
from pathlib import Path

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

STUDIO = Path(__file__).resolve().parent.parent
SOURCES = STUDIO / "sources"
ANALYSES = STUDIO / "analyses"
BIBLE = STUDIO / "bible"          # commun à tous les projets : realisation, conformite, recettes, concepts
PROJETS = STUDIO / "projets"      # un dossier par vidéo unique ou par série
MUSIQUE = STUDIO / "musique"

FONT_BOLD = "C:/Windows/Fonts/ariblk.ttf"


def police(taille, gras=True):
    """Police TrueType : Arial sous Windows, DejaVu sous Linux, sinon police par défaut."""
    from PIL import ImageFont
    for f in (("C:/Windows/Fonts/arialbd.ttf" if gras else "C:/Windows/Fonts/arial.ttf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, taille)
        except OSError:
            continue
    return ImageFont.load_default()


def run(cmd, **kw):
    """Lance une commande, renvoie stdout+stderr, lève une erreur lisible si échec."""
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode != 0:
        print("ERREUR commande :", " ".join(str(c) for c in cmd), file=sys.stderr)
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit(1)
    return r.stdout + r.stderr


def duree(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.strip().splitlines()[0])


def a_un_son(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
               "-of", "csv=p=0", str(path)])
    return bool(out.strip())


def args_projet(argv):
    """`<projet> [epNNN]` -> (projet, episode). Épisode par défaut : ep001 (vidéo unique)."""
    pos = [a for a in argv if not a.startswith("--")]
    if not pos:
        raise SystemExit("Usage : <projet> [epNNN]   (ex. : la-ferme ep003, ou mon-projet pour une vidéo unique)")
    return pos[0], (pos[1] if len(pos) > 1 else "ep001")


def lire_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def ecrire_json(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


_modele = None


def whisper(audio, langue=None, prompt=None):
    """Transcription mot par mot. GPU si possible, sinon CPU."""
    global _modele
    import os
    try:  # DLL CUDA installées par pip (nvidia-cublas-cu12, nvidia-cudnn-cu12)
        import nvidia.cublas
        import nvidia.cudnn
        for pkg in (nvidia.cublas, nvidia.cudnn):
            b = Path(list(pkg.__path__)[0]) / "bin"
            if b.exists():
                os.add_dll_directory(str(b))
                os.environ["PATH"] = str(b) + os.pathsep + os.environ["PATH"]
    except ImportError:
        pass
    from faster_whisper import WhisperModel
    if _modele is None:
        try:
            _modele = WhisperModel("medium", device="cuda", compute_type="float16")
            # test rapide : certaines installs CUDA plantent seulement à l'usage
            list(_modele.transcribe(str(audio), language=langue, word_timestamps=True)[0])[:1]
        except Exception as e:  # noqa: BLE001
            print(f"(GPU indisponible pour whisper : {str(e)[:120]} -> CPU)")
            _modele = WhisperModel("small", device="cpu", compute_type="int8")
    src = str(audio)
    if src.endswith(".wav"):  # wav 16 kHz mono : lecture directe (évite un conflit de version PyAV)
        import wave
        import numpy as np
        with wave.open(src, "rb") as wv:
            src = np.frombuffer(wv.readframes(wv.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    segs, info = _modele.transcribe(src, language=langue, word_timestamps=True,
                                    initial_prompt=prompt, vad_filter=True)
    mots, phrases = [], []
    for s in segs:
        phrases.append({"debut": round(s.start, 2), "fin": round(s.end, 2), "texte": s.text.strip()})
        for w in (s.words or []):
            mots.append({"debut": round(w.start, 2), "fin": round(w.end, 2), "mot": w.word.strip(),
                         "p": round(w.probability, 2)})  # fiabilité du mot (0-1) : sous 0,5 = signalé incertain
    return {"langue": info.language, "phrases": phrases, "mots": mots}


# ---------- plans : ancien format (replique/parle) et nouveau format (duree + timeline) ----------
def duree_plan(p):
    """Durée du clip Grok : 6 ou 10 s (défaut 6)."""
    return int(p.get("duree", 6))


def dialogues(p):
    """Liste [{t, parle, emotion, texte}] ; convertit l'ancien format (une seule réplique)."""
    if p.get("dialogues"):
        return p["dialogues"]
    if p.get("replique"):
        return [{"t": f"0-{duree_plan(p)}", "parle": p.get("parle"), "emotion": p.get("emotion", ""),
                 "texte": p["replique"]}]
    return []


def texte_plan(p):
    return " ".join(d["texte"] for d in dialogues(p))


def parleurs(p):
    vus = []
    for d in dialogues(p):
        if d.get("parle") and d["parle"] not in vus:
            vus.append(d["parle"])
    return vus


def bornes(t):
    """« 0.3-1.8 » → (0.3, 1.8) ; « 2 » → (2.0, 2.0) ; (None, None) si illisible."""
    a, _, z = str(t).partition("-")
    try:
        return float(a), float(z or a)
    except ValueError:
        return None, None


def timeline(p):
    """Actions [{t, action, son?}] ; convertit l'ancien format (un seul champ mouvement)."""
    return p.get("timeline") or [{"t": f"0-{duree_plan(p)}", "action": p.get("mouvement", "")}]


def image_plan(p, fin=False):
    """Contenu résolu de l'image de début ou de fin : {cadrage, angle, persos, detail_image, texte_decor}.
    L'image de fin n'écrit que ce qui change : cadrage, angle, personnages, tenues et texte du décor viennent
    sinon du début (pas detail_image, qui décrit un instant précis)."""
    src = (p.get("fin") or {}) if fin else p
    tenues = {x["id"]: x.get("tenue") for x in p["persos"]}
    return {"cadrage": src.get("cadrage", p["cadrage"]),
            "angle": src.get("angle", p.get("angle", "face")),
            "persos": [dict(x, tenue=x.get("tenue", tenues.get(x["id"]))) for x in src.get("persos", p["persos"])],
            "detail_image": src.get("detail_image"),
            "texte_decor": src.get("texte_decor") or p.get("texte_decor")}


def compat_plan(p):
    """Ajoute replique/parle (format attendu par monter.py) à un plan du nouveau format."""
    q = dict(p)
    q["replique"] = texte_plan(p)
    q["parle"] = (parleurs(p) or [None])[0]
    return q


# ====================================================================== prononciation (dialogues dits par Grok)
# Ce qui se déforme le plus souvent à l'oral généré : chiffres, sigles, anglicismes, noms propres rares.
# Une alerte = une formulation à risque, avec une proposition plus facile à dire ; jamais une garantie.
_UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze",
           "treize", "quatorze", "quinze", "seize"]
_DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _moins_de_cent(n):
    if n < 17:
        return _UNITES[n]
    if n < 20:
        return "dix-" + _UNITES[n - 10]
    d, u = divmod(n, 10)
    if d == 7:
        return "soixante" + (" et " if u == 1 else "-") + _moins_de_cent(10 + u)
    if d == 8:
        return "quatre-vingts" if u == 0 else "quatre-vingt-" + _UNITES[u]
    if d == 9:
        return "quatre-vingt-" + _moins_de_cent(10 + u)
    return _DIZAINES[d] + ("" if u == 0 else " et un" if u == 1 else "-" + _UNITES[u])


def _moins_de_mille(n):
    c, r = divmod(n, 100)
    tete = "" if c == 0 else "cent" if c == 1 else _UNITES[c] + " cent" + ("s" if r == 0 else "")
    queue = _moins_de_cent(r) if r or not c else ""
    return " ".join(x for x in (tete, queue) if x)


def nombre_en_lettres(n):
    """Entier → toutes lettres, orthographe traditionnelle (3 000 000 → « trois millions »)."""
    n = int(n)
    if n < 1000:
        return _moins_de_mille(n)
    morceaux = []
    for valeur, sing, plur in ((10 ** 9, "milliard", "milliards"), (10 ** 6, "million", "millions")):
        q, n = divmod(n, valeur)
        if q:
            morceaux.append(f"{nombre_en_lettres(q)} {sing if q == 1 else plur}")
    q, n = divmod(n, 1000)
    if q:
        avant = _moins_de_mille(q)
        avant = avant[:-1] if avant.endswith(("vingts", "cents")) else avant  # « quatre-vingt mille »
        morceaux.append("mille" if q == 1 else f"{avant} mille")
    if n:
        morceaux.append(_moins_de_mille(n))
    return " ".join(morceaux)


ANGLICISMES = ("live", "story", "stories", "like", "likes", "follow", "followers", "business", "cash", "deal", "fake",
               "challenge", "game", "team", "crush", "flex", "hater", "haters", "boss", "shopping", "look", "fun",
               "random", "cool", "big", "money", "check", "spoiler", "level", "best", "sorry", "please", "chill")
# Mots en capitales qui ne sont pas des sigles (cris, interjections) : pas d'alerte.
_PAS_SIGLES = {"NON", "OUI", "QUOI", "MOI", "TOI", "STOP", "NAN", "AH", "OH", "EH", "HEIN", "PAPA", "MAMAN", "QUI",
               "LUI", "ELLE", "VOUS", "NOUS", "JAMAIS", "TOUT", "RIEN", "OK", "DEHORS", "ARRETE", "ARRÊTE", "AU", "SECOURS"}
_PAS_NOMS = {"Dieu", "Monsieur", "Madame", "Mademoiselle", "Maître", "Docteur", "Papa", "Maman", "Noël"}


def risques_prononciation(texte, noms_connus=(), aides=None):
    """[(mot, nature, proposition)] des formulations qui risquent d'être mal dites par Grok.
    noms_connus : prénoms du casting (déjà choisis faciles à dire) ; aides : {mot: comment le dire} déjà fourni."""
    import re
    aides = {k.lower() for k in (aides or {})}
    connus = {n.lower() for n in noms_connus}
    out = []
    for m in re.finditer(r"\d[\d  .]*\d|\d", texte):
        brut = m.group(0)
        if brut.lower() in aides:
            continue
        chiffres = re.sub(r"[  .]", "", brut)
        apres = texte[m.end():m.end() + 2]
        if apres.startswith(",") and apres[1:2].isdigit():
            out.append((brut, "chiffre décimal", "arrondir et l'écrire en lettres (« deux millions et demi »)"))
        elif chiffres.isdigit() and len(chiffres) <= 12:
            out.append((brut, "chiffre", f"l'écrire en lettres : « {nombre_en_lettres(chiffres)} »"))
    for m in re.finditer(r"\b[A-ZÀ-Ý]{2,6}\b", texte):
        mot = m.group(0)
        if mot not in _PAS_SIGLES and mot.lower() not in aides and mot.lower() not in connus:
            out.append((mot, "sigle", "le remplacer par un mot, ou l'écrire comme il se dit (« P-D-G » → « pédégé »)"))
    for mot in re.findall(r"[A-Za-zÀ-ÿ'’-]+", texte):
        if mot.lower() in ANGLICISMES and mot.lower() not in aides:
            out.append((mot, "anglicisme", "le remplacer par un mot français courant (Grok peut le prononcer à l'anglaise ou à la française)"))
    # nom propre : majuscule hors début de phrase, pas un prénom du casting
    for m in re.finditer(r"(?<![.!?…]\s)(?<!^)\b([A-ZÀ-Ý][a-zà-ÿ]{2,})\b", texte):
        mot = m.group(1)
        debut = texte[:m.start()].rstrip()
        if not debut or debut[-1] in ".!?…«\"" or mot.lower() in connus or mot in _PAS_NOMS or mot.lower() in aides:
            continue
        out.append((mot, "nom propre", "vérifier qu'il se dit sans hésitation ; sinon le simplifier ou ajouter une aide (champ prononcer)"))
    return out


# ====================================================================== atelier de hooks (avant le storyboard)
# Trois entrées narratives différentes : mécanisme (vocabulaire hook_types de bible/grille.json), première image,
# question posée au spectateur, payoff qui tient la promesse. À ne pas confondre avec hooks_alternatifs (republication).
def controle_hooks(atelier, types_hook=None):
    """[problèmes] de l'atelier {"options": [{id, mecanisme, premiere_image, question, payoff}], "choisi", "pourquoi"}."""
    from difflib import SequenceMatcher
    if not isinstance(atelier, dict):
        return ["atelier de hooks absent"]
    opts = [o for o in atelier.get("options") or [] if isinstance(o, dict)]
    pb = []
    if len(opts) != 3:
        pb.append(f"3 hooks attendus ({len(opts)})")
    for o in opts:
        manque = [k for k in ("id", "mecanisme", "premiere_image", "question", "payoff") if not str(o.get(k, "")).strip()]
        if manque:
            pb.append(f"hook {o.get('id', '?')} : manque {', '.join(manque)}")
        if types_hook and o.get("mecanisme") and o["mecanisme"] not in types_hook:
            pb.append(f"hook {o.get('id', '?')} : mécanisme « {o['mecanisme']} » inconnu ({', '.join(types_hook)})")
    meca = [o.get("mecanisme") for o in opts if o.get("mecanisme")]
    if len(set(meca)) < len(meca):
        pb.append("deux hooks ont le même mécanisme : ce sont des reformulations, pas trois entrées différentes")
    for i, a in enumerate(opts):
        for z in opts[i + 1:]:
            for k, seuil in (("premiere_image", 0.6), ("question", 0.7)):
                r = SequenceMatcher(None, str(a.get(k, "")).lower(), str(z.get(k, "")).lower()).ratio()
                if a.get(k) and z.get(k) and r >= seuil:
                    pb.append(f"hooks {a.get('id')} et {z.get('id')} : {k} trop proches ({round(100 * r)} %)")
    if atelier.get("choisi") not in {o.get("id") for o in opts}:
        pb.append(f"hook choisi inconnu ({atelier.get('choisi')})")
    elif not str(atelier.get("pourquoi", "")).strip():
        pb.append("pourquoi ce hook : à dire en une phrase")
    return pb
