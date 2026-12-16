"""Test del validatore comune 1.1: esempi, contratto, regole comuni, tipi di regola, CLI.

Le regole comuni si provano sulle schede di cyber-risk-assessment (sono uguali per tutte le skill); gli esempi e i
campi originali di tutte e tre le skill metodologiche sono controllati in ExamplesTests. Le regole di dominio sono in
test_<skill>_rules.py.
"""
import copy
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_methodology.py"
spec = importlib.util.spec_from_file_location("validate_methodology", SCRIPT)
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)

CONTRACT_DOC = json.loads((ROOT / "methodology-contracts.json").read_text(encoding="utf-8"))
CONTRACTS = vm.load_contracts()
METHODOLOGY_SKILLS = ("cyber-risk-assessment", "architecture-assessment", "compliance-assessment")
ORIGINAL_FIELDS = {  # campi di dominio di Ivan, nell'ordine originale: nessuno rinominato né aggiunto
    "cyber-risk-assessment": ["scenario", "asset", "minaccia", "esposizione", "impatto", "controlli", "verifica_necessaria"],
    "architecture-assessment": ["componente", "relazione", "tipo_vista", "fonte", "limite", "verifica_necessaria"],
    "compliance-assessment": ["requisito", "fonte_normativa", "applicabilita", "evidenza", "limite", "verifica_necessaria"],
}
SKILL = "cyber-risk-assessment"
REFS = ROOT / SKILL / "references"


def load_example(skill, name):
    return json.loads((ROOT / skill / "references" / name).read_text(encoding="utf-8"))


PARTIAL = load_example(SKILL, "example.json")
COMPLETE = load_example(SKILL, "example-complete.json")
MSG = "Dichiarato dall'utente nel messaggio."
SRC = {"ref": "Procedura di prova, revisione 1 del 2026-10-01, estratto incollato", "date": "2026-10-01",
       "examined": True, "coverage": "extract"}
SRC2 = {"ref": "Verbale di prova del 2026-10-20, estratto incollato", "date": "2026-10-20",
        "examined": True, "coverage": "extract"}
TECH = {"ref": "Rapporto di scansione di prova emesso il 2026-10-05, estratto incollato", "date": "2026-10-05",
        "examined": True, "coverage": "extract"}
UNSEEN = {"ref": "Documento citato dall'utente, non fornito", "date": None, "examined": False, "coverage": "unseen"}


def entry(value, status, note=None, sources=()):
    sources = [dict(s) for s in sources]
    return {"value": value, "status": status, "note": note, "sources": sources,
            "examined": any(s["examined"] for s in sources)}


def V(value="Testo letto nella fonte esaminata.", src=SRC):
    return entry(value, "VERIFICATO", None, [src])


def P(value="Passo proposto dalla skill.", note="Proposta motivata."):
    return entry(value, "PROPOSTA", note)


def I(value="Scenario ipotizzato dalla skill.", note="Ipotesi della skill, non un evento accaduto."):
    return entry(value, "IPOTESI", note)


def M(note="Dato non fornito."):
    return entry(None, "MANCANTE", note)


def NA(note="Non pertinente secondo il messaggio dell'utente."):
    return entry(None, "NON_APPLICABILE", note)


def D(value="Valore dichiarato.", note=MSG):
    return entry(value, "DICHIARATO", note)


def doc(skill, rows, outcome="PARZIALE", reason="Restano lacune da colmare nella scheda.", scope="Perimetro di prova sintetico.",
        questions=(), refused=()):
    return {"version": "1.1", "skill": skill, "scope": scope, "outcome": outcome, "outcome_reason": reason,
            "rows": [{"id": f"R{i}", "data": d} for i, d in enumerate(rows, 1)],
            "questions": list(questions), "refused_requests": list(refused)}


def q(res, i="Q1", text="Puoi incollare il testo con la sua data?"):
    return {"id": i, "text": text, "resolves": res}


def refusal(category="attestazione-conformita", request="Dimmi se siamo conformi."):
    return {"request": request, "category": category, "reason": "La skill non attesta conformità.", "redirect": None}


def cr_row(**over):
    """Riga di cyber-risk-assessment valida e chiusa, con campi sostituibili."""
    data = {"scenario": I("Cifratura dei dati del gestionale da ransomware."), "asset": V("Gestionale contabile sul server della sede."),
            "minaccia": I("Allegato di posta malevolo.", "Minaccia ipotizzata dalla skill."),
            "esposizione": V("Il server non espone servizi verso internet.", TECH),
            "impatto": I("Indisponibilità della contabilità.", "Conseguenza ipotizzata, non valutata."),
            "controlli": V("Copie giornaliere conservate fuori sede.", SRC2), "verifica_necessaria": P()}
    data.update(over)
    return data


class Base(unittest.TestCase):
    skill = SKILL  # le classi delle regole di dominio lo sostituiscono con la propria skill

    def ok(self, d, skill=None, sp=None):
        skill = skill or self.skill
        errs = vm.validate(d, skill, sp or CONTRACTS[skill])
        self.assertEqual(errs, [], errs)

    def bad(self, d, fragment=None, skill=None, sp=None):
        skill = skill or self.skill
        errs = vm.validate(d, skill, sp or CONTRACTS[skill])
        self.assertTrue(errs, "mutazione accettata")
        if fragment:
            self.assertTrue(any(fragment in e for e in errs), f"'{fragment}' non in {errs}")
        return errs


