"""Tests du catalogue des vidéos (outils/corpus.py).

Lancer depuis la racine :  python3 -m unittest discover -s tests -v
Aucun accès à TikTok : la source est remplacée par une fausse, tout se passe dans un dossier temporaire.
Comptes, vidéos et chiffres sont inventés.
"""
import contextlib
import datetime as dt
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import corpus  # noqa: E402
import mecaniques  # noqa: E402
from corpus import Corpus, ErreurRecup  # noqa: E402

T0 = dt.datetime(2026, 11, 1, 12, tzinfo=dt.timezone.utc)
VID = 7_700_000_000_000_000_000


def jour(n):
    return (T0 + dt.timedelta(days=n)).timestamp()


def entree(i, vues=1000, publie=0, releve=30, compte="alpha", **plus):
    """Entrée au format yt-dlp."""
    e = {"id": str(VID + i), "url": f"https://www.tiktok.com/@{compte}/video/{VID + i}", "uploader": compte,
         "uploader_id": f"id-{compte}", "channel": compte.title(), "description": f"vidéo {i}", "timestamp": jour(publie),
         "duration": 60, "track": "son", "artists": ["auteur"], "view_count": vues, "like_count": 10, "comment_count": 0,
         "repost_count": 2, "save_count": 5, "epoch": jour(releve)}
    e.update(plus)
    return {k: v for k, v in e.items() if v != "ABSENT"}


class FausseSource:
    nom = "test"

    def __init__(self, comptes=None, videos=None):
        self.comptes, self.videos, self.appels = comptes or {}, videos or {}, []

    def lister(self, compte, maxi):
        self.appels.append(compte)
        x = self.comptes[compte]
        if isinstance(x, list) and x and isinstance(x[0], list):  # une réponse différente à chaque appel
            x = x.pop(0)
        for e in x[:maxi]:
            if isinstance(e, BaseException):
                raise e
            yield e

    def video(self, url):
        vid = url.rsplit("/", 1)[-1]
        self.appels.append(vid)
        x = self.videos[vid]
        if isinstance(x, BaseException):
            raise x
        return x


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def ouvrir(self, *comptes):
        c = Corpus(self.tmp)
        for x in comptes:
            c.ajouter_compte(x)
        if comptes:
            c.sauver_comptes()
        return c

    def lancer(self, c, source, ops=None, **k):
        self.pauses = []
        ops = ops if ops is not None else [f"inventaire:{x}" for x in sorted(c.comptes)]
        return c.executer(ops, source, dormir=self.pauses.append, dire=lambda *_: None, **k)

    def cli(self, *args, source=None):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            code = corpus.main(list(args), corpus=Corpus(self.tmp), source=source)
        return code, s.getvalue()

    def meta(self, vid, **m):
        d = self.tmp / "analyses" / str(vid)
        d.mkdir(parents=True, exist_ok=True)
        (d / "meta.json").write_text(json.dumps({"id": str(vid), **m}), encoding="utf-8")
        return d


class Import(Base):
    def test_un_compte_plusieurs_videos(self):
        c = self.ouvrir("https://www.tiktok.com/@Alpha")
        b = self.lancer(c, FausseSource({"alpha": [entree(i) for i in range(120)]}))
        self.assertEqual(b["termine"], 1)
        d = Corpus(self.tmp)  # relu depuis le disque
        self.assertEqual(len(d.videos), 120)
        v = d.videos[str(VID)]
        self.assertEqual((v["compte_utilisateur"], v["compte_nom"], v["duree_s"], v["musique"], v["publie_le"]),
                         ("alpha", "Alpha", 60, "son", "2026-11-01T12:00:00Z"))
        self.assertEqual(d.comptes["alpha"]["id"], "id-alpha")
        self.assertEqual(d.recuperation(str(VID)), ("complète", ""))

    def test_plusieurs_comptes(self):
        c = self.ouvrir("alpha", ".beta")
        self.lancer(c, FausseSource({"alpha": [entree(1)], ".beta": [entree(2, compte=".beta")]}))
        d = Corpus(self.tmp)
        self.assertEqual(d.ou, {str(VID + 1): "alpha", str(VID + 2): ".beta"})

    def test_doublons(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1), entree(1), entree(2)]}))
        self.assertEqual(c.etats["inventaire:alpha"]["resultat"]["doublons"], 1)
        self.lancer(c, FausseSource({"alpha": [entree(1, releve=31), entree(2, releve=31)]}))
        d = Corpus(self.tmp)
        self.assertEqual(len(d.videos), 2)
        self.assertEqual(len(d.releves[str(VID + 1)]), 2)

    def test_compte_deja_suivi(self):
        c = self.ouvrir("alpha")
        self.assertEqual(c.ajouter_compte("@ALPHA"), ("alpha", False))

    def test_meme_compte_renomme_refuse(self):
        c = self.ouvrir("alpha", "nouveau")
        self.lancer(c, FausseSource({"alpha": [entree(1)], "nouveau": [entree(1, uploader_id="id-alpha", uploader="nouveau")]}))
        self.assertEqual(c.etats["inventaire:nouveau"]["statut"], "echec_definitif")
        self.assertEqual(len(Corpus(self.tmp).videos), 1)

    def test_video_d_un_autre_compte_ignoree(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1), entree(2, compte="intrus")]}))
        self.assertEqual(list(c.videos), [str(VID + 1)])

    def test_limite_max_signalee(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(i) for i in range(10)]}), maxi=4)
        self.assertEqual(len(c.videos), 4)
        self.assertIsNone(c.comptes["alpha"]["dernier_inventaire_complet"])


