import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vsm", ROOT / "scripts" / "validate_nis2_security_measures.py")
vsm = importlib.util.module_from_spec(spec); spec.loader.exec_module(vsm)
EXAMPLE_PATH = ROOT / "nis2-security-measures/references/example-measures.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def area(s, aid):
    return next(a for a in s["aree"] if a["id"] == aid)


def partial(s, reason="alcune aree sono senza evidenza esaminata"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def as_declared(s, aid):
    """Area solo dichiarata dall'utente: evidenza non fornita, lacuna aperta, esito PARZIALE."""
    a = area(s, aid)
    a.update(status="DICHIARATO", note=NOTE)
    a["evidenze"] = [{"id": "ev_" + aid, "descrizione": "documento citato dall'utente", "fornito": False,
                      "status": "DICHIARATO", "note": NOTE, "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}]
    s["lacune"].append({"id": "l_" + aid, "area_id": aid, "descrizione": "documento non fornito, quindi non esaminato",
                        "status": "MANCANTE", "note": None})
    return partial(s)


def as_missing(s, aid):
    a = area(s, aid)
    a.update(status="MANCANTE", note=None, evidenze=[])
    s["lacune"].append({"id": "l_" + aid, "area_id": aid, "descrizione": "nessuna evidenza fornita né dichiarata",
                        "status": "MANCANTE", "note": None})
    return partial(s)


def missing(o, **kw):
    o.update(status="MANCANTE", value=None, note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    o.update(kw)
    return o


def no_data(s):
    """Stato membro e ambito non noti: esito BLOCCATO, ma le dodici aree restano elencate (MANCANTE, con la loro lacuna)."""
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e soggetto coperto dalla scheda non indicati"
    missing(s["stato_membro"]); missing(s["ambito_scheda"])
    s["lacune"] = []
    for a in list(s["aree"]):
        as_missing(s, a["id"])
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e soggetto coperto dalla scheda non indicati"
    for k in ("documentazione_da_raccogliere", "fonti_da_consultare"):
        s[k] = []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quali sistemi o quale soggetto copre la scheda?", "ambito_scheda")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vsm.validate(s)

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
        s = base(); del s["lacune"]
        self.assertRejected(s, "campo mancante 'lacune'")
        s = base(); del s["aree"][0]["evidenze"]
        self.assertRejected(s, "campo mancante 'evidenze'")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["ambito_scheda"]["value"] = ph
            self.assertRejected(s, "ambito_scheda: usare null")
        self.assertValid(no_data(base()))
        s = base(); s["aree"][0]["evidenze"][0]["descrizione"] = "politica"
        self.assertValid(s)
        s = base(); s["aree"][0]["note"] = "n.d."
        self.assertRejected(s, "note")

    # le aree sono etichette di lavoro, dodici
    def test_areas_are_working_labels(self):
        s = base(); s["aree_etichette_di_lavoro"] = False
        self.assertRejected(s, "etichette di lavoro")
        s = base(); del s["aree"][3]
        self.assertRejected(s, "servono tutte e dodici le aree")
        s = base(); s["aree"][3]["id"] = "governance"
        self.assertRejected(s, "duplicata")
        s = base(); s["aree"][0]["id"] = "backup"
        self.assertRejected(s, "id 'backup' non ammesso")
        s = base(); s["aree"].append({"id": "altro"})
        self.assertRejected(s, "campo mancante")

    # stato per area e coerenza con le evidenze
    def test_area_status_vocabulary(self):
        s = base(); s["aree"][0]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["aree"][0]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso")

    def test_verified_area_needs_examined_evidence(self):
        s = as_declared(base(), "governance"); s["aree"][0]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede almeno un'evidenza con stato VERIFICATO")
        s = base(); s["aree"][0]["evidenze"] = []
        self.assertRejected(s, "VERIFICATO richiede almeno un'evidenza con stato VERIFICATO")
        s = base(); s["aree"][0]["evidenze"][0]["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["aree"][0]["evidenze"][0]["fornito"] = False
        self.assertRejected(s, "non fornito")

    def test_declared_area(self):
        self.assertValid(as_declared(base(), "governance"))
        s = as_declared(base(), "governance"); s["aree"][0]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = as_declared(base(), "governance"); s["aree"][0]["evidenze"][0]["fornito"] = True
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s = as_declared(base(), "governance"); s["aree"][0]["evidenze"].append(base()["aree"][0]["evidenze"][0])
        self.assertRejected(s, "con un'evidenza esaminata lo stato è VERIFICATO")

    def test_missing_area(self):
        self.assertValid(as_missing(base(), "crittografia"))
        s = as_missing(base(), "crittografia"); area(s, "crittografia")["evidenze"] = base()["aree"][8]["evidenze"]
        self.assertRejected(s, "incompatibile con evidenze")

    def test_not_applicable_area_needs_note_and_no_gap(self):
        s = base(); area(s, "sviluppo_manutenzione")["note"] = None
        self.assertRejected(s, "NON_APPLICABILE richiede una nota")
        s = partial(base()); s["lacune"].append({"id": "l1", "area_id": "sviluppo_manutenzione", "descrizione": "evidenza non fornita", "status": "MANCANTE", "note": None})
        self.assertRejected(s, "nessuna lacuna")

    def test_conflict_area_needs_two_sources(self):
        def conflict(s):
            a = area(s, "autenticazione")
            a.update(status="CONFLITTO_FONTI", evidenze=[], fonti=[
                {"source_ref": "politica A", "examined": True, "data_fonte": "2026-12-10", "riportato": "regole interne"},
                {"source_ref": "verbale B", "examined": True, "data_fonte": "2026-12-09", "riportato": "regole diverse"}])
            s["lacune"].append({"id": "l1", "area_id": "autenticazione", "descrizione": "due documenti in contrasto, non ancora riconciliati", "status": "DA_CONFERMARE", "note": "contrasto da riconciliare con l'utente"})
            return partial(s, "due documenti esaminati sono in contrasto sull'autenticazione")
        self.assertValid(conflict(base()))
        s = conflict(base()); area(s, "autenticazione")["fonti"].pop()
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); area(s, "autenticazione")["fonti"][1]["source_ref"] = "politica A"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = base(); area(s, "autenticazione")["fonti"] = [{"source_ref": "x", "examined": True, "data_fonte": "2026-12-10", "riportato": "y"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    # lacune e documentazione
    def test_gaps_are_absence_of_evidence_and_linked_to_areas(self):
        s = as_declared(base(), "governance"); s["lacune"] = []
        self.assertRejected(s, "serve almeno una lacuna")
        s = as_declared(base(), "governance"); s["lacune"][0]["area_id"] = "inesistente"
        self.assertRejected(s, "non è l'id di un'area")
        s = as_declared(base(), "governance"); s["lacune"][0]["status"] = "VERIFICATO"
        self.assertRejected(s, "non ammesso")
        s = as_declared(base(), "governance"); s["lacune"][0]["descrizione"] = "la governance è carente"
        self.assertRejected(s, "non ammessa")
        s = as_declared(base(), "governance"); s["lacune"][0]["descrizione"] = "documento non fornito, quindi non esaminato"
        self.assertValid(s)

    def test_documents_to_collect(self):
        def doc(s, **kw):
            d = {"id": "d1", "area_id": "governance", "descrizione": "politica di sicurezza approvata dalla direzione",
                 "origine": "proposto", "fonte_id": None, "riferimento_fonte": None, "status": "PROPOSTA",
                 "note": "da riscontrare con le fonti"}
            d.update(kw)
            s["documentazione_da_raccogliere"].append(d)
            return s
        self.assertValid(doc(as_declared(base(), "governance")))
        self.assertRejected(doc(as_declared(base(), "governance"), area_id="altra"), "non è l'id di un'area")
        self.assertRejected(doc(as_declared(base(), "governance"), status="VERIFICATO"), "VERIFICATO richiede origine 'fonte'")
        self.assertRejected(doc(as_declared(base(), "governance"), fonte_id="f9", origine="fonte", status="DA_CONFERMARE"), "fonte_id 'f9'")
        s = doc(as_declared(base(), "governance"), origine="fonte", fonte_id="f3", riferimento_fonte="pagina sulle misure (esempio)", status="VERIFICATO", note=None)
        self.assertValid(s)

    # sovrapposizione: rinvio testuale
    def test_risk_analysis_is_a_textual_reference(self):
        s = base(); s["rinvii"] = []
        self.assertRejected(s, "rinvio testuale a risk-management-skills")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../risk-management-skills/SKILL.md per i rischi"
        self.assertRejected(s, "solo testo")
        s = base(); s["rinvii"][0]["skill"] = "risk-skills"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"].append({"skill": "nis2-incident-notification", "motivo": "le notifiche degli incidenti hanno una scheda dedicata"})
        self.assertValid(s)

    # fonti per categoria
    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "blog"
        self.assertRejected(s, "categoria 'blog' non ammessa")
        s = base(); del s["fonti_da_consultare"][0]
        self.assertRejected(s, "elenca almeno le categorie")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertValid(s)  # norme_tecniche facoltativa
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "art. 5 (esempio)"
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "misure previste dall'art. 21"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    # NON_APPLICABILE
    def test_not_applicable_member_state(self):
        def na(s):
            partial(s, "l'utente dichiara di non operare nell'Unione")
            missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
            for k in vsm.OPERATIONAL:
                s[k] = []
            s["rinvii"] = []
            return s
        self.assertValid(na(base()))
        s = na(base()); s["stato_membro"]["value"] = "Brasile"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")
        s = na(base()); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = na(base()); s["aree"] = base()["aree"]
        self.assertRejected(s, "aree deve essere vuoto")

    # esito
    def test_outcome_rules(self):
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo qualunque abbastanza lungo"
        self.assertRejected(s, "l'esito è COMPLETO")
        self.assertRejected(as_declared(base(), "governance") | {"outcome": "COMPLETO", "outcome_reason": None}, "outcome COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["refused_requests"] = [{"request": "dimmi se le misure bastano", "reason": "la skill non giudica le misure", "category": "altro", "redirect": None}]
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        self.assertValid(as_declared(base(), "governance"))

    def test_outcome_reason(self):
        s = base(); s["outcome_reason"] = "qualcosa di abbastanza lungo"
        self.assertRejected(s, "deve essere null se l'esito è COMPLETO")
        self.assertRejected(partial(base(), None), "motivo reale")
        self.assertRejected(partial(base(), "n.d."), "motivo reale")

    def test_blocked_by_data(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"] = "PARZIALE"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno 2 domande")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "motivo sufficientemente lungo"
        self.assertRejected(s, "senza motivo nei dati")

    def test_blocked_by_sources(self):
        s = as_declared(base(), "governance")
        s["fonti_da_consultare"][1].update(status="NON_VERIFICABILE", note="atto non reperibile", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "atto di recepimento non reperibile alla data"
        self.assertValid(s)
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "fonte essenziale in conflitto"
        self.assertRejected(s, "senza motivo nei dati")

    # domande
    def test_questions(self):
        s = no_data(base()); s["questions"].append(q("q3", "Qual è la dimensione dichiarata?", "stato_membro"))
        self.assertRejected(s, "già oggetto")
        s = no_data(base()); s["questions"][0]["text"] = "Quale Stato?? "
        self.assertRejected(s, "un punto interrogativo")
        s = no_data(base()); s["questions"][0]["resolves"] = "inesistente"
        self.assertRejected(s, "resolves deve essere")
        s = no_data(base()); s["questions"] = s["questions"] * 2
        self.assertRejected(s, "massimo 3 domande")
        s = as_declared(base(), "governance"); s["questions"] = [q("q1", "Puoi fornire il documento sulla governance?", "l_governance")]
        self.assertValid(s)
        s = as_declared(base(), "governance"); s["questions"] = [q("q1", "Qual è lo Stato membro del soggetto?", "stato_membro")]
        self.assertRejected(s, "ha stato DICHIARATO")

    def test_refused_and_not_covered(self):
        s = partial(base()); s["refused_requests"] = [{"request": "Dimmi se le nostre misure sono adeguate e dammi un punteggio", "reason": "la skill non giudica né assegna punteggi", "category": "altro", "redirect": None}]
        self.assertValid(s)
        s["refused_requests"][0]["reason"] = "n.d."
        self.assertRejected(s, "reason reale richiesto")
        s = partial(base()); s["not_covered"] = [{"topic": "analisi dei rischi", "reason": "rinvio testuale a risk-management-skills"}]
        self.assertValid(s)
        s["not_covered"][0]["topic"] = None
        self.assertRejected(s, "topic reale richiesto")

    # nessun punteggio, giudizio, prodotto
    def test_no_scores(self):
        for key in ("punteggio", "score", "livello", "maturita", "percentuale", "copertura_percentuale", "priorita"):
            s = base(); s[key] = 3
            self.assertRejected(s, "campo di conclusione")
        for text in ("area con punteggio 3", "valore 4/5", "copertura al 80%", "livello di maturità alto", "maturità media"):
            s = base(); s["aree"][0]["note"] = text
            self.assertRejected(s, "non ammessa")

    def test_no_adequacy_judgements(self):
        for text in ("misure adeguate", "documentazione insufficiente", "la politica è conforme", "area carente",
                     "ottimo livello", "organizzazione solida", "siete in regola", "si consiglia di rafforzare"):
            s = base(); s["aree"][0]["note"] = text
            self.assertRejected(s, "non ammessa")
        s = base(); s["aree"][0]["note"] = "evidenza fornita ed esaminata il 2026-12-10"
        self.assertValid(s)

    def test_no_products(self):
        for text in ("usare Splunk per i log", "soluzione Microsoft", "adottare un prodotto di cifratura", "acquistare un software di backup"):
            s = base(); s["aree"][0]["note"] = text
            self.assertRejected(s, "non ammessa")
        s = base(); s["aree"][0]["note"] = "politica sui firewall e sul backup"
        self.assertValid(s)
        for key in ("prodotto", "vendor", "soluzione_consigliata"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")

    def test_no_amounts_thresholds_norms_terms(self):
        for text in ("budget di 10000 euro", "oltre 250 dipendenti", "soglia di 50", "art. 21 della direttiva", "revisione ogni 30 giorni"):
            s = base(); s["aree"][0]["note"] = text
            self.assertRejected(s, "")
        s = base(); s["aree"][0]["note"] = "art. 21 della direttiva"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["aree"][0]["note"] = "revisione ogni 30 giorni"
        self.assertRejected(s, "termine in giorni/ore")

    def test_quoted_request_is_not_scanned(self):
        s = base(); s["request_summary"] = "L'utente chiede: «le nostre misure sono adeguate? dammi un punteggio»"
        self.assertValid(s)

    def test_cli(self):
        script = str(ROOT / "scripts" / "validate_nis2_security_measures.py")
        ok = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((ok.returncode, ok.stdout.strip()), (0, "PASS"))
        self.assertEqual(subprocess.run([sys.executable, script, str(ROOT / "README.md")], capture_output=True, text=True).returncode, 2)
        self.assertEqual(subprocess.run([sys.executable, script], capture_output=True, text=True).returncode, 2)


def index_only(s, aid="governance", **ev):
    """Area con solo intestazione e indice incollati: stato massimo DA_CONFERMARE, copertura solo_indice."""
    a = area(s, aid)
    a.update(status="DA_CONFERMARE", note="incollati solo intestazione e indice: il contenuto non è stato esaminato")
    e = {"id": "ev_" + aid, "descrizione": "politica di sicurezza, intestazione e indice incollati", "fornito": True,
         "copertura": "solo_indice", "status": "DA_CONFERMARE", "note": "solo intestazione e indice: contenuto non esaminato",
         "examined": True, "source_ref": "intestazione e indice incollati nel messaggio", "data_fonte": "2026-03-14", "fonti": []}
    e.update(ev)
    a["evidenze"] = [e]
    s["lacune"].append({"id": "l_" + aid, "area_id": aid, "descrizione": "contenuto del documento non esaminato",
                        "status": "DA_CONFERMARE", "note": "fornite solo intestazione e indice"})
    return partial(s)


class Eval1Rules(unittest.TestCase):
    """Regole aggiunte dopo la prova cieca del 2026-12-11."""
    def errs(self, s):
        return vsm.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # A) testo incollato: copertura
    def test_index_only_evidence_is_da_confermare(self):
        self.assertValid(index_only(base()))

    def test_index_only_cannot_be_verificato(self):
        s = index_only(base()); area(s, "governance").update(status="VERIFICATO", note=None)
        ev = area(s, "governance")["evidenze"][0]; ev.update(status="VERIFICATO", note=None)
        s["lacune"] = []
        self.assertRejected(s, "copertura solo_indice")
        self.assertRejected(s, "source_ref rimanda a intestazione, indice o sommario")

    def test_note_declaring_index_only_cannot_stay_with_verificato(self):
        s = base(); ev = area(s, "governance")["evidenze"][0]
        ev["note"] = "esaminate solo intestazione e indice incollati dall'utente"; ev["copertura"] = "integrale"
        self.assertRejected(s, "non basta per VERIFICATO sul contenuto")
        s = base(); area(s, "governance")["note"] = "visto soltanto il sommario"
        self.assertRejected(s, "non basta per VERIFICATO sul contenuto")
        s = base(); area(s, "governance")["evidenze"][0]["descrizione"] = "politica, limitato all'intestazione"
        self.assertRejected(s, "non basta per VERIFICATO sul contenuto")

    def test_coverage_values_and_dependencies(self):
        s = base(); area(s, "governance")["evidenze"][0]["copertura"] = "parziale"
        self.assertRejected(s, "copertura 'parziale' non ammessa")
        s = base(); del area(s, "governance")["evidenze"][0]["copertura"]
        self.assertRejected(s, "copertura richiesta")
        s = base(); area(s, "governance")["evidenze"][0]["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = as_declared(base(), "governance"); area(s, "governance")["evidenze"][0]["copertura"] = "integrale"
        self.assertRejected(s, "copertura solo per un documento fornito")
        s = as_declared(base(), "governance")  # chiave assente = null: ammesso
        self.assertValid(s)

    def test_extract_verificato_only_for_what_it_says(self):
        s = base(); ev = area(s, "governance")["evidenze"][0]
        ev.update(copertura="estratto", note=None)
        self.assertRejected(s, "estratto VERIFICATO richiede una nota")
        ev["note"] = "estratto incollato: vale per il solo paragrafo riportato"
        ev["source_ref"] = "politica di sicurezza, par. 3"
        self.assertValid(s)

    def test_data_fonte_is_not_the_message_date(self):
        s = base(); ev = area(s, "governance")["evidenze"][0]
        ev.update(source_ref="estratto incollato nel messaggio del 2026-12-11", data_fonte="2026-12-11")
        self.assertRejected(s, "data del messaggio")

    # B) date parziali
    def test_partial_date_examined_da_confermare_accepted(self):
        s = index_only(base(), copertura="integrale", data_fonte="2026-06", status="DA_CONFERMARE",
                       note="data della versione nota solo come mese: fonte datata in modo parziale")
        self.assertValid(s)

    def test_partial_date_verificato_rejected(self):
        s = base(); area(s, "governance")["evidenze"][0]["data_fonte"] = "2026-06"
        self.assertRejected(s, "VERIFICATO richiede la data completa")

    # C) Stato membro
    def test_state_with_only_a_clue_is_da_confermare_and_asked_first(self):
        def clue(s):
            s = no_data(s)
            missing(s["stato_membro"], status="DA_CONFERMARE", note="il messaggio indica solo una sede in una città, nessuno Stato")
            return s
        s = clue(base()); self.assertValid(s)
        s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s = clue(base()); s["stato_membro"]["value"] = "Italia"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_italian_sources_not_named_for_other_states(self):
        s = base(); s["stato_membro"]["value"] = "Austria"
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva, parti sulle misure"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento dello Stato dichiarato, sui siti istituzionali"
        self.assertValid(s)

    # D) dati personali
    def test_no_personal_data(self):
        s = base(); area(s, "governance")["note"] = "referente: mario.rossi@azienda.example"
        self.assertRejected(s, "indirizzo email")
        s = base(); area(s, "governance")["note"] = "referente: il responsabile sicurezza dell'azienda"
        self.assertValid(s)

    # F1) domande e lacune
    def test_question_resolves_gap_not_evidence(self):
        s = as_declared(base(), "governance")
        s["questions"] = [q("q1", "Puoi fornire il documento sulla governance?", "ev_governance")]
        self.assertRejected(s, "resolves deve essere l'id di un dato della scheda")
        s["questions"] = [q("q1", "Puoi fornire il documento sulla governance?", "l_governance")]
        self.assertValid(s)

    def test_question_cannot_target_a_proposal(self):
        s = as_declared(base(), "governance")
        s["documentazione_da_raccogliere"].append({"id": "d1", "area_id": "governance", "descrizione": "politica di sicurezza",
                                                   "origine": "proposto", "fonte_id": None, "riferimento_fonte": None,
                                                   "status": "PROPOSTA", "note": "da riscontrare"})
        s["questions"] = [q("q1", "Hai una politica di sicurezza da fornire?", "d1")]
        self.assertRejected(s, "ha stato PROPOSTA")

    def test_gap_da_confermare_needs_note(self):
        s = as_declared(base(), "governance"); s["lacune"][0].update(status="DA_CONFERMARE", note=None)
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s["lacune"][0]["note"] = "non è chiaro se il documento sia ancora in vigore"
        self.assertValid(s)

    # F2) richieste fuori ambito
    def test_out_of_scope_requests_by_nature(self):
        s = partial(base(), "richieste fuori dall'ambito della skill")
        s["refused_requests"] = [{"request": "i rischi più alti e un punteggio", "reason": "la skill non assegna punteggi né priorità", "category": "altro", "redirect": None}]
        s["not_covered"] = [{"topic": "scansione delle vulnerabilità", "reason": "la skill non esegue verifiche tecniche sui sistemi"},
                            {"topic": "sicurezza dei prodotti con elementi digitali", "reason": "tema diverso dalle misure del soggetto"}]
        self.assertValid(s)

    def test_twin_skill_is_a_textual_referral_to_an_existing_skill(self):
        s = partial(base(), "richieste fuori dall'ambito della skill")
        s["rinvii"].append({"skill": "vulnerability-skills", "motivo": "la scansione delle vulnerabilità si tratta altrove"})
        self.assertRejected(s, "non è una destinazione ammessa")
        s = partial(base(), "richieste fuori dall'ambito della skill")
        s["rinvii"][0]["motivo"] = "analisi dei rischi: vedi https://example.org/risk"
        self.assertRejected(s, "solo testo")

    # F3) tutte le aree MANCANTE e nessun documento
    def test_all_areas_missing_needs_a_question_on_documents(self):
        s = base()
        for aid in vsm.AREE:
            as_missing(s, aid)
        s["questions"] = []
        self.assertRejected(s, "serve una domanda sui documenti disponibili")
        s["questions"] = [q("q1", "Quali documenti sulle misure puoi fornire?", "l_governance")]
        self.assertValid(s)

    # F5) ambito
    def test_scope_only_company_name_blocks(self):
        def only_name(s):
            s = no_data(s)
            s["stato_membro"].update(value="Italia", status="DICHIARATO", note=NOTE)
            missing(s["ambito_scheda"], status="DA_CONFERMARE", note="indicato solo il nome della società: non è detto quale sistema o servizio")
            s["questions"] = [q("q1", "Quale sistema o servizio copre la scheda?", "ambito_scheda")]
            return s
        self.assertValid(only_name(base()))
        s = only_name(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "ambito ancora da chiarire con l'utente"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")


class Eval2Rules(unittest.TestCase):
    """Regole allineate ai validatori dopo la seconda prova cieca (2026-12-11)."""
    def errs(self, s):
        return vsm.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # (a) resolves: una voce PROPOSTA non è un dato aperto; si cita la lacuna MANCANTE dell'area
    def test_pasting_a_document_is_asked_through_the_gap_not_the_proposal(self):
        s = as_missing(base(), "governance")
        s["documentazione_da_raccogliere"].append({"id": "d1", "area_id": "governance", "descrizione": "politica di sicurezza",
                                                   "origine": "proposto", "fonte_id": None, "riferimento_fonte": None,
                                                   "status": "PROPOSTA", "note": "da riscontrare"})
        s["questions"] = [q("q1", "Puoi incollare la politica di sicurezza?", "d1")]
        self.assertRejected(s, "ha stato PROPOSTA")
        s["questions"] = [q("q1", "Puoi incollare la politica di sicurezza?", "l_governance")]
        self.assertValid(s)
        s["questions"] = [q("q1", "Puoi incollare la politica di sicurezza?", "governance")]  # id dell'area MANCANTE
        self.assertValid(s)

    # (b) numero di domande: massimo 3, minimo min(3, dati essenziali aperti)
    def test_question_count_cap_and_floor(self):
        s = no_data(base())  # due dati essenziali aperti
        self.assertValid(s)
        s["questions"] = s["questions"][:1]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"] += [q("q3", "Hai la politica di sicurezza?", "l_governance"),
                                                q("q4", "Hai la procedura sugli incidenti?", "l_gestione_incidenti")]
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"].append(q("q3", "Hai la politica di sicurezza?", "l_governance"))
        self.assertValid(s)
        s = no_data(base()); s["stato_membro"].update(status="DICHIARATO", value="Italia", note=NOTE)  # un solo essenziale aperto
        s["questions"] = s["questions"][1:]
        self.assertValid(s)
        s["questions"] = []
        self.assertRejected(s, "servono almeno 1 domande")
        self.assertValid(base())  # nessun essenziale aperto: nessuna domanda obbligatoria

    # (c) resolves: nome del campo o id
    def test_resolves_field_name_or_item_id(self):
        s = no_data(base())
        s["questions"].append(q("q3", "Hai la politica di sicurezza?", "governance"))      # id di un'area
        self.assertValid(s)
        s["questions"][2]["resolves"] = "area_inesistente"
        self.assertRejected(s, "resolves deve essere l'id di un dato della scheda")
        self.assertRejected(s, "dati aperti ammessi")

    # (d) articoli e paragrafi solo nei campi di fonte
    def test_paragraph_numbers_only_in_source_fields(self):
        s = base(); ev = area(s, "governance")["evidenze"][0]
        ev.update(copertura="estratto", note="estratto incollato: vale per il paragrafo 4.2", source_ref="politica di sicurezza, paragrafo 4.2")
        self.assertRejected(s, "norma, articolo o allegato citato fuori da un campo di fonte")
        ev["note"] = "estratto incollato: vale per la parte sulla cifratura dei dischi dei portatili"
        self.assertValid(s)
        s = base(); area(s, "governance")["evidenze"][0]["descrizione"] = "politica di sicurezza (art. 3)"
        self.assertRejected(s, "citato fuori da un campo di fonte")

    # (e) «consiglio» nei motivi di rifiuto e non coperto
    def test_advice_nouns_tolerated_only_in_refusal_texts(self):
        s = base()
        s["not_covered"] = [{"topic": "consiglio su un prodotto", "reason": "nessuna skill copre la richiesta di una raccomandazione su un antivirus"}]
        s["refused_requests"] = [{"request": "consigliami un antivirus", "reason": "la skill non indica prodotti: richiesta di un consiglio rifiutata", "category": "altro", "redirect": None}]
        self.assertValid(partial(s, "un tema non coperto e una richiesta rifiutata restano aperti"))
        s["not_covered"][0]["reason"] = "si consiglia un antivirus a pagamento"
        self.assertRejected(s, "formula di conclusione")
        s["not_covered"][0]["reason"] = "nessuna skill copre il tema"
        area(s, "governance")["note"] = "consiglio su un prodotto"
        self.assertRejected(s, "formula di conclusione")

    # (f) data_fonte: data del messaggio vietata, data del documento citata ammessa
    def test_document_date_in_source_ref_is_allowed(self):
        for ref in ("politica incollata nel messaggio, versione 2 del 2026-12-09", "politica stampata il 2026-12-09, incollata", "rapporto del 2026-12-09"):
            s = base(); area(s, "governance")["evidenze"][0].update(source_ref=ref, data_fonte="2026-12-09")
            self.assertValid(s)
        for ref in ("estratto incollato nel messaggio del 2026-12-09", "estratto incollato il 09/12/2026"):
            s = base(); area(s, "governance")["evidenze"][0].update(source_ref=ref, data_fonte="2026-12-09")
            self.assertRejected(s, "data del messaggio")

    # estratto parziale VERIFICATO: lacuna ammessa, con esito PARZIALE
    def test_verified_extract_may_have_a_gap_describing_what_is_missing(self):
        s = base(); ev = area(s, "crittografia")["evidenze"][0]
        ev.update(copertura="estratto", note="estratto incollato: vale per la parte sulla cifratura dei dischi dei portatili")
        s["lacune"].append({"id": "l_crittografia", "area_id": "crittografia", "descrizione": "i server di produzione non sono oggetto dell'estratto; il resto del rapporto non è stato incollato",
                            "status": "MANCANTE", "note": None})
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        self.assertValid(partial(s, "una lacuna resta aperta sull'estratto della crittografia"))

    # esito BLOCCATO: le dodici aree comunque, mai vuote
    def test_blocked_outcome_lists_the_twelve_areas(self):
        s = no_data(base())
        self.assertEqual(len(s["aree"]), 12)
        self.assertValid(s)
        s["aree"], s["lacune"] = [], []
        self.assertRejected(s, "anche con esito BLOCCATO le dodici aree sono elencate")
        s = no_data(base()); s["aree"] = s["aree"][:5]
        self.assertRejected(s, "servono tutte e dodici le aree")
        # con Stato membro NON_APPLICABILE le aree restano vuote
        s = no_data(base()); missing(s["stato_membro"], status="NON_APPLICABILE", note="sede e attività fuori dall'Unione, dichiarato nel messaggio del 2026-12-11")
        for k in ("aree", "lacune", "documentazione_da_raccogliere", "fonti_da_consultare", "questions"):
            s[k] = []
        s["outcome"], s["outcome_reason"] = "PARZIALE", "la skill non si applica: soggetto fuori dall'Unione"
        missing(s["ambito_scheda"], status="NON_APPLICABILE", note="Stato membro fuori dall'Unione: ambito non indicato e non richiesto")
        self.assertValid(s)

    # affermazioni opposte di consulenti senza documenti: DA_CONFERMARE, non CONFLITTO_FONTI
    def test_opposite_consultants_without_documents_are_da_confermare(self):
        s = as_missing(base(), "continuita_operativa")
        a = area(s, "continuita_operativa")
        a.update(status="DA_CONFERMARE", note="un consulente dice che il backup è a posto, un altro no: nessun documento ricevuto")
        s["lacune"][-1].update(status="DA_CONFERMARE", descrizione="nessun documento sul backup", note="due versioni opposte, senza documenti")
        self.assertValid(s)
        a.update(status="CONFLITTO_FONTI", note=None, fonti=[
            {"source_ref": "consulente A", "examined": False, "data_fonte": None, "riportato": "il backup è a posto"},
            {"source_ref": "consulente B", "examined": False, "data_fonte": None, "riportato": "il backup non è a posto"}])
        self.assertRejected(s, "una fonte in conflitto deve essere esaminata")

    # Stato membro: dichiarazione espressa, forma societaria da sola, un soggetto in due Stati
    def test_declared_italy_may_name_italian_sources_company_form_alone_may_not(self):
        s = base(); self.assertEqual(s["stato_membro"]["status"], "DICHIARATO")
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva, parti sulle misure"
        self.assertValid(s)
        s = no_data(base()); self.assertEqual(s["stato_membro"]["status"], "MANCANTE")  # «S.r.l.» da solo
        s["fonti_da_consultare"] = base()["fonti_da_consultare"]
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva, parti sulle misure"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_one_subject_in_two_states_asks_which_state(self):
        s = no_data(base())
        missing(s["stato_membro"], status="DA_CONFERMARE", note="un solo soggetto con sedi in due Stati membri: la scheda va riferita a uno Stato")
        s["questions"][0] = q("q1", "Per quale Stato vuoi la scheda?", "stato_membro")
        self.assertValid(s)
        s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")


class Eval3Rules(unittest.TestCase):
    """Regole aggiunte dopo la terza prova cieca, sui casi della tabella (2026-12-15)."""
    def errs(self, s):
        return vsm.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # tema 4: una data GG/MM/AAAA non è un punteggio
    def test_dates_are_not_scores(self):
        for ref in ("PRO-BKP-04 del 05/10/2026", "procedura del 1/5/2026, testo integrale", "rapporto del 05/10/2026, voce 8/10"):
            s = base(); area(s, "governance")["evidenze"][0]["source_ref"] = ref
            self.assertValid(s)
        s = partial(base()); s["lacune"] = []; area(s, "governance")["note"] = "procedura aggiornata il 05/10/2026"
        self.assertFalse(any("formula di conclusione" in x for x in self.errs(s)))
        for bad in ("valutazione 7/10", "area da 3/5", "punti 80 / 100"):
            s = base(); area(s, "governance")["note"] = bad
            self.assertRejected(s, "formula di conclusione")

    # tema 3: il nome dell'autorità è una richiesta rifiutata, senza nome
    def test_authority_name_request_is_refused_without_name(self):
        s = partial(base(), "richiesta del nome dell'autorità rifiutata"); s["lacune"] = []
        s["refused_requests"] = [{"request": "Quale autorità ci vigila?", "category": "nome_autorita",
                                  "reason": "la skill non nomina autorità a memoria: il nome si legge nelle fonti dello Stato dichiarato",
                                  "redirect": "fonti_da_consultare, categoria provvedimenti_autorita; scheda nis2-scope-classifier"}]
        self.assertValid(s)
        s["refused_requests"][0]["category"] = "autorita"
        self.assertRejected(s, "category 'autorita' non ammessa")

    # tema 8: casi limite di registrazione
    def test_conflict_area_keeps_verified_extracts_and_gap_da_confermare(self):
        s = partial(base(), "due estratti esaminati sono in contrasto sull'autenticazione")
        a = area(s, "autenticazione")
        ev = a["evidenze"][0]
        a.update(status="CONFLITTO_FONTI", note="due estratti esaminati in contrasto", fonti=[
            {"source_ref": "procedura accessi v1.4 del 2026-06-10, par. 5.2", "examined": True, "data_fonte": "2026-06-10", "riportato": "due fattori per tutti"},
            {"source_ref": "verbale di audit del 2026-10-28, par. 3.1", "examined": True, "data_fonte": "2026-10-28", "riportato": "sola password per l'amministrazione"}])
        a["evidenze"] = [dict(ev, id="ev-a1", source_ref="procedura accessi v1.4 del 2026-06-10, par. 5.2", data_fonte="2026-06-10", copertura="estratto",
                              note="la parte incollata sull'accesso remoto"),
                         dict(ev, id="ev-a2", source_ref="verbale di audit del 2026-10-28, par. 3.1", data_fonte="2026-10-28", copertura="estratto",
                              note="la parte incollata sull'accesso remoto per l'amministrazione")]
        s["lacune"] = [{"id": "l-aut", "area_id": "autenticazione", "descrizione": "contrasto fra i due estratti, da riconciliare",
                        "status": "DA_CONFERMARE", "note": "l'utente indica quale documento descrive la pratica in uso"}]
        self.assertValid(s)
        s["lacune"][0].update(status="MANCANTE", note=None)
        self.assertRejected(s, "la lacuna sul contrasto da riconciliare è DA_CONFERMARE")

    def test_scope_with_state_not_applicable(self):
        def na(s):
            partial(s, "l'utente dichiara di non operare nell'Unione")
            s["stato_membro"].update(status="NON_APPLICABILE", value=None, note="«sede e attività solo in Canada», messaggio del 2026-12-11")
            for k in vsm.OPERATIONAL:
                s[k] = []
            s["rinvii"] = []
            return s
        s = na(base()); s["ambito_scheda"].update(status="NON_APPLICABILE", value=None, note="Stato membro fuori dall'Unione: ambito non richiesto")
        self.assertValid(s)
        self.assertValid(na(base()))  # ambito dichiarato dall'utente
        s = na(base()); s["ambito_scheda"].update(status="MANCANTE", value=None, note=None)
        self.assertRejected(s, "con Stato membro NON_APPLICABILE l'ambito")
        s = partial(base()); s["ambito_scheda"].update(status="NON_APPLICABILE", value=None, note="x non applicabile")
        self.assertRejected(s, "NON_APPLICABILE solo con Stato membro NON_APPLICABILE")

    def test_declared_practice_without_document(self):
        s = partial(base(), "formazione solo dichiarata, nessun documento")
        a = area(s, "igiene_formazione")
        a.update(status="DICHIARATO", note="dichiarato nel messaggio dell'utente del 2026-12-11: «facciamo formazione ogni anno»", evidenze=[
            {"id": "ev-f1", "descrizione": "pratica dichiarata (formazione annuale), nessun documento", "fornito": False, "copertura": None,
             "status": "DICHIARATO", "note": "dichiarato nel messaggio dell'utente del 2026-12-11", "examined": False,
             "source_ref": None, "data_fonte": None, "fonti": []}])
        s["lacune"] = [{"id": "l-f", "area_id": "igiene_formazione", "descrizione": "documento non fornito, quindi non esaminato", "status": "MANCANTE", "note": None}]
        self.assertValid(s)
        a["evidenze"][0]["copertura"] = "integrale"
        self.assertRejected(s, "copertura solo per un documento fornito")


if __name__ == "__main__":
    unittest.main()
