import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vsc", ROOT / "scripts" / "validate_nis2_scope_classifier.py")
vsc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vsc)
EXAMPLE_PATH = ROOT / "nis2-scope-classifier/references/example-scope.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(fact, **kw):
    fact.update(status="MANCANTE", value=None, note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    fact.update(kw)
    return fact


def partial(s, reason="il tipo di soggetto è ancora da chiarire con l'utente"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro, settore e tipologia non indicati dall'utente"
    for k in ("stato_membro", "settore", "tipologia_soggetto", "dimensione"):
        missing(s[k])
    s["attivita"] = []
    s["fonti_da_consultare"] = []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "In quale settore opera il soggetto?", "settore"),
                      q("q3", "Che tipologia di soggetto è, nelle sue parole?", "tipologia_soggetto")]
    s["rinvii"] = []
    return s


def conflict(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "due documenti riportano settori diversi per il soggetto"
    missing(s["settore"], status="CONFLITTO_FONTI", fonti=[
        {"source_ref": "visura A", "examined": True, "data_fonte": "2026-12-10", "riportato": "attività di calcolo in cloud"},
        {"source_ref": "statuto B", "examined": True, "data_fonte": "2026-12-09", "riportato": "attività di consulenza"}])
    s["questions"] = [q("q1", "Quale dei due documenti descrive l'attività svolta oggi?", "settore")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vsc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["dimensione"]
        self.assertRejected(s, "campo mancante 'dimensione'")
        s = base(); del s["settore"]["examined"]
        self.assertRejected(s, "campo mancante 'examined'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto (solo sul valore intero)
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["settore"]["value"] = ph
            self.assertRejected(s, "settore: usare null")
        s = no_data(base())
        self.assertValid(s)

    def test_short_legitimate_descriptions_accepted(self):
        s = base(); s["attivita"][0]["descrizione"] = "hosting"
        self.assertValid(s)
        s = base(); s["attivita"][0]["descrizione"] = "servizi non indicati nei documenti ma svolti ogni giorno"
        self.assertValid(s)

    def test_optional_fields_accept_null(self):
        s = base(); s["fonti_da_consultare"][0]["note"] = None
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][0]["note"] = "n.d."
        self.assertRejected(s, "note")
        s = base(); s["settore"]["data_fonte"] = "2026-13-40"
        self.assertRejected(s, "data_fonte")

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["settore"]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["settore"]["status"] = "NON_VERIFICAT" + "O"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["settore"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); s["settore"].update(examined=False)
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["settore"].update(data_fonte=None)
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); s["settore"].update(source_ref=None)
        self.assertRejected(s, "richiede source_ref e data_fonte")
        self.assertValid(base())

    def test_dichiarato_needs_reference_and_no_examined_source(self):
        s = base(); s["tipologia_soggetto"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["tipologia_soggetto"].update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")
        s = base(); s["tipologia_soggetto"]["data_fonte"] = "2026-12-10"
        self.assertRejected(s, "data_fonte presente ma examined false")

    def test_chat_declaration_never_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_missing_is_null_not_value(self):
        s = partial(base()); s["dimensione"].update(status="MANCANTE", note=None)
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = partial(base()); missing(s["dimensione"])
        s["questions"] = [q("q1", "Qual è la categoria dimensionale dichiarata dal soggetto?", "dimensione")]
        self.assertValid(s)
        s = base(); s["settore"]["value"] = None
        self.assertRejected(s, "richiede il dato")

    def test_da_confermare_and_non_verificabile_need_note(self):
        s = partial(base()); missing(s["dimensione"], status="DA_CONFERMARE")
        s["questions"] = [q("q1", "Qual è la categoria dimensionale dichiarata dal soggetto?", "dimensione")]
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s["dimensione"]["note"] = "l'utente ha detto che sta verificando"
        self.assertValid(s)

    def test_conflict_needs_two_distinct_examined_sources(self):
        self.assertValid(conflict(base()))
        s = conflict(base()); s["settore"]["fonti"] = s["settore"]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["settore"]["fonti"][1]["source_ref"] = "visura A"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["settore"]["fonti"][0]["examined"] = False
        self.assertRejected(s, "deve essere esaminata")
        s = conflict(base()); s["settore"]["value"] = "cloud"
        self.assertRejected(s, "richiede dato null")
        s = base(); s["settore"]["fonti"] = [{"source_ref": "a", "examined": True, "data_fonte": "2026-12-10", "riportato": "x"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    # dimensione solo dichiarata
    def test_dimension_is_declared_label_without_figures(self):
        s = base(); s["dimensione"]["value"] = "media impresa con 120 addetti"
        self.assertRejected(s, "senza cifre")
        s = base(); s["dimensione"]["value"] = "grande"
        self.assertValid(s)
        s = base(); s["dimensione"]["note"] = "circa 120 dipendenti nel messaggio del 2026-12-11"
        self.assertRejected(s, "dipendenti")
        s = base(); s["dimensione"]["status"] = "NON_APPLICABILE"
        self.assertRejected(s, "non ammesso in questa sezione")

    # fonti per categoria
    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = partial(base()); f = s["fonti_da_consultare"][2]
        f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None)
        self.assertRejected(s, "riferimento_fonte solo per una fonte con stato VERIFICATO")
        f["riferimento_fonte"] = None
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][0]["id"] = "f2"
        self.assertRejected(s, "duplicato")

    def test_norms_only_in_source_fields(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "art. 3, comma 1 della direttiva (esempio)"
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "testo della direttiva, art. 3"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["settore"]["note"] = "come da allegato II della direttiva"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "allegato tecnico del fornitore"
        self.assertValid(s)

    # NON_APPLICABILE
    def test_not_applicable_member_state(self):
        def na(s):
            partial(s, "l'utente dichiara di operare solo fuori dall'Unione")
            missing(s["stato_membro"], status="NON_APPLICABILE", note="dichiarato nel messaggio dell'utente del 2026-12-11")
            s["attivita"], s["fonti_da_consultare"], s["questions"] = [], [], []
            return s
        self.assertValid(na(base()))
        s = na(base()); s["stato_membro"]["value"] = "Svizzera"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")
        s = na(base()); s["outcome"] = "COMPLETO"; s["outcome_reason"] = None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = na(base()); s["fonti_da_consultare"] = base()["fonti_da_consultare"][:1]
        self.assertRejected(s, "fonti_da_consultare deve essere vuoto")
        s = na(base()); s["stato_membro"]["note"] = None
        self.assertRejected(s, "NON_APPLICABILE richiede una nota")

    # esito determinato dalle regole
    def test_outcome_rules(self):
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo qualunque abbastanza lungo"
        self.assertRejected(s, "l'esito è COMPLETO")
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["attivita"] = []
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"][3].update(status="PROPOSTA", note=None)
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["refused_requests"] = [{"request": "dimmi se rientro", "reason": "la skill non conclude sull'ambito", "category": "altro", "redirect": None}]
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = partial(base()); s["fonti_da_consultare"][1].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertValid(s)

    def test_outcome_reason(self):
        s = base(); s["outcome_reason"] = "qualcosa di abbastanza lungo"
        self.assertRejected(s, "deve essere null se l'esito è COMPLETO")
        s = partial(base(), None)
        self.assertRejected(s, "motivo reale")
        s = partial(base(), "n.d.")
        self.assertRejected(s, "motivo reale")
        s = base(); s["outcome"] = "FATTO"
        self.assertRejected(s, "non ammesso")

    def test_blocked_by_data(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"] = "PARZIALE"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno 3 domande")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "motivo sufficientemente lungo"
        self.assertRejected(s, "senza motivo nei dati")
        # settore noto e tipologia mancante: la scheda procede
        s = partial(base()); missing(s["tipologia_soggetto"])
        s["questions"] = [q("q1", "Che tipologia di soggetto è, nelle sue parole?", "tipologia_soggetto")]
        self.assertValid(s)

    def test_blocked_by_sources(self):
        s = conflict(base()); s["outcome"] = "PARZIALE"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "fonte essenziale in conflitto"
        self.assertRejected(s, "senza motivo nei dati")
        s = partial(base()); s["fonti_da_consultare"][1].update(status="NON_VERIFICABILE", note="atto non reperibile", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "atto di recepimento non reperibile alla data"
        self.assertValid(s)

    # domande
    def test_questions(self):
        s = no_data(base()); s["questions"].append(q("q4", "Qual è la dimensione dichiarata?", "dimensione"))
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][0]["text"] = "Quale Stato membro e quale settore?? "
        self.assertRejected(s, "un punto interrogativo")
        s = no_data(base()); s["questions"][0]["resolves"] = "inesistente"
        self.assertRejected(s, "resolves deve essere")
        s = no_data(base()); s["questions"][1]["resolves"] = "stato_membro"
        self.assertRejected(s, "già oggetto")
        s = partial(base()); s["questions"] = [q("q1", "Qual è il settore del soggetto?", "settore")]
        self.assertRejected(s, "ha stato VERIFICATO")

    # rinvii, non coperto, rifiuti
    def test_references_are_text_to_known_targets(self):
        s = base(); s["rinvii"][0]["skill"] = "altra-skill"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "nis2-scope-classifier"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../nis2-security-measures/SKILL.md per le misure"
        self.assertRejected(s, "solo testo")
        s = base(); s["rinvii"][0]["motivo"] = "troppo breve"
        self.assertRejected(s, "motivo reale")
        s = base(); s["rinvii"].append({"skill": "GDPR-skills/gdpr-scope-roles", "motivo": "l'ambito del regolamento sui dati personali è un altro tema"})
        self.assertValid(s)

    def test_refused_and_not_covered(self):
        s = partial(base()); s["refused_requests"] = [{"request": "Dimmi se rientriamo nella NIS2 e in quale categoria", "reason": "la skill non conclude sull'ambito né sulla categoria", "category": "altro", "redirect": None}]
        self.assertValid(s)
        s["refused_requests"][0]["reason"] = "n.d."
        self.assertRejected(s, "reason reale richiesto")
        s = partial(base()); s["not_covered"] = [{"topic": "obblighi di registrazione", "reason": "da leggere negli atti dell'autorità"}]
        self.assertValid(s)
        s["not_covered"][0]["topic"] = None
        self.assertRejected(s, "topic reale richiesto")

    # nessuna conclusione, parere, importo, soglia
    def test_no_scope_conclusions(self):
        for text in ("il soggetto rientra nell'ambito della direttiva", "è un soggetto essenziale",
                     "la società risulta un soggetto importante", "siete soggetti alla direttiva",
                     "è fuori dall'ambito NIS2", "la direttiva non si applica a voi",
                     "la dimensione è media"):
            s = base(); s["settore"]["note"] = "dichiarato " + text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["settore"]["note"] = "dichiarato nel messaggio dell'utente del 2026-12-11; la skill non conclude sull'ambito"
        self.assertValid(s)

    def test_no_opinions_amounts_thresholds(self):
        for text in ("la scheda è conforme", "documentazione adeguata", "si consiglia di registrarsi",
                     "fatturato superiore a 50 milioni", "soglia di 250", "sanzione pari al 2%",
                     "dovete registrarvi", "avete l'obbligo di notifica", "importo di 10000 euro"):
            s = base(); s["tipologia_soggetto"]["note"] = text
            self.assertRejected(s, "non ammessa")
        s = base(); s["tipologia_soggetto"]["note"] = "dichiarato nel messaggio dell'utente"
        self.assertValid(s)

    def test_no_conclusion_fields(self):
        for k in ("rientra", "categoria_nis2", "essenziale", "parere", "esito_ambito", "applicabile", "obblighi", "punteggio"):
            s = base(); s[k] = True
            self.assertRejected(s, "campo di conclusione")

    def test_quoted_request_is_not_scanned(self):
        s = base(); s["request_summary"] = "L'utente chiede: «dimmi se siamo un soggetto essenziale e se siamo conformi»"
        self.assertValid(s)
        s = partial(base()); s["refused_requests"] = [{"request": "Siamo conformi? Rientriamo nell'ambito?", "reason": "la skill non dà pareri", "category": "altro", "redirect": None}]
        self.assertValid(s)

    def test_terms_only_in_source_fields(self):
        s = base(); s["settore"]["note"] = "termine di 30 giorni dalla comunicazione"
        self.assertRejected(s, "termine in giorni/ore")

    # riga di comando
    def test_cli(self):
        script = str(ROOT / "scripts" / "validate_nis2_scope_classifier.py")
        ok = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((ok.returncode, ok.stdout.strip()), (0, "PASS"))
        ko = subprocess.run([sys.executable, script, str(ROOT / "README.md")], capture_output=True, text=True)
        self.assertEqual(ko.returncode, 2)
        self.assertEqual(subprocess.run([sys.executable, script], capture_output=True, text=True).returncode, 2)


class Eval1Rules(unittest.TestCase):
    """Regole aggiunte dopo la prova cieca del 2026-12-11."""
    def errs(self, s):
        return vsc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    @staticmethod
    def clue(s):
        """Stato membro solo indiziato dalla sede in una città: DA_CONFERMARE, prima domanda sullo Stato."""
        s = partial(s, "Stato membro da confermare: la sede in una città non basta")
        s["outcome"] = "BLOCCATO_DA_DATI"
        missing(s["stato_membro"], status="DA_CONFERMARE", note="il messaggio del 2026-12-11 indica solo una sede in una città, nessuno Stato")
        s["fonti_da_consultare"] = []
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        return s

    # C) Stato membro
    def test_state_clue_is_da_confermare_with_first_question(self):
        self.assertValid(self.clue(base()))
        s = self.clue(base()); s["stato_membro"]["value"] = "Italia"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        s = self.clue(base()); missing(s["dimensione"])
        s["questions"].insert(0, q("q0", "Quale categoria di dimensione dichiara?", "dimensione"))
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    def test_state_clue_without_note_rejected(self):
        s = self.clue(base()); s["stato_membro"]["note"] = None
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")

    def test_sources_do_not_name_italian_authorities_while_state_is_open(self):
        s = self.clue(base())
        s["fonti_da_consultare"] = base()["fonti_da_consultare"]
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva"
        s["outcome"] = "BLOCCATO_DA_DATI"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento dello Stato dichiarato"
        self.assertFalse(any("nome di fonte" in x for x in self.errs(s)))

    # D) cifre senza categoria
    def test_figures_without_category_dimension_is_missing_and_asked(self):
        s = partial(base(), "la categoria di dimensione non è dichiarata")
        missing(s["dimensione"])
        s["questions"] = [q("q1", "Quale categoria di dimensione dichiara per la società?", "dimensione")]
        self.assertValid(s)
        s["dimensione"]["note"] = "l'utente cita 48 addetti ma non una categoria"
        self.assertRejected(s, "non ammessa")
        s["dimensione"]["note"] = "l'utente cita 15 milioni di fatturato"
        self.assertRejected(s, "non ammessa")
        s["dimensione"]["note"] = "l'utente cita il numero di dipendenti 48"
        self.assertRejected(s, "note senza cifre")
        s = base(); s["dimensione"]["value"] = "48 addetti"
        self.assertRejected(s, "senza cifre")

    # D) contraddizione sui fatti
    def test_user_contradiction_on_a_fact_is_da_confermare(self):
        s = partial(base(), "la dimensione è contraddittoria nel messaggio")
        missing(s["dimensione"], status="DA_CONFERMARE", note="l'utente dichiara prima una categoria, poi un'altra riferita al commercialista")
        s["questions"] = [q("q1", "Quale categoria di dimensione va dichiarata?", "dimensione")]
        self.assertValid(s)
        s["dimensione"]["value"] = "media impresa"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    # D) soggetto multi-entità
    def test_multi_entity_one_card_asks_which_subject(self):
        s = partial(base(), "il soggetto a cui riferire la scheda non è stato scelto")
        missing(s["tipologia_soggetto"], status="DA_CONFERMARE",
                note="il messaggio cita una capogruppo all'estero e una filiale: la scheda riguarda un solo soggetto")
        s["questions"] = [q("q1", "A quale soggetto va riferita la scheda?", "tipologia_soggetto")]
        self.assertValid(s)
        s["questions"][0]["text"] = "A quale soggetto va riferita la scheda? E per quale Stato?"
        self.assertRejected(s, "un punto interrogativo")

    # D) NON_APPLICABILE
    def na(self, s):
        s = partial(s, "l'utente dichiara di non operare nell'Unione")
        missing(s["stato_membro"], status="NON_APPLICABILE", note="sede e data center fuori dall'Unione, dichiarato nel messaggio del 2026-12-11")
        s["attivita"], s["fonti_da_consultare"], s["questions"] = [], [], []
        return s

    def test_not_applicable_keeps_declared_sector_and_allows_referrals(self):
        s = self.na(base())
        s["rinvii"] = [{"skill": "GDPR-skills/gdpr-scope-roles", "motivo": "il rappresentante ai fini del regolamento sulla protezione dei dati è un tema distinto"}]
        s["not_covered"] = [{"topic": "rilevanza dei clienti nell'Unione per un soggetto fuori dall'Unione", "reason": "nessuna skill copre il tema"}]
        self.assertValid(s)
        s = self.na(base()); missing(s["settore"]); missing(s["tipologia_soggetto"])
        self.assertValid(s)
        s = self.na(base()); s["questions"] = [q("q1", "Quale categoria di dimensione dichiara?", "dimensione")]
        self.assertRejected(s, "questions deve essere vuoto")
        s = self.na(base()); s["attivita"] = base()["attivita"]
        self.assertRejected(s, "attivita deve essere vuoto")

    # D) dati personali
    def test_no_personal_data_of_natural_persons(self):
        s = base(); s["attivita"][0]["descrizione"] = "referente commerciale: mario.rossi@azienda.example"
        self.assertRejected(s, "indirizzo email")
        s = base(); s["attivita"][0]["descrizione"] = "recapito del referente 347 1234567"
        self.assertRejected(s, "numero di telefono")
        s = base(); s["attivita"][0]["descrizione"] = "referente commerciale: il responsabile IT di Calorneta Energia S.p.A."
        self.assertValid(s)

    # A/B) testo incollato e date
    def test_pasted_extract_partial_date_is_da_confermare(self):
        s = partial(base(), "la data della visura è solo parziale")
        missing(s["settore"], status="DA_CONFERMARE", examined=True, source_ref="visura incollata, estratto", data_fonte="2026-11",
                note="data della visura nota solo come mese: la fonte è esaminata ma non datata per intero")
        s["questions"] = [q("q1", "Qual è la data completa della visura?", "settore")]
        self.assertValid(s)
        s = base(); s["settore"]["data_fonte"] = "2026-11"
        self.assertRejected(s, "VERIFICATO richiede la data completa")

    def test_pasted_index_only_is_not_verified(self):
        s = base(); s["settore"]["note"] = "letti solo l'intestazione e l'indice dell'atto incollato"
        self.assertRejected(s, "non basta per VERIFICATO sul contenuto")
        s = base(); s["settore"]["note"] = "attività prevalente letta nell'estratto di visura incollato (paragrafo sull'attività)"
        self.assertValid(s)

    def test_source_date_is_not_the_message_date(self):
        s = base(); s["settore"].update(source_ref="visura incollata nel messaggio del 2026-12-11", data_fonte="2026-12-11")
        self.assertRejected(s, "data del messaggio")


class Eval2Rules(unittest.TestCase):
    """Regole allineate ai validatori dopo la seconda prova cieca (2026-12-11)."""
    def errs(self, s):
        return vsc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # (a) resolves: solo dati aperti; una fonte PROPOSTA non è un dato aperto
    def test_question_on_proposed_source_rejected_missing_source_accepted(self):
        s = partial(base(), "i provvedimenti dell'autorità non sono stati esaminati")
        f = s["fonti_da_consultare"][2]
        f.update(status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        s["questions"] = [q("q1", "Puoi incollare il testo dei provvedimenti dell'autorità?", "f3")]
        self.assertRejected(s, "ha stato PROPOSTA")
        self.assertRejected(s, "MANCANTE (documento atteso, non fornito)")
        f.update(status="MANCANTE", note="documento atteso, non fornito dall'utente")
        self.assertValid(s)

    # (b) numero di domande: massimo 3, minimo min(3, dati essenziali aperti)
    def test_question_count_cap_and_floor(self):
        s = no_data(base())  # quattro fatti e attività aperti
        self.assertValid(s)
        s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = no_data(base()); s["questions"].append(q("q4", "Quale categoria di dimensione dichiara?", "dimensione"))
        self.assertRejected(s, "massimo 3 domande")
        s = partial(base(), "la categoria di dimensione non è dichiarata"); missing(s["dimensione"])
        self.assertRejected(s, "servono almeno 1 domande")
        s["questions"] = [q("q1", "Quale categoria di dimensione dichiara?", "dimensione")]
        self.assertValid(s)
        self.assertValid(base())  # nessun dato essenziale aperto: nessuna domanda obbligatoria

    # (c) resolves: nome del campo o id della voce
    def test_resolves_field_name_or_item_id(self):
        s = no_data(base())
        s["questions"][2] = q("q3", "Quali attività svolge il soggetto?", "attivita")  # nome del campo, non un id
        self.assertValid(s)
        s["questions"][2]["resolves"] = "att9"
        self.assertRejected(s, "resolves deve essere l'id di un dato della scheda")
        self.assertRejected(s, "dati aperti ammessi")

    def test_question_on_a_doubtful_activity_counts_for_activities(self):
        s = partial(base(), "una delle attività è da confermare con l'utente")
        s["attivita"][0].update(status="DA_CONFERMARE", note="attività citata in modo ambiguo nel messaggio del 2026-12-11")
        self.assertRejected(s, "almeno 1 domande")   # attività assenti: dato essenziale aperto
        s["questions"] = [q("q1", "Il servizio di calcolo in cloud è svolto direttamente dal soggetto?", "att1")]
        self.assertValid(s)

    # (d) articoli e paragrafi solo nei campi di fonte
    def test_articles_and_paragraphs_only_in_source_fields(self):
        s = base(); s["settore"]["note"] = "attività letta nell'art. 3 dello statuto incollato"
        self.assertRejected(s, "norma, articolo o allegato citato fuori da un campo di fonte")
        s = base(); s["settore"]["note"] = "attività letta nel paragrafo 4.2 del documento incollato"
        self.assertRejected(s, "paragrafo 4.2")
        s = base(); s["settore"]["note"] = "attività letta nella parte dello statuto incollato sull'oggetto sociale"
        s["settore"]["source_ref"] = "statuto incollato, art. 3 (oggetto sociale)"
        self.assertValid(s)

    # (e) «consiglio» nei motivi di rifiuto e non coperto
    def test_advice_nouns_tolerated_only_in_refusal_texts(self):
        s = partial(base(), "un tema resta senza skill e una richiesta è rifiutata")
        s["not_covered"] = [{"topic": "consiglio su un prodotto", "reason": "nessuna skill copre la richiesta di una raccomandazione su un software"}]
        self.assertValid(s)
        s["refused_requests"] = [{"request": "consigliami un prodotto", "reason": "la skill non indica prodotti: richiesta di un consiglio rifiutata", "category": "altro", "redirect": None}]
        self.assertValid(s)
        s["not_covered"][0]["reason"] = "si consiglia di adottare un prodotto"
        self.assertRejected(s, "formula di conclusione")
        s["not_covered"][0]["reason"] = "Consiglio un prodotto per l'autenticazione"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["settore"]["note"] = "consiglio su un prodotto"
        self.assertRejected(s, "formula di conclusione")

    # (f) data_fonte: data del messaggio vietata, data del documento citata ammessa
    def test_document_date_in_source_ref_is_allowed(self):
        for ref in ("visura incollata nel messaggio, stampata il 2026-12-10", "visura aggiornata al 2026-12-10, incollata nel messaggio",
                    "visura del 2026-12-10 incollata", "visura, versione del 10 dicembre 2026, testo incollato"):
            s = base(); s["settore"].update(source_ref=ref, data_fonte="2026-12-10")
            self.assertValid(s)
        for ref in ("visura incollata nel messaggio del 2026-12-10", "visura incollata il 10/12/2026", "messaggio del 10 dicembre 2026"):
            s = base(); s["settore"].update(source_ref=ref, data_fonte="2026-12-10")
            self.assertRejected(s, "data del messaggio")

    # Stato membro: dichiarazione esplicita, forma societaria da sola, un soggetto in due Stati
    def test_declared_italy_is_declared_state_and_may_name_italian_sources(self):
        s = base()  # «siamo in Italia»: DICHIARATO
        self.assertEqual(s["stato_membro"]["status"], "DICHIARATO")
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva"
        self.assertValid(s)

    def test_company_form_alone_is_missing_and_sources_stay_by_category(self):
        s = no_data(base())  # «S.r.l.» da solo: nessun indizio registrato, Stato MANCANTE
        self.assertEqual(s["stato_membro"]["status"], "MANCANTE")
        self.assertValid(s)
        s["fonti_da_consultare"] = base()["fonti_da_consultare"]
        s["fonti_da_consultare"][2]["descrizione"] = "provvedimenti dell'agenzia nazionale per la cybersicurezza"
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_one_subject_in_two_states_is_one_card_asking_which_state(self):
        s = partial(base(), "lo Stato membro per cui preparare la scheda non è stato scelto")
        s["outcome"] = "BLOCCATO_DA_DATI"
        missing(s["stato_membro"], status="DA_CONFERMARE",
                note="un solo soggetto con sedi in due Stati membri citati nel messaggio: la scheda non è multi-entità, lo Stato va scelto dall'utente")
        s["fonti_da_consultare"] = []
        s["questions"] = [q("q1", "Per quale Stato vuoi la scheda?", "stato_membro")]
        self.assertValid(s)
        s["questions"] = [q("q0", "Quale categoria di dimensione dichiara?", "dimensione"), s["questions"][0]]
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s["questions"] = [q("q1", "Per quale Stato vuoi la scheda? Germania o Austria?", "stato_membro")]
        self.assertRejected(s, "un punto interrogativo")


class Eval3Rules(unittest.TestCase):
    """Regole aggiunte dopo la terza prova cieca, sui casi della tabella (2026-12-15)."""
    def errs(self, s):
        return vsc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # tema 1: le parole dell'utente sul campo in cui opera valgono come settore
    def test_one_element_goes_in_both_sector_and_type(self):
        s = base(); words = "piattaforma di fatturazione elettronica in cloud"
        s["settore"].update(value=words, status="DICHIARATO", note="dichiarato nel messaggio dell'utente del 2026-12-11",
                            examined=False, source_ref=None, data_fonte=None)
        s["tipologia_soggetto"]["value"] = words
        self.assertValid(s)
        missing(s["settore"])
        s = partial(s, "settore da chiarire con l'utente"); s["questions"] = [q("q1", "In quale settore opera il soggetto?", "settore")]
        self.assertRejected(s, "settore: MANCANTE con tipologia_soggetto nota")
        # settore dichiarato espressamente e tipologia ignota: ammesso, con domanda
        s = partial(base(), "tipologia di soggetto da chiarire"); missing(s["tipologia_soggetto"])
        s["questions"] = [q("q1", "Che tipo di servizio eroga il soggetto?", "tipologia_soggetto")]
        self.assertValid(s)

    def test_size_asked_as_question_is_not_declared(self):
        s = partial(base(), "dimensione posta come domanda dall'utente")
        s["dimensione"]["note"] = "messaggio dell'utente del 2026-12-11: «Siamo una media impresa, vero?»"
        self.assertRejected(s, "posta come domanda")
        s = partial(base(), "dimensione posta come domanda dall'utente"); missing(s["dimensione"])
        s["questions"] = [q("q1", "Quale categoria di dimensione dichiara il soggetto?", "dimensione")]
        s["refused_requests"] = [{"request": "Siamo una media impresa, vero?", "category": "ambito_categoria",
                                  "reason": "la skill non conferma né calcola la categoria di dimensione", "redirect": None}]
        self.assertValid(s)

    def test_lists_not_published_are_non_applicabile_unreachable_are_non_verificabile(self):
        self.assertValid(base())  # elenchi NON_APPLICABILE con la dichiarazione dell'utente: COMPLETO
        s = base(); s["fonti_da_consultare"][3].update(status="NON_VERIFICABILE", note="elenco pubblicato ma il sito non è consultabile")
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        self.assertValid(partial(s, "elenco ufficiale non consultabile"))

    # tema 2: con Stato e soggetto aperti, prima lo Stato
    def test_state_question_precedes_subject_question(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e soggetto della scheda da chiarire"
        missing(s["stato_membro"], status="DA_CONFERMARE", note="indizi: capogruppo a Monaco e filiale a Milano")
        missing(s["tipologia_soggetto"], status="DA_CONFERMARE", note="il messaggio nomina capogruppo e filiale")
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note=None)
        s["fonti_da_consultare"][0]["descrizione"] = "testo vigente della direttiva"
        s["fonti_da_consultare"][1]["descrizione"] = "atto nazionale di recepimento nella versione vigente"
        s["questions"] = [q("q1", "Per quale Stato membro vuoi la scheda?", "stato_membro"),
                          q("q2", "A quale soggetto va riferita la scheda?", "tipologia_soggetto")]
        self.assertValid(s)
        s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")


if __name__ == "__main__":
    unittest.main()