class Inconnues(Base):
    def test_zero_absent_illisible_et_jamais_demande(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1, comment_count=0, save_count=None, repost_count="beaucoup",
                                                      like_count="ABSENT")]}))
        r = Corpus(self.tmp).dernier(str(VID + 1))
        self.assertEqual((r["commentaires"], r["favoris"], r["partages"], r["likes"]), (0, "ND", "ERR", "ND"))
        self.assertIsInstance(r["commentaires"], int)
        self.assertEqual(c.recuperation(str(VID + 1))[0], "partielle")
        c.ajouter_releves("alpha", [{"id": str(VID + 1), "releve_le": "2026-12-25T00:00:00Z", "vues": 5, "source": "x"}])
        self.assertIsNone(Corpus(self.tmp).dernier(str(VID + 1))["favoris"])  # jamais demandé : ni 0 ni ND

    def test_une_valeur_connue_n_est_pas_effacee(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1)]}))
        self.lancer(c, FausseSource({"alpha": [entree(1, releve=40, track=None, artists=None, duration=None)]}))
        v = c.videos[str(VID + 1)]
        self.assertEqual((v["musique"], v["duree_s"]), ("son", 60))

    def test_champ_absent_note(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1, track=None)]}))
        self.assertIn("musique", c.videos[str(VID + 1)]["champs_absents"])
        self.assertIsNone(c.videos[str(VID + 1)]["musique"])


class Historique(Base):
    def test_releves_dates_et_evolution(self):
        c = self.ouvrir("alpha")
        for j, vues in ((1, 15000), (3, 42000), (7, 95000), (30, 280000)):
            self.lancer(c, FausseSource({"alpha": [entree(1, vues, releve=j)]}))
        rs = Corpus(self.tmp).dates(str(VID + 1))
        self.assertEqual([r["vues"] for r in rs], [15000, 42000, 95000, 280000])
        self.assertEqual(rs[0]["releve_le"], "2026-11-02T12:00:00Z")
        self.assertEqual(corpus.ecart(rs[0], rs[1]), (27000, 2.0, True))
        _, t = self.cli("evolution", str(VID + 1))
        for x in ("J+1 ", "J+3 ", "J+7 ", "J+30 ", "280 000"):
            self.assertIn(x, t)

    def test_ajout_seulement(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1, releve=1)]}))
        f = self.tmp / "corpus" / "releves" / "@alpha.csv"
        avant = f.read_bytes()
        self.lancer(c, FausseSource({"alpha": [entree(1, 5000, releve=2)]}))
        self.assertTrue(f.read_bytes().startswith(avant))

    def test_comparer_deux_dates(self):
        c = self.ouvrir("alpha")
        for j, vues in ((10, 1000), (20, 3000), (30, 9000)):
            self.lancer(c, FausseSource({"alpha": [entree(1, vues, releve=j)]}))
        ps, sans = corpus.paires(c, "alpha", "2026-11-11", "2026-11-21")
        self.assertEqual([(a["vues"], b["vues"]) for _, a, b in ps], [(1000, 3000)])
        self.assertEqual(corpus.paires(c, "alpha", "2026-11-11", "2026-11-16"), ([], 1))  # pas de relevé ce jour-là : rien d'inventé

    def test_arrondi_de_tiktok(self):
        a, b = ({"vues": v, "releve_le": f"2026-11-0{i}T00:00:00Z"} for i, v in ((1, 2_600_000), (2, 2_700_000)))
        self.assertFalse(corpus.ecart(a, b)[2])
        self.assertEqual(corpus.fiabilite({"vues": 2_600_000}, "x"), "arrondie")
        self.assertEqual(corpus.fiabilite({"vues": 9118}, "x"), "exacte")

    def test_ligne_tronquee_toleree(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1, releve=1)]}))
        f = self.tmp / "corpus" / "releves" / "@alpha.csv"
        with open(f, "a", encoding="utf-8") as h:
            h.write(f"{VID + 1};2026-11-0")
        d = Corpus(self.tmp)
        self.assertEqual(len(d.alertes), 1)
        self.lancer(d, FausseSource({"alpha": [entree(1, 7000, releve=2)]}))
        self.assertEqual([r["vues"] for r in Corpus(self.tmp).releves[str(VID + 1)]], [1000, 7000])


