"""Chantier 1 · audio Grok : structure des prompts vidéo (outils/bible.py prompt_grok) et contrôles de verifier.py.

Ces tests valident la STRUCTURE des prompts et les règles du studio, jamais la qualité réelle d'un clip Grok.
Lancer depuis la racine :  python3 -m unittest discover -s tests -v
"""
import contextlib
import copy
import io
import re
import unittest

from aide_v4 import en_v4, plan_simple
from test_controle import EPISODES_EXISTANTS, BaseProjet, bible, commun, doctor, niveaux, verifier

REGIS = {"id": "regis", "place": "gauche", "jeu": "furieux"}
SANDRINE = {"id": "sandrine", "place": "droite", "jeu": "digne"}
MATHIEU = {"id": "mathieu", "place": "centre", "jeu": "inquiet"}


def dl(t, qui, texte, **x):
    return dict({"t": t, "parle": qui, "emotion": "colère froide", "fonction": "attaque", "texte": texte}, **x)


class Prompt(BaseProjet):
    SOURCE = "la-meute-grise"

    def b(self):
        return bible.Bible(self.SOURCE)

    def test_un_locuteur(self):
        b = self.b()
        g = bible.prompt_grok(b, plan_simple(1, [REGIS, SANDRINE], [dl("0.5-2", "regis", "Pourquoi t'as fait ça ?")]))
        self.assertIn("Une seule voix audible : celle du lion à crinière dorée.", g)
        self.assertIn("« Pourquoi t'as fait ça ? »", g)
        self.assertIn("la louve grise à droite de l'image : silencieux, bouche fermée", g)
        self.assertIn("Pendant ce temps, la louve grise écoute, bouche fermée.", g)
        self.assertEqual(g.count("QUI PARLE"), 1)
        # la voix de la louve, qui ne parle pas ici, n'est pas donnée à Grok
        self.assertNotIn(b.persos["sandrine"]["voix"], g)
        self.assertIn(b.persos["regis"]["voix"], g)

    def test_deux_locuteurs_qui_se_repondent(self):
        g = bible.prompt_grok(self.b(), plan_simple(1, [REGIS, SANDRINE], [
            dl("0.4-2", "regis", "Pourquoi t'as fait ça ?"), dl("2.6-4.5", "sandrine", "Parce que tu m'as menti.")]))
        self.assertIn("2 voix seulement, chacune à son tour : le lion à crinière dorée, puis la louve grise", g)
        self.assertIn("Le lion à crinière dorée termine sa phrase avant la réplique suivante.", g)
        self.assertLess(g.index("Pourquoi t'as fait ça"), g.index("Parce que tu m'as menti"))
        self.assertIn("aucun chevauchement", g)
        self.assertEqual(g.count("QUI PARLE"), 2)

    def test_deux_repliques_du_meme_personnage(self):
        g = bible.prompt_grok(self.b(), plan_simple(1, [REGIS], [dl("0.4-1.6", "regis", "Dehors."), dl("2-3.5", "regis", "Toi et ton chiot.")]))
        self.assertEqual(g.count("QUI PARLE"), 1)
        self.assertIn("le lion à crinière dorée enchaîne", g)
        self.assertIn("Une seule voix audible", g)

    def test_plan_muet(self):
        g = bible.prompt_grok(self.b(), plan_simple(1, [REGIS], [], muet="la couronne tombe"))
        self.assertIn("Personne ne parle", g)
        self.assertNotIn("VOIX (", g)
        self.assertNotIn("QUI PARLE", g)

    def test_voix_hors_champ(self):
        g = bible.prompt_grok(self.b(), plan_simple(1, [SANDRINE], [dl("0.5-2", "regis", "Dehors.", hors_champ=True)]))
        self.assertIn("voix hors champ ; personne à l'image ne bouge les lèvres", g)
        self.assertNotIn("Aucune voix hors champ", g)

    def test_parole_retiree_des_actions(self):
        p = plan_simple(1, [REGIS], [dl("0.5-2", "regis", "Dehors.")])
        p["timeline"] = [{"t": "0-3", "action": "Il pose la couronne sur la table et parle, glacial"},
                         {"t": "3-6", "action": "Régis répond tout bas"}]
        g = bible.prompt_grok(self.b(), p)
        deroule = g.split("DÉROULÉ")[1].split("DIALOGUES")[0]
        self.assertIn("Il pose la couronne sur la table, glacial.", deroule)
        self.assertNotRegex(deroule, r"\b(parle|répond)\b")
        self.assertNotIn("Régis", deroule)  # action vide après retrait : pas d'événement fantôme

    def test_camera_sans_consigne_interne_ni_contradiction(self):
        g = bible.prompt_grok(self.b(), plan_simple(1, [REGIS], [], muet="x", camera="zoom_dramatique"))
        cam = next(x for x in g.splitlines() if x.startswith("Caméra"))
        self.assertNotIn("(", cam)
        self.assertNotIn("lent et continu", cam)

    def test_foule_sans_paroles_et_musique_non_contredite(self):
        b = self.b()
        p = plan_simple(1, [REGIS], [], muet="x", son="foule joyeuse, musique de fête lointaine")
        g = bible.prompt_grok(b, p)
        self.assertIn(bible.SANS_PAROLES, g)
        self.assertIn("Aucune autre musique", g)
        self.assertNotIn("Aucune musique.", g)
        self.assertEqual(bible.ambiance("pendule qui bat"), "pendule qui bat")

    def test_aide_de_prononciation_dans_le_prompt(self):
        g = bible.prompt_grok(self.b(), plan_simple(1, [REGIS], [dl("0.5-2", "regis", "Vortex a tout pris.", prononcer={"Vortex": "vor-tèx"})]))
        self.assertIn("« Vortex » se dit « vor-tèx »", g)

    def test_prenoms_absents_hors_repliques(self):
        """Grok ne connaît pas les prénoms : ils n'apparaissent que dans les répliques dites."""
        b = self.b()
        for p in self.ep["plans"]:
            g = bible.prompt_grok(b, p)
            hors_repliques = re.sub(r"« [^»]* »", "", g)
            for x in b.persos.values():
                if x.get("etiquette"):
                    self.assertNotRegex(hors_repliques, rf"\b{re.escape(x['nom'])}\b", f"plan {p['n']}")


