"""Tests de la préparation /adapter-video (outils/adapter.py).

Lancer depuis la racine :  python3 -m unittest discover -s tests
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import adapter  # noqa: E402

ID = "7690648445484289302"


class Identifiant(unittest.TestCase):
    def test_id_tiktok_dans_le_nom(self):
        self.assertEqual(adapter.identifiant(f"snaptik_{ID}_v3.mp4"), ID)
        self.assertEqual(adapter.identifiant(f"C:/x/{ID}.mp4"), ID)

    def test_horodatage_13_chiffres_pas_un_id(self):
        self.assertEqual(adapter.identifiant("ssstik.io_1733512345678.mp4", date(2026, 12, 7)),
                         "local-20261207-ssstik-io-1733512345678")

    def test_nom_libre_simplifie(self):
        self.assertEqual(adapter.identifiant("Vidéo (3).MP4", date(2026, 12, 7)), "local-20261207-video-3")


class ChoisirFichier(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def creer(self, nom, age):
        f = self.tmp / nom
        f.write_bytes(b"x")
        t = time.time() - age
        os.utime(f, (t, t))
        return f

    def test_prend_la_tiktok_la_plus_recente_pas_nos_clips(self):
        self.creer(f"snaptik_{ID}_v3.mp4", 300)
        recent = self.creer("snaptik_7691970273033112854_v3.mp4", 100)
        self.creer("bunker-ep3-05-v4.mp4", 10)  # notre clip Grok, plus récent : ignoré
        self.assertEqual(adapter.choisir_fichier(None, self.tmp), recent)

    def test_aucune_tiktok_arrete_et_liste(self):
        self.creer("bunker-ep3-05-v4.mp4", 10)
        with self.assertRaises(SystemExit) as e:
            adapter.choisir_fichier(None, self.tmp)
        self.assertIn("bunker-ep3-05-v4.mp4", str(e.exception))

    def test_fichier_donne(self):
        f = self.creer("ma video.mp4", 1)
        self.assertEqual(adapter.choisir_fichier(str(f)), f)
        with self.assertRaises(SystemExit):
            adapter.choisir_fichier(str(self.tmp / "absent.mp4"))
        with self.assertRaises(SystemExit):
            adapter.choisir_fichier(str(self.creer("notes.txt", 1)))


class Importer(unittest.TestCase):
    def test_copie_sans_toucher_l_original(self):
        tmp = Path(tempfile.mkdtemp())
        src = tmp / f"snaptik_{ID}_v3.MP4"
        src.write_bytes(b"video")
        with mock.patch.object(adapter, "SOURCES", tmp / "sources"):
            dest = adapter.importer(src, ID)
            self.assertEqual(dest, tmp / "sources" / "videos" / ID / f"{ID}.mp4")
            self.assertEqual(dest.read_bytes(), b"video")
            self.assertTrue(src.exists())
            self.assertEqual(adapter.importer(dest, ID), dest)  # déjà importée : rien à faire


class FusionnerMeta(unittest.TestCase):
    ANALYSE = {"id": ID, "url": "C:/sources/videos/x.mp4", "compte": None, "vues": None, "likes": None,
               "commentaires": None, "partages": None, "favoris": None, "duree": 53.5}

    def test_sans_lien_ni_releve_stats_inconnues(self):
        m = adapter.fusionner_meta(self.ANALYSE, fichier="snaptik.mp4")
        self.assertEqual(m["stats"], "inconnues")
        for k in ("vues", "likes", "commentaires", "partages", "favoris", "compte"):
            self.assertIsNone(m[k])
        self.assertFalse([k for k in m if k.startswith("taux_")])
        self.assertEqual(m["url"], f"https://www.tiktok.com/video/{ID}")
        self.assertEqual(m["fichier"], "snaptik.mp4")
        self.assertIn("INCONNUES", adapter.ligne_stats(m))

    def test_id_local_pas_d_url_inventee(self):
        m = adapter.fusionner_meta(dict(self.ANALYSE, id="local-20261207-video"))
        self.assertIsNone(m["url"])

    def test_releve_precedent_conserve(self):
        ancien = {"id": ID, "vues": 200000, "vues_source": "approximation donnée par l'utilisateur",
                  "duree": 53.0, "serie": "x"}
        m = adapter.fusionner_meta(self.ANALYSE, ancien)
        self.assertEqual((m["vues"], m["vues_source"], m["serie"]), (200000, ancien["vues_source"], "x"))
        self.assertEqual(m["duree"], 53.5)  # la mesure de l'analyse l'emporte
        self.assertEqual(m["stats"], "reprises d'une analyse précédente")

    def test_lien_prioritaire_et_taux(self):
        m = adapter.fusionner_meta(self.ANALYSE, {"id": ID, "vues": 200000},
                                   {"vues": 1000, "likes": 50, "commentaires": None, "compte": "abc"}, "https://t/1")
        self.assertEqual((m["vues"], m["likes"], m["compte"], m["url"]), (1000, 50, "abc", "https://t/1"))
        self.assertEqual(m["taux_likes"], 5.0)
        self.assertNotIn("taux_commentaires", m)  # donnée absente = pas de taux
        self.assertEqual(m["stats"], "relevées sur le lien")

    def test_lien_sans_vues_ne_remplace_rien(self):
        m = adapter.fusionner_meta(self.ANALYSE, None, {"vues": None}, "https://t/1")
        self.assertEqual(m["stats"], "inconnues")
        self.assertIsNone(m["vues"])


class Preparer(unittest.TestCase):
    """Parcours de l'outil avec analyse et découpage simulés (pas de ffmpeg ni de whisper en test)."""

    def test_parcours(self):
        tmp = Path(tempfile.mkdtemp())
        dl = tmp / "Downloads"
        dl.mkdir()
        (dl / f"snaptik_{ID}_v3.mp4").write_bytes(b"video")
        analyses, sources = tmp / "analyses", tmp / "sources"
        (analyses / ID).mkdir(parents=True)
        (analyses / ID / "meta.json").write_text(json.dumps({"id": ID, "vues": 200000}), encoding="utf-8")

        def faux_analyser(chemin):  # comme analyse.py : écrase meta.json avec des stats vides
            meta = dict(FusionnerMeta.ANALYSE, url=chemin)
            (analyses / ID / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
            (analyses / ID / "brut.json").write_text(json.dumps({"meta": meta, "phrases": [], "plans": []}), encoding="utf-8")

        decoupes = []
        with mock.patch.object(adapter, "TELECHARGEMENTS", dl), mock.patch.object(adapter, "ANALYSES", analyses), \
                mock.patch.object(adapter, "SOURCES", sources), \
                mock.patch.dict(sys.modules, {"analyse": mock.Mock(analyser=faux_analyser),
                                              "copier": mock.Mock(traiter=decoupes.append)}), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(adapter.preparer(), ID)
        mp4 = sources / "videos" / ID / f"{ID}.mp4"
        self.assertTrue(mp4.exists() and (dl / f"snaptik_{ID}_v3.mp4").exists())
        self.assertEqual(decoupes, [str(mp4)])
        for f in ("meta.json", "brut.json"):
            d = json.loads((analyses / ID / f).read_text(encoding="utf-8"))
            meta = d.get("meta", d)
            self.assertEqual((meta["vues"], meta["stats"]), (200000, "reprises d'une analyse précédente"))
        self.assertIn("200000 vues", out.getvalue())


if __name__ == "__main__":
    unittest.main()