class Reprise(Base):
    def test_coupure_brutale_puis_reprise(self):
        """Ctrl+C au milieu du 2e compte : le 1er est fini, le reçu du 2e est gardé, le 3e reste à traiter."""
        c = self.ouvrir("alpha", "beta", "gamma")
        s = FausseSource({"alpha": [entree(1)], "gamma": [entree(9, compte="gamma")],
                          "beta": [[entree(2, compte="beta"), KeyboardInterrupt()],
                                   [entree(2, compte="beta"), entree(3, compte="beta")]]})
        with self.assertRaises(KeyboardInterrupt):
            self.lancer(c, s)
        d = Corpus(self.tmp)
        self.assertEqual(set(d.videos), {str(VID + 1), str(VID + 2)})
        self.assertEqual([d.etats[f"inventaire:{x}"]["statut"] for x in ("alpha", "beta", "gamma")],
                         ["termine", "a_reessayer", "a_traiter"])
        s.appels.clear()
        self.lancer(d, s, d.a_reprendre())
        self.assertEqual(s.appels, ["beta", "gamma"])  # alpha n'est pas refait
        self.assertEqual(len(Corpus(self.tmp).videos), 4)
        self.assertEqual(len(d.releves[str(VID + 2)]), 1)  # même relevé : pas répété

    def test_processus_tue(self):
        c = self.ouvrir("alpha")
        c.etat("inventaire:alpha", "en_cours")
        self.assertEqual(Corpus(self.tmp).a_reprendre(), ["inventaire:alpha"])

    def test_relancer_seulement_les_echecs(self):
        c = self.ouvrir("alpha")
        for op, st in (("video:1", "a_traiter"), ("video:2", "a_reessayer"), ("video:3", "echec_definitif"), ("video:4", "termine")):
            c.etat(op, st)
        self.assertEqual(c.a_reprendre(echecs=True), ["video:2"])
        self.assertEqual(c.a_reprendre(echecs=True, definitifs=True), ["video:2", "video:3"])
        self.assertEqual(c.a_reprendre(), ["video:1", "video:2"])

    def test_actualiser_saute_ce_qui_est_frais(self):
        self.ouvrir("alpha", "beta")
        s = FausseSource({"alpha": [entree(1)], "beta": [entree(2, compte="beta")]})
        self.cli("actualiser", "alpha", source=s)
        s.appels.clear()
        self.cli("actualiser", source=s)
        self.assertEqual(s.appels, ["beta"])