class TousLesEpisodes(unittest.TestCase):
    def test_chaque_replique_existante_est_recopiee_mot_pour_mot(self):
        for projet, nom in EPISODES_EXISTANTS:
            b = bible.Bible(projet)
            ep = commun.lire_json(b.episodes / nom / "episode.json")
            for p in ep["plans"]:
                with self.subTest(projet=projet, ep=nom, plan=p["n"]):
                    g = bible.prompt_grok(b, p)
                    for d in commun.dialogues(p):
                        self.assertIn(f"« {d['texte']} »", g)
                    self.assertIn("RÈGLES AUDIO", g)
                    self.assertIn("RÈGLES IMAGE", g)
                    # aucun silencieux ne reçoit sa voix
                    parlent = {d["parle"] for d in commun.dialogues(p)}
                    for x in p["persos"]:
                        if x["id"] not in parlent and b.persos[x["id"]]["voix"] not in {b.persos[i]["voix"] for i in parlent}:
                            self.assertNotIn(b.persos[x["id"]]["voix"], g)


class Locuteurs(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_trois_locuteurs_signales_sans_bloquer_et_justifiables(self):
        ep = copy.deepcopy(self.ep)
        p = next(x for x in ep["plans"] if x["n"] == 12)  # louve, louveteau, ours à l'image
        p["dialogues"].append({"t": "7-8.5", "parle": "mathieu", "emotion": "ému", "fonction": "reaction", "texte": "Bravo, petit."})
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "locuteurs_clip"), ["À VOIR"])
        self.assertNotIn("locuteurs_clip", self.echecs(res))
        ep["choix_creatifs"] = dict(ep.get("choix_creatifs") or {}, locuteurs_clip="trois voix voulues pour le triomphe")
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "locuteurs_clip"), ["CHOIX"])

    def test_deux_locuteurs_ne_sont_pas_signales(self):
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "locuteurs_clip"), ["OK"])


    def test_deux_locuteurs_partout_sans_alerte_ni_decoupage(self):
        """Échange à deux dans un clip de 10 s (A, B, A, B) : aucun contrôle ni indice ne le signale, et rien ne le
        découpe (même nombre de plans, donc d'images et de clips)."""
        ep = en_v4(self.ep)
        p = next(x for x in ep["plans"] if x["n"] == 5)  # louve et lion, 10 s
        p["dialogues"] = [dl("0.3-1.8", "sandrine", "C'est ton fils."), dl("2.2-3.8", "regis", "Pas le mien."),
                          dl("4.4-6", "sandrine", "Regarde-le au moins."), dl("6.6-8.4", "regis", "Dehors, tous les deux.")]
        for x in p["timeline"]:
            x["action"] = bible.sans_parole(x["action"])
        nb_plans = len(ep["plans"])
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "locuteurs_clip"), ["OK"])
        self.assertNotIn("plus de 2", next(x["mesure"] for x in res if x["id"] == "lisible_grok"))
        self.assertFalse([r for r in doctor.risques_grok(bible.Bible(self.SOURCE), ep) if 5 in r["plans"] and "parlent" in r["constat"]])
        self.assertEqual(len(ep["plans"]), nb_plans)
        g = bible.prompt_grok(bible.Bible(self.SOURCE), p)
        self.assertIn("2 voix seulement", g)
        self.assertEqual(g.count("QUI PARLE"), 4)

    def test_trois_locuteurs_signales_aussi_en_10_s_et_par_le_doctor(self):
        ep = copy.deepcopy(self.ep)
        p = next(x for x in ep["plans"] if x["n"] == 12)
        p["dialogues"].append({"t": "7-8.5", "parle": "mathieu", "emotion": "ému", "fonction": "reaction", "texte": "Bravo, petit."})
        self.assertEqual(p["duree"], 10)
        risques = doctor.risques_grok(bible.Bible(self.SOURCE), ep)
        self.assertTrue([r for r in risques if r["plans"] == [12] and "3 personnes parlent" in r["constat"]])


