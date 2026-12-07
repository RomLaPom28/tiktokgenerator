"""Tests du storyboard canonique (outils/storyboard.py, bible/storyboard.schema.json).

Lancer depuis la racine :  python3 -m unittest discover -s tests
"""
import contextlib
import io
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_controle import EPISODES_EXISTANTS, RACINE, BaseProjet, niveaux  # noqa: E402

import bible  # noqa: E402
import commun  # noqa: E402
import doctor  # noqa: E402
import storyboard  # noqa: E402

SCHEMA = json.loads((RACINE / "bible" / "storyboard.schema.json").read_text(encoding="utf-8"))
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool, "null": type(None)}


def conforme(x, s, ou="$"):
    """Écarts au schéma ; couvre seulement les mots-clés utilisés dans storyboard.schema.json (pas de dépendance)."""
    if "$ref" in s:
        return conforme(x, SCHEMA["$defs"][s["$ref"].rsplit("/", 1)[1]], ou)
    if "anyOf" in s:
        essais = [conforme(x, a, ou) for a in s["anyOf"]]
        return [] if not all(essais) else essais[0]
    if "const" in s:
        return [] if x == s["const"] else [f"{ou} != {s['const']}"]
    if "enum" in s:
        return [] if x in s["enum"] else [f"{ou} hors enum : {x}"]
    t = s["type"] if isinstance(s["type"], list) else [s["type"]]
    if not any(isinstance(x, TYPES[k]) and (k == "boolean" or not isinstance(x, bool)) for k in t):
        return [f"{ou} : {x!r} n'est pas {t}"]
    err = []
    if isinstance(x, str) and "pattern" in s and not re.search(s["pattern"], x):
        err.append(f"{ou} : {x} ne suit pas {s['pattern']}")
    if isinstance(x, dict):
        props = s["properties"]
        err += [f"{ou}.{k} manque" for k in s["required"] if k not in x] + [f"{ou}.{k} inconnu" for k in x if k not in props]
        for k in x.keys() & props.keys():
            err += conforme(x[k], props[k], f"{ou}.{k}")
    if isinstance(x, list):
        for i, y in enumerate(x):
            err += conforme(y, s["items"], f"{ou}[{i}]")
    return err


class EpisodesExistants(unittest.TestCase):
    def test_tous_se_chargent_suivent_le_schema_et_leurs_liens_menent_quelque_part(self):
        self.assertTrue(EPISODES_EXISTANTS)
        for projet, nom in EPISODES_EXISTANTS:
            with self.subTest(projet=projet, ep=nom):
                b = bible.Bible(projet)
                ep = commun.lire_json(b.episodes / nom / "episode.json")
                self.assertEqual(storyboard.structure(ep), ([], []))
                self.assertFalse(any(storyboard.references(b, ep).values()))
                sb = storyboard.construire(b, nom, ep)
                self.assertEqual(conforme(sb, SCHEMA), [])
                self.assertEqual(len(sb["plans"]), len(ep["plans"]))
                persos, lieux = {x["id"] for x in sb["personnages"]}, {x["id"] for x in sb["lieux"]}
                for p in sb["plans"]:
                    self.assertIn(p["lieu"], lieux)
                    self.assertLessEqual(set(p["personnages"]), persos)
                    self.assertLessEqual({d["parle"] for d in p["dialogues"]}, set(p["personnages"]))
                    self.assertEqual(p["clip"]["image_debut"], p["image_debut"]["id"])
                    self.assertEqual(p["clip"]["image_fin"], p["image_fin"] and p["image_fin"]["id"])

    def test_ancien_format_replique_unique(self):
        b = bible.Bible("la-ferme")
        ep = commun.lire_json(b.episodes / "ep001" / "episode.json")
        p = storyboard.construire(b, "ep001", ep)["plans"][0]
        self.assertEqual([(d["debut"], d["fin"], d["parle"], d["texte"]) for d in p["dialogues"]],
                         [(0, 6, ep["plans"][0]["parle"], ep["plans"][0]["replique"])])
        self.assertEqual(p["timeline"][0]["action"], ep["plans"][0]["mouvement"])


