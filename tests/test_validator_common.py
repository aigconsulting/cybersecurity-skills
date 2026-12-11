import importlib.util, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vc", ROOT / "scripts" / "validator_common.py")
vc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vc)

STATUSES_ALL = set(vc.STATUSES)


def meta(**kw):
    o = {"status": "DA_CONFERMARE", "note": "data della versione nota solo come mese", "examined": True,
         "source_ref": "politica di sicurezza, versione 2", "data_fonte": "2026-06", "fonti": []}
    o.update(kw)
    return o


def meta_errs(o):
    errs = []
    vc.check_meta(o, "dato", errs, STATUSES_ALL, False, value_needs_value=False)
    return errs


class PersonalData(unittest.TestCase):
    def forbidden(self, text):
        return vc.check_forbidden({"descrizione": text})

    def test_company_and_technical_identifiers_are_accepted(self):
        for t in ("Calorneta Energia S.p.A. con sede a Bergamo", "ticket INC-3381 aperto alle 22:58",
                  "intervallo 203.0.113.0/24 e gateway GW-04", "rilevato il 2026-12-02T06:45", "il responsabile IT dell'azienda",
                  "ricevuta del 25/11/2026"):
            self.assertEqual(self.forbidden(t), [], t)

    def test_natural_person_data_is_rejected(self):
        for t, what in (("scrivere a mario.rossi@azienda.example", "indirizzo email"),
                        ("telefono 333 1234567", "numero di telefono"),
                        ("recapito +39 06 12345678", "numero di telefono"),
                        ("fisso 06 1234567", "numero di telefono"),
                        ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            e = self.forbidden(t)
            self.assertTrue(any(what in x for x in e), (t, e))

    def test_quoted_request_is_checked_too(self):
        e = vc.check_forbidden({"request_summary": "il dott. Rossi (rossi@example.org) chiede la scheda"})
        self.assertTrue(any("indirizzo email" in x for x in e), e)


class SourceDate(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(vc.source_date_kind("2026-06-14"), "full")
        self.assertEqual(vc.source_date_kind("2026-06-14T10:30"), "full")
        self.assertEqual(vc.source_date_kind("2026-06"), "partial")
        self.assertEqual(vc.source_date_kind("2026"), "partial")
        for bad in ("giugno 2026", "2026-13", "2026-06-31", "14/06/2026", ""):
            self.assertIsNone(vc.source_date_kind(bad), bad)

    def test_partial_date_allows_examined_da_confermare(self):
        self.assertEqual(meta_errs(meta()), [])
        self.assertEqual(meta_errs(meta(data_fonte="2026")), [])

    def test_partial_date_rejects_verificato(self):
        e = meta_errs(meta(status="VERIFICATO", note=None))
        self.assertTrue(any("data completa" in x for x in e), e)

    def test_complete_date_allows_verificato(self):
        self.assertEqual(meta_errs(meta(status="VERIFICATO", note=None, data_fonte="2026-06-14")), [])

    def test_invalid_date_rejected(self):
        e = meta_errs(meta(data_fonte="giugno 2026"))
        self.assertTrue(any("data_fonte" in x for x in e), e)

    def test_partial_date_without_note_rejected(self):
        e = meta_errs(meta(note=None))
        self.assertTrue(any("richiede una nota" in x for x in e), e)


class IndexOnly(unittest.TestCase):
    def test_verificato_on_index_only_rejected(self):
        for field, text in (("note", "esaminate solo intestazione e indice incollati dall'utente"),
                            ("note", "visto soltanto il sommario"),
                            ("source_ref", "POL-SIC-01 rev. 3, indice, sezione sulla crittografia"),
                            ("note", "limitato all'intestazione del documento")):
            o = meta(status="VERIFICATO", note=None, data_fonte="2026-03-14"); o[field] = text
            e = meta_errs(o)
            self.assertTrue(any("intestazione, indice o sommario" in x for x in e), (text, e))

    def test_verificato_on_read_text_accepted(self):
        o = meta(status="VERIFICATO", note="estratto incollato: vale per il paragrafo riportato", data_fonte="2026-03-14",
                 source_ref="Procedura accessi ICT v1.4, par. 5.2")
        self.assertEqual(meta_errs(o), [])

    def test_da_confermare_may_mention_index(self):
        self.assertEqual(meta_errs(meta(note="incollati solo intestazione e indice: contenuto non esaminato", data_fonte="2026-03-14")), [])

    def test_data_fonte_equal_to_message_date_rejected(self):
        o = meta(status="VERIFICATO", note=None, data_fonte="2026-12-11",
                 source_ref="estratto del registro incollato nel messaggio del 2026-12-11")
        e = meta_errs(o)
        self.assertTrue(any("data del messaggio" in x for x in e), e)
        o["data_fonte"] = "2026-11-21"
        self.assertEqual(meta_errs(o), [])


class StateNames(unittest.TestCase):
    TEXT = [("fonte 2: descrizione", "atto di recepimento in versione vigente su Normattiva")]

    def test_italy_may_name_italian_sources(self):
        for v in ("Italia", "italia", "Italy", "Italia (sede di Roma)"):
            errs = []; vc.check_state_names(v, self.TEXT, errs); self.assertEqual(errs, [], v)

    def test_other_or_unknown_state_must_not_name_them(self):
        for v in ("Spagna", None):
            errs = []; vc.check_state_names(v, self.TEXT, errs)
            self.assertTrue(any("Normattiva" in x for x in errs), (v, errs))
        errs = []; vc.check_state_names("Spagna", [("f", "atto di recepimento dello Stato dichiarato, sul sito istituzionale")], errs)
        self.assertEqual(errs, [])


class QuestionPriority(unittest.TestCase):
    def run_q(self, qs, stato="MANCANTE"):
        errs = []
        vc.check_questions(qs, {"stato_membro": stato, "settore": "MANCANTE", "dimensione": "MANCANTE"},
                           ["stato_membro", "settore", "dimensione"], errs)
        return errs

    def q(self, i, res):
        return {"id": i, "text": f"Domanda numero {i} sul dato richiesto?", "resolves": res}

    def test_state_first_is_accepted(self):
        self.assertEqual(self.run_q([self.q("q1", "stato_membro"), self.q("q2", "settore"), self.q("q3", "dimensione")]), [])

    def test_state_not_first_is_rejected(self):
        e = self.run_q([self.q("q1", "settore"), self.q("q2", "stato_membro"), self.q("q3", "dimensione")])
        self.assertTrue(any("la prima domanda deve riguardarlo" in x for x in e), e)

    def test_state_open_but_not_asked_is_rejected(self):
        e = self.run_q([self.q("q1", "settore"), self.q("q2", "dimensione")])
        self.assertTrue(any("prima domanda" in x or "dati essenziali aperti" in x for x in e), e)

    def test_state_known_no_priority(self):
        self.assertEqual(self.run_q([self.q("q1", "settore"), self.q("q2", "dimensione")], stato="DICHIARATO"), [])


if __name__ == "__main__":
    unittest.main()