class Erreurs(Base):
    def test_une_video_en_erreur_n_arrete_pas_les_autres(self):
        ids = [str(VID + i) for i in (1, 2, 3)]
        for i in ids:
            self.meta(i, compte="alpha", url=f"https://www.tiktok.com/@alpha/video/{i}")
        c = self.ouvrir()
        c.importer()
        s = FausseSource(videos={ids[0]: entree(1), ids[1]: ErreurRecup("This post has been removed", "definitive"), ids[2]: entree(3)})
        b = self.lancer(c, s, [f"video:{i}" for i in ids])
        self.assertEqual((b["termine"], b["echec_definitif"]), (2, 1))
        self.assertEqual(c.recuperation(ids[1])[0], "erreur")
        self.assertIsNone(c.dernier(ids[1]))  # une erreur ne crée aucun chiffre
        self.assertIn("removed", (self.tmp / "corpus" / "journal.jsonl").read_text(encoding="utf-8"))

    def test_entree_illisible_isolee(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(1), {"_illisible": "<html>"}, {"id": None}, entree(2)]}))
        self.assertEqual(len(c.videos), 2)
        self.assertEqual(c.etats["inventaire:alpha"]["statut"], "termine")

    def test_temporaire_reessaye_puis_reussit(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [[ErreurRecup("HTTP Error 429")], [entree(1)]]}))
        self.assertEqual(c.etats["inventaire:alpha"]["statut"], "termine")
        self.assertEqual(self.pauses[0], corpus.ATTENTES[0])

    def test_temporaire_jamais_definitif(self):
        c = self.ouvrir("alpha")
        for _ in range(5):
            self.lancer(c, FausseSource({"alpha": [ErreurRecup("timed out")]}))
        self.assertEqual(c.etats["inventaire:alpha"]["statut"], "a_reessayer")

    def test_ambigu_definitif_apres_trois_passages(self):
        c = self.ouvrir("alpha")
        vus = []
        for _ in range(3):
            self.lancer(c, FausseSource({"alpha": [ErreurRecup("Your IP address is blocked", "ambigue")]}))
            vus.append(c.etats["inventaire:alpha"]["statut"])
        self.assertEqual(vus, ["a_reessayer", "a_reessayer", "echec_definitif"])

    def test_coupe_circuit(self):
        c = self.ouvrir(*[f"c{i}" for i in range(8)])
        s = FausseSource({f"c{i}": [ErreurRecup("blocked", "ambigue")] for i in range(8)})
        b = self.lancer(c, s)
        self.assertEqual((len(s.appels), b["reportees"]), (corpus.COUPE_CIRCUIT, 3))
        self.assertEqual(c.etats["inventaire:c7"]["statut"], "a_traiter")

    def test_nature_des_messages_reels(self):
        for msg, n in (("Unable to extract secondary user ID. If you…", "ambigue"),
                       ("Your IP address is blocked from accessing this post", "ambigue"),
                       ("This user's account is private. Log into an account that has access", "definitive"),
                       ("HTTP Error 429: Too Many Requests", "temporaire"), ("Read timed out", "temporaire")):
            self.assertEqual(corpus.nature_erreur(msg), n, msg)


