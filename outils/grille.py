"""Contrôle qualité, import, validation humaine et exports des analyses à l'aveugle (grille v3, étape 2).

    python outils/grille.py controler CODE           contrôle sortie/analyse.json contre le paquet (erreurs bloquantes + avertissements)
    python outils/grille.py importer CODE            analyse contrôlée -> analyses/<id>/grille/<version>__<analyste>__<date>.json
    python outils/grille.py page [CODE ...]          aveugle/validation.html : confirmer / corriger / signaler, puis exporter
    python outils/grille.py valider [FICHIER.json]   intègre l'export de la page (défaut : le plus récent des Téléchargements)
    python outils/grille.py accord CODE              compare deux codages indépendants de la même vidéo (double codage)
    python outils/grille.py exporter [--jointure]    CSV : analyses, mécaniques citées, combinaisons, propositions ;
                                                     --jointure ajoute la catégorie de performance (phase B, dans aveugle/prive/)

Le contrôle ne juge pas la qualité éditoriale : il vérifie que l'analyse est traçable (timecodes, citations, personnages,
vocabulaires, preuves). Une mécanique n'est jamais « validée » par ce script : seulement par la page de validation.
"""
import argparse
import csv
import difflib
import html
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aveugle import Aveugle, lire, ecrire, maintenant  # noqa: E402
from commun import ANALYSES, BIBLE, STUDIO  # noqa: E402

GRILLE = BIBLE / "grille.json"
REFS_SPECIALES = {"inconnu", "hors_champ", "narrateur", "voix_off", "foule", "aucun", ""}


# ====================================================================== utilitaires
def norm(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]", " ", t).split())


def texte(v):
    """Valeur d'affirmation -> (texte, nature déclarée ou None)."""
    if isinstance(v, dict) and "texte" in v:
        return str(v.get("texte") or ""), v.get("nature")
    return (v if isinstance(v, str) else ""), None


def bornes(t):
    """12.4 -> (12.4, 12.4) ; [3, 5] -> (3, 5) ; « 3-5 » -> (3, 5) ; None si illisible."""
    if isinstance(t, bool):
        return None
    if isinstance(t, (int, float)):
        return float(t), float(t)
    if isinstance(t, (list, tuple)) and len(t) == 2 and all(isinstance(x, (int, float)) for x in t):
        return float(t[0]), float(t[1])
    if isinstance(t, str):
        m = re.fullmatch(r"\s*([\d.]+)\s*s?\s*(?:[-–]\s*([\d.]+)\s*s?)?\s*", t)
        if m:
            return float(m.group(1)), float(m.group(2) or m.group(1))
    return None


def vide(v):
    return v is None or v == "" or v == [] or v == {} or (isinstance(v, dict) and "texte" in v and not v["texte"])


def tous_textes(d, chemin=""):
    if isinstance(d, dict):
        if "texte" in d and isinstance(d["texte"], str):
            yield chemin, d["texte"]
        for k, v in d.items():
            if k != "texte":
                yield from tous_textes(v, f"{chemin}.{k}" if chemin else k)
    elif isinstance(d, list):
        for i, x in enumerate(d):
            yield from tous_textes(x, f"{chemin}[{i}]")
    elif isinstance(d, str):
        yield chemin, d


