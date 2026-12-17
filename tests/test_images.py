"""Chaîne d'images (ChatGPT → image de début → Grok) : alertes de outils/images.py, branchement dans verifier.py.

Lancer depuis la racine :  python3 -m unittest discover -s tests -v
Les projets de test sont des COPIES temporaires (BaseProjet) : les vrais projets ne sont jamais modifiés.
"""
import copy
import json
import unittest

from aide_v4 import en_v4, plan_simple
from test_controle import BaseProjet, niveaux

import images  # noqa: E402

REGIS = {"id": "regis", "place": "gauche", "jeu": "furieux, menton levé"}
SANDRINE = {"id": "sandrine", "place": "droite", "jeu": "digne, regard droit"}


def parle(*qui):
    return [{"t": f"{i * 2 + 0.5}-{i * 2 + 2}", "parle": q, "emotion": "froid", "fonction": "attaque", "texte": "Dehors."}
            for i, q in enumerate(qui)]


def ep_de(*plans):
    return {"numero": 1, "titre": "t", "plans": list(plans)}


class LocuteurVisage(unittest.TestCase):
    def raisons(self, plan):
        return [(pid, r) for _, pid, r in images.locuteurs_invisibles(ep_de(plan))]

    def test_profil_permis(self):
        p = plan_simple(1, [REGIS, SANDRINE], parle("regis", "sandrine"), angle="profil")
        self.assertEqual(self.raisons(p), [])

    def test_premier_plan_fond_et_insert(self):
        dos = dict(REGIS, place="premier_plan")
        self.assertEqual([x[0] for x in self.raisons(plan_simple(1, [dos, SANDRINE], parle("regis")))], ["regis"])
        loin = dict(SANDRINE, place="fond")
        self.assertEqual([x[0] for x in self.raisons(plan_simple(1, [REGIS, loin], parle("sandrine")))], ["sandrine"])
        ins = plan_simple(1, [REGIS], parle("regis"), cadrage="INSERT")
        self.assertIn("INSERT", self.raisons(ins)[0][1])

    def test_ecoute_de_dos_sans_alerte(self):
        """Celui qui écoute peut être de dos (amorce) : seul celui qui parle compte."""
        dos = dict(SANDRINE, place="premier_plan")
        self.assertEqual(self.raisons(plan_simple(1, [REGIS, dos], parle("regis"), cadrage="AMORCE")), [])

    def test_voix_hors_champ_sans_alerte(self):
        d = parle("regis")
        d[0]["hors_champ"] = True
        self.assertEqual(self.raisons(plan_simple(1, [dict(SANDRINE, place="centre")], d)), [])

    def test_angle_dos_vise_celui_qui_est_de_dos(self):
        tom = {"id": "regis", "place": "gauche", "jeu": "de dos, minuscule, face au ballon"}
        kev = {"id": "sandrine", "place": "droite", "jeu": "sur le côté, plié de rire"}
        r = self.raisons(plan_simple(1, [tom, kev], parle("regis", "sandrine"), angle="dos"))
        self.assertEqual([x[0] for x in r], ["regis"])

    def test_angle_dos_sans_precision(self):
        r = self.raisons(plan_simple(1, [REGIS, SANDRINE], parle("regis"), angle="dos"))
        self.assertIn("préciser", r[0][1])
        vers = dict(REGIS, jeu="se retourne de trois quarts vers la caméra")
        self.assertEqual(self.raisons(plan_simple(1, [vers, SANDRINE], parle("regis"), angle="dos")), [])

    def test_jeu_qui_cache_le_visage(self):
        cache = dict(REGIS, jeu="se cache le visage sous sa casquette")
        self.assertTrue(self.raisons(plan_simple(1, [cache], parle("regis"))))
        flou = dict(REGIS, jeu="flou au second plan, sourcil levé")
        self.assertTrue(self.raisons(plan_simple(1, [flou], parle("regis"))))


