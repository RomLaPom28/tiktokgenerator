"""Tests de outils/reproduire.py images (mode reproduction : images de référence par plan).

Vidéo de synthèse générée par ffmpeg (600x1068, 4 plans de 2 s) :
  1. mire fixe                           -> une image
  2. grande bande blanche qui traverse   -> trois images (mouvement)
  3. petit carré qui bouge un peu        -> une image (LIMITE connue : mouvement trop petit pour le seuil)
  4. mire qui fond au noir               -> trois images (LIMITE connue : un fondu compte comme un mouvement)

Lancer depuis la racine :  python3 -m unittest discover -s tests
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))
import reproduire  # noqa: E402
from commun import ecrire_json, lire_json  # noqa: E402

VID = "7000000000000000001"
W, H = 600, 1068
FILTRE = ("[1][2]overlay=x='t*150':y=0[mv];[3][4]overlay=x='100+t*20':y=500[petit];"
          "[5]fade=t=out:st=0:d=2[fondu];[0][mv][petit][fondu]concat=n=4:v=1:a=0,format=yuv420p")
ENTREES = [f"smptebars=s={W}x{H}:d=2:r=30", f"color=c=gray:s={W}x{H}:d=2:r=30", f"color=c=white:s=120x{H}:d=2:r=30",
           f"color=c=gray:s={W}x{H}:d=2:r=30", "color=c=white:s=40x40:d=2:r=30", f"smptebars=s={W}x{H}:d=2:r=30"]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg absent")
class TestImages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls._tmp.name)
        cls.video = cls.base / "synth.mp4"
        cmd = ["ffmpeg", "-loglevel", "error", "-y"]
        for e in ENTREES:
            cmd += ["-f", "lavfi", "-i", e]
        subprocess.run(cmd + ["-filter_complex", FILTRE, "-c:v", "libx264", str(cls.video)], check=True)
        cls.defaut = cls()  # une extraction par défaut partagée par les tests qui ne font que lire le résultat
        cls.defaut.setUp()
        cls.index = cls.defaut.lancer()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        """Chaque test part d'un studio vide (sources/ et analyses/ temporaires) qui contient la vidéo et ses plans."""
        self.studio = Path(tempfile.mkdtemp(dir=self.base))
        self.sources, self.analyses = self.studio / "sources", self.studio / "analyses"
        (self.sources / "videos" / VID).mkdir(parents=True)
        shutil.copyfile(self.video, self.sources / "videos" / VID / f"{VID}.mp4")
        (self.analyses / VID).mkdir(parents=True)
        ecrire_json(self.analyses / VID / "plans.json", {"nombre": 4, "plans": [
            {"n": i + 1, "debut": 2.0 * i, "fin": 2.0 * (i + 1), "duree": 2.0} for i in range(4)]})
        self.plein = self.sources / "videos" / VID / "plans"
        self.leger = self.analyses / VID / "plans"

    def lancer(self, demandes=()):
        return reproduire.images(VID, set(demandes), sources=self.sources, analyses=self.analyses)

    def noms(self, dos, ext):
        return sorted(f.stem for f in dos.glob(f"*.{ext}"))

    # ------------------------------------------------------------------ nombre d'images
    def test_une_image_par_plan_fixe_trois_pour_le_mouvement(self):
        index, d = self.index, self.defaut
        modes = {x["n"]: (x["mode"], len(x["images"])) for x in index["plans"]}
        self.assertEqual(modes[1], ("une", 1))
        self.assertEqual(modes[2], ("mouvement", 3))
        attendu = ["001", "002-a", "002-b", "002-c", "003", "004-a", "004-b", "004-c"]
        self.assertEqual(self.noms(d.plein, "png"), attendu)
        self.assertEqual(self.noms(d.leger, "jpg"), attendu)
        self.assertLess(index["plans"][0]["mouvement"], 1.0)
        self.assertGreater(index["plans"][1]["mouvement"], 3 * reproduire.SEUIL_MOUVEMENT)

    def test_instants_dans_le_plan_et_dans_l_ordre(self):
        for x in self.index["plans"]:
            t = [i["t"] for i in x["images"]]
            self.assertEqual(t, sorted(t))
            self.assertTrue(all(x["debut"] <= v < x["fin"] for v in t), x)

    # ------------------------------------------------------------------ résolution
    def test_resolution_originale_et_copie_legere(self):
        from PIL import Image
        index, d = self.index, self.defaut
        self.assertEqual(index["resolution"], [W, H])
        for f in d.plein.glob("*.png"):
            with Image.open(f) as im:
                self.assertEqual(im.size, (W, H), f.name)
        for f in d.leger.glob("*.jpg"):
            with Image.open(f) as im:
                self.assertEqual(im.size, (540, round(H * 540 / W)), f.name)
        self.assertEqual(len(list(d.plein.glob("*.png"))), 8)
        self.assertEqual(list(d.leger.glob("*.png")), [], "aucune pleine résolution dans analyses/")
        self.assertEqual(list(d.plein.glob("*.jpg")), [], "aucune copie légère dans sources/")

    def test_pas_d_agrandissement(self):
        from PIL import Image
        src, dest = self.studio / "petit.png", self.studio / "petit.jpg"
        Image.new("RGB", (360, 640), "red").save(src)
        reproduire.copie_legere(src, dest)
        with Image.open(dest) as im:
            self.assertEqual(im.size, (360, 640))

    # ------------------------------------------------------------------ --plans
    def test_plans_force_trois_images_et_reste_demande(self):
        self.lancer()
        index = self.lancer({1})
        p1 = index["plans"][0]
        self.assertEqual((p1["mode"], [i["nom"] for i in p1["images"]]), ("demande", ["001-a", "001-b", "001-c"]))
        self.assertNotIn("001", self.noms(self.plein, "png"), "l'ancienne image unique est retirée")
        self.assertNotIn("001", self.noms(self.leger, "jpg"))
        index = self.lancer()  # relance sans --plans : la demande est gardée (index.json)
        self.assertEqual(index["plans"][0]["mode"], "demande")
        self.assertEqual(index["plans"][2]["mode"], "une", "les autres plans ne changent pas")

    def test_ligne_de_commande(self):
        anciens = reproduire.SOURCES, reproduire.ANALYSES
        reproduire.SOURCES, reproduire.ANALYSES = self.sources, self.analyses
        try:
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()) as out:
                reproduire.main(["images", VID, "--plans", "1, 3"])
        finally:
            reproduire.SOURCES, reproduire.ANALYSES = anciens
        modes = [x["mode"] for x in lire_json(self.leger / "index.json")["plans"]]
        self.assertEqual(modes, ["demande", "mouvement", "demande", "mouvement"])
        self.assertIn("4 plans, 4 en trois images, 12 images", out.getvalue())

    def test_plan_inconnu_refuse_sans_rien_ecrire(self):
        with self.assertRaises(SystemExit):
            self.lancer({9})
        self.assertFalse(self.leger.exists())
        self.assertFalse(self.plein.exists())

    def test_fichiers_etrangers_conserves(self):
        self.leger.mkdir(parents=True)
        (self.leger / "notes.txt").write_text("à garder", encoding="utf-8")
        (self.leger / "planche_01.jpg").write_bytes(b"x")
        self.lancer()
        self.assertTrue((self.leger / "notes.txt").exists())
        self.assertTrue((self.leger / "planche_01.jpg").exists())

    # ------------------------------------------------------------------ limites connues (figées exprès)
    def test_limite_petit_mouvement_non_detecte(self):
        """Un objet de 40 px qui se déplace de 40 px sur une image de 600x1068 reste sous le seuil."""
        p3 = self.index["plans"][2]
        self.assertEqual(p3["mode"], "une")
        self.assertLess(p3["mouvement"], reproduire.SEUIL_MOUVEMENT)

    def test_limite_fondu_compte_comme_mouvement(self):
        """Un changement de lumière global (fondu, flash) donne un fort écart sans mouvement réel."""
        self.assertEqual(self.index["plans"][3]["mode"], "mouvement")

    # ------------------------------------------------------------------ Git
    @unittest.skipUnless(shutil.which("git"), "git absent")
    def test_pleine_resolution_hors_git(self):
        """Dans un dépôt qui a le .gitignore du studio : les PNG ne sont jamais ajoutés, les JPG et l'index oui."""
        shutil.copyfile(RACINE / ".gitignore", self.studio / ".gitignore")
        self.lancer()
        git = ["git", "-C", str(self.studio)]
        subprocess.run(git + ["init", "-q"], check=True)
        subprocess.run(git + ["add", "-A"], check=True)
        suivis = subprocess.run(git + ["ls-files"], capture_output=True, text=True, check=True).stdout.split()
        self.assertFalse([f for f in suivis if f.endswith(".png") or f.startswith("sources/videos/")], suivis)
        self.assertIn(f"analyses/{VID}/plans/001.jpg", suivis)
        self.assertIn(f"analyses/{VID}/plans/index.json", suivis)

    @unittest.skipUnless(shutil.which("git"), "git absent")
    def test_chemins_reels_du_depot(self):
        self.assertEqual(reproduire.SOURCES, RACINE / "sources")
        self.assertEqual(reproduire.ANALYSES, RACINE / "analyses")

        def ignore(chemin):
            return subprocess.run(["git", "-C", str(RACINE), "check-ignore", "-q", chemin]).returncode == 0
        self.assertTrue(ignore(f"sources/videos/{VID}/plans/001-a.png"))
        self.assertFalse(ignore(f"analyses/{VID}/plans/001-a.jpg"))
        self.assertFalse(ignore(f"analyses/{VID}/plans/index.json"))