class Classement(Base):
    def remplir(self, vues, compte="alpha", base=0, **k):
        c = self.ouvrir(compte)
        self.lancer(c, FausseSource({compte: [entree(base + i, v, publie=i * 0.5, compte=compte, **k) for i, v in enumerate(vues)]}),
                    [f"inventaire:{compte}"])
        return c

    def cat(self, c, compte, i):
        return c.classer(compte)[str(VID + i)]["categorie"]

    def test_relatif_au_compte(self):
        """Les mêmes 50 000 vues : faible sur un gros compte, forte sur un petit."""
        gros = [1_000_000 + 10_000 * i for i in range(12)] + [50_000]
        petit = [1_000 + 10 * i for i in range(12)] + [50_000]
        self.remplir(gros, "gros")
        c = self.remplir(petit, "petit", base=100)
        self.assertEqual(self.cat(c, "gros", 12), "faible")
        self.assertEqual(self.cat(c, "petit", 112), "forte")
        self.assertEqual(self.cat(c, "petit", 106), "intermediaire")

    def test_trop_recente_non_evaluable(self):
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(i, 1000 + i, publie=i * 0.5) for i in range(12)] + [entree(50, 3, publie=27)]}))
        r = c.classer("alpha")[str(VID + 50)]
        self.assertEqual(r["categorie"], "non_evaluable")
        self.assertIn("trop récente", r["raison"])

    def test_donnees_insuffisantes(self):
        c = self.remplir([1000, 5, 90000])
        self.assertEqual({r["categorie"] for r in c.classer("alpha").values()}, {"non_evaluable"})
        c = self.remplir([1000 + i for i in range(12)], "beta", base=100, view_count=None)
        self.assertEqual({r["raison"] for r in c.classer("beta").values()}, {"vues : indisponible"})

    def test_periode_comparable(self):
        """Une vidéo publiée 200 jours avant les autres n'a pas de comparables."""
        c = self.ouvrir("alpha")
        self.lancer(c, FausseSource({"alpha": [entree(i, 1000 + i, publie=i * 0.5) for i in range(12)] + [entree(60, 9, publie=-200)]}))
        self.assertIn("comparable", c.classer("alpha")[str(VID + 60)]["raison"])

    def test_duree_prise_en_compte(self):
        c = self.ouvrir("alpha")
        courtes = [entree(i, 1000 + i, publie=i * 0.5) for i in range(12)]
        longues = [entree(20 + i, 90_000 + i, publie=i * 0.5, duration=400) for i in range(12)]
        self.lancer(c, FausseSource({"alpha": courtes + longues}))
        r = c.classer("alpha")[str(VID + 6)]
        self.assertTrue(r["duree_prise_en_compte"])
        self.assertEqual(r["categorie"], "intermediaire")  # comparée aux courtes, pas aux longues

    def test_methodes_et_seuils(self):
        c = self.remplir([1000 + 10 * i for i in range(12)] + [1600])
        i = str(VID + 12)
        self.assertEqual(c.classer("alpha", methode="rang")[i]["categorie"], "forte")
        self.assertEqual(c.classer("alpha", methode="mediane")[i]["categorie"], "intermediaire")
        self.assertEqual(c.classer("alpha", methode="mediane", haut=1.3)[i]["categorie"], "forte")

    def test_vues_toutes_identiques(self):
        c = self.remplir([500] * 12)
        self.assertEqual({r["categorie"] for r in c.classer("alpha").values()}, {"intermediaire"})
        self.assertEqual({r["categorie"] for r in c.classer("alpha", methode="ecart").values()}, {"non_evaluable"})

    def test_echantillon_equilibre(self):
        vues = [100, 110, 120, 130, 1000, 1010, 1020, 1030, 1040, 9000, 9100, 9200, 9300]
        self.remplir(vues, "alpha")
        c = self.remplir([v * 50 for v in vues], "beta", base=100)
        e = c.echantillon(taille=12)
        self.assertEqual(e["obtenu"], 12)
        self.assertEqual(len({v["id"] for v in e["videos"]}), 12)
        for cpt in ("alpha", "beta"):
            cats = [v["categorie"] for v in e["videos"] if v["compte"] == cpt]
            self.assertEqual({k: cats.count(k) for k in set(cats)}, {"forte": 2, "intermediaire": 2, "faible": 2})
        self.assertEqual([v["id"] for v in e["videos"]], [v["id"] for v in c.echantillon(taille=12)["videos"]])  # reproductible
        self.assertLess(c.echantillon(taille=300)["obtenu"], 300)  # jamais complété de force

    def test_echantillon_fige_et_liens(self):
        self.remplir([100, 110, 120, 130, 1000, 1010, 1020, 1030, 1040, 9000, 9100, 9200, 9300])
        self.assertEqual(self.cli("echantillon", "--taille", "3", "--nom", "pilote")[0], 0)
        with self.assertRaises(SystemExit):
            self.cli("echantillon", "--taille", "3", "--nom", "pilote")
        liens = self.cli("liens", "pilote")[1].split()
        self.assertEqual(len(liens), 3)
        d = self.meta(liens[0].rsplit("/", 1)[-1])
        (d / "brut.json").write_text("{}", encoding="utf-8")
        self.assertEqual(len(self.cli("liens", "pilote")[1].split()), 2)  # déjà analysée : pas retéléchargée