def similarite(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a in b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def meilleure_phrase(citation, t, contenu, marge=3.0):
    """Meilleure correspondance de la citation dans la transcription autour de t (fenêtre glissante sur les mots)."""
    tb = bornes(t)
    mots = contenu.get("mots") or contenu.get("_mots") or []
    if tb:
        mots = [m for m in mots if tb[0] - marge <= m["t"] <= tb[1] + marge] or mots
    n = max(1, len(norm(citation).split()))
    best, ou = 0.0, ""
    phrases = [" ".join(m["mot"] for m in mots[i:i + k]) for k in {n - 1, n, n + 1} if k > 0
               for i in range(0, max(1, len(mots) - k + 1))]
    phrases += [p["texte"] for p in contenu.get("phrases") or []]
    for p in phrases:
        s = similarite(citation, p)
        if s > best:
            best, ou = s, p
    return round(best, 2), ou


# ====================================================================== contrôle
def controler(analyse, contenu, grille, bibliotheque):
    """-> {"erreurs": [...], "avertissements": [...], "mesures": {...}}. Erreur = bloque l'import."""
    E, A = [], []
    voc, seuils, dims = grille["vocabulaires"], grille["seuils"], grille["dimensions"]
    D = float(contenu["duree_s"])

    # --- structure
    manque = [k for k in grille["format_sortie"]["racine"] if k not in analyse]
    if manque:
        E.append(f"clés racine absentes : {', '.join(manque)}")
    if analyse.get("grille") != grille["version"]:
        E.append(f"version de grille {analyse.get('grille')!r} ≠ {grille['version']}")
    if analyse.get("code") != contenu.get("code"):
        E.append(f"code {analyse.get('code')!r} ≠ paquet {contenu.get('code')}")

    def t_ok(t, ou):
        b = bornes(t)
        if b is None:
            E.append(f"{ou} : timecode illisible {t!r}")
            return None
        if b[0] < -0.05 or b[1] > D + 0.5 or b[0] > b[1]:
            E.append(f"{ou} : timecode {t!r} hors de la vidéo (0-{D} s)")
            return None
        return b

    # --- personnages
    refs = set()
    for i, p in enumerate(analyse.get("personnages") or []):
        ou = f"personnages[{i}]"
        if vide(p.get("ref")):
            E.append(f"{ou} : personnage sans ref")
        else:
            refs.add(str(p["ref"]))
        for k in dims["C_personnages"]["obligatoires"]:
            if vide(p.get(k)):
                E.append(f"{ou}.{k} manquant")
        if p.get("role") and p["role"] not in voc["roles"]:
            E.append(f"{ou}.role {p['role']!r} hors vocabulaire")

    def ref_ok(r, ou):
        for x in (r if isinstance(r, list) else [r]):
            if str(x or "") not in refs and norm(x) not in REFS_SPECIALES:
                E.append(f"{ou} : personnage {x!r} non déclaré dans personnages")

    for i, r in enumerate(analyse.get("relations") or []):
        ref_ok([r.get("a"), r.get("b")], f"relations[{i}]")
        if r.get("type") and r["type"] not in voc["relations"]:
            E.append(f"relations[{i}].type {r['type']!r} hors vocabulaire")

    # --- séquences : continuité et couverture
    seqs = analyse.get("sequences") or []
    if not seqs:
        E.append("aucune séquence")
    intervalles = []
    for i, s in enumerate(seqs):
        ou = f"sequences[{i}]"
        for k in grille["sequence"]["obligatoires"]:
            if k not in s:
                E.append(f"{ou}.{k} manquant")
        if vide(s.get("description")) or len(texte(s.get("description"))[0]) < 15:
            E.append(f"{ou} : séquence vide ou sans description")
        a, b = s.get("debut"), s.get("fin")
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and t_ok([a, b], ou):
            intervalles.append((float(a), float(b), i))
        if s.get("visibles"):
            ref_ok(s["visibles"], f"{ou}.visibles")
        if s.get("locuteur"):
            ref_ok(s["locuteur"], f"{ou}.locuteur")
        if s.get("confiance") and s["confiance"] not in grille["confiance"]:
            E.append(f"{ou}.confiance {s['confiance']!r} hors vocabulaire")
    intervalles.sort()
    couvert, curseur = 0.0, 0.0
    for a, b, i in intervalles:
        if a - curseur > seuils["trou_max_s"]:
            E.append(f"trou de {a - curseur:.1f} s sans séquence avant sequences[{i}] ({curseur:.1f}-{a:.1f} s)")
        if curseur - a > 0.3:
            A.append(f"sequences[{i}] chevauche la précédente de {curseur - a:.1f} s")
        couvert += max(0.0, b - max(a, curseur))
        curseur = max(curseur, b)
    if D - curseur > seuils["trou_max_s"]:
        E.append(f"fin non couverte : {curseur:.1f}-{D} s")
    couverture = round(couvert / D, 3) if D else 0
    if couverture < seuils["couverture_min"]:
        E.append(f"couverture {couverture:.0%} < {seuils['couverture_min']:.0%}")

    # --- dimensions : champs obligatoires et vocabulaires
    for nom, dim in dims.items():
        v = analyse.get(dim["champ"])
        items = v if dim.get("liste") else [v]
        if dim.get("liste") and not v:
            (A if nom in ("B_attention",) else E).append(f"{dim['champ']} : liste vide")
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                E.append(f"{dim['champ']} : format invalide")
                continue
            for k in dim["obligatoires"]:
                if k not in it:
                    E.append(f"{dim['champ']}{f'[{i}]' if dim.get('liste') else ''}.{k} manquant")
            if "t" in it and it["t"] is not None and nom != "C_personnages":
                t_ok(it["t"], f"{dim['champ']}[{i}].t")
    h = analyse.get("hook") or {}
    for x in h.get("types") or []:
        if x not in voc["hook_types"]:
            E.append(f"hook.types {x!r} hors vocabulaire")
    for i, x in enumerate(analyse.get("attention") or []):
        if x.get("etat") and x["etat"] not in voc["attention_etat"]:
            E.append(f"attention[{i}].etat {x['etat']!r} hors vocabulaire")
    st = analyse.get("structure") or {}
    if st.get("type") and st["type"] not in voc["structures"]:
        E.append(f"structure.type {st['type']!r} hors vocabulaire")
    for i, x in enumerate(st.get("etapes") or []):
        if x.get("etape") not in voc["etapes"]:
            E.append(f"structure.etapes[{i}].etape {x.get('etape')!r} hors vocabulaire")
    for i, x in enumerate(analyse.get("emotions") or []):
        for k in ("exprimee", "visee"):
            if x.get(k) and x[k] not in voc["emotions"]:
                E.append(f"emotions[{i}].{k} {x[k]!r} hors vocabulaire")
        if x.get("par"):
            ref_ok(x["par"], f"emotions[{i}].par")
    fin = analyse.get("fin") or {}
    if fin.get("type") and fin["type"] not in voc["fins"]:
        E.append(f"fin.type {fin['type']!r} hors vocabulaire")

    # --- dialogues : citations exactes
    seuil_cit = seuils["similarite_citation_min"]
    dial = analyse.get("dialogues") or []
    sims = []
    for i, d in enumerate(dial):
        ou = f"dialogues[{i}]"
        if d.get("locuteur"):
            ref_ok(d["locuteur"], f"{ou}.locuteur")
        if d.get("fonction") and d["fonction"] not in voc["fonctions_replique"]:
            E.append(f"{ou}.fonction {d['fonction']!r} hors vocabulaire")
        src = d.get("source")
        if src not in voc["sources_dialogue"]:
            E.append(f"{ou}.source {src!r} hors vocabulaire")
        cit = texte(d.get("citation"))[0]
        if src == "inaudible":
            continue
        if not cit:
            E.append(f"{ou} : citation vide")
            continue
        s, proche = meilleure_phrase(cit, d.get("t"), contenu)
        sims.append(s)
        if src == "transcription" and s < seuil_cit:
            E.append(f"{ou} : citation introuvable dans la transcription ({s:.0%}) : « {cit[:60]} » "
                     f"(plus proche : « {proche[:60]} ») — inventée, ou source à corriger")
        elif src == "transcription" and s < 0.9:
            A.append(f"{ou} : citation approximative ({s:.0%}) : « {cit[:50]} » / « {proche[:50]} »")
        elif src in ("corrigee", "sous_titre_incruste") and vide(d.get("note")):
            A.append(f"{ou} : source {src} sans `note` expliquant la correction")
        for k in ("effet", "mecanisme"):
            if len(texte(d.get(k))[0]) < seuils["longueur_min_justification"]:
                A.append(f"{ou}.{k} trop court pour être vérifiable")
    phrases = contenu.get("phrases") or []
    if phrases and len(phrases) <= 15 and len(dial) < 0.6 * len(phrases):
        A.append(f"{len(dial)} dialogues analysés pour {len(phrases)} phrases transcrites (moins de 15 : toutes attendues)")

    # --- mécaniques
    connues = {m["id"] for m in bibliotheque.get("mecaniques", [])}
    variantes = {f"{m['id']}.{v['id']}" for m in bibliotheque.get("mecaniques", []) for v in m.get("variantes", [])}
    vues = Counter()
    for i, m in enumerate(analyse.get("mecaniques") or []):
        ou = f"mecaniques[{i}]"
        for k in grille["mecanique_citee"]["obligatoires"]:
            if vide(m.get(k)):
                E.append(f"{ou}.{k} manquant (une mécanique sans timecode ni preuve n'est pas recevable)")
        mid = str(m.get("id") or "")
        if mid.startswith("proposition:"):
            for k in ("description", "declencheur", "deroulement"):
                if vide(m.get(k)):
                    E.append(f"{ou} : proposition sans {k}")
        elif mid not in connues and mid not in variantes:
            E.append(f"{ou}.id {mid!r} inconnu de la bibliothèque (sinon `proposition:<nom>`)")
        if m.get("t") is not None:
            t_ok(m["t"], f"{ou}.t")
        if len(texte(m.get("preuve"))[0]) < seuils["longueur_min_justification"]:
            E.append(f"{ou}.preuve trop courte pour être observable")
        if m.get("confiance") and m["confiance"] not in grille["confiance"]:
            E.append(f"{ou}.confiance hors vocabulaire")
        vues[mid] += 1
    for mid, n in vues.items():
        if n > 1:
            A.append(f"mécanique {mid} citée {n} fois : doublon ou passages distincts ?")

    # --- formulations vagues, natures
    vagues = [norm(v) for v in grille["formulations_vagues"]]
    for chemin, t in tous_textes({k: v for k, v in analyse.items() if k not in ("dialogues",)}):
        n = f" {norm(t)} "
        for v in vagues:
            if f" {v} " in n:
                A.append(f"{chemin} : formulation vague « {v} »")
    for chemin, v in [(c, x) for c, x in _affirmations(analyse)]:
        if v.get("nature") not in grille["natures"]:
            E.append(f"{chemin}.nature {v.get('nature')!r} hors vocabulaire")

    # --- limites et lectures
    if vide(analyse.get("limites")):
        A.append("limites vide : le son n'est pas entendu et les images sont discontinues, à signaler")
    lues = " ".join(map(str, analyse.get("sources_lues") or []))
    non_lues = [p["fichier"] for p in contenu.get("planches", []) if Path(p["fichier"]).name not in lues]
    if non_lues:
        A.append(f"planches non déclarées lues : {', '.join(non_lues)}")

    return {"erreurs": E, "avertissements": A,
            "mesures": {"couverture": couverture, "sequences": len(seqs), "dialogues": len(dial),
                        "similarite_citations_min": min(sims) if sims else None,
                        "mecaniques": len(analyse.get("mecaniques") or []),
                        "propositions": sum(1 for m in analyse.get("mecaniques") or [] if str(m.get("id", "")).startswith("proposition:"))}}


def _affirmations(d, chemin=""):
    if isinstance(d, dict):
        if "texte" in d and "nature" in d:
            yield chemin, d
        for k, v in d.items():
            yield from _affirmations(v, f"{chemin}.{k}" if chemin else k)
    elif isinstance(d, list):
        for i, x in enumerate(d):
            yield from _affirmations(x, f"{chemin}[{i}]")


# ====================================================================== orchestration
class Grilles:
    def __init__(self, aveugle=None, analyses=ANALYSES):
        self.a = aveugle or Aveugle()
        self.analyses = Path(analyses)
        self.grille = lire(GRILLE)

    def paquet(self, code):
        return self.a.paquets / code

    def controler(self, code):
        p = self.paquet(code)
        f = p / "sortie" / "analyse.json"
        if not f.exists():
            raise SystemExit(f"{code} : pas d'analyse ({f})")
        try:
            analyse = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as e:
            r = {"erreurs": [f"JSON invalide : {e}"], "avertissements": [], "mesures": {}}
        else:
            contenu = lire(p / "contenu.json")
            if not contenu.get("mots") and (p / "_mots.json").exists():  # méthode v2 : mots gardés hors du contenu
                contenu["_mots"] = [{"t": m["t"], "mot": m["mot"]} for m in lire(p / "_mots.json")]
            r = controler(analyse, contenu, self.grille, lire(p / "bibliotheque.json"))
        r["controle_le"] = maintenant()
        ecrire(p / "sortie" / "controle.json", r)
        self.a.statut(code, "controle_echec" if r["erreurs"] else "analysee",
                      erreurs=len(r["erreurs"]), avertissements=len(r["avertissements"]))
        self.a.sauver()
        return r

    def dossier(self, vid):
        base = self.analyses if not vid.startswith("local-") else self.a.r / "locales"
        return base / vid / "grille"

    def importer(self, code, force=False):
        e = self.a.entree(code)
        r = self.controler(code)
        if r["erreurs"] and not force:
            raise SystemExit(f"{code} : {len(r['erreurs'])} erreur(s) bloquante(s), import refusé "
                             f"(aveugle/paquets/{code}/sortie/controle.json)")
        analyse = lire(self.paquet(code) / "sortie" / "analyse.json")
        slug = re.sub(r"[^\w.-]+", "-", str(analyse.get("analyste") or "inconnu")).strip("-").lower()
        d = self.dossier(e["id"])
        d.mkdir(parents=True, exist_ok=True)
        n = 1 + len(list(d.glob(f"{self.grille['version']}__{slug}__{date.today().isoformat()}*.json")))
        f = d / f"{self.grille['version']}__{slug}__{date.today().isoformat()}{'' if n == 1 else f'-{n}'}.json"
        ecrire(f, {"id": e["id"], "code": code, "grille": self.grille["version"], "analyste": analyse.get("analyste"),
                   "importe_le": maintenant(), "aveugle": True,
                   "controle": {k: r[k] for k in ("erreurs", "avertissements", "mesures")},
                   "validation": {"statut": "a_valider", "elements": {}},
                   "analyse": analyse})
        rel = f.relative_to(STUDIO) if f.is_relative_to(STUDIO) else f
        self.a.statut(code, "importee", fichier=str(rel).replace("\\", "/"))
        self.a.sauver()
        return f

    def importees(self):
        """[(entree manifeste, chemin, enveloppe)] de toutes les analyses importées."""
        out = []
        for e in self.a.manifeste["videos"]:
            d = self.dossier(e["id"])
            for f in sorted(d.glob("*.json")) if d.exists() else []:
                out.append((e, f, lire(f)))
        return out

    # ---------------------------------------------------------------- validation humaine
    def valider(self, fichier):
        data = lire(fichier)
        n = 0
        for e, f, env in self.importees():
            for cle, v in (data.get(env["code"]) or {}).items():
                env["validation"]["elements"][cle] = {**v, "le": data.get("_exporte_le") or maintenant()}
                n += 1
            if data.get(env["code"]):
                el = env["validation"]["elements"].values()
                env["validation"]["statut"] = ("signalee" if any(x["decision"] == "signaler" for x in el) else
                                               "corrigee" if any(x["decision"] == "corriger" for x in el) else "relue")
                ecrire(f, env)
        self.a.journal("validation", fichier=str(fichier), decisions=n)
        return n

    def page(self, codes=None):
        blocs = []
        for e, f, env in self.importees():
            if codes and e["code"] not in codes:
                continue
            blocs.append(bloc_html(e["code"], env, self.paquet(e["code"])))
        sortie = self.a.r / "validation.html"
        sortie.write_text(PAGE.replace("%BLOCS%", "\n".join(blocs) or "<p>Aucune analyse importée.</p>"), encoding="utf-8")
        return sortie

    # ---------------------------------------------------------------- double codage
    def accord(self, code):
        e = self.a.entree(code)
        envs = [lire(f) for f in sorted(self.dossier(e["id"]).glob("*.json"))]
        if len(envs) < 2:
            raise SystemExit(f"{code} : un seul codage importé, il en faut deux")
        x, y = envs[-2]["analyse"], envs[-1]["analyse"]

        def jac(a, b):
            a, b = set(a), set(b)
            return round(len(a & b) / len(a | b), 2) if a | b else 1.0

        bx = {round(s["debut"]) for s in x.get("sequences", [])[1:]}
        by = {round(s["debut"]) for s in y.get("sequences", [])[1:]}
        proches = sum(1 for b in bx if any(abs(b - c) <= 1 for c in by))
        return {"code": code, "codages": [env["analyste"] for env in envs[-2:]],
                "hook_types": jac(x["hook"].get("types", []), y["hook"].get("types", [])),
                "structure_identique": x["structure"].get("type") == y["structure"].get("type"),
                "fin_identique": x["fin"].get("type") == y["fin"].get("type"),
                "mecaniques": jac([m["id"] for m in x.get("mecaniques", [])], [m["id"] for m in y.get("mecaniques", [])]),
                "frontieres_sequences": round(proches / max(len(bx), len(by), 1), 2),
                "roles": jac([p.get("role") for p in x.get("personnages", [])], [p.get("role") for p in y.get("personnages", [])])}

    # ---------------------------------------------------------------- exports
    def exporter(self, jointure=False):
        dos = self.a.r / "exports"
        dos.mkdir(parents=True, exist_ok=True)
        lignes, mecas, combis, props = [], [], [], defaultdict(list)
        for e, f, env in self.importees():
            an, val = env["analyse"], env["validation"]
            ms = sorted(an.get("mecaniques") or [], key=lambda m: (bornes(m.get("t")) or (0, 0))[0])
            lignes.append({"code": e["code"], "id": e["id"], "analyste": env["analyste"], "grille": env["grille"],
                           "validation": val["statut"], "duree_s": an["sequences"][-1]["fin"] if an.get("sequences") else "",
                           "hook_types": "|".join(an["hook"].get("types", [])), "structure": an["structure"].get("type"),
                           "fin": an["fin"].get("type"), "sequences": len(an.get("sequences", [])),
                           "dialogues": len(an.get("dialogues", [])), "personnages": len(an.get("personnages", [])),
                           "mecaniques": "|".join(m["id"] for m in ms), "fichier": f.name})
            for i, m in enumerate(ms):
                v = val["elements"].get(f"mecaniques[{an['mecaniques'].index(m)}]", {})
                mecas.append({"code": e["code"], "id_video": e["id"], "mecanique": m["id"], "t": json.dumps(m.get("t")),
                              "role": m.get("role"), "confiance": m.get("confiance"), "ordre": i + 1,
                              "validation": v.get("decision", "a_valider"), "preuve": texte(m.get("preuve"))[0]})
                if m["id"].startswith("proposition:"):
                    props[m["id"]].append({"code": e["code"], "t": m.get("t"), "description": texte(m.get("description"))[0]})
            if len(ms) >= 2:
                combis.append({"code": e["code"], "sequence": " > ".join(m["id"] for m in ms),
                               "paires": "|".join(f"{a['id']}>{b['id']}" for a, b in zip(ms, ms[1:]))})
        ecrire_csv(dos / "analyses.csv", lignes)
        ecrire_csv(dos / "mecaniques_citees.csv", mecas)
        ecrire_csv(dos / "combinaisons.csv", combis)
        ecrire(dos / "propositions.json", {k: {"videos": len({x["code"] for x in v}), "exemples": v} for k, v in props.items()})
        sortie = [dos / n for n in ("analyses.csv", "mecaniques_citees.csv", "combinaisons.csv", "propositions.json")]
        if jointure:  # phase B : seulement la jointure, aucune statistique calculée ici (étape 3)
            perf = {}
            for fs in self.a.prive.glob("selection-*.json"):
                for v in lire(fs)["videos"]:
                    perf[v["id"]] = {k: v.get(k) for k in ("trio", "compte", "categorie", "vues", "ratio", "releve_le")}
            j = [{**ligne, **perf.get(ligne["id"], {})} for ligne in lignes]
            ecrire_csv(self.a.prive / "jointure.csv", j)
            sortie.append(self.a.prive / "jointure.csv")
        return sortie


def ecrire_csv(f, lignes):
    cles = list(dict.fromkeys(k for ligne in lignes for k in ligne)) or ["vide"]
    with open(f, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cles)
        w.writeheader()
        w.writerows(lignes)


# ====================================================================== page de validation
def esc(v):
    if isinstance(v, (dict, list)) and not (isinstance(v, dict) and "texte" in v):
        v = json.dumps(v, ensure_ascii=False)
    t, nature = texte(v) if isinstance(v, dict) else (str(v if v is not None else ""), None)
    return html.escape(t) + (f' <i class="n">[{nature}]</i>' if nature and nature != "observation" else "")


def element(code, cle, titre, corps):
    return (f'<div class="el" data-code="{code}" data-cle="{html.escape(cle)}"><div class="t">{titre}</div>{corps}'
            '<div class="b"><button data-d="confirmer">Confirmer</button><button data-d="corriger">Corriger</button>'
            '<button data-d="signaler">Signaler</button><input placeholder="correction ou raison"></div></div>')


def bloc_html(code, env, paquet):
    an, ctl = env["analyse"], env["controle"]
    rel = f"paquets/{code}"
    hook = "".join(f'<img src="{rel}/{h["fichier"]}" title="{h["t"]} s">'
                   for h in (lire(paquet / "contenu.json") or {}).get("images_hook", []))
    planches = "".join(f'<img class="pl" src="{rel}/{p["fichier"]}">'
                       for p in (lire(paquet / "contenu.json") or {}).get("planches", []))
    h = an.get("hook", {})
    out = [f'<section><h2>{code} <small>{esc(an.get("analyste"))} · grille {env["grille"]} · '
           f'{len(ctl["erreurs"])} erreur(s), {len(ctl["avertissements"])} avertissement(s)</small></h2>',
           f'<p>{esc(an.get("resume"))}</p><details><summary>Images</summary><div class="hk">{hook}</div>{planches}</details>',
           f'<details><summary>Contrôle</summary><ul>{"".join(f"<li>{html.escape(x)}</li>" for x in ctl["erreurs"] + ctl["avertissements"])}</ul></details>',
           f'<p class="lim"><b>Limites :</b> {esc(an.get("limites"))}</p>',
           element(code, "hook", "A. Hook (0-3 s)", "<table>" + "".join(
               f"<tr><td>{k}</td><td>{esc(v)}</td></tr>" for k, v in h.items()) + "</table>")]
    out.append("<h3>Séquences</h3>")
    for i, s in enumerate(an.get("sequences", [])):
        out.append(element(code, f"sequences[{i}]", f'{s.get("debut")}–{s.get("fin")} s · {esc(s.get("fonction"))}',
                           f'<p>{esc(s.get("description"))}</p><p class="d">{esc(s.get("dialogue"))}</p>'
                           f'<p class="m">mécanisme : {esc(s.get("mecanisme"))} · rétention : {esc(s.get("effet_retention"))} · confiance {esc(s.get("confiance"))}</p>'))
    out.append("<h3>Dialogues</h3>")
    for i, d in enumerate(an.get("dialogues", [])):
        out.append(element(code, f"dialogues[{i}]", f'{esc(d.get("t"))} s · {esc(d.get("locuteur"))} · {esc(d.get("fonction"))} · {esc(d.get("source"))}',
                           f'<p class="d">« {esc(d.get("citation"))} »</p><p class="m">effet : {esc(d.get("effet"))}<br>mécanisme : {esc(d.get("mecanisme"))}</p>'))
    out.append("<h3>Personnages et structure</h3>")
    for i, p in enumerate(an.get("personnages", [])):
        out.append(element(code, f"personnages[{i}]", f'{esc(p.get("ref"))} · {esc(p.get("role"))}',
                           f'<p>{esc(p.get("apparence"))} — pouvoir : {esc(p.get("pouvoir"))} — objectif : {esc(p.get("objectif"))}</p>'))
    st = an.get("structure", {})
    out.append(element(code, "structure", f'Structure : {esc(st.get("type"))}',
                       "<ol>" + "".join(f'<li>{esc(x.get("etape"))} {esc(x.get("debut"))}–{esc(x.get("fin"))} s : {esc(x.get("resume"))}</li>'
                                        for x in st.get("etapes", [])) + f'</ol><p class="m">{esc(st.get("commentaire"))}</p>'))
    fin = an.get("fin", {})
    out.append(element(code, "fin", f'I. Fin : {esc(fin.get("type"))}', f'<p>{esc(fin.get("description"))}</p>'
                       f'<p class="m">engagement potentiel : {esc(fin.get("engagement_potentiel"))}</p>'))
    out.append("<h3>Mécaniques</h3>")
    for i, m in enumerate(an.get("mecaniques", [])):
        out.append(element(code, f"mecaniques[{i}]", f'{esc(m.get("id"))} · {esc(m.get("t"))} s · {esc(m.get("role"))} · confiance {esc(m.get("confiance"))}',
                           f'<p>{esc(m.get("preuve"))}</p>' + (f'<p class="m">{esc(m.get("description"))}</p>' if m.get("description") else "")))
    out.append("</section>")
    return "\n".join(out)


PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><title>Validation des analyses à l'aveugle</title>
<style>body{font:15px/1.45 system-ui,sans-serif;max-width:1100px;margin:auto;padding:16px;background:#fafafa}
section{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px 16px;margin:18px 0}
.el{border-left:4px solid #ccc;padding:6px 10px;margin:8px 0}.el.confirmer{border-color:#2a2}.el.corriger{border-color:#e90}
.el.signaler{border-color:#d22}.t{font-weight:600}.d{font-style:italic}.m{color:#555;font-size:13px}.n{color:#a60}
.b button{margin-right:4px}.b input{width:45%}.hk img{width:110px;margin:2px}.pl{width:100%;margin:4px 0}
td{vertical-align:top;padding:2px 8px;border-bottom:1px solid #eee}#bar{position:sticky;top:0;background:#fafafa;padding:8px 0}
</style><div id="bar"><b>Validation humaine</b> — Confirmer = juste ; Corriger = écrire la correction ; Signaler = faux ou
invérifiable. Rien n'est validé sans ta décision. <button id="exp">Exporter mes décisions</button> <span id="nb"></span></div>
%BLOCS%
<script>
const K='validation-aveugle',S=JSON.parse(localStorage.getItem(K)||'{}');
function maj(){document.querySelectorAll('.el').forEach(e=>{const v=(S[e.dataset.code]||{})[e.dataset.cle];
e.className='el'+(v?' '+v.decision:'');if(v)e.querySelector('input').value=v.texte||''});
document.getElementById('nb').textContent=Object.values(S).reduce((n,x)=>n+Object.keys(x).length,0)+' décision(s)'}
document.querySelectorAll('.el button').forEach(b=>b.onclick=()=>{const e=b.closest('.el'),c=e.dataset.code,t=e.querySelector('input').value;
if(b.dataset.d!=='confirmer'&&!t){alert('Écris la correction ou la raison');return}
(S[c]=S[c]||{})[e.dataset.cle]={decision:b.dataset.d,texte:t};localStorage.setItem(K,JSON.stringify(S));maj()});
document.getElementById('exp').onclick=()=>{const d=Object.assign({_exporte_le:new Date().toISOString()},S),
a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,1)],{type:'application/json'}));
a.download='validation-aveugle-'+new Date().toISOString().slice(0,10)+'.json';a.click()};maj();
</script></html>"""


# ====================================================================== commande
def main(argv=None, g=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for nom in ("controler", "importer", "accord"):
        s = sp.add_parser(nom)
        s.add_argument("code")
        if nom == "importer":
            s.add_argument("--force", action="store_true", help="importer malgré des erreurs (marquées dans le fichier)")
    s = sp.add_parser("page")
    s.add_argument("codes", nargs="*")
    s = sp.add_parser("valider")
    s.add_argument("fichier", nargs="?")
    s = sp.add_parser("exporter")
    s.add_argument("--jointure", action="store_true")
    x = ap.parse_args(argv)
    g = g or Grilles()
    if x.cmd == "controler":
        r = g.controler(x.code)
        print(f"{x.code} : {len(r['erreurs'])} erreur(s), {len(r['avertissements'])} avertissement(s) · {r['mesures']}")
        for t in r["erreurs"]:
            print("  ERREUR", t)
        for t in r["avertissements"]:
            print("  avert.", t)
    elif x.cmd == "importer":
        print(f"importée : {g.importer(x.code, x.force)}")
    elif x.cmd == "accord":
        print(json.dumps(g.accord(x.code), ensure_ascii=False, indent=1))
    elif x.cmd == "page":
        print(f"page : {g.page(x.codes)}")
    elif x.cmd == "valider":
        f = x.fichier or max((Path.home() / "Downloads").glob("validation-aveugle-*.json"),
                             key=lambda p: p.stat().st_mtime, default=None)
        if not f:
            raise SystemExit("aucun fichier validation-aveugle-*.json dans les Téléchargements")
        print(f"{g.valider(f)} décision(s) intégrée(s) depuis {f}")
    elif x.cmd == "exporter":
        for f in g.exporter(x.jointure):
            print(f)


if __name__ == "__main__":
    main()