class Vue(BaseProjet):
    def vue(self):
        return storyboard.construire(bible.Bible(self.SOURCE), "ep001", self.ep)

    def fichier(self, nom):
        f = self.f_ep.parent / nom
        f.parent.mkdir(exist_ok=True)
        f.write_bytes(b"x")

    def test_image_de_fin_herite_du_debut(self):
        p = self.ep["plans"][0]
        p["persos"][0]["tenue"] = "base"
        p.update(detail_image="un instant", texte_decor="« A »", fin={"cadrage": "TGP"})
        fin = self.vue()["plans"][0]["image_fin"]
        self.assertEqual((fin["cadrage"], fin["angle"], fin["texte_decor"]), ("TGP", p["angle"], "« A »"))
        self.assertEqual([x["id"] for x in fin["personnages"]], [x["id"] for x in p["persos"]])
        self.assertIsNone(fin["detail"])

    def test_fichiers_relies_au_bon_plan(self):
        n = next(p["n"] for p in self.ep["plans"] if p.get("fin"))
        for f in ("images/01.png", f"images/{n:02d}-fin.jpg", "images/01-milieu.png", "clips/01.mp4", "clips/03.mp4"):
            self.fichier(f)
        sb = self.vue()
        p = {x["n"]: x for x in sb["plans"]}
        self.assertTrue(p[1]["image_debut"]["present"])
        self.assertEqual((p[n]["image_fin"]["fichier"], p[n]["image_fin"]["present"]), (f"images/{n:02d}-fin.jpg", True))
        self.assertEqual([x for x in p if p[x]["clip"]["present"]], [1, 3])
        self.assertEqual(p[3]["clip"]["fichier"], "clips/03.mp4")
        self.assertEqual(sb["alertes_fichiers"], [])

    def test_fichiers_mal_nommes_signales_sans_erreur_technique(self):
        self.ep["plans"][0].pop("fin", None)
        self.ecrire()
        for f in ("images/99.png", "images/01-fin.png", "images/02.png", "images/02.jpg", "clips/grok.mp4"):
            self.fichier(f)
        texte = " ".join(self.vue()["alertes_fichiers"])
        for attendu in ("99.png", "01-fin.png", "02.jpg, 02.png", "grok.mp4"):
            self.assertIn(attendu, texte)
        self.assertEqual(self.echecs(self.verifier()[0]), [])

    def test_association_des_clips(self):
        f = storyboard.associer_clips
        a, c = Path("01.mp4"), Path("3-essai.mov")
        self.assertEqual(f([a, c], [1, 2, 3]), {1: a, 3: c})       # le clip 3 ne glisse pas sur le plan 2
        self.assertEqual(f([], [1]), {})
        for ambigu in (["grok.mp4"], ["01.mp4", "1-b.mp4"], ["04.mp4"]):
            self.assertIsNone(f([Path(x) for x in ambigu], [1, 2, 3]), ambigu)

    def lancer(self, *options):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["storyboard.py", self.SOURCE, "ep001", *options]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as fin:
            storyboard.main()
        return fin.exception.code, out.getvalue(), err.getvalue()

    def test_commande(self):
        code, out, _ = self.lancer()
        self.assertEqual(code, 0)
        self.assertIn("ERREURS TECHNIQUES", out)
        self.ep["plans"][0]["lieu"] = "lune"
        self.ecrire()
        code, out, err = self.lancer("--json")
        self.assertEqual(code, 1)
        self.assertIsNone(next(x for x in json.loads(out)["lieux"] if x["id"] == "lune")["nom"])
        self.assertIn("lieu=lune", err)
        self.f_ep.write_text("{", encoding="utf-8")
        self.assertEqual(self.lancer()[0], 1)


class ErreursTechniques(BaseProjet):
    def test_structure_abimee_signalee_au_lieu_de_planter(self):
        casses = {
            "fin.persos[0].id": ("fin", {"persos": [{"jeu": "x"}]}),
            "fin doit être un objet": ("fin", "elle pleure"),
            "fin.persos doit être une liste": ("fin", {"persos": None}),
            "dialogues[0] doit être un objet": ("dialogues", ["Salut"]),
            "timeline doit être une liste": ("timeline", {"t": "0-1"}),
            "duree doit être": ("duree", "six"),
            "lieu doit être un texte": ("lieu", ["a"]),
            "persos doit être une liste": ("persos", None),
        }
        origine = dict(self.ep["plans"][0])
        for attendu, (champ, valeur) in casses.items():
            with self.subTest(attendu):
                self.ep["plans"][0] = dict(origine, **{champ: valeur})
                self.ecrire()
                res, ctx = self.verifier()
                self.assertIsNone(ctx["ep"])
                self.assertIn(attendu, " ".join(str(x["mesure"]) for x in res if x["niveau"] == "ÉCHEC"))
        self.f_ep.write_text("[]", encoding="utf-8")
        self.assertEqual(self.echecs(self.verifier()[0]), ["json_valide"])

    def test_reference_cassee_dans_l_image_de_fin(self):
        p = self.ep["plans"][0]
        p["fin"] = {"cadrage": "XXL", "persos": [{"id": "fantome", "jeu": "x"}, dict(p["persos"][0], tenue="pyjama")]}
        self.ecrire()
        e = self.echecs(self.verifier()[0])
        for rid in ("codes_realisation", "persos_existants", "tenues_existantes"):
            self.assertIn(rid, e)

    def test_id_en_double(self):
        for nom, cle in (("personnages.json", "personnages"), ("lieux.json", "lieux")):
            f = self.dossier / nom
            d = json.loads(f.read_text(encoding="utf-8"))
            d[cle].append(d[cle][0])
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        mesure = next(x for x in self.verifier()[0] if x["id"] == "ids_uniques")
        self.assertEqual(mesure["niveau"], "ÉCHEC")
        self.assertIn("personnages.json", mesure["mesure"])
        self.assertIn("lieux.json", mesure["mesure"])

    def test_le_storyboard_ne_contient_que_du_technique(self):
        reg = doctor.controles()["regles"]
        b = bible.Bible(self.SOURCE)
        for rid in storyboard.references(b, self.ep):
            self.assertEqual(reg[rid]["nature"], "technique", rid)
        self.assertEqual(niveaux(self.verifier()[0], "types_champs"), ["OK"])


if __name__ == "__main__":
    unittest.main()