class CompositionFenetre(unittest.TestCase):
    def test_echo_a_deux_plans_detecte(self):
        a = plan_simple(1, [REGIS, SANDRINE], parle("regis"), apport=None)
        b = plan_simple(2, [REGIS], parle("regis"), cadrage="PE", apport=None)
        c = plan_simple(3, [dict(REGIS), dict(SANDRINE)], parle("sandrine"), cadrage="GP", apport=None)  # PR ≈ GP
        self.assertEqual(images.compositions_fenetre(ep_de(a, b, c)), [(3, 1)])

    def test_au_dela_de_3_plans_rien(self):
        pl = [plan_simple(1, [REGIS], [], apport=None)] + [plan_simple(i, [REGIS], [], cadrage="PE", angle=an, apport=None)
                                                           for i, an in ((2, "face"), (3, "plongee"), (4, "profil"))]
        pl.append(plan_simple(5, [REGIS], [], apport=None))
        self.assertEqual(images.compositions_fenetre(ep_de(*pl)), [])

    def test_variations_qui_comptent(self):
        a = plan_simple(1, [REGIS, SANDRINE], [], apport=None)
        for diff in ({"angle": "contre_plongee"}, {"lumiere": "nuit"}, {"lieu": "autre"}, {"cadrage": "PA"}):
            b = dict(plan_simple(2, [REGIS, SANDRINE], [], apport=None), **diff)
            self.assertEqual(images.compositions_fenetre(ep_de(a, b)), [], diff)
        inverse = plan_simple(2, [dict(REGIS, place="centre"), SANDRINE], [], apport=None)
        self.assertEqual(images.compositions_fenetre(ep_de(a, inverse)), [])

    def test_memes_personnages_ne_comptent_pas(self):
        """Mêmes places, autres personnages : composition répétée quand même (c'est l'image qu'on compare)."""
        a = plan_simple(1, [REGIS, SANDRINE], [], apport=None)
        b = plan_simple(2, [dict(SANDRINE, place="gauche"), dict(REGIS, place="droite")], [], apport=None)
        self.assertEqual(images.compositions_fenetre(ep_de(a, b)), [(2, 1)])

    def test_apport_different_permis(self):
        a = plan_simple(1, [REGIS], [], apport="confrontation")
        b = plan_simple(2, [REGIS], [], apport="revelation")
        self.assertEqual(images.compositions_fenetre(ep_de(a, b)), [])


class Branchement(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_alertes_jamais_bloquantes(self):
        ep = en_v4(self.ep)
        p = ep["plans"][1]
        qui = next(d["parle"] for d in p["dialogues"] if not d.get("hors_champ"))
        for x in p["persos"]:
            if x["id"] == qui:
                x["place"] = "premier_plan"
        ep["plans"][2] = dict(copy.deepcopy(ep["plans"][0]), n=3)
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "locuteur_visage"), ["À VOIR"])
        self.assertEqual(niveaux(res, "composition_fenetre"), ["À VOIR"])
        self.assertNotIn("locuteur_visage", self.echecs(res))
        ep["choix_creatifs"] = {"locuteur_visage": "réplique voulue de dos", "composition_fenetre": "écho voulu"}
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "locuteur_visage"), ["CHOIX"])
        self.assertEqual(niveaux(res, "composition_fenetre"), ["CHOIX"])