class VoixEtPrononciation(BaseProjet):
    SOURCE = "la-meute-grise"

    def test_voix_instable_signalee_en_controle_4_seulement(self):
        f = self.dossier / "personnages.json"
        pj = commun.lire_json(f)
        next(x for x in pj["personnages"] if x["id"] == "regis")["voix"] = "voix grave, qui devient aiguë quand il panique"
        commun.ecrire_json(f, pj)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "voix_stable"), [])  # épisode controle 2 : règle non appliquée
        self.ecrire(en_v4(self.ep))
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "voix_stable"), ["À VOIR"])

    def test_voix_stabilisees_du_projet(self):
        self.ecrire(en_v4(self.ep))
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "voix_stable"), ["OK"])

    def test_prononciation(self):
        r = commun.risques_prononciation("Il a 3 000 000 € et le PDG de Vortex fait un live, Régis.", ["Régis"])
        natures = {n for _, n, _ in r}
        self.assertEqual(natures, {"chiffre", "sigle", "anglicisme", "nom propre"})
        self.assertIn("trois millions", next(p for m, n, p in r if n == "chiffre"))
        self.assertEqual(commun.risques_prononciation("NON ! Lucas, reviens !", ["Lucas"]), [])
        self.assertEqual(commun.risques_prononciation("Vortex a tout pris.", [], {"Vortex": "vor-tèx"}), [])

    def test_nombres_en_lettres(self):
        for n, txt in {21: "vingt et un", 71: "soixante et onze", 80: "quatre-vingts", 91: "quatre-vingt-onze",
                       200: "deux cents", 201: "deux cent un", 1000: "mille", 80000: "quatre-vingt mille",
                       3000000: "trois millions", 2500: "deux mille cinq cents"}.items():
            self.assertEqual(commun.nombre_en_lettres(n), txt)

    def test_prononciation_ne_modifie_jamais_les_dialogues(self):
        """Les propositions (lettres, phonétique) restent des aides : episode.json, le prompt Grok et pack.json gardent
        la réplique telle qu'écrite par l'auteur, chiffres et sigles compris."""
        texte = "Le PDG de Vortex a versé 3 000 000 € en live."
        ep = en_v4(self.ep)
        ep["plans"][0]["dialogues"][0]["texte"] = texte
        ep["plans"][0]["dialogues"][0]["prononcer"] = {"Vortex": "vor-tèx"}
        self.ecrire(ep)
        avant = self.f_ep.read_bytes()
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "prononcable"), ["À VOIR"])  # signalé…
        m = next(x["mesure"] for x in res if x["id"] == "prononcable")
        self.assertIn("trois millions", m)                          # … avec une proposition…
        self.assertEqual(self.f_ep.read_bytes(), avant)             # … mais l'épisode n'est pas réécrit
        b = bible.Bible(self.SOURCE)
        g = bible.prompt_grok(b, ep["plans"][0])
        self.assertIn(f"« {texte} »", g)                            # réplique intacte dans le prompt
        self.assertIn("« Vortex » se dit « vor-tèx »", g)           # l'aide est à côté, entre parenthèses
        self.assertNotIn("trois millions", g)
        import pack
        with contextlib.redirect_stdout(io.StringIO()):
            _, pk = pack.construire(b, "ep001")
        self.assertEqual(pk["plans"][0]["dialogues"][0]["texte"], texte)

    def test_prononcable_et_parole_dans_actions_en_controle_4(self):
        ep = en_v4(self.ep)
        ep["plans"][0]["dialogues"][0]["texte"] = "Montre-moi mes 3 héritiers."
        ep["plans"][0]["timeline"][1]["action"] = "il se penche en avant et parle"
        self.ecrire(ep)
        res, _ = self.verifier()
        self.assertEqual(niveaux(res, "prononcable"), ["À VOIR"])
        self.assertEqual(niveaux(res, "parole_dans_actions"), ["À VOIR"])
        self.assertFalse(self.echecs(res))


if __name__ == "__main__":
    unittest.main()
