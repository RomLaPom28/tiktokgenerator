"""Contrôles de la chaîne d'images (ChatGPT → image de début → clip Grok) : ce que le code sait mesurer seul.

Fonctions pures sur episode.json (et la bible du projet quand il le faut), appelées par verifier.py.
Tout ici est une ALERTE (recommandation ou préférence, bible/controles.json), jamais un blocage : seule l'image réelle
dit si un visage est lisible ou si une composition se répète. Écarter une alerte voulue : choix_creatifs de l'épisode.

- locuteurs_invisibles : qui parle doit avoir un visage et une bouche exploitables par Grok dans l'image de DÉBUT.
  Un profil n'est pas un défaut ; de dos, masqué, au premier plan flou, au fond ou hors cadre (INSERT) en est un.
- compositions_fenetre : un plan qui reprend la composition d'un des 3 plans précédents (pas seulement le précédent).
  C'est la continuité de COMPOSITION qui est visée ; la continuité narrative (objets, tenues, positions qui persistent)
  reste voulue et n'est jamais comptée comme répétition.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import dialogues  # noqa: E402
from doctor import FAMILLE, norm  # noqa: E402

# Le jeu d'un locuteur qui lui cache le visage (texte normalisé par norm : minuscules, sans accents ni ponctuation).
VISAGE_CACHE = (r"\bde dos\b|\bdos (a|tourne)|\btourne le dos\b|\b(cache|enfouit|plonge) (son|le) visage\b"
                r"|\bvisage (cache|masque|enfoui|dans l ombre|dans les mains)\b|\btete dans les mains\b"
                r"|\b(en|a) contre jour\b|\bflou\b|\bsilhouette\b")
# Ce qui, dans le jeu, retourne le visage vers la caméra malgré un angle « dos » (plan par-dessus l'épaule, etc.).
VISAGE_VERS_CAMERA = r"\b(de face|face (a la )?camera|vers la camera|de trois quarts|de profil)\b"


def locuteurs_invisibles(ep):
    """[(n, id, raison)] : un personnage qui parle dans le plan (hors voix hors champ) sans visage exploitable
    dans l'image de début. Le profil reste permis : Grok anime une bouche de profil si elle est visible."""
    out = []
    for p in ep["plans"]:
        persos = {x["id"]: x for x in p.get("persos", [])}
        parlent = []
        for d in dialogues(p):
            if not d.get("hors_champ") and d.get("parle") in persos and d["parle"] not in parlent:
                parlent.append(d["parle"])
        # Angle « dos » : il vise le personnage dont le jeu dit « de dos » ; si aucun ne le dit, on ne sait pas qui.
        de_dos = [pid for pid, x in persos.items() if re.search(VISAGE_CACHE, norm(x.get("jeu", "")))]
        for pid in parlent:
            x = persos[pid]
            jeu = norm(x.get("jeu", ""))
            if p.get("cadrage") == "INSERT":
                raison = "plan INSERT (objet ou main) : son visage n'est pas dans le cadre"
            elif x.get("place") == "premier_plan":
                raison = "placé au premier plan (de dos et flou)"
            elif x.get("place") == "fond":
                raison = "placé à l'arrière-plan : visage petit ou flou"
            elif p.get("angle") == "dos" and not de_dos and not re.search(VISAGE_VERS_CAMERA, jeu):
                raison = "angle « dos » sans préciser qui est de dos : écrire dans le jeu qui tourne le dos et qui fait face"
            elif re.search(VISAGE_CACHE, jeu):
                raison = f"son jeu rend son visage illisible (« {x.get('jeu', '')[:60]} »)"
            else:
                continue
            out.append((p["n"], pid, raison))
    return out


def composition(p):
    """Ce qui fait qu'on voit « la même image » : échelle, angle, nombre et places des personnages, lieu, lumière.
    Les personnages eux-mêmes n'y sont pas : retrouver les mêmes personnes est de la continuité, pas une répétition."""
    return (FAMILLE.get(p.get("cadrage"), p.get("cadrage")), p.get("angle", "face"), len(p.get("persos", [])),
            tuple(sorted(x.get("place") or "" for x in p.get("persos", []))), p.get("lieu"), p.get("lumiere"))


def compositions_fenetre(ep, fenetre=3):
    """[(n, n_precedent)] : plan dont la composition reprend celle d'un des `fenetre` plans précédents.
    Exception (règle du 17/12/2026) : deux plans qui déclarent des apports différents ne se répètent pas."""
    pl = ep["plans"]
    out = []
    for i, p in enumerate(pl):
        for q in reversed(pl[max(0, i - fenetre):i]):
            if p.get("apport") and q.get("apport") and p["apport"] != q["apport"]:
                continue
            if composition(p) == composition(q):
                out.append((p["n"], q["n"]))
                break
    return out



def erreurs_fiches(b):
    """Champs facultatifs des fiches (prompt image controle 5) mal formés → [messages]. Absents = rien à dire."""
    err = []
    for pid, x in b.persos.items():
        if x.get("identite") is not None and not (isinstance(x["identite"], str) and x["identite"].strip()):
            err.append(f"{pid}.identite doit être un texte non vide")
        sig = x.get("signature")
        if sig is not None and not (isinstance(sig, list) and all(isinstance(s, str) and s.strip() for s in sig)):
            err.append(f"{pid}.signature doit être une liste de textes")
        rt = x.get("refs_tenues")
        if rt is not None:
            if not isinstance(rt, dict) or not all(isinstance(v, str) and v.strip() for v in rt.values()):
                err.append(f"{pid}.refs_tenues doit être un objet tenue → fichier")
            else:
                err += [f"{pid}.refs_tenues : tenue « {t} » non déclarée dans tenues" for t in rt if t not in x["tenues"]]
                err += [f"{pid}.refs_tenues : « base » a déjà sa référence (champ ref)" for t in rt if t == "base"]
    for lid, l in b.lieux.items():
        if l.get("decor_court") is not None and not (isinstance(l["decor_court"], str) and l["decor_court"].strip()):
            err.append(f"lieu {lid}.decor_court doit être un texte non vide")
    return err


def fins_sans_changement(ep):
    """[n] : image de fin qui ne déclare aucun changement (ni personnages/jeux, ni détail, ni texte, ni cadrage) :
    une 2e génération pour rien (bible/production.md : une image par plan, deux pour un changement visuel important)."""
    return [p["n"] for p in ep["plans"] if isinstance(p.get("fin"), dict)
            and not any(p["fin"].get(k) for k in ("persos", "detail_image", "texte_decor", "cadrage"))]


def tenues_recurrentes_sans_ref(b, ep, mini=3):
    """[(id, tenue, nb de plans)] : tenue autre que « base » présente dans au moins `mini` plans, sans portrait propre
    (refs_tenues). Suggestion seulement : un portrait de tenue n'est utile que si elle change nettement la silhouette."""
    from collections import Counter
    c = Counter((x["id"], x.get("tenue") or "base") for p in ep["plans"] for x in p["persos"])
    return [(pid, t, k) for (pid, t), k in c.items()
            if t != "base" and k >= mini and pid in b.persos and t not in (b.persos[pid].get("refs_tenues") or {})]
