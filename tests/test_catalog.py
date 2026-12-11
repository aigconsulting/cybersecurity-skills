import importlib.util, pathlib, tempfile, unittest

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


def check_text(text):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "demo"
        p.mkdir()
        (p / "SKILL.md").write_text(text, encoding="utf-8")
        return cs.check_skill(p / "SKILL.md")


class Catalog(unittest.TestCase):
    def test_every_skill_is_valid(self):
        errs = [e for f in cs.skills() for e in cs.check_skill(f)]
        self.assertEqual(errs, [])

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

    def test_readme_count_and_links(self):
        errs = cs.check_readme(["inesistente", "a", "b", "c", "d"])
        self.assertTrue(any("non elencata" in e for e in errs))
        self.assertTrue(any("dichiara" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
