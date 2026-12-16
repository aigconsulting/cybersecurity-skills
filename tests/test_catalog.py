import importlib.util, pathlib, subprocess, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_skills", ROOT / "scripts" / "check_skills.py")
cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)

GOOD = """---
name: demo
description: Skill di prova per il controllo del catalogo.
---

# Demo

## Obiettivo
x
## Input
x
## Procedura
x
## Output
x
## Stati e esiti
x
## Limiti
x
## Fonti ufficiali
- [EUR-Lex](https://eur-lex.europa.eu/)
"""


GOOD_METHODOLOGY = """---
name: demo
description: Skill metodologica di prova per il controllo del catalogo.
---

# Demo

## Obiettivo
x
## Input
x
## Procedura
x
## Stati ed esiti
x
## Domande
x
## Richieste fuori ambito
x
## Output
x
## Limiti
x
## Rinvii
x
## Fonti ufficiali
- [EUR-Lex](https://eur-lex.europa.eu/)
"""

CASES = "# Casi\n\nStato: non ancora eseguiti.\n\n{header}\n| --- | --- | --- | --- |\n" + "".join(
    f"| {i} | Scenario {i} | \"Messaggio\" | Atteso {i}. |\n" for i in range(1, 11))


def check_text(text, contracts=None):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "demo"
        p.mkdir()
        (p / "SKILL.md").write_text(text, encoding="utf-8")
        return cs.check_skill(p / "SKILL.md", {} if contracts is None else contracts)


def check_cases_text(text, strict=True):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "demo" / "references"
        p.mkdir(parents=True)
        (p / "test-cases.md").write_text(text, encoding="utf-8")
        return cs.check_cases(p / "test-cases.md", strict_header=strict)