class ChampsFacultatifs(BaseProjet):
    SOURCE = "la-meute-grise"

    def fiches(self, **regis):
        f = self.dossier / "personnages.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        next(x for x in d["personnages"] if x["id"] == "regis").update(regis)
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def test_absents_sans_effet(self):
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "fiches_images"), ["OK"])

    def test_bien_formes(self):
        self.fiches(identite="lion massif, crinière dorée", signature=["chevalière en or à la patte droite"],
                    refs_tenues={"ruine": "refs/regis-ruine.png"})
        f = self.dossier / "lieux.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        d["lieux"][0]["decor_court"] = "rideaux dorés flous"
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        ep = copy.deepcopy(self.ep)
        ep["plans"][1]["continuite"] = "le dossier reste dans la patte de Sandrine"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "fiches_images"), ["OK"])
        self.assertEqual(self.echecs(res), [])

    def test_mal_formes_bloquent(self):
        self.fiches(signature="chevalière", refs_tenues={"smoking": "refs/x.png"})
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "fiches_images"), ["ÉCHEC"])
        mesure = next(x["mesure"] for x in res if x["id"] == "fiches_images")
        self.assertIn("signature", mesure)
        self.assertIn("smoking", mesure)

    def test_continuite_doit_etre_un_texte(self):
        ep = copy.deepcopy(self.ep)
        ep["plans"][0]["continuite"] = ["dossier"]
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertIn("types_champs", self.echecs(res))

    def test_decor_cadrage_couvre_tous_les_cadrages(self):
        import commun
        r = commun.lire_json(commun.BIBLE / "realisation.json")
        self.assertEqual(set(r["decor_cadrage"]), set(r["cadrages"]))
        self.assertTrue(set(r["decor_cadrage"].values()) <= {"complet", "court"})


class PromptV5(BaseProjet):
    SOURCE = "la-meute-grise"

    def setUp(self):
        super().setUp()
        import bible
        self.bible = bible
        self.ep5 = en_v4(self.ep)
        self.ep5["controle"] = 5

    def prompt(self, n, fin=False, ep=None):
        b = self.bible.Bible(self.SOURCE)
        ep = ep or self.ep5
        return self.bible.prompt_image(b, ep["plans"][n - 1], fin=fin, ep=ep)

    def test_anciens_episodes_inchanges(self):
        """Sans controle 5 : exactement l'ancien prompt (référence : bible.py avant la v5, recopiée ici)."""
        b = self.bible.Bible(self.SOURCE)
        p = self.ep["plans"][4]
        t = self.bible.prompt_image(b, p, ep=self.ep)
        self.assertTrue(t.startswith("Image 5 : "))
        self.assertIn("que les portraits de référence et les images précédentes", t)
        self.assertNotIn("PERSONNAGES", t)
        ep4 = en_v4(self.ep)
        self.assertNotIn("COMPOSITION :", self.bible.prompt_image(b, ep4["plans"][4], ep=ep4))

    def test_blocs_dans_l_ordre(self):
        t = self.prompt(5)
        blocs = ["Image 5 · format vertical 9:16.", "CE QU'ON VOIT :", "PERSONNAGES", "COMPOSITION :", "PROFONDEUR :",
                 "DÉCOR", "LUMIÈRE", "STYLE :", "Rendu :", "CONTINUITÉ :"]
        pos = [t.index(x) for x in blocs]
        self.assertEqual(pos, sorted(pos))
        self.assertEqual(t.count("STYLE :"), 1)
        self.assertNotIn("Qualité :", t)  # rendu court « cinema » au lieu de la qualité qui répétait le style

    def test_continuite_narrative_gardee_composition_variee(self):
        t = self.prompt(5)
        self.assertIn("mêmes visages, couleurs, tenues et accessoires que les références", t)
        self.assertIn("Composition nouvelle : ne reprends ni le cadrage, ni l'angle, ni le placement", t)
        self.assertNotIn("Composition nouvelle", self.prompt(1))  # rien avant la première image
        ep = copy.deepcopy(self.ep5)
        ep["plans"][4]["continuite"] = "le dossier reste dans la patte de Sandrine"
        self.assertIn("garde aussi : le dossier reste", self.prompt(5, ep=ep))

    def test_meme_lieu_que_le_plan_precedent(self):
        ep = self.ep5
        p, q = ep["plans"][3], ep["plans"][4]
        t = self.prompt(5)
        self.assertEqual("même décor que l'image précédente" in t, p["lieu"] == q["lieu"])

    def test_image_de_fin_garde_la_composition(self):
        t = self.prompt(5, fin=True)
        self.assertIn("Image 5 FIN", t)
        self.assertIn("même cadrage, même angle", t)
        self.assertNotIn("Composition nouvelle", t)

    def test_references_et_tenues(self):
        f = self.dossier / "personnages.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        r = next(x for x in d["personnages"] if x["id"] == "regis")
        r.update(identite="lion massif, immense crinière dorée en brushing, petits yeux ambrés hautains",
                 signature=["chevalière en or à la patte droite"], refs_tenues={"ruine": "refs/regis-ruine.png"})
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        t5, t13 = self.prompt(5), self.prompt(13)
        self.assertIn("Régis (lion massif, immense crinière", t5)
        self.assertNotIn("museau large", t5)  # identité courte au lieu de l'adn complet
        self.assertIn("Toujours visible : chevalière en or à la patte droite", t5)
        self.assertIn("référence « regis.png »", t5)
        self.assertIn("référence « regis-ruine.png »", t13)
        self.assertIn("Changement de tenue depuis l'image 5", t13)
        b = self.bible.Bible(self.SOURCE)
        sans = json.loads((self.dossier / "personnages.json").read_text(encoding="utf-8"))
        next(x for x in sans["personnages"] if x["id"] == "regis").pop("refs_tenues")
        (self.dossier / "personnages.json").write_text(json.dumps(sans, ensure_ascii=False), encoding="utf-8")
        self.assertIn("référence « regis.png » pour le visage seulement", self.prompt(13))
        self.assertNotIn("pour le visage seulement", self.prompt(5))

    def test_decor_selon_le_cadrage(self):
        f = self.dossier / "lieux.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        for l in d["lieux"]:
            l["decor_court"] = "COURT-" + l["id"]
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        serre = next(p["n"] for p in self.ep5["plans"] if p["cadrage"] in ("GP", "TGP", "PR"))
        large = next(p["n"] for p in self.ep5["plans"] if p["cadrage"] in ("PE", "PA", "PM"))
        self.assertIn("DÉCOR (derrière, flou) : COURT-", self.prompt(serre))
        self.assertNotIn("COURT-", self.prompt(large))
        self.assertIn("figurants", self.prompt(large).split("DÉCOR")[1].split("\n")[0])

    def test_locuteurs_visibles_et_texte_negatif(self):
        ep = copy.deepcopy(self.ep5)
        p = ep["plans"][4]
        p["texte_decor"] = "aucun texte lisible dans ce cadrage"
        t = self.prompt(5, ep=ep)
        self.assertNotIn("Seul texte visible", t)
        self.assertIn("Aucun texte", t)
        if any(not d.get("hors_champ") for d in p.get("dialogues", [])):
            self.assertIn("bien visibles et nets", t)

    def test_tous_les_plans_s_assemblent_et_fin_justifiee(self):
        self.ecrire(self.ep5)
        res, _ = self.verifier()
        self.assertNotIn("compat_pack", self.echecs(res))
        self.assertEqual(niveaux(res, "fin_justifiee"), ["OK"])
        ep = copy.deepcopy(self.ep5)
        n = next(p["n"] for p in ep["plans"] if p.get("fin"))
        ep["plans"][n - 1]["fin"] = {"focus": "rien"}
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "fin_justifiee"), ["À VOIR"])


