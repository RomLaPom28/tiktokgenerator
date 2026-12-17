"""Chantier 2 · direction artistique : focus et apport, prompts image, contrôles de répétitivité (verifier.py, doctor.py).

Lancer depuis la racine :  python3 -m unittest discover -s tests -v
"""
import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from aide_v4 import en_v4, plan_simple
from test_controle import BaseProjet, bible, commun, doctor, niveaux

import storyboard  # noqa: E402

REGIS = {"id": "regis", "place": "centre", "jeu": "furieux"}
SANDRINE = {"id": "sandrine", "place": "droite", "jeu": "digne"}


def parle(qui, texte="Dehors."):
    return [{"t": "0.5-2", "parle": qui, "emotion": "froid", "fonction": "attaque", "texte": texte}]


class Codes(unittest.TestCase):
    def test_realisation_json(self):
        r = commun.lire_json(commun.BIBLE / "realisation.json")
        self.assertIn("trois_quarts", r["angles"])
        self.assertIn("PM", r["cadrages"])
        self.assertTrue({"revelation", "reaction", "confrontation", "information", "action", "consequence",
                         "transition", "suspense"} <= set(r["apports"]))
        self.assertFalse([k for k, v in r["cameras"].items() if "épisode" in v or "maximum" in v],
                         "consigne interne dans une description de caméra (elle serait recopiée dans le prompt Grok)")

    def test_checklist_pack_duree_65_70(self):
        import pack
        ligne = next(x for x in pack.CHECKLIST if x.startswith("Durée finale"))
        self.assertIn("65 à 70 s", ligne)
        self.assertNotIn("61", ligne)

    def test_storyboard_type_focus_et_apport(self):
        ep = {"numero": 1, "titre": "t", "plans": [dict(plan_simple(1, [REGIS], []), focus=3)]}
        _, types = storyboard.structure(ep)
        self.assertTrue(any("focus" in t for t in types))


class FocusApport(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_obligatoires_en_controle_4_seulement(self):
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "focus_apport"), [])  # ancien épisode : pas imposé
        ep = en_v4(self.ep)
        del ep["plans"][2]["focus"]
        ep["plans"][4]["apport"] = "joli"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "focus_apport"), ["ÉCHEC"])
        m = next(x["mesure"] for x in res if x["id"] == "focus_apport")
        self.assertIn("plan 3", m)
        self.assertIn("« joli » inconnu", m)
        self.ecrire(en_v4(self.ep))
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "focus_apport"), ["OK"])
        self.assertFalse(self.echecs(res))

    def test_focus_dans_les_prompts(self):
        b = bible.Bible(self.SOURCE)
        p = plan_simple(1, [REGIS], parle("regis"), focus="la main de Régis qui lâche la couronne")
        img = bible.prompt_image(b, p)
        self.assertIn("Sujet principal, net et bien lisible : la main du lion à crinière dorée qui lâche la couronne.", img)
        self.assertEqual(bible._sans_prenoms(b, "Il parle à Régis, peur de le perdre"), "Il parle au lion à crinière dorée, peur de le perdre")
        self.assertIn("Point d'attention du plan :", bible.prompt_grok(b, p))
        sans = plan_simple(1, [REGIS], parle("regis"))
        del sans["focus"]
        self.assertNotIn("Sujet principal", bible.prompt_image(b, sans))  # rien d'ajouté sans focus

    def test_plan1_large_permis_avec_focus(self):
        ep = en_v4(self.ep)
        ep["plans"][0]["cadrage"] = "PE"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "plan1_serre"), ["OK"])
        ep["controle"] = 3
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "plan1_serre"), ["À VOIR"])


class Repetitivite(unittest.TestCase):
    def ep(self, plans):
        return {"controle": 4, "plans": plans}

    def test_tetes_parlantes(self):
        plans = [plan_simple(1, [REGIS], parle("regis")), plan_simple(2, [SANDRINE], parle("sandrine")),
                 plan_simple(3, [REGIS], parle("regis"), apport="reaction"),
                 plan_simple(4, [REGIS, SANDRINE], parle("regis"), cadrage="PT"),
                 plan_simple(5, [REGIS], parle("regis"), angle="contre_plongee")]
        self.assertEqual(doctor.tetes_parlantes(self.ep(plans)), [1, 2])

    def test_meme_cadrage_autre_fonction_n_est_pas_une_repetition(self):
        plans = [plan_simple(1, [REGIS], parle("regis"), apport="confrontation"),
                 plan_simple(2, [REGIS], parle("regis"), apport="revelation"),
                 plan_simple(3, [REGIS], parle("regis"), apport="revelation", cadrage="GP")]
        self.assertEqual(doctor.compositions_proches(self.ep(plans)), ["2-3"])  # PR et GP : même famille, même apport

    def test_familles_differentes(self):
        plans = [plan_simple(1, [REGIS], parle("regis"), apport="reaction"),
                 plan_simple(2, [REGIS], parle("regis"), apport="reaction", cadrage="INSERT")]
        self.assertEqual(doctor.compositions_proches(self.ep(plans)), [])