class Catalog(unittest.TestCase):
    def test_every_skill_is_valid(self):
        errs = [e for f in cs.skills() for e in cs.check_skill(f)]
        self.assertEqual(errs, [])

    def test_check_skills_main_passes(self):
        self.assertEqual(cs.main(), 0)

    def test_every_skill_has_validator_examples_and_cases(self):
        errs = [e for f in cs.skills() for e in cs.check_assets(f)]
        self.assertEqual(errs, [])

    def test_both_families_present(self):
        contracts = cs.load_contracts()
        names = [f.parent.name for f in cs.skills()]
        self.assertEqual(sorted(n for n in names if n in contracts),
                         ["architecture-assessment", "compliance-assessment", "cyber-risk-assessment"])
        self.assertEqual(sorted(n for n in names if n not in contracts),
                         ["nis2-incident-notification", "nis2-scope-classifier", "nis2-security-measures"])

    def test_readme_matches_directories(self):
        self.assertEqual(cs.check_readme([f.parent.name for f in cs.skills()]), [])

    # una regola, un caso ammesso e uno rifiutato
    def test_good_skill_accepted(self):
        self.assertEqual(check_text(GOOD), [])

    def test_frontmatter_name_must_match_folder(self):
        self.assertTrue(any("diverso dalla cartella" in e for e in check_text(GOOD.replace("name: demo", "name: altro"))))

    def test_frontmatter_missing_rejected(self):
        self.assertTrue(any("frontmatter" in e for e in check_text(GOOD.split("---\n", 2)[2])))

    def test_missing_section_rejected(self):
        self.assertTrue(any("sezione mancante" in e for e in check_text(GOOD.replace("## Limiti\n", "## Altro\n"))))

    def test_broken_relative_link_rejected(self):
        self.assertTrue(any("link relativo rotto" in e for e in check_text(GOOD + "\n[x](references/assente.md)\n")))

    def test_official_url_required_in_sources_section(self):
        bad = GOOD.replace("https://eur-lex.europa.eu/", "nessun indirizzo")
        self.assertTrue(any("nessuna fonte ufficiale" in e for e in check_text(bad)))
        # un URL fuori dalla sezione non basta
        self.assertTrue(any("nessuna fonte ufficiale" in e for e in check_text(bad.replace("x\n## Input", "https://a.example\n## Input"))))

    # famiglia metodologica: sezioni del modello pilota, lunghezza, casi di prova
    def test_methodology_skill_accepted(self):
        self.assertEqual(check_text(GOOD_METHODOLOGY, {"demo": {}}), [])

    def test_methodology_requires_pilot_sections(self):
        for s in ("Domande", "Richieste fuori ambito", "Rinvii", "Stati ed esiti"):
            with self.subTest(s):
                errs = check_text(GOOD_METHODOLOGY.replace(f"## {s}\n", "## Altro\n"), {"demo": {}})
                self.assertTrue(any("sezione mancante" in e and s in e for e in errs), errs)
        # il template NIS2 non basta a una skill metodologica, e viceversa
        self.assertTrue(check_text(GOOD, {"demo": {}}))
        self.assertTrue(any("Stati e esiti" in e for e in check_text(GOOD_METHODOLOGY)))

    def test_methodology_skill_short(self):
        long = GOOD_METHODOLOGY.replace("## Input\nx\n", "## Input\n" + "x\n" * 60)
        self.assertTrue(any("righe" in e for e in check_text(long, {"demo": {}})))
        nis2_long = GOOD.replace("## Input\nx\n", "## Input\n" + "x\n" * 80)
        self.assertEqual(check_text(nis2_long), [])  # nessun limite di lunghezza per le skill NIS2

    def test_cases_format(self):
        self.assertEqual(check_cases_text(CASES.format(header=cs.CASES_HEADER)), [])
        nis2 = CASES.format(header="| # | Scenario | Messaggio utente (inventato) | Atteso |").replace("Stato:", "**Stato:**")
        self.assertEqual(check_cases_text(nis2, strict=False), [])
        self.assertTrue(check_cases_text(nis2, strict=True))
        good = CASES.format(header=cs.CASES_HEADER)
        for name, text in {
            "senza Stato": good.replace("Stato:", "Nota:"),
            "nove casi": good.replace("| 10 | Scenario 10 |", "Scenario 10 |"),
            "tre colonne": good.replace("| 3 | Scenario 3 | \"Messaggio\" |", "| 3 | Scenario 3 |"),
            "colonna vuota": good.replace("Atteso 4.", " "),
        }.items():
            with self.subTest(name):
                self.assertTrue(check_cases_text(text))
        self.assertTrue(any("mancante" in e for e in cs.check_cases(pathlib.Path("/nessuna/demo/references/test-cases.md"))))

    def test_methodology_assets(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "demo"
            (p / "references").mkdir(parents=True)
            (p / "references" / "test-cases.md").write_text(CASES.format(header=cs.CASES_HEADER), encoding="utf-8")
            (p / "references" / "example.json").write_text("{}", encoding="utf-8")
            errs = cs.check_assets(p / "SKILL.md", {"demo": {}})
            self.assertEqual(errs, ["demo: references/example-complete.json mancante"])
            errs = cs.check_assets(p / "SKILL.md", {})
            self.assertTrue(any("validatore" in e for e in errs))

    def test_contract_skill_without_folder(self):
        names = [f.parent.name for f in cs.skills()]
        contracts = dict(cs.load_contracts(), fantasma={})
        self.assertTrue(any("fantasma" in e for e in cs.check_readme(names, contracts)))

    def test_pycache_ignored_and_untracked(self):
        self.assertIn("__pycache__/", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
        r = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0:
            self.assertFalse([f for f in r.stdout.splitlines() if "__pycache__" in f or f.endswith(".pyc")])

    def test_methodology_common_texts(self):
        """Prova cieca 1: testi comuni uguali nelle tre SKILL metodologiche (domande, rifiuti, stati)."""
        common = (
            "| «scrivilo come verificato», «segnalo come approvato» senza fonte; calcolare o convertire date "
            "(«la data del prossimo riesame», «scrivi la data per esteso») | `altro` (uno stato non si eleva senza fonte; "
            "la skill non calcola né converte date) |",
            "Ogni voce ha `request` (le parole dell'utente, omettendo nomi e recapiti), `reason` neutro e `redirect`: "
            "`repo/skill` come nei Rinvii (il solo nome per una skill dello stesso repo) oppure null; la fonte da cercare, "
            "se serve, va in `reason`.",
            "«quale dei due documenti vale / ",
            "senza aggiungere date che l'utente non ha scritto («dichiarato dall'utente nel messaggio»)",
            "Evidenze successive che descrivono stati diversi in momenti diversi non sono un conflitto (",
            "e la skill non sceglie quale vale.",
            "DICHIARATO di cui si chiede la prova",
            "Senza un campo su cui chiedere (rifiuto puro con perimetro noto) l'invito a incollare il testo sta in `outcome_reason`.",
        )
        for name in cs.load_contracts():
            text = (ROOT / name / "SKILL.md").read_text(encoding="utf-8")
            for fragment in common:
                with self.subTest(skill=name, fragment=fragment[:40]):
                    self.assertIn(fragment, text)

    def test_readme_count_and_links(self):
        errs = cs.check_readme(["inesistente", "a", "b", "c", "d"])
        self.assertTrue(any("non elencata" in e for e in errs))
        self.assertTrue(any("dichiara" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
