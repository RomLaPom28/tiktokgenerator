"""Outils communs aux tests des règles du 17/12/2026 (épisodes "controle": 4) : audio Grok, réalisation, hooks.

Les projets de test sont des COPIES temporaires (BaseProjet de test_controle) : les vrais projets ne sont jamais modifiés.
"""
import copy

APPORTS = ["confrontation", "action", "reaction", "revelation", "escalade", "consequence", "decision", "suspense"]


def atelier_valide():
    return {"options": [
        {"id": "A", "mecanisme": "injustice", "premiere_image": "un lion tient une couronne d'or au-dessus d'un berceau vide",
         "question": "à qui va cette couronne ?", "payoff": "le louveteau gris gagne le pot d'or"},
        {"id": "B", "mecanisme": "revelation", "premiere_image": "gros plan sur un bébé gris dans des draps dorés",
         "question": "pourquoi ce bébé n'est-il pas doré ?", "payoff": "le père découvre trop tard ce qu'il a perdu"},
        {"id": "C", "mecanisme": "mystere", "premiere_image": "une porte de manoir qui se referme sous la pluie",
         "question": "qui vient d'être mis dehors, et pourquoi ?", "payoff": "elle revient devant la foule un an plus tard"}],
        "choisi": "A", "pourquoi": "l'injustice se comprend en une seconde", "payoff_plan": 12}


def en_v4(ep, atelier=True):
    """Copie d'un épisode passée en controle 4, avec focus et apport sur chaque plan (apports variés)."""
    ep = copy.deepcopy(ep)
    ep["controle"] = 4
    for i, p in enumerate(ep["plans"]):
        p["focus"] = f"ce qui compte au plan {p['n']}"
        p["apport"] = APPORTS[i % len(APPORTS)]
    if atelier:
        ep["atelier_hooks"] = atelier_valide()
    return ep


def plan_simple(n, persos, dialogues, cadrage="PR", angle="face", apport="confrontation", **extra):
    """Plan minimal valide du projet la-meute-grise (lieu salon_heritier)."""
    p = {"n": n, "role": "developpement", "duree": 6, "lieu": "salon_heritier", "lumiere": "jour", "cadrage": cadrage,
         "angle": angle, "camera": "fixe", "comprendre": "on comprend", "focus": "le visage", "apport": apport,
         "persos": persos, "timeline": [{"t": "0-3", "action": "il recule d'un pas"}], "dialogues": dialogues}
    p.update(extra)
    return p
