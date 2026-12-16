#!/usr/bin/env python3
"""Controlli statici del catalogo (solo libreria standard).

Il repo ha due famiglie di skill:
- skill NIS2 (nis2-*), ciascuna con il proprio validatore `scripts/validate_<nome>.py` e le sezioni del loro
  template (Obiettivo, Input, Procedura, Output, Stati e esiti, Limiti, Fonti ufficiali, con le varianti ammesse);
- skill metodologiche, elencate in `methodology-contracts.json` e validate da `scripts/validate_methodology.py`,
  con le sezioni del modello pilota (Obiettivo, Input, Procedura, Stati ed esiti, Domande, Richieste fuori ambito,
  Output, Limiti, Rinvii, Fonti ufficiali), SKILL.md breve ed esempi PARZIALE e COMPLETO.

Per entrambe verifica: frontmatter (name = cartella, description non vuota), sezioni minime, link relativi esistenti
(SKILL.md e README), fonti ufficiali (URL nella sezione «Fonti ufficiali»), validatore presente, casi di prova
(10 righe a 4 colonne con la riga «Stato:») e coerenza fra cartelle, README e contratto.
Non valida la correttezza normativa o metodologica né il comportamento agentico delle skill.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "methodology-contracts.json"
# Skill NIS2: ogni voce elenca le intestazioni accettate (il repo usa due varianti di template).
REQUIRED = (
    ("Competenza e criterio di attivazione", "Obiettivo"),
    ("Input necessari", "Input"),
    ("Metodo", "Procedura"),
    ("Output atteso", "Output"),
    ("Stati e esiti", "Stati e esiti"),
    ("Limiti e sicurezza", "Limiti"),
    ("Fonti ufficiali di partenza", "Fonti ufficiali"),
)
# Skill metodologiche: sezioni del modello pilota, comuni ai repo metodologici.
REQUIRED_METHODOLOGY = ("Obiettivo", "Input", "Procedura", "Stati ed esiti", "Domande", "Richieste fuori ambito",
                        "Output", "Limiti", "Rinvii", "Fonti ufficiali")
METHODOLOGY_EXAMPLES = ("example.json", "example-complete.json")
METHODOLOGY_MAX_LINES = 70
CASES_HEADER = "| # | Scenario | Messaggio | Atteso |"
CASES_HEADER_RE = re.compile(r"^\| # \| Scenario \| [^|]+ \| Atteso \|$", re.M)  # NIS2: «Messaggio utente (inventato)»


def skills():
    return sorted(p for p in ROOT.glob("*/SKILL.md"))


def load_contracts():
    """Skill del contratto metodologico ({} se il file manca); ValueError se è illeggibile."""
    if not CONTRACTS.exists():
        return {}
    try:
        data = json.loads(CONTRACTS.read_text(encoding="utf-8"))
        return dict(data["skills"])
    except (ValueError, KeyError, TypeError) as e:
        raise ValueError(f"methodology-contracts.json illeggibile: {e}") from e


def section(text, names):
    """Testo della prima sezione «## nome» trovata (fino alla successiva «## »), o None."""
    for name in names:
        m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        if m:
            return m.group(1)
    return None


def relative_links(text):
    return re.findall(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)", text)


def check_skill(path, contracts=None):
    """Controlli sul testo di SKILL.md, secondo la famiglia (metodologica se la skill è nel contratto)."""
    contracts = load_contracts() if contracts is None else contracts
    name = path.parent.name
    methodology = name in contracts
    errs = []
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
    if not m:
        return [f"{name}: frontmatter assente o malformato"]
    if m.group(1).strip() != name:
        errs.append(f"{name}: name '{m.group(1)}' diverso dalla cartella")
    if len(m.group(2).strip()) < 20:
        errs.append(f"{name}: description troppo breve")
    if methodology:
        for s in REQUIRED_METHODOLOGY:
            if f"## {s}\n" not in text:
                errs.append(f"{name}: sezione mancante '{s}' (modello pilota delle skill metodologiche)")
        if len(text.splitlines()) > METHODOLOGY_MAX_LINES:
            errs.append(f"{name}: SKILL.md oltre {METHODOLOGY_MAX_LINES} righe")
    else:
        for options in REQUIRED:
            if not any(f"## {o}\n" in text for o in options):
                errs.append(f"{name}: sezione mancante '{options[0]}' (o '{options[1]}')")
    for link in relative_links(text):
        if not (path.parent / link.split("#")[0]).exists():
            errs.append(f"{name}: link relativo rotto '{link}'")
    fonti = section(text, REQUIRED[-1])
    if fonti is not None and not re.search(r"https?://", fonti):
        errs.append(f"{name}: nessuna fonte ufficiale (URL) nella sezione Fonti ufficiali")
    return errs


