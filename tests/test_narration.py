"""Chantier 3 · narration : atelier de hooks, grille du Script Doctor (critères controle 4), compatibilité des revues.

Lancer depuis la racine :  python3 -m unittest discover -s tests -v
"""
import contextlib
import copy
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from aide_v4 import atelier_valide, en_v4
from test_controle import EPISODES_EXISTANTS, BaseProjet, bible, commun, doctor, niveaux

import creer  # noqa: E402

TYPES = commun.lire_json(commun.BIBLE / "grille.json")["vocabulaires"]["hook_types"]


class Atelier(unittest.TestCase):
    def test_trois_hooks_distincts(self):
        self.assertEqual(commun.controle_hooks(atelier_valide(), TYPES), [])

    def test_meme_mecanisme_refuse(self):
        a = atelier_valide()
        a["options"][2]["mecanisme"] = "injustice"
        self.assertTrue(any("même mécanisme" in x for x in commun.controle_hooks(a, TYPES)))

    def test_reformulations_refusees(self):
        a = atelier_valide()
        a["options"][1]["premiere_image"] = a["options"][0]["premiere_image"] + " en or"
        self.assertTrue(any("premiere_image trop proches" in x for x in commun.controle_hooks(a, TYPES)))

    def test_incomplet(self):
        a = atelier_valide()
        a["options"] = a["options"][:2]
        a["options"][1]["payoff"] = ""
        a["choisi"] = "Z"
        pb = commun.controle_hooks(a, TYPES)
        self.assertTrue(any("3 hooks attendus" in x for x in pb))
        self.assertTrue(any("manque payoff" in x for x in pb))
        self.assertTrue(any("hook choisi inconnu" in x for x in pb))
        self.assertTrue(any("inconnu" in x for x in commun.controle_hooks(
            dict(atelier_valide(), options=[dict(o, mecanisme="choc") for o in atelier_valide()["options"]]), TYPES)))


class AtelierVerifier(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_absent_en_controle_4_signale_sans_bloquer(self):
        self.ecrire(en_v4(self.ep, atelier=False))
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "atelier_hooks"), ["À VOIR"])
        self.assertFalse(self.echecs(res))

    def test_valide(self):
        self.ecrire(en_v4(self.ep))
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "atelier_hooks"), ["OK"])

    def test_payoff_plan_inexistant(self):
        ep = en_v4(self.ep)
        ep["atelier_hooks"]["payoff_plan"] = 40
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertIn("plan inexistant", next(x["mesure"] for x in res if x["id"] == "atelier_hooks"))

    def test_ancien_episode_non_concerne(self):
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "atelier_hooks"), [])
        self.assertEqual(niveaux(res, "hooks_alternatifs"), ["OK"])  # les hooks de republication restent à part


class HistoireCreer(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.f = self.tmp / "histoire.json"
        self.v = {"id": "A", "nom": "n", "logline": "l", "debut": "d", "conflit": "c", "motivations": [{"perso": "p", "veut": "v"}],
                  "progression": ["1"], "retournements": ["r"], "climax": "c", "fin": "f", "emotions": ["e"],
                  "personnages": ["p"], "decors": ["d"], "univers": {"casting": "humains", "rendu": "3d_cartoon"}}
        self.b = creer.Base()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def lancer(self, niveau, hooks=None):
        (self.tmp / "projet.json").write_text(json.dumps({"creer": niveau}), encoding="utf-8")
        v = dict(self.v, hooks=hooks) if hooks else self.v
        moteur = next(iter(self.b.moteurs))
        self.f.write_text(json.dumps({"titre": "t", "moteur_narratif": moteur, "variantes": [v], "choix": None}), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            res, md = creer.histoire(self.b, str(self.f))
        return [n for n, m in res if "hooks" in m], md

    def test_creer_4_exige_l_atelier(self):
        self.assertEqual(self.lancer(4)[0], ["ÉCHEC"])
        niv, md = self.lancer(4, atelier_valide())
        self.assertEqual(niv, ["OK"])
        self.assertIn("← retenu", md)

    def test_ancien_projet_sans_atelier_non_bloque(self):
        self.assertEqual(self.lancer(3)[0], [])


class Grille(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_criteres_selon_controle(self):
        self.assertEqual(len(doctor.criteres(self.ep)), 11)
        v4 = en_v4(self.ep)
        self.assertEqual(len(doctor.criteres(v4)), 13)
        self.assertEqual(set(doctor.modele_revue(v4)["grille"]), set(doctor.criteres(v4)))
        self.assertEqual(set(doctor.indices(bible.Bible(self.SOURCE), v4)), set(doctor.criteres(v4)))

    def test_revue_ancienne_reste_valide_mais_exigee_complete_en_controle_4(self):
        b = bible.Bible(self.SOURCE)
        rv, err, perimee = doctor.lire_revue(b, "ep001", self.ep)
        self.assertIsNotNone(rv)
        self.assertEqual(err, [])
        self.assertFalse(perimee, "l'empreinte d'un ancien épisode ne doit pas changer")
        v4 = en_v4(self.ep)
        self.ecrire(v4)
        _, err, _ = doctor.lire_revue(b, "ep001", v4)
        self.assertTrue(any("promesse_payoff" in e for e in err))

    def test_indices_controle_4(self):
        b = bible.Bible(self.SOURCE)
        v4 = en_v4(self.ep, atelier=False)
        ind = doctor.indices(b, v4)
        self.assertEqual(ind["promesse_payoff"][0], "a_ameliorer")
        ind = doctor.indices(b, en_v4(self.ep))
        self.assertEqual(ind["promesse_payoff"][0], "valide")
        self.assertIn(ind["intensite"][0], doctor.NOTES)


class Empreintes(unittest.TestCase):
    def test_revues_existantes_non_perimees_par_ces_changements(self):
        """Les revues écrites sur la version actuelle des épisodes restent valides (aucune revue n'est cassée)."""
        for projet, nom in EPISODES_EXISTANTS:
            b = bible.Bible(projet)
            ep = commun.lire_json(b.episodes / nom / "episode.json")
            rv, err, _ = doctor.lire_revue(b, nom, ep)
            with self.subTest(projet=projet, ep=nom):
                self.assertEqual(err, [])


if __name__ == "__main__":
    unittest.main()