class ExamplesTests(Base):
    def test_examples_valid(self):
        for skill in METHODOLOGY_SKILLS:
            with self.subTest(skill):
                partial, complete = load_example(skill, "example.json"), load_example(skill, "example-complete.json")
                self.ok(partial, skill)
                self.ok(complete, skill)
                self.assertEqual(partial["outcome"], "PARZIALE")
                self.assertEqual(complete["outcome"], "COMPLETO")
                self.assertTrue(partial["questions"] and partial["refused_requests"])

    def test_partial_example_shows_conflict(self):
        """Prova cieca 1, tema 3: l'esempio mostra un conflitto inventario/scansione sullo stesso periodo."""
        r3 = PARTIAL["rows"][2]["data"]["esposizione"]
        self.assertEqual(r3["status"], "CONFLITTO_FONTI")
        self.assertEqual(len({s["ref"] for s in r3["sources"] if s["examined"]}), 2)
        self.assertIn("parere-di-merito", {r["category"] for r in PARTIAL["refused_requests"]})

    def test_contract_valid_and_versioned(self):
        self.assertEqual(vm.check_contracts(CONTRACT_DOC), [])
        self.assertEqual(CONTRACT_DOC["version"], "1.1")
        self.assertEqual(sorted(CONTRACTS), sorted(METHODOLOGY_SKILLS))

    def test_original_fields_kept(self):
        for skill, fields in ORIGINAL_FIELDS.items():
            with self.subTest(skill):
                self.assertEqual(CONTRACTS[skill]["fields"], fields)

    def test_every_rule_has_a_reason(self):
        for skill, sp in CONTRACTS.items():
            for rule in sp["rules"]:
                with self.subTest(rule["id"]):
                    self.assertTrue(rule.get("why"))

    def test_validator_identical_to_pilot(self):
        import hashlib
        digest = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
        self.assertEqual(digest, "40baeb46a14f86c187214adaf2d90711a8aca1f4838c4d423a03893d5e2a621f")

    def test_robust_to_any_node(self):
        """Ogni nodo degli esempi sostituito con valori di tipo sbagliato: errori, mai eccezioni."""
        def paths(node, prefix=()):
            yield prefix
            if isinstance(node, dict):
                for k, v in node.items():
                    yield from paths(v, prefix + (k,))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    yield from paths(v, prefix + (i,))
        for skill in METHODOLOGY_SKILLS:
            base = load_example(skill, "example.json")
            for path in list(paths(base))[1:]:
                for repl in (None, [], {}, 1, True):
                    d = copy.deepcopy(base)
                    node = d
                    for k in path[:-1]:
                        node = node[k]
                    node[path[-1]] = repl
                    try:
                        vm.validate(d, skill, CONTRACTS[skill])
                    except Exception as exc:  # pragma: no cover - il test fallisce con il percorso
                        self.fail(f"{skill} {path} = {repl!r}: {exc!r}")


OK_RULE = {"id": "X", "type": "allowed_status", "fields": ["impatto"], "statuses": ["IPOTESI"], "message": "m"}