class TestMesures(unittest.TestCase):
    """Fonctions pures, sans ffmpeg."""

    def test_ecart(self):
        from PIL import Image
        a, b = Image.new("RGB", (100, 100), "black"), Image.new("RGB", (100, 100), "white")
        self.assertEqual(reproduire.ecart(a, a), 0)
        self.assertGreater(reproduire.ecart(a, b), 250)
        self.assertEqual(reproduire.mouvement(a, b, a), reproduire.ecart(a, b), "un aller-retour reste détecté")

    def test_nettete(self):
        from PIL import Image, ImageDraw, ImageFilter
        im = Image.new("RGB", (300, 300), "white")
        d = ImageDraw.Draw(im)
        for x in range(0, 300, 20):
            d.rectangle([x, 0, x + 9, 300], fill="black")
        self.assertGreater(reproduire.nettete(im), reproduire.nettete(im.filter(ImageFilter.GaussianBlur(6))))

    def test_instants_bornes(self):
        a, mil, c = reproduire.instants({"debut": 6.0, "fin": 8.0}, total=8.0)
        self.assertEqual((a, mil, c), (6.2, [6.8, 7.0, 7.2], 7.8))
        a, mil, c = reproduire.instants({"debut": 7.9, "fin": 8.0}, total=8.0)  # plan minuscule en fin de vidéo
        self.assertTrue(7.9 <= a <= c <= 7.9 + 1e-9 and all(7.9 <= t <= 7.9 for t in mil))

    def test_liste_plans(self):
        self.assertEqual(reproduire.liste_plans("4,9"), {4, 9})
        self.assertEqual(reproduire.liste_plans(" 1, 3 "), {1, 3})
        import argparse
        with self.assertRaises(argparse.ArgumentTypeError):
            reproduire.liste_plans("4,x")


if __name__ == "__main__":
    unittest.main()