def check_cases(path, strict_header=True):
    """Casi di prova: riga «Stato:», intestazione a 4 colonne, 10 casi con 4 colonne compilate."""
    name = path.parents[1].name
    if not path.exists():
        return [f"{name}: references/test-cases.md mancante"]
    text = path.read_text(encoding="utf-8")
    errs = []
    if not re.search(r"^(\*\*)?Stato:", text, re.M):
        errs.append(f"{name}: test-cases.md senza la riga «Stato: …»")
    if strict_header and CASES_HEADER not in text:
        errs.append(f"{name}: test-cases.md senza l'intestazione {CASES_HEADER}")
    elif not strict_header and not CASES_HEADER_RE.search(text):
        errs.append(f"{name}: test-cases.md senza l'intestazione | # | Scenario | … | Atteso |")
    rows = [line for line in text.splitlines() if re.match(r"^\| \d+ \|", line)]
    if len(rows) != 10:
        errs.append(f"{name}: test-cases.md deve avere 10 casi (trovati {len(rows)})")
    for line in rows:
        cells = re.split(r"(?<!\\)\|", line)[1:-1]
        if len(cells) != 4 or not all(c.strip() for c in cells):
            errs.append(f"{name}: caso '{line[:12]}…' non ha 4 colonne compilate")
    return errs


def check_assets(path, contracts=None):
    """Validatore, esempi e casi di prova della skill, secondo la famiglia."""
    contracts = load_contracts() if contracts is None else contracts
    name = path.parent.name
    refs = path.parent / "references"
    errs = []
    if name in contracts:
        if not (ROOT / "scripts" / "validate_methodology.py").exists():
            errs.append(f"{name}: scripts/validate_methodology.py mancante")
        for ex in METHODOLOGY_EXAMPLES:
            if not (refs / ex).exists():
                errs.append(f"{name}: references/{ex} mancante")
        errs += check_cases(refs / "test-cases.md", strict_header=True)
    else:
        validator = ROOT / "scripts" / f"validate_{name.replace('-', '_')}.py"
        if not validator.exists():
            errs.append(f"{name}: validatore {validator.relative_to(ROOT)} mancante")
        if not list(refs.glob("example*.json")):
            errs.append(f"{name}: nessun esempio references/example*.json")
        errs += check_cases(refs / "test-cases.md", strict_header=False)
    return errs


def check_readme(names, contracts=None):
    contracts = load_contracts() if contracts is None else contracts
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    linked = set(re.findall(r"\(([^/)]+)/SKILL\.md\)", readme))
    errs = [f"README: skill non elencata '{n}'" for n in sorted(set(names) - linked)]
    errs += [f"README: link a skill inesistente '{n}'" for n in sorted(linked - set(names))]
    errs += [f"methodology-contracts.json: skill senza cartella '{n}'" for n in sorted(set(contracts) - set(names))]
    m = re.search(r"Catalogo di (\d+) skill", readme)
    if not m:
        errs.append("README: manca la dichiarazione «Catalogo di N skill»")
    elif int(m.group(1)) != len(names):
        errs.append(f"README: dichiara {m.group(1)} skill, trovate {len(names)}")
    for link in relative_links(readme):
        if not (ROOT / link.split("#")[0]).exists():
            errs.append(f"README: link relativo rotto '{link}'")
    return errs


def main():
    try:
        contracts = load_contracts()
    except ValueError as e:
        print(f"ERRORE {e}")
        return 1
    files = skills()
    errs = [e for f in files for e in check_skill(f, contracts) + check_assets(f, contracts)]
    errs += check_readme([f.parent.name for f in files], contracts)
    for e in errs:
        print("ERRORE", e)
    methodology = sum(f.parent.name in contracts for f in files)
    print(f"{len(files)} skill controllate ({len(files) - methodology} NIS2, {methodology} metodologiche), {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