class AnciennesDonnees(Base):
    def test_import_date_inconnue_jamais_devinee(self):
        self.meta(VID + 1, compte="alpha", vues=2_600_000, likes=0, date="20261112", duree=104.0)
        c = self.ouvrir()
        c.importer()
        d = Corpus(self.tmp)
        r = d.releves[str(VID + 1)][0]
        self.assertIsNone(r["releve_le"])
        self.assertEqual((r["fiabilite"], r["likes"], r["favoris"]), ("non_datee", 0, None))
        self.assertIsNone(d.dernier(str(VID + 1)))
        self.assertEqual(d.classer("alpha")[str(VID + 1)]["raison"], "aucun relevé daté")

    def test_import_rejouable(self):
        self.meta(VID + 1, compte="alpha", vues=10)
        c = self.ouvrir()
        c.importer()
        c = Corpus(self.tmp)
        c.importer()
        self.assertEqual((len(c.videos), len(c.releves[str(VID + 1)])), (1, 1))

    def test_analyse_future_datee(self):
        self.meta(VID + 1, compte="alpha", vues=10, releve_le="2026-12-03T10:00:00Z")
        c = self.ouvrir()
        c.importer()
        self.assertEqual(c.dernier(str(VID + 1))["vues"], 10)

    def test_approximation_de_l_utilisateur(self):
        self.meta(VID + 1, compte=None, vues=200000, vues_source="approximation donnée par l'utilisateur")
        c = self.ouvrir()
        c.importer()
        self.assertEqual(c.ou[str(VID + 1)], corpus.SANS_COMPTE)
        self.assertEqual(c.releves[str(VID + 1)][0]["fiabilite"], "approximative")

    def test_compte_decouvert_sans_doublon(self):
        self.meta(VID + 1, compte=None, vues=200000, url=f"https://www.tiktok.com/video/{VID + 1}")
        c = self.ouvrir()
        c.importer()
        self.lancer(c, FausseSource(videos={str(VID + 1): entree(1)}), [f"video:{VID + 1}"])
        d = Corpus(self.tmp)
        self.assertEqual((len(d.videos), d.ou[str(VID + 1)], d.alertes), (1, "alpha", []))

    def test_inventaire_apres_import_puis_import(self):
        """La date précise de l'inventaire n'est pas dégradée par l'ancienne fiche (jour seulement)."""
        self.meta(VID + 1, compte="alpha", vues=10, date="20261101", duree=61.3, description="ancienne")
        c = self.ouvrir()
        c.importer()
        self.lancer(c, FausseSource({"alpha": [entree(1)]}))
        c.importer()
        v = Corpus(self.tmp).videos[str(VID + 1)]
        self.assertEqual((v["publie_le"], v["publie_precision"], v["description"]), ("2026-11-01T12:00:00Z", "seconde", "vidéo 1"))

    def test_statut_local(self):
        d = self.meta(VID + 1)
        c = self.ouvrir()
        self.assertEqual(c.statut_local(str(VID + 1)), {"analyse": "métadonnées", "video_locale": False})
        (d / "brut.json").write_text("{}", encoding="utf-8")
        (d / "mecaniques.json").write_text("{}", encoding="utf-8")
        v = self.tmp / "sources" / "videos" / str(VID + 1)
        v.mkdir(parents=True)
        (v / "x.mp4").write_bytes(b"")
        self.assertEqual(c.statut_local(str(VID + 1)), {"analyse": "codée", "video_locale": True})

    def test_vraies_analyses_lues_sans_etre_modifiees(self):
        shutil.copytree(RACINE / "analyses", self.tmp / "analyses", ignore=shutil.ignore_patterns("*.jpg"))
        avant = {f: f.read_bytes() for f in (self.tmp / "analyses").rglob("*") if f.is_file()}
        c = self.ouvrir()
        c.importer()
        self.assertEqual(len(c.videos), len(list((RACINE / "analyses").glob("*/meta.json"))))
        self.assertEqual(avant, {f: f.read_bytes() for f in (self.tmp / "analyses").rglob("*") if f.is_file()})

    def test_bibliotheque_des_mecaniques_intacte(self):
        registre, reg = mecaniques.charger_registre()
        erreurs, _ = mecaniques.verifier(registre, reg, mecaniques.charger_corpus())
        self.assertEqual(erreurs, [])


class Commande(Base):
    def test_toutes_les_vues(self):
        self.cli("ajouter", "@alpha", "--niche", "fruits")
        s = FausseSource({"alpha": [entree(i, 1000 + i * 100, publie=i * 0.5) for i in range(14)] + [entree(40, save_count=None)]})
        self.assertEqual(self.cli("actualiser", "--niche", "fruits", "--pause", "0", source=s)[0], 0)
        for args, attendu in ((["etat"], "15 vidéos"), (["stats", "alpha"], "favoris"), (["sans-donnees"], "favoris indisponible"),
                              (["classer", "--detail"], "Total"), (["comparer", "alpha"], "0 vidéo(s) comparables"),
                              (["journal"], ""), (["reprendre"], "Rien à faire")):
            code, t = self.cli(*args)
            self.assertEqual(code, 0, args)
            self.assertIn(attendu, t)


if __name__ == "__main__":
    unittest.main()
