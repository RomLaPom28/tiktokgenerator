"""Page de casting d'un projet : tous les portraits de référence à générer d'un coup dans UNE conversation ChatGPT.

    projets/<projet>/casting.json   prompts (ouverture + un portrait par personnage)
    projets/<projet>/casting.html   page avec les prompts en clair et des boutons Copier

Usage : python outils/casting.py <projet>
Ensuite chaque portrait est enregistré sous projets/<projet>/refs/<id>.png ; pack.py s'en sert pour chaque épisode.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bible import Bible, nature, prompt_portrait  # noqa: E402
from commun import ecrire_json  # noqa: E402
from pack import CSS, JS, esc  # noqa: E402


def ouverture_casting(b):
    noms = ", ".join(f"{x['nom']} ({nature(x)})" for x in (b.persos[i] for i in b.ordre))
    genre = "d'une série" if b.univers.get("rendu") == "realiste" else "d'une série d'animation"
    return (f"On va créer le casting complet {genre}. Je vais t'envoyer une fiche par personnage : "
            "pour chaque message, génère UNE seule image (portrait de référence en pied, format vertical 9:16, "
            "fond uni), sans commentaire.\n\n"
            f"STYLE commun à tous : {b.style}\n\n"
            f"Les {len(b.ordre)} personnages : {noms}.\n\n"
            "Règles : chaque personnage doit être immédiatement reconnaissable et TRÈS différent des autres "
            "(silhouette, couleurs, accessoire signature). Respecte chaque détail de la fiche à la lettre "
            "(couleurs, accessoires, chiffre affiché sur la poitrine). Ces portraits sont la référence officielle : "
            "plus tard dans cette conversation, quand je citerai un prénom, reprends exactement ce visage et ces "
            "couleurs. Réponds juste OK à ce message.")


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage : python outils/casting.py <projet>")
    b = Bible(sys.argv[1])
    portraits = [{"id": i, "nom": b.persos[i]["nom"], "animal": nature(b.persos[i]),
                  "arme": b.persos[i].get("arme", ""), "arrive": b.persos[i].get("arrive", ""),
                  "ref": b.persos[i].get("ref", f"refs/{i}.png"), "prompt": prompt_portrait(b, i)} for i in b.ordre]
    data = {"projet": b.id, "titre": b.projet.get("titre", b.id), "ouverture": ouverture_casting(b), "portraits": portraits}
    ecrire_json(b.dossier / "casting.json", data)

    compteur = iter(range(1, 999))

    def bloc(label, texte, tag="ChatGPT", cls=""):
        k = f"p{next(compteur)}"
        return (f'<div class="p"><header><span><span class="tag {cls}">{esc(tag)}</span> {esc(label)}</span>'
                f'<button class="c" data-k="{k}">Copier</button></header><pre id="{k}">{esc(texte)}</pre></div>')

    cartes = "".join(
        f'<section><h3><b>{n:02d}</b>{esc(x["nom"])} · {esc(x["animal"])}'
        f'{"<span class=d>ép. " + str(x["arrive"]) + "</span>" if x["arrive"] else ""}</h3>'
        f'<p class="r">Arme : {esc(x["arme"])} · enregistrer sous <b>{esc(x["ref"])}</b></p>'
        f'{bloc("Portrait " + x["nom"], x["prompt"])}</section>'
        for n, x in enumerate(portraits, 1))
    page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(data['titre'])} · casting</title><style>{CSS}</style></head><body><main>
<h1>{esc(data['titre'])} · casting complet</h1>
<p class="res">{len(portraits)} portraits à générer dans UNE nouvelle conversation ChatGPT, dans l'ordre. Garde ensuite cette même conversation pour les images des épisodes, et enregistre chaque portrait sous le nom indiqué : si ChatGPT dérive sur un visage, rejoins le portrait en pièce jointe.</p>
<div class="bar"><div><i></i></div><p></p></div>
<h2>Étape 1 · Ouverture</h2><section>{bloc("Message d'ouverture du casting", data['ouverture'], 'ChatGPT', 'o')}</section>
<h2>Étape 2 · Les {len(portraits)} portraits</h2>
{cartes}
<p style="text-align:center"><button class="c" id="raz" style="background:var(--mute)">Remettre la progression à zéro</button></p>
</main><script>{JS}</script></body></html>"""
    (b.dossier / "casting.html").write_text(page, encoding="utf-8")
    print(f"OK : {(b.dossier / 'casting.html').as_posix()} ({len(portraits)} portraits)")


if __name__ == "__main__":
    main()
