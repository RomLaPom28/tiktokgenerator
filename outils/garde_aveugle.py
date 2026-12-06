"""Garde d'étanchéité de l'analyse à l'aveugle (hook PreToolUse de Claude Code, voir .claude/settings.json).

Inactif tant que aveugle/ACTIF n'existe pas : aucun effet sur le reste du studio.
Actif (python outils/aveugle.py ouvrir V01) : pour toute la session,
- lecture (Read, Glob, Grep) seulement dans aveugle/paquets/<code actif>/ ;
- écriture (Write, Edit, NotebookEdit) seulement dans aveugle/paquets/<code actif>/sortie/ ;
- Bash / PowerShell : seulement `python outils/aveugle.py fermer|etat` ;
- web, navigateur et contrôle de l'ordinateur : refusés.
Tout refus est journalisé dans aveugle/journal.jsonl. Code de sortie 2 = outil bloqué, raison lue par Claude.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
LECTURE = {"Read", "Glob", "Grep", "LS"}
ECRITURE = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
SHELL = {"Bash", "PowerShell"}
WEB = ("WebFetch", "WebSearch", "mcp__Claude_Browser__", "mcp__claude-in-chrome__", "mcp__computer-use__",
       "mcp__terminal__", "mcp__claude-artifacts__", "mcp__75495c02")
COMMANDE_OK = re.compile(r"^\s*(python3?|py)(\s+-I)?\s+[\"']?(\./)?outils[/\\]aveugle\.py[\"']?\s+(fermer|etat)\s*$")


def chemins(nom, entree):
    if nom in ("Read", "Write", "Edit", "MultiEdit"):
        return [entree.get("file_path")]
    if nom == "NotebookEdit":
        return [entree.get("notebook_path")]
    if nom in ("Glob", "Grep", "LS"):
        return [entree.get("path")]  # absent = dossier courant = racine du studio : refusé
    return []


def dedans(chemin, racine, cwd):
    if not chemin:
        return False
    p = Path(chemin)
    p = (p if p.is_absolute() else Path(cwd) / p).resolve()
    a, b = str(p).lower().replace("\\", "/"), str(racine.resolve()).lower().replace("\\", "/")
    return a == b or a.startswith(b + "/")


def decider(evt, studio=STUDIO):
    """None = autorisé ; sinon raison du refus."""
    verrou = studio / "aveugle" / "ACTIF"
    if not verrou.exists():
        return None
    try:
        codes = json.loads(verrou.read_text(encoding="utf-8")).get("codes") or []
    except (OSError, ValueError):
        codes = []
    nom, entree, cwd = evt.get("tool_name", ""), evt.get("tool_input") or {}, evt.get("cwd") or str(studio)
    paquets = [studio / "aveugle" / "paquets" / c for c in codes]
    if nom in LECTURE or nom in ECRITURE:
        zones = paquets if nom in LECTURE else [p / "sortie" for p in paquets]
        for c in chemins(nom, entree):
            if not any(dedans(c, z, cwd) for z in zones):
                return (f"analyse à l'aveugle en cours : {nom} limité à "
                        f"{', '.join(str(z) for z in zones) or '(aucun paquet)'} ; refusé : {c or '(dossier courant)'}")
        motif = str(entree.get("pattern", "")) if nom == "Glob" else ""
        if ".." in motif or (motif and (Path(motif).is_absolute() or motif[:1] in "/\\")
                             and not any(dedans(motif.split("*")[0] or "/", z, cwd) for z in zones)):
            return "analyse à l'aveugle en cours : motif Glob hors du paquet refusé"
        return None
    if nom in SHELL:
        if COMMANDE_OK.match(entree.get("command", "")):
            return None
        return "analyse à l'aveugle en cours : seul `python outils/aveugle.py fermer` (ou etat) est permis"
    if nom.startswith(WEB):
        return "analyse à l'aveugle en cours : accès web, navigateur et terminal refusés"
    return None


def main():
    try:
        evt = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        evt = {}
    raison = decider(evt)
    if raison is None:
        sys.exit(0)
    try:
        with (STUDIO / "aveugle" / "journal.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
                                "evenement": "refus_garde", "outil": evt.get("tool_name"),
                                "entree": {k: str(v)[:200] for k, v in (evt.get("tool_input") or {}).items()},
                                "agent": evt.get("agent_type") or evt.get("agent_id")}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    sys.stderr.buffer.write(raison.encode("utf-8"))
    sys.exit(2)


if __name__ == "__main__":
    main()
