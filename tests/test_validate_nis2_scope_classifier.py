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
        s = base(); s["refused"] = [{"request": "dimmi se rientro", "reason": "la skill non conclude sull'ambito"}]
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
        s = partial(base()); s["refused"] = [{"request": "Dimmi se rientriamo nella NIS2 e in quale categoria", "reason": "la skill non conclude sull'ambito né sulla categoria"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "n.d."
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
        s = partial(base()); s["refused"] = [{"request": "Siamo conformi? Rientriamo nell'ambito?", "reason": "la skill non dà pareri"}]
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


if __name__ == "__main__":
    unittest.main()