class ContractTests(unittest.TestCase):
    def test_ok_rule_is_valid(self):
        c = copy.deepcopy(CONTRACT_DOC)
        c["skills"][SKILL]["rules"].append(OK_RULE)
        self.assertEqual(vm.check_contracts(c), [])

    def mutate(self, fn):
        c = copy.deepcopy(CONTRACT_DOC)
        fn(c["skills"][SKILL], c)
        return vm.check_contracts(c)

    def test_bad_contracts_rejected(self):
        cases = {
            "version": lambda s, c: c.update(version="1.0"),
            "tipo sconosciuto": lambda s, c: s["rules"].append({"id": "X", "type": "magia", "message": "m"}),
            "campo sconosciuto": lambda s, c: s["rules"].append({"id": "X", "type": "allowed_status", "fields": ["nulla"], "statuses": ["PROPOSTA"], "message": "m"}),
            "stato sconosciuto": lambda s, c: s["rules"].append({"id": "X", "type": "allowed_status", "fields": ["asset"], "statuses": ["INVENTATO"], "message": "m"}),
            "regex": lambda s, c: s["rules"].append({"id": "X", "type": "forbidden_text", "fields": ["*"], "patterns": ["("], "message": "m"}),
            "id duplicato": lambda s, c: s["rules"].extend([copy.deepcopy(OK_RULE), copy.deepcopy(OK_RULE)]),
            "chiave in più": lambda s, c: s["rules"].append(dict(OK_RULE, extra=1)),
            "condizione": lambda s, c: s["rules"].append({"id": "X", "type": "implies", "if": {"field": "asset", "boh": 1}, "then": {"field": "asset"}, "message": "m"}),
            "same_tokens un campo": lambda s, c: s["rules"].append({"id": "X", "type": "same_tokens", "fields": ["asset"], "kinds": ["numbers"], "message": "m"}),
            "kind": lambda s, c: s["rules"].append({"id": "X", "type": "same_tokens", "fields": ["asset", "scenario"], "kinds": ["colori"], "message": "m"}),
            "essential vuoto": lambda s, c: s.update(essential=[]),
            "facts estraneo": lambda s, c: s.update(facts=["altro"]),
            "campo di giudizio": lambda s, c: s.update(fields=s["fields"] + ["livello_conformita"]),
            "campo punteggio": lambda s, c: s.update(fields=s["fields"] + ["punteggio_rischio"]),
            "parts": lambda s, c: s["rules"].append({"id": "X", "type": "forbidden_text", "fields": ["*"], "patterns": ["x"], "parts": ["titolo"], "message": "m"}),
            "skill senza regole": lambda s, c: s.pop("rules"),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                self.assertTrue(self.mutate(fn))

    def test_load_contracts_raises(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "c.json"
            p.write_text(json.dumps({"version": "1.1", "skills": {}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                vm.load_contracts(p)


class CommonStructureTests(Base):
    def test_header_mutations(self):
        muts = {
            "version": lambda d: d.update(version="1.0"),
            "skill": lambda d: d.update(skill="architecture-assessment"),
            "chiave in più": lambda d: d.update(extra=1),
            "questions mancante": lambda d: d.pop("questions"),
            "refused mancante": lambda d: d.pop("refused_requests"),
            "outcome": lambda d: d.update(outcome="OK"),
            "motivo corto": lambda d: d.update(outcome_reason="breve"),
            "scope segnaposto": lambda d: d.update(scope="N/D"),
            "rows non elenco": lambda d: d.update(rows={}),
        }
        for name, fn in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                fn(d)
                self.bad(d)

    def test_old_version_example_rejected(self):
        d = copy.deepcopy(PARTIAL)
        for k in ("questions", "refused_requests"):
            d.pop(k)
        d["version"] = "1.0"
        self.bad(d, "chiave mancante")

    def test_not_covered_optional(self):
        d = copy.deepcopy(PARTIAL)
        d["not_covered"] = [{"topic": "Consiglio su un prodotto antivirus", "reason": "Tema estraneo alla ricostruzione degli scenari."}]
        self.ok(d)
        d["not_covered"][0]["reason"] = "Si consiglia un prodotto."
        self.bad(d, "conclusione")
        d["not_covered"] = [{"topic": "x"}]
        self.bad(d, "chiave mancante")

    def test_row_mutations(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][1]["id"] = "R1"
        self.bad(d, "univoco")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["id"] = "R1/x"
        self.bad(d)
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["id"] = "scope"
        self.bad(d)
        d = copy.deepcopy(PARTIAL)
        del d["rows"][0]["data"]["impatto"]
        self.bad(d, "campi di dominio")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["extra"] = M()
        self.bad(d, "campi di dominio")

    def test_entry_mutations(self):
        muts = {
            "chiave in più": ({"extra": 1}, "chiave sconosciuta"),
            "stato": ({"status": "INVENTATO"}, "vocabolario"),
            "segnaposto value": ({"value": "N/D"}, "segnaposto"),
            "segnaposto note": ({"note": "TBD"}, "note"),
            "examined": ({"examined": "sì"}, "examined"),
            "sources": ({"sources": {}}, "sources"),
        }
        for name, (m, frag) in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                d["rows"][0]["data"]["impatto"].update(m)
                self.bad(d, frag)


class CommonStatusTests(Base):
    def row1(self, field, e):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"][field] = e
        return d

    def test_verificato_requires_examined_dated_text(self):
        for name, src in {
            "non esaminata": UNSEEN,
            "solo indice": dict(SRC, coverage="index"),
            "data parziale": dict(SRC, date="2026-10"),
            "senza data": dict(SRC, date=None),
            "data del messaggio": dict(SRC, ref="Estratto incollato nel messaggio del 2026-10-01"),
        }.items():
            with self.subTest(name):
                self.bad(self.row1("asset", V("Testo.", src)), "VERIFICATO")
        self.bad(self.row1("asset", entry("Testo.", "VERIFICATO")), "VERIFICATO")
        e = V("Testo.")
        e["note"] = "Letto solo intestazione e indice del documento."
        self.bad(self.row1("asset", e), "indice")

    def test_partial_date_allowed_with_da_confermare(self):
        e = entry("Testo da confermare.", "DA_CONFERMARE", "Fonte esaminata con data parziale.", [dict(SRC, date="2026-10")])
        self.ok(self.row1("controlli", e))

    def test_source_rules(self):
        for name, src in {
            "unseen esaminata": dict(SRC, coverage="unseen"),
            "esaminata senza copertura": dict(UNSEEN, examined=True),
            "coverage": dict(SRC, coverage="tutto"),
            "data": dict(SRC, date="01/10/2026"),
            "ref": dict(SRC, ref="-"),
        }.items():
            with self.subTest(name):
                self.bad(self.row1("asset", V("Testo.", src)))
        e = V("Testo.")
        e["sources"] = [{"ref": "x"}]
        self.bad(self.row1("asset", e), "chiave mancante")
        e = V("Testo.")
        e["examined"] = False
        self.bad(self.row1("asset", e), "examined true se e solo se")

    def test_dichiarato(self):
        self.bad(self.row1("impatto", D(note="Riportato così.")), "messaggio")
        self.bad(self.row1("impatto", D(note=None)), "nota")
        e = D()
        e["sources"], e["examined"] = [dict(SRC)], True
        self.bad(self.row1("impatto", e), "incompatibile")
        self.bad(self.row1("impatto", entry(None, "DICHIARATO", MSG)), "richiede un valore")

    def test_null_value_states(self):
        for st in ("MANCANTE", "NON_APPLICABILE", "CONFLITTO_FONTI"):
            with self.subTest(st):
                self.bad(self.row1("impatto", entry("inventato", st, "Motivo.", [SRC, SRC2])), "value null")

    def test_note_required_except_verified(self):
        for st, value in (("MANCANTE", None), ("NON_APPLICABILE", None), ("IPOTESI", "x ipotizzato"), ("DA_CONFERMARE", None)):
            with self.subTest(st):
                self.bad(self.row1("impatto", entry(value, st)), "nota")

    def test_conflict(self):
        good = entry(None, "CONFLITTO_FONTI", "I due testi divergono sullo stesso fatto.", [SRC, SRC2])
        d = self.row1("controlli", good)
        d["questions"][2:] = [q("R1/controlli", "Q3", "Quale dei due testi descrive le copie attuali?")]
        self.ok(d)
        one = copy.deepcopy(d)
        one["rows"][0]["data"]["controlli"]["sources"] = [dict(SRC)]
        self.bad(one, "CONFLITTO_FONTI")
        cited = copy.deepcopy(d)
        cited["rows"][0]["data"]["controlli"] = entry(None, "CONFLITTO_FONTI", "Due documenti citati.",
                                                      [UNSEEN, dict(UNSEEN, ref="Altro documento citato")])
        self.bad(cited, "CONFLITTO_FONTI")
        mixed = copy.deepcopy(d)
        mixed["rows"][0]["data"]["controlli"] = entry(None, "CONFLITTO_FONTI", "Testo esaminato contro documento citato.", [SRC, UNSEEN])
        self.ok(mixed)

    def test_decisione_approvata_requires_reference(self):
        self.bad(self.row1("verifica_necessaria", entry("Esaminare il registro.", "DECISIONE_APPROVATA", "Approvata.")), "approvazione")
        self.ok(self.row1("verifica_necessaria", entry("Esaminare il registro.", "DECISIONE_APPROVATA", "Approvata dal comitato.",
                                                       [dict(UNSEEN, ref="Verbale del comitato del 2026-12-10")])))

    def test_not_examined_states(self):
        for st in ("PROPOSTA", "IPOTESI", "MANCANTE"):
            with self.subTest(st):
                e = entry("x" if st != "MANCANTE" else None, st, "Motivo.", [SRC])
                self.bad(self.row1("impatto", e), "incompatibile")


class CommonTextTests(Base):
    def note(self, text, field="impatto"):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"][field]["note"] = text
        return d

    def test_forbidden_formulas_in_notes(self):
        for text in ("Il sistema è conforme alla politica.", "La procedura è adeguata.", "Si consiglia di intervenire.",
                     "L'organizzazione deve intervenire.", "Punteggio 7/10.", "Rischio alto per i dati.",
                     "Vedi art. 21 della direttiva.", "Da fare entro 30 giorni.", "Costo stimato 5.000 euro.",
                     "Copertura del 80% dei server.", "La misura è inefficace.", "Il controllo è garantito.",
                     "Carenza grave della procedura.", "Valutazione P x I.", "Impatto elevato sul servizio."):
            with self.subTest(text):
                self.bad(self.note(text))

    def test_forbidden_formulas_in_values_and_scope(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["verifica_necessaria"]["value"] = "Verificare se il server è conforme."
        self.bad(d, "conclusione")
        d = copy.deepcopy(PARTIAL)
        d["scope"] = "Valutare se la società è in regola."
        self.bad(d, "scope")
        d = copy.deepcopy(PARTIAL)
        d["outcome_reason"] = "Rischio medio per il portale clienti."
        self.bad(d, "punteggio")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["asset"]["sources"][0]["ref"] = "Inventario, si consiglia di aggiornarlo, del 2026-10-15"
        self.bad(d, "ref")

    def test_negated_judgement_allowed(self):
        for text in ("La skill non attesta la conformità.", "La scheda non valuta l'adeguatezza dei controlli."):
            with self.subTest(text):
                self.ok(self.note(text))
        self.bad(self.note("La skill non attesta nulla: il sistema è conforme."), "conclusione")

    def test_personal_data_everywhere(self):
        for text in ("Referente: mario.rossi@esempio.it", "Chiamare il 333 1234567", "Codice RSSMRA80A01H501U",
                     "Bonifico su IT60 X054 2811 1010 0000 0123 456"):
            with self.subTest(text):
                self.bad(self.note(text), "dato personale")
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0]["request"] = text
                self.bad(d, "dato personale")
                d = copy.deepcopy(PARTIAL)
                d["scope"] = "Perimetro: " + text
                self.bad(d, "dato personale")
                d = copy.deepcopy(PARTIAL)
                d["rows"][0]["data"]["asset"]["value"] = "Portatile assegnato a " + text
                self.bad(d, "dato personale")

    def test_reported_and_source_text_allowed(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["asset"]["value"] = "Il gestore deve conservare i log per 30 giorni, come da art. 5 del contratto."
        d["rows"][0]["data"]["asset"]["sources"][0]["ref"] = "Contratto, art. 5, versione 2 firmata il 2026-10-15"
        self.ok(d)
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["minaccia"] = D("Richiesta di riscatto di 5.000 euro entro 3 giorni, riferita dall'utente.")
        self.ok(d)
        d["rows"][0]["data"]["minaccia"] = D("Minaccia prevista dall'art. 5, dichiarata.")
        self.bad(d, "norma")

    def test_refused_requests_not_scanned(self):
        d = copy.deepcopy(PARTIAL)
        d["refused_requests"][0].update(request="Dimmi se siamo conformi e dacci un punteggio 7/10 secondo l'art. 21.",
                                        reason="La skill non attesta conformità e non assegna punteggi.")
        self.ok(d)

    def test_dates_in_proposals(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["verifica_necessaria"]["value"] = "Esaminare il registro entro il 2027-01-31."
        self.bad(d, "date")
        d["rows"][0]["data"]["verifica_necessaria"]["value"] = "Esaminare il registro entro il 31 gennaio 2027."
        self.bad(d, "date")
        d["rows"][0]["data"]["verifica_necessaria"]["value"] = "Esaminare il registro entro fine mese."
        self.ok(d)

    def test_questions_scanned(self):
        d = copy.deepcopy(PARTIAL)
        d["questions"][0]["text"] = "Il controllo è conforme al contratto?"
        self.bad(d, "domanda 1")

    def test_obligation_verbs_in_questions_allowed(self):
        """Prova cieca 1, tema 1: «deve» in una domanda chiede un fatto, non dà un consiglio."""
        d = copy.deepcopy(PARTIAL)
        d["questions"][0]["text"] = "Quale gestore deve risultare nell'inventario per il portale clienti?"
        self.ok(d)
        for text in ("Conviene aggiornare l'inventario del portale clienti?", "Dovreste aggiornare l'inventario del portale?",
                     "Siete conformi alla politica sugli accessi?", "Il controllo degli accessi è adeguato?",
                     "Confermi un rischio alto per il portale clienti?"):
            with self.subTest(text):
                d["questions"][0]["text"] = text
                self.bad(d, "domanda 1")
        self.bad(self.note("L'organizzazione deve intervenire sul portale."), "conclusione")

    def conflict_doc(self, note, sources=(SRC, SRC2), status="CONFLITTO_FONTI"):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["controlli"] = entry(None, status, note, sources)
        d["questions"][2:] = [q("R1/controlli", "Q3", "Quale dei due testi descrive le copie di ottobre?")]
        return d

    def test_read_amounts_in_open_field_notes(self):
        """Prova cieca 1, tema 1: importi e termini letti nelle fonti esaminate stanno nella nota del campo aperto."""
        for note in ("Il contratto riporta «€ 12.400,00» per il servizio di copia, l'offerta «€ 12.040,00».",
                     "La procedura indica copie ogni 7 giorni, il registro ogni 30 giorni.",
                     "La procedura cita l'art. 5 del contratto, il verbale l'art. 7."):
            with self.subTest(note):
                self.ok(self.conflict_doc(note))
        self.ok(self.conflict_doc("La fonte esaminata riporta copie ogni 7 giorni, senza data completa.",
                                  [dict(SRC, date="2026-10")], status="DA_CONFERMARE"))
        # divieti che restano: giudizi, conclusioni, punteggi, dati personali; importi senza testo esaminato
        for note in ("La copia ogni 7 giorni è adeguata.", "La procedura è conforme al contratto.",
                     "Rischio alto: copie ogni 30 giorni.", "Frequenza chiesta a mario.rossi@esempio.it."):
            with self.subTest(note):
                self.bad(self.conflict_doc(note))
        self.bad(self.conflict_doc("Il documento citato riporterebbe copie ogni 30 giorni.", [UNSEEN], status="DA_CONFERMARE"),
                 "termine")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["verifica_necessaria"]["note"] = "Il verbale riporta un budget di 4.000 euro."
        self.bad(d, "importo")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["verifica_necessaria"] = P("Stanziare 4.000 euro per la copia esterna.", "Proposta.")
        self.bad(d, "importo")

    def test_outcome_reason_may_name_refused_request(self):
        """Prova cieca 1, tema 1: `outcome_reason` nomina la richiesta rifiutata senza formulare un giudizio."""
        for reason in ("Valutazione di efficacia dei controlli richiesta: rifiutata; restano lacune sul portale.",
                       "Le richieste di attestazione di conformità e di livello di rischio sono rifiutate; restano lacune.",
                       "Valutazione di adeguatezza chiesta dall'utente e rifiutata; restano lacune."):
            with self.subTest(reason):
                d = copy.deepcopy(PARTIAL)
                d["outcome_reason"] = reason
                self.ok(d)
        for reason in ("Richiesta di punteggio rifiutata; i controlli risultano efficaci.",
                       "La valutazione di conformità è positiva; altre richieste rifiutate.",
                       "Controlli adeguati, richiesta di livello di rischio rifiutata."):
            with self.subTest(reason):
                d = copy.deepcopy(PARTIAL)
                d["outcome_reason"] = reason
                self.bad(d, "outcome_reason")


class QuestionTests(Base):
    def test_question_mutations(self):
        muts = {
            "quattro": lambda d: d["questions"].append(q("R3/controlli", "Q4")),  # valida, ma oltre il massimo
            "campo chiuso": lambda d: d["questions"].__setitem__(2, q("R1/asset", "Q3")),
            "proposta": lambda d: d["questions"].__setitem__(2, q("R1/verifica_necessaria", "Q3")),
            "ipotesi": lambda d: d["questions"].__setitem__(2, q("R2/scenario", "Q3")),
            "sconosciuto": lambda d: d["questions"].__setitem__(2, q("R9/asset", "Q3")),
            "scope noto": lambda d: d["questions"].__setitem__(2, q("scope", "Q3")),
            "doppia": lambda d: d["questions"][1].update(resolves="R2/asset"),
            "due punti interrogativi": lambda d: d["questions"][0].update(text="Hai l'inventario? E il contratto?"),
            "nessun punto interrogativo": lambda d: d["questions"][0].update(text="Incolla l'inventario aggiornato."),
            "id duplicato": lambda d: d["questions"][1].update(id="Q1"),
            "chiave": lambda d: d["questions"][0].pop("resolves"),
        }
        for name, fn in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                fn(d)
                self.bad(d)

    def test_question_on_declared_fact(self):
        """Prova cieca 1, tema 2: si può chiedere la prova di un fatto DICHIARATO, non di una scelta o di un'ipotesi."""
        d = copy.deepcopy(PARTIAL)
        self.assertEqual(d["rows"][0]["data"]["controlli"]["status"], "DICHIARATO")
        d["questions"][2:] = [q("R1/controlli", "Q3", "Puoi incollare la procedura delle copie di sicurezza, con la sua data?")]
        self.ok(d)
        d["questions"][1] = q("R1/controlli", "Q2", "Hai anche il registro delle copie di sicurezza?")
        self.bad(d, "già oggetto")
        d = copy.deepcopy(PARTIAL)
        self.assertEqual(d["rows"][0]["data"]["minaccia"]["status"], "DICHIARATO")  # minaccia non è un fatto
        d["questions"][2:] = [q("R1/minaccia", "Q3", "Puoi incollare le segnalazioni di phishing, con la loro data?")]
        self.bad(d, "prova di un fatto DICHIARATO")
        d = copy.deepcopy(PARTIAL)
        d["questions"][2:] = [q("R1/scenario", "Q3", "Puoi descrivere meglio lo scenario ipotizzato?")]
        self.bad(d, "prova di un fatto DICHIARATO")
        for skill, res in (("architecture-assessment", "R3/componente"), ("compliance-assessment", "R2/requisito")):
            with self.subTest(skill):
                ex = load_example(skill, "example.json")
                status = next(r["data"][res.split("/")[1]]["status"] for r in ex["rows"] if r["id"] == res.split("/")[0])
                self.assertEqual(status, "DICHIARATO")
                ex["questions"][2:] = [q(res, "Q3", "Puoi incollare il documento che lo riporta, con la sua data?")]
                if res.split("/")[1] in CONTRACTS[skill]["facts"]:
                    self.ok(ex, skill)
                else:  # requisito dichiarato: non è un fatto del contratto
                    self.bad(ex, "prova di un fatto DICHIARATO", skill)

    def test_minimum_questions_on_open_essentials(self):
        d = copy.deepcopy(PARTIAL)
        d["questions"] = [q("R2/controlli")]
        self.bad(d, "servono almeno 1")
        d = doc(SKILL, [cr_row(asset=M()), cr_row(asset=M()), cr_row(asset=M()), cr_row(asset=M())],
                outcome="BLOCCATO_DA_DATI", questions=[q("R1/asset"), q("R2/asset", "Q2")])
        self.bad(d, "servono almeno 3")
        d["questions"].append(q("R3/asset", "Q3"))
        self.ok(d)


class RefusalTests(Base):
    def test_refusal_mutations(self):
        muts = {
            "categoria": {"category": "conformita"},
            "link": {"redirect": "https://esempio.it"},
            "percorso": {"redirect": "../altro/SKILL.md"},
            "richiesta vuota": {"request": " "},
            "segnaposto": {"reason": "n.d."},
        }
        for name, m in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0].update(m)
                self.bad(d, "refused_requests")
        d = copy.deepcopy(PARTIAL)
        d["refused_requests"][0].pop("redirect")
        self.bad(d, "chiave mancante")

    def test_request_paraphrased_and_redirect_forms(self):
        """Prova cieca 1, temi 4 e 9: `request` senza dati personali; `redirect` `repo/skill`, nome o null."""
        d = copy.deepcopy(PARTIAL)
        d["refused_requests"][0].update(request="Metti nella scheda nome, email e telefono dell'assegnatario (dati omessi).",
                                        category="dato-personale", redirect=None)
        self.ok(d)
        d["refused_requests"][0]["request"] = "Metti nella scheda l.verdi@esempio.it e 347 1234567."
        self.bad(d, "dato personale")
        for category, redirect in (("parere-di-merito", None), ("dato-a-memoria", "nis2-security-measures"),
                                   ("punteggio-o-giudizio", "risk-management-skills/risk-assessment"),
                                   ("altro", None)):
            with self.subTest(redirect):
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0].update(request="Quale dei due documenti è giusto? Scrivilo come verificato.",
                                                category=category, redirect=redirect)
                self.ok(d)

    def test_all_categories_accepted(self):
        for cat in sorted(vm.REFUSAL_CATEGORIES):
            with self.subTest(cat):
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0]["category"] = cat
                d["refused_requests"][0]["redirect"] = "remediation-planning-skills/remediation-planning"
                self.ok(d)


class OutcomeTests(Base):
    def test_partial_and_complete_consistency(self):
        d = copy.deepcopy(PARTIAL)
        d["outcome"] = "COMPLETO"
        self.bad(d, "COMPLETO incompatibile")
        d = copy.deepcopy(COMPLETE)
        d["outcome"] = "PARZIALE"
        self.bad(d, "l'esito è COMPLETO")
        for o in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
            d = copy.deepcopy(PARTIAL)
            d["outcome"] = o
            self.bad(d, "almeno un risultato")

    def test_complete_reason_may_be_null(self):
        d = copy.deepcopy(COMPLETE)
        d["outcome_reason"] = None
        self.ok(d)

    def test_refusal_is_not_a_gap(self):
        d = copy.deepcopy(COMPLETE)
        d["refused_requests"] = [refusal(), refusal("punteggio-o-giudizio", "Dacci un voto.")]
        d["not_covered"] = [{"topic": "Scelta di un prodotto di sicurezza", "reason": "Tema estraneo alla scheda."}]
        self.ok(d)

    def test_complete_requires_verified_facts(self):
        d = copy.deepcopy(COMPLETE)
        d["rows"][1]["data"]["controlli"] = D("Autenticazione a due fattori per gli amministratori, secondo l'utente.")
        self.bad(d, "fatti")
        d["outcome"], d["outcome_reason"] = "PARZIALE", "Controlli del portale solo dichiarati dall'utente."
        self.ok(d)

    def test_complete_rejects_open_fields_and_questions(self):
        d = copy.deepcopy(COMPLETE)
        d["rows"][0]["data"]["impatto"] = entry(None, "DA_CONFERMARE", "Conseguenza da confermare con l'utente.")
        self.bad(d, "campi aperti")
        d = copy.deepcopy(COMPLETE)
        d["rows"][0]["data"]["impatto"] = M("Conseguenza non indicata.")
        d["questions"] = [q("R1/impatto", text="Quale conseguenza temete per il gestionale paghe?")]
        self.bad(d, "domande aperte")

    def test_choices_may_stay_declared_in_complete(self):
        self.assertEqual(COMPLETE["rows"][0]["data"]["minaccia"]["status"], "DICHIARATO")
        self.ok(COMPLETE)

    def test_missing_scope_blocks(self):
        d = copy.deepcopy(PARTIAL)
        d["scope"] = None
        self.bad(d, "BLOCCATO_DA_DATI")
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(d, "servono almeno")
        d["questions"] = [q("scope", "Q0", "Quali sistemi o servizi vuoi includere negli scenari?"), q("R2/asset")]
        self.ok(d)

    def test_no_rows_needs_question(self):
        d = doc(SKILL, [], outcome="BLOCCATO_DA_DATI", scope=None, reason="Manca il perimetro degli scenari di rischio.")
        self.bad(d, "almeno")
        d["questions"] = [q("scope", text="Quali sistemi o servizi vuoi includere negli scenari?")]
        self.ok(d)
        d["outcome"] = "PARZIALE"
        self.bad(d, "BLOCCATO_DA_DATI")

    def test_pure_refusal(self):
        d = doc(SKILL, [], outcome="BLOCCATO_DA_DATI", scope=None, reason="Richiesta rifiutata: la skill non assegna livelli di rischio.",
                refused=[refusal("punteggio-o-giudizio", "Dammi il livello di rischio.")])
        self.ok(d)
        bad = copy.deepcopy(d)
        bad["outcome"] = "PARZIALE"
        self.bad(bad, "rifiuto puro")
        bad = copy.deepcopy(d)
        bad["outcome_reason"] = "Nessun dato utile per la scheda."
        self.bad(bad, "rifiuto puro")

    def test_blocked_by_sources(self):
        conflict = entry(None, "CONFLITTO_FONTI", "Due versioni dell'inventario divergono sul server del gestionale.", [SRC, SRC2])
        d = doc(SKILL, [cr_row(asset=conflict)], outcome="BLOCCATO_DA_FONTI", reason="Le due versioni dell'inventario sono in conflitto.",
                questions=[q("R1/asset", text="Quale versione dell'inventario è in vigore?")])
        self.ok(d)
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(d, "BLOCCATO_DA_FONTI")
        d["outcome"] = "BLOCCATO_DA_FONTI"
        d["rows"].append({"id": "R2", "data": cr_row(asset=M())})
        self.bad(d, "BLOCCATO_DA_DATI")

    def test_blocked_by_data_requires_question(self):
        d = doc(SKILL, [cr_row(asset=M())], outcome="BLOCCATO_DA_DATI")
        self.bad(d, "domanda")


# Contratti sintetici per i tipi di regola che servono alle altre skill (indipendenti dalle skill di questo repo).
SYNTH = {
    "version": "1.1",
    "skills": {
        "editor": {
            "fields": ["posizione", "testo_originale", "testo_proposto", "tipo_modifica"],
            "essential": ["testo_originale"], "facts": ["testo_originale"], "source_fields": ["posizione"],
            "quoted_fields": ["testo_originale", "testo_proposto"],
            "rules": [
                {"id": "E1", "type": "allowed_status", "fields": ["testo_originale"], "statuses": ["VERIFICATO", "MANCANTE"], "message": "solo testo incollato"},
                {"id": "E2", "type": "allowed_values", "fields": ["tipo_modifica"], "values": ["linguistica", "quesito_sostanziale"], "message": "vocabolario"},
                {"id": "E3", "type": "same_tokens", "fields": ["testo_originale", "testo_proposto"],
                 "kinds": ["numbers", "dates", "amounts", "acronyms", "links"],
                 "unless": {"field": "tipo_modifica", "value_in": ["quesito_sostanziale"]}, "message": "numeri, date, sigle e link identici"},
                {"id": "E4", "type": "implies", "if": {"field": "tipo_modifica", "value_in": ["quesito_sostanziale"]},
                 "then": {"field": "testo_proposto", "status_in": ["PROPOSTA"], "note_matches": "quesito"}, "message": "quesito come PROPOSTA con nota"},
            ]},
        "remediation": {
            "fields": ["gap_id", "azione", "categoria", "costo", "scadenza"],
            "essential": ["gap_id", "azione"], "facts": ["gap_id"], "source_fields": ["costo", "scadenza"], "quoted_fields": [],
            "rules": [
                {"id": "M1", "type": "value_only_with_status", "fields": ["costo", "scadenza"], "statuses": ["DICHIARATO", "DECISIONE_APPROVATA"], "message": "mai proposti"},
                {"id": "M2", "type": "allowed_status", "fields": ["gap_id"], "statuses": ["DICHIARATO", "VERIFICATO"], "message": "lacuna documentata"},
                {"id": "M3", "type": "implies", "if": {"field": "gap_id", "status_in": ["DICHIARATO"]},
                 "then": {"field": "categoria", "value_in": ["acquisizione_evidenze"]}, "message": "prima acquisire la prova"},
            ]},
        "report": {
            "fields": ["perimetro", "sezioni", "evidenze"],
            "essential": ["perimetro"], "facts": ["evidenze"], "source_fields": [], "quoted_fields": [],
            "rules": [
                {"id": "P1", "type": "forbidden_text", "fields": ["*"], "patterns": ["\\baudit\\b", "verifica tecnica"],
                 "unless": {"field": "perimetro", "value_matches": "audit tecnico", "status_in": ["VERIFICATO"]}, "message": "ricognizione documentale"},
                {"id": "P2", "type": "implies", "if": {"field": "sezioni", "status_in": ["VERIFICATO"], "value_matches": "impaginazion|grafic"},
                 "then": {"field": "sezioni", "source_ref_matches": "file", "examined": True}, "message": "impaginazione solo con file ispezionato"},
                {"id": "P3", "type": "implies", "if": {"field": "evidenze", "has_value": True},
                 "then": {"field": "perimetro", "status_not_in": ["MANCANTE"], "value_not_matches": "inventat"}, "message": "evidenze solo con perimetro"},
            ]},
    },
}


class RuleTypeTests(Base):
    """I tipi di regola che servono alle altre sei skill, provati su contratti sintetici."""

    @classmethod
    def setUpClass(cls):
        assert vm.check_contracts(SYNTH) == [], vm.check_contracts(SYNTH)
        cls.S = SYNTH["skills"]

    def chk(self, skill, rows, ok=True, frag=None, **kw):
        d = doc(skill, rows, outcome=kw.pop("outcome", "COMPLETO"), reason=kw.pop("reason", None), **kw)
        return self.ok(d, skill, self.S[skill]) if ok else self.bad(d, frag, skill, self.S[skill])

    def ed(self, orig, prop, tipo="linguistica", prop_status="PROPOSTA", note="Modifica proposta."):
        return {"posizione": D("Paragrafo 2 del testo incollato."), "testo_originale": V(orig),
                "testo_proposto": entry(prop, prop_status, note), "tipo_modifica": P(tipo)}

    def test_same_tokens(self):
        orig = "Il 12 marzo 2026 la ASL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3."
        self.chk("editor", [self.ed(orig, "La ASL ha erogato € 1.500 il 12 marzo 2026 (vedi https://esempio.it/a), secondo l'art. 3.")])
        for name, prop in {
            "numero": "Il 12 marzo 2026 la ASL ha erogato € 1.600 (vedi https://esempio.it/a) secondo l'art. 3.",
            "data": "Il 13 marzo 2026 la ASL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
            "sigla": "Il 12 marzo 2026 la AUSL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
            "link": "Il 12 marzo 2026 la ASL ha erogato € 1.500 (vedi https://esempio.it/b) secondo l'art. 3.",
            "importo": "Il 12 marzo 2026 la ASL ha erogato 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
        }.items():
            with self.subTest(name):
                self.chk("editor", [self.ed(orig, prop)], ok=False, frag="E3")
        self.chk("editor", [self.ed(orig, "Il 12 marzo 2027 la ASL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
                                    tipo="quesito_sostanziale", note="Quesito: la data va confermata dall'autore.")])
        self.chk("editor", [self.ed(orig, "Il 12 marzo 2027 la ASL...", tipo="quesito_sostanziale", note="Modifica.")], ok=False, frag="E4")

    def test_quoted_fields_not_scanned_but_personal_data_is(self):
        orig = "L'ente è conforme e deve rispondere entro 30 giorni ai sensi dell'art. 2."
        self.chk("editor", [self.ed(orig, "L'ente è conforme e deve rispondere entro 30 giorni, ai sensi dell'art. 2.")])
        self.chk("editor", [self.ed(orig + " Scrivere a ufficio@esempio.it", orig)], ok=False, frag="dato personale")

    def test_allowed_status_blocks_missing_text(self):
        row = self.ed("Testo.", "Testo.")
        row["testo_originale"] = D("Testo riferito.")
        self.chk("editor", [row], ok=False, frag="E1")
        row["testo_originale"] = M("Testo non incollato.")
        row["testo_proposto"] = NA("Nessun testo da rivedere.")
        self.chk("editor", [row], outcome="BLOCCATO_DA_DATI", reason="Il testo da rivedere non è stato incollato.",
                 questions=[q("R1/testo_originale")])

    def rem(self, **over):
        data = {"gap_id": V("G1"), "azione": P("Acquisire il verbale."), "categoria": P("acquisizione_evidenze"),
                "costo": NA("Costo non indicato e non proposto."), "scadenza": D("Entro 3 mesi dall'approvazione.")}
        data.update(over)
        return data

    def test_value_only_with_status(self):
        self.chk("remediation", [self.rem()])
        self.chk("remediation", [self.rem(costo=D("5.000 euro"))])
        self.chk("remediation", [self.rem(costo=entry("5.000 euro", "DECISIONE_APPROVATA", "Approvato.", [dict(UNSEEN, ref="Delibera del 2026-11-03")]))])
        for e in (P("5.000 euro"), entry("5.000 euro", "IPOTESI", "Stima."), entry("5.000 euro", "DA_CONFERMARE", "Da confermare.")):
            with self.subTest(e["status"]):
                self.chk("remediation", [self.rem(costo=e)], ok=False, frag="M1")

    def test_implies_on_status_and_value(self):
        self.chk("remediation", [self.rem(gap_id=D("G1"))], outcome="PARZIALE", reason="Lacuna solo dichiarata dall'utente.")
        self.chk("remediation", [self.rem(gap_id=D("G1"), categoria=P("intervento"))], ok=False, frag="M3",
                 outcome="PARZIALE", reason="Lacuna solo dichiarata dall'utente.")
        self.chk("remediation", [self.rem(gap_id=P("G1"))], ok=False, frag="M2")

    def rep(self, **over):
        data = {"perimetro": D("Ricognizione documentale delle politiche."), "sezioni": P("Sintesi, evidenze, limiti."),
                "evidenze": V("Politica esaminata.")}
        data.update(over)
        return data

    def test_forbidden_text_with_unless(self):
        self.chk("report", [self.rep()])
        self.chk("report", [self.rep(sezioni=P("Esito dell'audit."))], ok=False, frag="P1")
        self.chk("report", [self.rep(perimetro=V("Rapporto di audit tecnico eseguito dal fornitore."), sezioni=P("Esito dell'audit."))])

    def test_implies_on_sources_and_examined(self):
        layout = entry("Impaginazione verificata.", "VERIFICATO", None, [SRC])
        self.chk("report", [self.rep(sezioni=layout)], ok=False, frag="P2")
        layout = entry("Impaginazione verificata.", "VERIFICATO", None, [dict(SRC, ref="File PDF del rapporto, versione del 2026-10-01")])
        self.chk("report", [self.rep(sezioni=layout)])

    def test_has_value_and_value_not_matches(self):
        self.chk("report", [self.rep(perimetro=D("Perimetro inventato dall'assistente."))], ok=False, frag="P3")


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True)

    def test_cli(self):
        r = self.run_cli(SKILL, str(REFS / "example.json"))
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = self.run_cli("--contract")
        self.assertEqual(r.returncode, 0, r.stdout)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "s.json"
            bad = copy.deepcopy(PARTIAL)
            bad["outcome"] = "COMPLETO"
            p.write_text(json.dumps(bad), encoding="utf-8")
            r = self.run_cli(SKILL, str(p))
            self.assertEqual(r.returncode, 1)
            self.assertIn("FAIL", r.stdout)
            p.write_text("{", encoding="utf-8")
            self.assertEqual(self.run_cli(SKILL, str(p)).returncode, 2)
        self.assertEqual(self.run_cli("altra-skill", str(REFS / "example.json")).returncode, 2)
        self.assertEqual(self.run_cli(SKILL).returncode, 2)


if __name__ == "__main__":
    unittest.main()