class ReferencesEtRappels(BaseProjet):
    SOURCE = "la-meute-grise"

    def setUp(self):
        super().setUp()
        import bible
        self.bible = bible
        self.ep5 = en_v4(self.ep)
        self.ep5["controle"] = 5

    def regis(self, **champs):
        f = self.dossier / "personnages.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        next(x for x in d["personnages"] if x["id"] == "regis").update(champs)
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return self.bible.Bible(self.SOURCE)

    def test_aucun_portrait_de_tenue_sans_declaration(self):
        b = self.bible.Bible(self.SOURCE)
        self.assertEqual(self.bible.tenues_avec_ref(b, self.ep5), [])  # la tenue « ruine » existe mais n'est pas déclarée

    def test_portrait_de_tenue_fait_depuis_le_portrait_de_base(self):
        b = self.regis(refs_tenues={"ruine": "refs/regis-ruine.png"}, signature=["chevalière en or à la patte droite"])
        self.assertEqual(self.bible.tenues_avec_ref(b, self.ep5), [("regis", "ruine")])
        t = self.bible.prompt_portrait_tenue(b, "regis", "ruine")
        self.assertIn("Pars du portrait de référence joint « regis.png »", t)
        self.assertIn("même visage", t)
        self.assertIn("chevalière en or", t)
        self.assertIn(b.tenue("regis", "ruine"), t)
        ouv, refs = self.bible.ouverture_chatgpt(b, self.ep5)
        self.assertIn("refs/regis-ruine.png", refs)
        self.assertIn("« regis-ruine.png »", ouv)

    def test_ouverture_v5_methode_et_anciennes_inchangees(self):
        b = self.bible.Bible(self.SOURCE)
        ouv, _ = self.bible.ouverture_chatgpt(b, self.ep5)
        self.assertIn("Ce qui persiste d'une image à l'autre reste identique", ouv)
        self.assertIn("La composition change à chaque plan", ouv)
        ancienne, _ = self.bible.ouverture_chatgpt(b, self.ep)
        self.assertNotIn("MÉTHODE", ancienne)
        self.assertIn("EXACTEMENT les mêmes visages", ancienne)

    def test_rappels(self):
        b = self.bible.Bible(self.SOURCE)
        self.assertEqual(self.bible.rappels(b, self.ep), {})  # anciens épisodes : rien
        r = self.bible.rappels(b, self.ep5)
        for n, refs in r.items():
            self.assertTrue(refs)
            t = self.bible.prompt_image(b, self.ep5["plans"][n - 1], ep=self.ep5)
            self.assertIn("RAPPEL : je joins à nouveau", t)
        # retour après une longue absence → rappel ; présence continue sur peu d'images → pas de rappel
        ep = copy.deepcopy(self.ep5)
        ep["plans"] = ep["plans"][:6]
        for p in ep["plans"]:
            p.pop("fin", None)
        for i, p in enumerate(ep["plans"]):
            p["persos"] = [dict(REGIS, id="regis")] if i in (0, 5) else [dict(SANDRINE, id="sandrine")]
        r = self.bible.rappels(b, ep)
        self.assertEqual(r.get(6), ["refs/regis.png"])
        self.assertNotIn(2, r)

    def test_pack_v5(self):
        import pack
        self.regis(refs_tenues={"ruine": "refs/regis-ruine.png"})
        self.ecrire(self.ep5)
        b = self.bible.Bible(self.SOURCE)
        _, pk = pack.construire(b, "ep001")
        self.assertIn("refs/regis-ruine.png", [x["ref"] for x in pk["portraits"]])
        self.assertEqual(next(x for x in pk["portraits"] if x["ref"] == "refs/regis-ruine.png")["depuis"], "refs/regis.png")
        self.assertTrue(all("joindre" in p for p in pk["plans"]))
        pack.page_locale(b, "ep001", pk)
        page = (b.episodes / "ep001" / "pack.html").read_text(encoding="utf-8")
        self.assertIn("joindre refs/regis.png", page)
        if any(p["joindre"] for p in pk["plans"]):
            self.assertIn("joindre à nouveau", page)

    def test_pack_ancien_sans_cle_joindre(self):
        import pack
        _, pk = pack.construire(self.bible.Bible(self.SOURCE), "ep001")
        self.assertFalse(any("joindre" in p for p in pk["plans"]))

    def test_tenue_recurrente(self):
        ep = copy.deepcopy(self.ep5)
        avec = [p for p in ep["plans"] if any(x["id"] == "regis" for x in p["persos"])]
        self.assertGreaterEqual(len(avec), 3)
        for p in avec:  # tout l'épisode en tenue « ruine » (un seul lieu par tenue n'est pas exigé ici)
            for x in p["persos"]:
                if x["id"] == "regis":
                    x["tenue"] = "ruine"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "tenue_recurrente"), ["À VOIR"])
        self.regis(refs_tenues={"ruine": "refs/regis-ruine.png"})
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "tenue_recurrente"), ["OK"])


if __name__ == "__main__":
    unittest.main()