class RepetitiviteVerifier(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_cadrage_repete_selon_apport(self):
        ep = en_v4(self.ep)
        ep["plans"][11]["cadrage"] = ep["plans"][12]["cadrage"]
        ep["plans"][11]["apport"], ep["plans"][12]["apport"] = "revelation", "consequence"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "cadrage_repete"), ["OK"])
        ep["plans"][12]["apport"] = "revelation"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "cadrage_repete"), ["À VOIR"])

    def test_angles_et_reactions(self):
        ep = en_v4(self.ep)
        for p in ep["plans"]:
            p["angle"] = "face"
            if p["apport"] == "reaction":
                p["apport"] = "action"
            p.pop("muet", None)  # plus aucun plan de réaction
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "angles_repetes"), ["À VOIR"])
        self.assertEqual(niveaux(res, "plans_reaction"), ["À VOIR"])
        self.assertFalse(self.echecs(res))

    def test_episode_reel_en_controle_4_sans_faux_positif_de_tete_parlante(self):
        self.ecrire(en_v4(self.ep))
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "tete_parlante"), ["OK"])



class SynchroPageTelephone(BaseProjet):
    """/episode étape 0 (projet à page téléphone, ex. la-ferme) : le doc `realisation` de la page, écrit avant les
    codes du 17/12/2026, ne doit plus effacer apports, l'angle trois_quarts ni le cadrage PM de bible/realisation.json."""
    SOURCE = "la-meute-grise"

    def setUp(self):
        super().setUp()
        self.bible_tmp = self.tmp / "bible"
        shutil.copytree(commun.BIBLE, self.bible_tmp)
        self._bible = bible.BIBLE
        bible.BIBLE = self.bible_tmp  # Bible() et la fusion lisent/écrivent ici, jamais dans le vrai bible/

    def tearDown(self):
        bible.BIBLE = self._bible
        super().tearDown()

    def page_ancienne(self):
        """Doc de la page tel qu'il était avant les nouveaux codes, avec une retouche faite sur la page."""
        page = json.loads((self.bible_tmp / "realisation.json").read_text(encoding="utf-8"))
        for k in ("apports", "_apports"):
            page.pop(k, None)
        page["angles"].pop("trois_quarts")
        page["cadrages"].pop("PM")
        page["lumieres"]["jour"] = "plein jour retouché sur la page"
        f = self.tmp / "doc_realisation_page.json"
        f.write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
        return f, page

    def synchroniser(self, f):
        argv = sys.argv
        sys.argv = ["bible.py", "fusionner-realisation", str(f)]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                bible.main()
        finally:
            sys.argv = argv
        return out.getvalue()

    def test_codes_nouveaux_conserves_et_page_appliquee(self):
        f, page = self.page_ancienne()
        self.assertNotIn("apports", page)  # une copie brute les perdrait : c'est le scénario corrigé
        out = self.synchroniser(f)
        r = json.loads((self.bible_tmp / "realisation.json").read_text(encoding="utf-8"))
        self.assertTrue({"revelation", "reaction", "confrontation"} <= set(r["apports"]))
        self.assertIn("trois_quarts", r["angles"])
        self.assertIn("PM", r["cadrages"])
        self.assertEqual(r["lumieres"]["jour"], "plein jour retouché sur la page")  # la page garde la main sur ses codes
        self.assertEqual(set(r["accroches"]), set(page["accroches"]))
        self.assertIn("apports", out)
        self.assertIn("angles.trois_quarts", out)

    def test_episode_controle_4_toujours_valide_apres_synchro(self):
        f, _ = self.page_ancienne()
        self.synchroniser(f)
        ep = en_v4(self.ep)
        ep["plans"][4]["angle"] = "trois_quarts"
        ep["plans"][5]["cadrage"] = "PM"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(self.echecs(res), [])
        self.assertEqual(niveaux(res, "codes_realisation"), ["OK"])
        self.assertEqual(niveaux(res, "focus_apport"), ["OK"])

    def test_fusion_listes_et_objets(self):
        r = bible.fusionner_realisation({"a": {"x": 1, "y": 2}, "l": [1, 2], "s": "local", "seul": 1},
                                        {"a": {"y": 3, "z": 4}, "l": [2, 3], "s": "page"})
        self.assertEqual(r, {"a": {"x": 1, "y": 3, "z": 4}, "l": [1, 2, 3], "s": "page", "seul": 1})


if __name__ == "__main__":
    unittest.main()
