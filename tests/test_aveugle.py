"""Tests de l'analyse à l'aveugle : paquets sans fuite, sélection privée, garde d'étanchéité, contrôles et import.
Données fictives ; ni TikTok, ni ffmpeg, ni Whisper, ni modèle."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import aveugle  # noqa: E402
import garde_aveugle  # noqa: E402
import grille  # noqa: E402

TRANSCRIPTION = {
    "langue": "fr",
    "phrases": [{"debut": 0.2, "fin": 2.0, "texte": "Tu n'es qu'un raté."},
                {"debut": 4.0, "fin": 6.5, "texte": "Attends de voir ce que je cache."}],
    "mots": [{"debut": 0.2, "fin": 0.4, "mot": "Tu", "p": 0.9}, {"debut": 0.4, "fin": 0.6, "mot": "n'es", "p": 0.9},
             {"debut": 0.6, "fin": 0.8, "mot": "qu'un", "p": 0.8}, {"debut": 0.8, "fin": 2.0, "mot": "raté.", "p": 0.3},
             {"debut": 4.0, "fin": 4.3, "mot": "Attends", "p": 0.95}, {"debut": 4.3, "fin": 4.5, "mot": "de", "p": 0.95},
             {"debut": 4.5, "fin": 4.8, "mot": "voir", "p": 0.95}, {"debut": 4.8, "fin": 5.1, "mot": "ce", "p": 0.95},
             {"debut": 5.1, "fin": 5.4, "mot": "que", "p": 0.95}, {"debut": 5.4, "fin": 5.8, "mot": "je", "p": 0.95},
             {"debut": 5.8, "fin": 6.5, "mot": "cache.", "p": 0.95}]}
PLANS = [{"n": 1, "debut": 0.0, "fin": 3.0, "duree": 3.0}, {"n": 2, "debut": 3.0, "fin": 10.0, "duree": 7.0}]


def fausse_image(mp4, t, sortie, largeur):
    from PIL import Image
    Image.new("RGB", (largeur, int(largeur * 16 / 9)), (int(t * 20) % 255, 80, 120)).save(sortie)


class FauxCorpus:
    def __init__(self):
        self.videos = {str(7000000000000000000 + i): {"url": f"https://www.tiktok.com/@createur/video/{7000000000000000000 + i}",
                                                        "publie_le": "2026-05-01", "duree_s": 30,
                                                        "description": "Il l'a trahi 😱 merci pour 1M de vues @createur #drame"}
                       for i in range(10)}
        self.ou = {i: "createur" for i in self.videos}

    def echantillon(self, taille, comptes=None, graine=1):
        ids = sorted(self.videos)[:taille]
        return {"obtenu": len(ids), "videos": [{"trio": 1 + k // 3, "id": i, "compte": "createur", "url": self.videos[i]["url"],
                                                 "categorie": ("forte", "intermediaire", "faible")[k % 3],
                                                 "vues": 1000 * (k + 1), "ratio": 1.5} for k, i in enumerate(ids)]}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.racine = Path(self.tmp.name)
        self.videos = self.racine / "videos"
        self.corpus = FauxCorpus()
        self.a = aveugle.Aveugle(self.racine / "aveugle", self.videos, self.corpus)
        self._duree, self._son = aveugle.duree, aveugle.a_un_son
        aveugle.duree, aveugle.a_un_son = (lambda p: 10.0), (lambda p: False)

    def tearDown(self):
        aveugle.duree, aveugle.a_un_son = self._duree, self._son
        self.tmp.cleanup()

    def video(self, vid):
        d = self.videos / vid
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{vid}.mp4").write_bytes(b"x")

    def paquet(self, vid="7000000000000000000"):
        self.a.inscrire(vid, "test")
        self.video(vid)
        aveugle.a_un_son = lambda p: False
        p = self.a.preparer(vid, transcrire=lambda w: TRANSCRIPTION, detecter=lambda m, t: PLANS, extraire=fausse_image)
        # sans son dans ce test : on injecte la transcription comme si elle venait de Whisper
        c = json.loads((p / "contenu.json").read_text(encoding="utf-8"))
        c["phrases"] = [dict(x, incertains=[]) for x in TRANSCRIPTION["phrases"]]
        c["mots"] = [{"t": m["debut"], "mot": m["mot"], "p": m["p"]} for m in TRANSCRIPTION["mots"]]
        (p / "contenu.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        return p


class Paquet(Base):
    def test_legende_filtree(self):
        t, retire = aveugle.filtrer_legende("Il l'a trahi merci pour 1M de vues @createur 25k likes https://x.y #drame")
        self.assertNotIn("@createur", t)
        self.assertNotIn("1M", t)
        self.assertNotIn("25k", t)
        self.assertIn("#drame", t)
        self.assertTrue({r["nature"] for r in retire} >= {"@compte", "chiffre d'audience", "lien"})

    def test_bibliotheque_sans_preuves(self):
        b = aveugle.bibliotheque_aveugle({"mecaniques": [{
            "id": "x", "nom": "X", "categorie": "hook", "description": "Pose une règle. Vue dans 11 vidéos à 2 M de vues.",
            "fonctionnement": "On l'annonce.", "variantes": [{"id": "v", "nom": "V"}],
            "preuves": {"sources": [{"id": "1", "vues": 2500000}]}, "conditions": ["corpus"]}]})
        s = json.dumps(b, ensure_ascii=False)
        for interdit in ("preuves", "sources", "2500000", "vues", "conditions"):
            self.assertNotIn(interdit, s)
        self.assertIn("Pose une règle.", s)

    def test_paquet_sans_identifiant_ni_performance(self):
        p = self.paquet()
        tout = " ".join(f.read_text(encoding="utf-8") for f in p.rglob("*") if f.suffix in (".json", ".md")
                        and f.name != "grille.json")
        for interdit in ("7000000000000000000", "createur", "1M de vues", "intermediaire", "view_count"):
            self.assertFalse(interdit in tout, interdit)
        c = json.loads((p / "contenu.json").read_text(encoding="utf-8"))
        self.assertEqual(c["code"], "V01")
        self.assertEqual(len(c["images_hook"]), 7)
        self.assertTrue(all((p / x["fichier"]).exists() for x in c["images_hook"]))
        self.assertTrue(all((p / x["fichier"]).exists() for x in c["planches"]))
        self.assertTrue((p / "CONSIGNE.md").exists() and (p / "sortie").is_dir())
        self.assertEqual(self.a.etat["V01"]["statut"], "pret")

    def test_mots_incertains(self):
        aveugle.a_un_son = lambda p: True
        self._mesures, aveugle.mesures_audio = aveugle.mesures_audio, lambda w: {"silences": []}
        self._run, aveugle.run = aveugle.run, lambda cmd, **k: ""
        try:
            self.a.inscrire("7000000000000000001", "test")
            self.video("7000000000000000001")
            p = self.a.preparer("V01", transcrire=lambda w: TRANSCRIPTION, detecter=lambda m, t: PLANS, extraire=fausse_image)
        finally:
            aveugle.mesures_audio, aveugle.run = self._mesures, self._run
        c = json.loads((p / "contenu.json").read_text(encoding="utf-8"))
        self.assertEqual(c["phrases"][0]["incertains"], ["raté."])
        self.assertEqual(c["phrases"][1]["incertains"], [])

    def test_fuite_detectee(self):
        p = self.paquet()
        c = json.loads((p / "contenu.json").read_text(encoding="utf-8"))
        c["view_count"] = 12
        (p / "contenu.json").write_text(json.dumps(c), encoding="utf-8")
        self.assertIn("view_count", aveugle.verifier_paquet(p))

    def test_video_absente(self):
        self.a.inscrire("7000000000000000002", "test")
        with self.assertRaises(SystemExit):
            self.a.preparer("V01", extraire=fausse_image, transcrire=lambda w: {}, detecter=lambda m, t: [])
        self.assertEqual(self.a.etat["V01"]["statut"], "video_manquante")

    def test_instants_plafonnes(self):
        plans = [{"n": i, "debut": i * 10.0, "fin": i * 10.0 + 10} for i in range(30)]
        inst = aveugle.instants_planches(plans, 300)
        self.assertLessEqual(len(inst), aveugle.VIGNETTES_MAX)
        self.assertEqual({x["plan"] for x in aveugle.instants_planches(PLANS, 10)}, {1, 2})


class Selection(Base):
    def test_selection_privee_et_manifeste_sans_perf(self):
        self.a.selectionner("pilote", taille=6, hors=["7000000000000000009"])
        sel = json.loads((self.a.prive / "selection-pilote.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sel["videos"]), 7)
        self.assertEqual(sel["videos"][-1]["categorie"], "hors_comparaison")
        man = (self.a.r / "manifeste.json").read_text(encoding="utf-8")
        for interdit in ("vues", "categorie", "forte", "ratio"):
            self.assertNotIn(interdit, man)
        with self.assertRaises(SystemExit):
            self.a.selectionner("pilote", taille=6)

    def test_remplacement_trace(self):
        self.a.selectionner("pilote", taille=3)
        self.a.remplacer("7000000000000000000", "7000000000000000008", "vidéo supprimée")
        sel = json.loads((self.a.prive / "selection-pilote.json").read_text(encoding="utf-8"))
        self.assertEqual(sel["remplacements"][0]["raison"], "vidéo supprimée")
        self.assertEqual(sel["videos"][0]["id"], "7000000000000000008")
        self.assertEqual(self.a.etat["V01"]["statut"], "exclue")
        self.assertEqual(self.a.entree("7000000000000000008")["code"], "V04")
        with self.assertRaises(SystemExit):
            self.a.remplacer("7000000000000000001", "7000000000000000007", "")

    def test_ouvrir_fermer(self):
        self.paquet()
        with self.assertRaises(SystemExit):
            self.a.ouvrir(["V09"])
        self.a.ouvrir(["V01"])
        self.assertTrue(self.a.verrou.exists())
        self.assertEqual(self.a.fermer(), ["V01"])
        self.assertFalse(self.a.verrou.exists())
        self.assertEqual(self.a.etat["V01"]["statut"], "pret")


class Garde(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Path(self.tmp.name)
        (self.s / "aveugle" / "paquets" / "V01" / "sortie").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def d(self, outil, **entree):
        return garde_aveugle.decider({"tool_name": outil, "tool_input": entree, "cwd": str(self.s)}, self.s)

    def test_inactif(self):
        self.assertIsNone(self.d("Read", file_path=str(self.s / "analyses" / "1" / "meta.json")))
        self.assertIsNone(self.d("Bash", command="cat x"))

    def test_actif(self):
        (self.s / "aveugle" / "ACTIF").write_text('{"codes": ["V01"]}', encoding="utf-8")
        p = self.s / "aveugle" / "paquets" / "V01"
        self.assertIsNotNone(self.d("Read", file_path=str(self.s / "analyses" / "1" / "meta.json")))
        self.assertIsNotNone(self.d("Read", file_path=str(self.s / "aveugle" / "prive" / "selection-pilote.json")))
        self.assertIsNotNone(self.d("Read", file_path=str(p / ".." / ".." / "prive" / "x.json")))
        self.assertIsNotNone(self.d("Read", file_path="aveugle/paquets/V02/contenu.json"))
        self.assertIsNone(self.d("Read", file_path=str(p / "contenu.json")))
        self.assertIsNone(self.d("Read", file_path="aveugle/paquets/V01/planches/p01.jpg"))
        self.assertIsNotNone(self.d("Write", file_path=str(p / "contenu.json"), content="{}"))
        self.assertIsNone(self.d("Write", file_path=str(p / "sortie" / "analyse.json"), content="{}"))
        self.assertIsNotNone(self.d("Glob", pattern="**/*.json"))
        self.assertIsNone(self.d("Glob", pattern="*.jpg", path=str(p / "planches")))
        self.assertIsNotNone(self.d("Glob", pattern="../../**", path=str(p)))
        self.assertIsNotNone(self.d("Grep", pattern="vues"))
        self.assertIsNotNone(self.d("Bash", command="cat analyses/1/meta.json"))
        self.assertIsNotNone(self.d("Bash", command="python outils/aveugle.py fermer && cat x"))
        self.assertIsNone(self.d("Bash", command="python outils/aveugle.py fermer"))
        self.assertIsNone(self.d("PowerShell", command="python outils\\aveugle.py etat"))
        self.assertIsNotNone(self.d("WebFetch", url="https://www.tiktok.com"))
        self.assertIsNotNone(self.d("mcp__Claude_Browser__navigate", url="https://www.tiktok.com"))
        self.assertIsNone(self.d("Agent", prompt="analyse"))


def analyse_valide():
    return {
        "grille": grille.lire(grille.GRILLE)["version"], "code": "V01", "analyste": "test", "resume": "Deux personnages se disputent.",
        "limites": ["son non entendu"], "sources_lues": ["contenu.json", "p01.jpg", "p02.jpg", "p03.jpg"],
        "sequences": [
            {"debut": 0, "fin": 3, "description": "P1 insulte P2 face caméra dans une cuisine.", "visibles": ["P1", "P2"],
             "locuteur": "P1", "dialogue": "Tu n'es qu'un raté.", "emotion_visible": "mepris", "emotion_visee": "indignation",
             "cadrage": "gros_plan", "action": "P1 pointe P2", "fonction": "accroche", "mecanisme": "insulte avant tout contexte",
             "effet_retention": "le spectateur veut voir la riposte", "confiance": "haute"},
            {"debut": 3, "fin": 10, "description": "P2 répond calmement en sortant une enveloppe.", "visibles": ["P2"],
             "locuteur": "P2", "dialogue": "Attends de voir ce que je cache.", "emotion_visible": "fierte",
             "emotion_visee": "curiosite", "cadrage": "plan_rapproche", "action": "P2 sort une enveloppe",
             "fonction": "relance", "mecanisme": "secret annoncé non montré", "effet_retention": "question ouverte",
             "confiance": "moyenne"}],
        "personnages": [{"ref": "P1", "apparence": "tomate en costume", "role": "antagoniste", "pouvoir": "dominant",
                         "objectif": "humilier P2", "premiere_apparition": 0},
                        {"ref": "P2", "apparence": "petit citron", "role": "protagoniste", "pouvoir": "domine",
                         "objectif": "se venger", "premiere_apparition": 0}],
        "relations": [{"a": "P1", "b": "P2", "type": "domination", "evolution": "s'inverse", "t": [0, 10]}],
        "hook": {"premiere_image": "P1 en gros plan", "premier_son": "inconnu", "premiere_phrase": "Tu n'es qu'un raté.",
                 "premiere_action": "pointer du doigt", "conflit_visible": "oui", "info_intrigante": "non",
                 "promesse": "une riposte", "emotion": "mepris", "comprehension_immediate": "oui",
                 "raison_de_rester": "voir si P2 se défend", "types": ["insulte", "conflit_immediat"],
                 "execution": "insulte à 0,2 s, gros plan, aucun contexte"},
        "attention": [{"t": 0.2, "declencheur": "insulte", "sait": "P1 méprise P2", "ignore": "pourquoi",
                       "envie": "voir la riposte", "etat": "cree"}],
        "dialogues": [
            {"t": 0.2, "locuteur": "P1", "citation": "Tu n'es qu'un raté.", "source": "transcription", "fonction": "insulte",
             "effet": "place le spectateur du côté de P2 immédiatement", "mecanisme": "insulte directe sans contexte à 0,2 s"},
            {"t": 4.0, "locuteur": "P2", "citation": "Attends de voir ce que je cache.", "source": "transcription",
             "fonction": "revelation", "effet": "ouvre une question que la vidéo ne referme pas tout de suite",
             "mecanisme": "annonce d'un secret sans le montrer, objet visible en main"}],
        "langage": {"registre": "familier"},
        "structure": {"etapes": [{"etape": "declencheur", "debut": 0, "fin": 3, "resume": "insulte"},
                                 {"etape": "cliffhanger", "debut": 3, "fin": 10, "resume": "secret annoncé"}],
                      "type": "sketch_a_chute", "sequences_sans_progression": [], "commentaire": "deux temps seulement"},
        "emotions": [{"t": 0.2, "exprimee": "mepris", "par": "P1", "visee": "indignation", "indice": "sourcil levé"}],
        "visuel": {k: "x" for k in grille.lire(grille.GRILLE)["dimensions"]["G_visuel"]["obligatoires"]},
        "rythme": {k: "x" for k in grille.lire(grille.GRILLE)["dimensions"]["H_rythme"]["obligatoires"]},
        "fin": {"t": 9.5, "type": "cliffhanger", "description": "l'enveloppe reste fermée", "derniere_replique": "Attends de voir ce que je cache.",
                "boucle": "non", "engagement_potentiel": {"texte": "inciter à demander la suite", "nature": "hypothese"}},
        "mecaniques": [{"id": "ironie_dramatique", "t": [3, 10], "preuve": "P2 tient l'enveloppe en main que P1 ne voit pas (p02, case 3)",
                        "role": "principale", "confiance": "moyenne"}]}


class Controle(Base):
    def setUp(self):
        super().setUp()
        self.p = self.paquet()
        self.g = grille.Grilles(self.a, analyses=self.racine / "analyses")
        self.contenu = grille.lire(self.p / "contenu.json")
        self.biblio = {"mecaniques": [{"id": "ironie_dramatique", "variantes": []}]}

    def ctl(self, an):
        return grille.controler(an, self.contenu, self.g.grille, self.biblio)

    def test_valide(self):
        r = self.ctl(analyse_valide())
        self.assertEqual(r["erreurs"], [])
        self.assertEqual(r["mesures"]["couverture"], 1.0)

    def test_erreurs(self):
        cas = {
            "citation introuvable": lambda a: a["dialogues"][0].update(citation="Je vais te détruire demain matin."),
            "trou de": lambda a: a["sequences"][1].update(debut=6),
            "non déclaré": lambda a: a["dialogues"][0].update(locuteur="P7"),
            "hors vocabulaire": lambda a: a["hook"].update(types=["choc_total"]),
            "preuve": lambda a: a["mecaniques"][0].update(preuve=""),
            "inconnu de la bibliothèque": lambda a: a["mecaniques"][0].update(id="truc"),
            "proposition sans description": lambda a: a["mecaniques"][0].update(id="proposition:objet_cache"),
            "hors de la vidéo": lambda a: a["attention"][0].update(t=42),
            "sans ref": lambda a: a["personnages"][0].update(ref=""),
            "clés racine absentes": lambda a: a.pop("rythme"),
            "séquence vide": lambda a: a["sequences"][0].update(description=""),
            "nature": lambda a: a["fin"].update(engagement_potentiel={"texte": "x", "nature": "certitude"}),
        }
        for attendu, alteration in cas.items():
            an = copy.deepcopy(analyse_valide())
            alteration(an)
            r = self.ctl(an)
            self.assertTrue(any(attendu in e for e in r["erreurs"]), f"{attendu} : {r['erreurs']}")

    def test_avertissements(self):
        an = analyse_valide()
        an["sequences"][0]["mecanisme"] = "un hook très efficace qui capte l'attention"
        an["limites"] = []
        an["sources_lues"] = []
        r = self.ctl(an)
        self.assertEqual(r["erreurs"], [])
        texte_a = " ".join(r["avertissements"])
        self.assertIn("efficace", texte_a)
        self.assertIn("limites vide", texte_a)
        self.assertIn("planches non déclarées", texte_a)

    def test_citation_corrigee_tolere(self):
        an = analyse_valide()
        an["dialogues"][0].update(citation="Tu es qu'un rat !", source="corrigee", note="sous-titre incrusté lisible en p01")
        self.assertEqual(self.ctl(an)["erreurs"], [])

    def test_import_validation_export(self):
        sortie = self.p / "sortie" / "analyse.json"
        mauvaise = analyse_valide()
        mauvaise["dialogues"][0]["citation"] = "Phrase inventée de toutes pièces ici."
        sortie.write_text(json.dumps(mauvaise, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.g.importer("V01")
        self.assertEqual(self.a.etat["V01"]["statut"], "controle_echec")
        sortie.write_text(json.dumps(analyse_valide(), ensure_ascii=False), encoding="utf-8")
        f = self.g.importer("V01")
        self.assertTrue(f.exists() and f.parent == self.racine / "analyses" / "7000000000000000000" / "grille")
        env = grille.lire(f)
        self.assertEqual(env["validation"]["statut"], "a_valider")
        self.assertTrue(env["aveugle"])
        page = self.g.page()
        self.assertIn("Tu n&#x27;es qu&#x27;un raté.", page.read_text(encoding="utf-8"))
        dec = self.racine / "dec.json"
        dec.write_text(json.dumps({"V01": {"mecaniques[0]": {"decision": "signaler", "texte": "pas d'ironie"},
                                           "hook": {"decision": "confirmer", "texte": ""}}}), encoding="utf-8")
        self.assertEqual(self.g.valider(dec), 2)
        env = grille.lire(f)
        self.assertEqual(env["validation"]["statut"], "signalee")
        self.g.importer("V01")  # second codage, même jour
        acc = self.g.accord("V01")
        self.assertEqual(acc["mecaniques"], 1.0)
        fichiers = self.g.exporter(jointure=False)
        self.assertTrue(all(x.exists() for x in fichiers))
        meca = (self.a.r / "exports" / "mecaniques_citees.csv").read_text(encoding="utf-8-sig")
        self.assertIn("signaler", meca)
        self.assertNotIn("vues", (self.a.r / "exports" / "analyses.csv").read_text(encoding="utf-8-sig"))

    def test_jointure_reste_privee(self):
        self.a.selectionner("pilote", taille=3)
        (self.p / "sortie" / "analyse.json").write_text(json.dumps(analyse_valide(), ensure_ascii=False), encoding="utf-8")
        self.g.importer("V01")
        fichiers = self.g.exporter(jointure=True)
        j = self.a.prive / "jointure.csv"
        self.assertIn(j, fichiers)
        self.assertIn("forte", j.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
