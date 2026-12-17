"""Non-régression des fenêtres de coupe de monter.rythme (transcription Whisper, durées et son simulés).

Les fenêtres attendues ont été relevées sur le code d'avant l'extraction des constantes (commit 7dfeb53) :
toute différence = changement de comportement du montage.

Lancer depuis la racine :  python3 -m unittest discover -s tests
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import monter  # noqa: E402


def M(*paires):
    """Mots Whisper simulés : (début, fin)."""
    return [{"debut": a, "fin": b, "mot": "x"} for a, b in paires]


# nom -> (clips : [(durée du clip, a du son, plan, mots Whisper)], nombre de plans ou None = un par clip)
SCENARIOS = {
    "parole_normale": ([(6.0, True, {"replique": "a"}, M((0.5, 1.0), (1.2, 3.1))),
                        (10.0, True, {"replique": "b"}, M((1.0, 1.4), (2.0, 4.0)))] * 6, None),
    "premier_plan_et_bords": ([(6.0, True, {"replique": "a"}, M((0.1, 0.5), (5.7, 5.95))),
                               (10.0, True, {"replique": "b"}, M((0.2, 0.6), (9.5, 9.9)))] * 4, None),
    "muet_et_sans_son": ([(6.0, True, {}, []), (10.0, False, {"replique": "c"}, []),
                          (6.0, True, {"replique": "d"}, [])] * 6, None),
    "parole_courte_min": ([(6.0, True, {"replique": "a"}, M((2.0, 2.3)))] * 12, None),
    "garder_manuel": ([(10.0, True, {"garder": [1.5, 8.25], "replique": "a"}, M((0.0, 9.0))),
                       (6.0, True, {"replique": "b"}, M((1.0, 3.0)))] * 6, None),
    "total_suffisant": ([(10.0, True, {"replique": "a"}, M((0.5, 9.0)))] * 8, None),
    "clip_tres_court": ([(2.0, True, {"replique": "a"}, M((0.5, 1.0))),
                         (6.0, True, {"replique": "b"}, M((1.0, 5.0)))] * 10, None),
    "plus_de_clips_que_de_plans": ([(6.0, True, {"replique": "a"}, M((1.0, 3.0)))] * 3, 1),
}

ATTENDU = {
    'parole_normale': [[0.0, 4.52], [0.7, 6.52], [0.2, 4.52], [0.7, 6.52], [0.2, 4.52], [0.7, 6.52], [0.2, 4.52], [0.7, 6.52], [0.2, 4.52], [0.7, 6.52], [0.2, 4.52], [0.7, 6.52]],
    'premier_plan_et_bords': [[0.0, 6.0], [0.0, 10.0], [0.0, 6.0], [0.0, 10.0], [0.0, 6.0], [0.0, 10.0], [0.0, 6.0], [0.0, 10.0]],
    'muet_et_sans_son': [[0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8], [0.0, 3.8]],
    'parole_courte_min': [[0.0, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0], [1.7, 6.0]],
    'garder_manuel': [[1.5, 8.47], [0.7, 3.9], [1.5, 8.47], [0.7, 3.9], [1.5, 8.47], [0.7, 3.9], [1.5, 8.47], [0.7, 3.9], [1.5, 8.47], [0.7, 3.9], [1.5, 8.47], [0.7, 3.9]],
    'total_suffisant': [[0.0, 9.6], [0.2, 9.6], [0.2, 9.6], [0.2, 9.6], [0.2, 9.6], [0.2, 9.6], [0.2, 9.6], [0.2, 9.6]],
    'clip_tres_court': [[0.0, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6], [0.2, 2.0], [0.7, 5.6]],
    'plus_de_clips_que_de_plans': [[0.0, 6.0], [0.0, 6.0], [0.0, 6.0]],
}


def jouer(scen, nb_plans=None):
    """Lance monter.rythme sans ffmpeg ni Whisper : chaque clip reçoit ses mots simulés."""
    plans = [s[2] for s in scen][:nb_plans]
    with tempfile.TemporaryDirectory() as d:
        dos = Path(d)
        clips = [dos / f"{i:02d}.mp4" for i in range(len(scen))]
        par = {str(c): s for c, s in zip(clips, scen)}
        file = [s[3] for i, s in enumerate(scen)
                if s[1] and i < len(plans) and plans[i].get("replique") and not plans[i].get("garder")]
        appels = []

        def run(cmd, **kw):
            Path(cmd[-1]).write_bytes(b"")  # le wav que rythme() supprime ensuite
            return ""

        def whisper(wav, langue=None, prompt=None):
            appels.append((langue, prompt))
            return {"mots": file.pop(0)}

        with mock.patch.object(monter, "duree", lambda p: par[str(p)][0]), \
                mock.patch.object(monter, "a_un_son", lambda p: par[str(p)][1]), \
                mock.patch.object(monter, "run", run), mock.patch.object(monter, "whisper", whisper):
            fen = monter.rythme(clips, plans, dos)
        reste_wav = (dos / "_r.wav").exists()
    return fen, file, appels, reste_wav


class TestRythme(unittest.TestCase):
    def test_fenetres_identiques_a_la_reference(self):
        for nom, (scen, nb) in SCENARIOS.items():
            with self.subTest(nom):
                fen, reste, _, wav = jouer(scen, nb)
                self.assertEqual([list(x) for x in fen], ATTENDU[nom])
                self.assertEqual(reste, [], "chaque transcription simulée est consommée")
                self.assertFalse(wav, "le wav temporaire est supprimé")

    def test_whisper_appele_seulement_avec_son_et_replique(self):
        _, _, appels, _ = jouer(*SCENARIOS["muet_et_sans_son"])
        self.assertEqual(appels, [("fr", "d")] * 6)
        _, _, appels, _ = jouer(*SCENARIOS["garder_manuel"])
        self.assertEqual(appels, [("fr", "b")] * 6, "un plan « garder » ne passe pas par Whisper")

    def test_constantes_de_coupe(self):
        self.assertEqual((monter.MARGE_AVANT, monter.MARGE_APRES, monter.PLAN_MUET, monter.PLAN_MIN, monter.DUREE_MIN),
                         (0.30, 0.60, 3.8, 2.5, 61.0))

    def test_regles_unitaires(self):
        """Un plan isolé, assez long au total pour ne pas être rallongé : les règles une à une."""
        long = [(10.0, True, {"replique": "z"}, M((0.5, 9.0)))] * 7  # 7 × 9,1 s > 61 s : pas de redistribution
        cas = [
            ("marges", (10.0, True, {"replique": "a"}, M((2.0, 2.5), (3.0, 5.0))), [1.7, 5.6]),
            ("minimum", (10.0, True, {"replique": "a"}, M((2.0, 2.2))), [1.7, 4.2]),
            ("muet", (10.0, True, {}, []), [0.0, 3.8]),
            ("bornes_du_clip", (10.0, True, {"replique": "a"}, M((0.1, 0.4), (9.6, 9.9))), [0.0, 10.0]),
        ]
        for nom, clip, attendu in cas:
            with self.subTest(nom):
                fen, _, _, _ = jouer(long + [clip])
                self.assertEqual(list(fen[-1]), attendu)
        fen, _, _, _ = jouer([(10.0, True, {"replique": "a"}, M((2.0, 2.5), (3.0, 5.0)))] + long)
        self.assertEqual(list(fen[0]), [0.0, 5.6], "le plan 1 démarre sur la première image")


if __name__ == "__main__":
    unittest.main()
