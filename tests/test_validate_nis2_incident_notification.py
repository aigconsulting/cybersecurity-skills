import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vin", ROOT / "scripts" / "validate_nis2_incident_notification.py")
vin = importlib.util.module_from_spec(spec); spec.loader.exec_module(vin)
EXAMPLE_PATH = ROOT / "nis2-incident-notification/references/example-incident.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(o, **kw):
    o.update(status="MANCANTE", value=None, note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    o.update(kw)
    return o


def partial(s, reason="fasi, termini e fonti non ancora esaminati con l'utente"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def unexamine(f):
    f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
    return f


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessun fatto sull'incidente e Stato membro non indicati"
    missing(s["stato_membro"]); missing(s["significativita_dichiarata"]); missing(s["dati_personali_coinvolti"])
    for k in ("cronologia", "destinatari", "fasi", "termini", "evidenze", "fonti_da_consultare", "rinvii"):
        s[k] = []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quando e come è stato rilevato l'incidente?", "cronologia"),
                      q("q3", "Il soggetto ha già riconosciuto l'incidente come significativo?", "significativita_dichiarata")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vin.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura, segnaposto
    def test_example_passes(self):
        self.assertValid(base())

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["termini"]
        self.assertRejected(s, "campo mancante 'termini'")
        s = base(); del s["cronologia"][0]["data_ora"]
        self.assertRejected(s, "campo mancante 'data_ora'")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["cronologia"][0]["descrizione"] = ph
            self.assertRejected(s, "descrizione reale richiesta")
        s = base(); s["cronologia"][2]["destinatario_id"] = None
        self.assertValid(s)
        s = base(); s["fasi"][0]["contenuto"][0]["note"] = "TBD"
        self.assertRejected(s, "note")
        s = base(); s["fasi"][0]["contenuto"][0]["elemento"] = "campo breve"
        self.assertValid(s)

    # date: complete, incomplete, null
    def test_dates_full_partial_or_null(self):
        for ok in ("2026-12-09", "2026-12", "2026", "2026-12-09T11:30", "2026-12-09T11:30:15Z", None):
            s = base(); s["cronologia"][1]["data_ora"] = ok
            if ok is None:
                s = partial(s); s["cronologia"][1].update(status="DA_CONFERMARE", note="ora non nota")
                s["questions"] = [q("q1", "A che ora si è svolta la valutazione?", "e2")]
            self.assertValid(s)
        for bad in ("ieri", "2026-13-01", "09/12/2026", "da definire", "2026-12-09 08:30"):
            s = base(); s["cronologia"][1]["data_ora"] = bad
            self.assertRejected(s, "data_ora")

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["cronologia"][0]["status"] = "DICHIARAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["cronologia"][0]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); s["cronologia"][2]["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["cronologia"][2]["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); s["evidenze"][0].update(examined=False, data_fonte=None)
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_dichiarato_needs_reference_and_chat_never_verified(self):
        s = base(); s["cronologia"][0]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["cronologia"][0]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["cronologia"][0].update(examined=True, source_ref="log", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")

    def test_event_with_known_status_needs_date(self):
        s = base(); s["cronologia"][0]["data_ora"] = None
        self.assertRejected(s, "richiede il dato")
        s = base(); s["cronologia"][0].update(status="MANCANTE", note=None)
        self.assertRejected(s, "MANCANTE richiede dato null")

    def test_conflict_needs_two_distinct_sources(self):
        def conflict(s):
            partial(s, "due documenti riportano ore diverse per il rilevamento")
            missing(s["cronologia"][0], status="CONFLITTO_FONTI", data_ora=None, fonti=[
                {"source_ref": "registro A", "examined": True, "data_fonte": "2026-12-10", "riportato": "mattina"},
                {"source_ref": "ticket B", "examined": True, "data_fonte": "2026-12-10", "riportato": "pomeriggio"}])
            s["cronologia"][0].pop("value")
            s["questions"] = [q("q1", "Quale documento fa fede per l'ora di rilevamento?", "e1")]
            return s
        c = conflict(base()); c["outcome"] = "PARZIALE"
        self.assertEqual([x for x in self.errs(c) if "value" in x], [])
        s = conflict(base()); s["cronologia"][0]["fonti"] = s["cronologia"][0]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["cronologia"][0]["fonti"][1]["source_ref"] = "registro A"
        self.assertRejected(s, "almeno due fonti documentali distinte")

    # cronologia
    def test_chronology_must_be_in_order(self):
        s = base(); s["cronologia"][1]["data_ora"] = "2026-12-09T07:00"
        self.assertRejected(s, "in ordine")
        s = base(); s["cronologia"][1]["data_ora"] = "2026-12-09"
        self.assertValid(s)
        s = base(); s["cronologia"][1]["data_ora"] = "2026-12"
        self.assertValid(s)

    def test_event_recipient_reference(self):
        s = base(); s["cronologia"][2]["destinatario_id"] = "d9"
        self.assertRejected(s, "non è l'id di un destinatario")
        s = base(); s["cronologia"][0]["destinatario_id"] = "d1"
        self.assertRejected(s, "solo per gli eventi di tipo comunicazione")
        s = base(); s["cronologia"][0]["evento"] = "scoperta"
        self.assertRejected(s, "evento 'scoperta' non ammesso")

    # destinatari, fasi: letti dalla fonte esaminata
    def test_items_read_from_source_need_verified_source(self):
        s = base(); s["destinatari"][0]["fonte_id"] = "f9"
        self.assertRejected(s, "fonte_id 'f9' non è l'id")
        s = base(); unexamine(s["fonti_da_consultare"][2])
        self.assertRejected(s, "VERIFICATO richiede fonte_id di una fonte con stato VERIFICATO")
        s = base(); s["destinatari"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); s["destinatari"][0]["origine"] = "dichiarato_utente"
        self.assertRejected(s, "VERIFICATO richiede origine 'fonte'")
        s = base(); s["destinatari"][0]["categoria"] = "tutti"
        self.assertRejected(s, "categoria 'tutti' non ammessa")

    def test_proposed_items_stay_proposals(self):
        s = base(); s["destinatari"][1]["status"] = "DICHIARATO"
        self.assertRejected(s, "DICHIARATO richiede origine 'dichiarato_utente'")
        s = base(); s["destinatari"][1]["fonte_id"] = "f3"
        self.assertRejected(s, "solo con origine 'fonte'")
        s = base(); s["fasi"][0]["contenuto"][1]["origine"] = "fonte"
        self.assertRejected(s, "PROPOSTA richiede origine 'proposto'")

    def test_phase_content_requires_verified_phase(self):
        s = partial(base()); s["fasi"][0].update(status="PROPOSTA", origine="proposto", fonte_id=None, riferimento_fonte=None,
                                                  nome="prima comunicazione", note="etichetta di lavoro da riscontrare")
        self.assertRejected(s, "fase senza stato VERIFICATO")
        for e in s["fasi"][0]["contenuto"]:
            e.update(status="PROPOSTA", origine="proposto", fonte_id=None, riferimento_fonte=None, note="da riscontrare")
        s["termini"][0]["status"] = "DA_CONFERMARE"
        s["termini"][0].update(termine_testo=None, decorrenza_testo=None, origine="fonte", note="da leggere nella fonte",
                               riferimento_fonte=None)
        self.assertValid(s)

    # termini: mai a memoria né calcolati
    def test_deadlines_only_read_or_declared(self):
        s = base(); s["termini"][0]["origine"] = "proposto"
        self.assertRejected(s, "origine 'proposto' non ammessa")
        s = base(); s["termini"][0].update(status="PROPOSTA")
        self.assertRejected(s, "stato PROPOSTA non ammesso")
        s = partial(base()); t = s["termini"][0]
        t.update(status="DA_CONFERMARE", note="da leggere nelle istruzioni", fonte_id=None, riferimento_fonte=None, origine="fonte")
        self.assertRejected(s, "termine e decorrenza solo con VERIFICATO")
        t.update(termine_testo=None, decorrenza_testo=None)
        self.assertValid(s)
        s = base(); s["termini"][0]["termine_testo"] = None
        self.assertRejected(s, "richiede termine_testo")
        s = base(); s["termini"][1]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["termini"][0]["fase_id"] = "fa9"
        self.assertRejected(s, "non è l'id di una fase")

    def test_no_computed_or_remembered_terms(self):
        s = base(); s["termini"][0]["descrizione"] = "termine di 24 ore dall'evento"
        self.assertRejected(s, "termine in giorni/ore")
        s = base(); s["termini"][1]["termine_testo"] = "come dichiarato: 24 ore dalla scoperta"
        self.assertValid(s)  # testo riportato così come dichiarato, in un campo di fonte
        for text in ("la scadenza è il 2026-12-10", "scade domani", "entro le 17 del giorno dopo", "notifica in ritardo"):
            s = base(); s["termini"][0]["note"] = text
            self.assertRejected(s, "non ammessa")
        for key in ("data_limite", "scadenza_calcolata", "ritardo"):
            s = base(); s["termini"][0][key] = "2026-12-10"
            self.assertRejected(s, "campo di conclusione")

    # significatività solo dichiarata, nessuna qualificazione
    def test_significance_only_declared(self):
        s = base(); s["significativita_dichiarata"]["value"] = "si"
        self.assertRejected(s, "true, false o null")
        s = base(); s["significativita_dichiarata"]["note"] = "l'incidente è significativo"
        self.assertRejected(s, "non ammessa")
        s = base(); s["significativita_dichiarata"]["note"] = "il soggetto lo ha qualificato come tale (messaggio del 2026-12-11)"
        self.assertValid(s)
        for key in ("incidente_significativo", "qualificazione", "gravita", "notificabile"):
            s = base(); s[key] = True
            self.assertRejected(s, "campo di conclusione")
        s = base(); s["significativita_dichiarata"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_declared_not_significant_blocks_completo(self):
        s = base(); s["significativita_dichiarata"]["value"] = False
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        self.assertValid(partial(s, "il soggetto dichiara che l'incidente non è stato riconosciuto significativo"))

    # sovrapposizione con GDPR-skills/gdpr-breach: solo testo
    def test_personal_data_requires_textual_reference_to_gdpr_breach(self):
        s = base(); s["rinvii"] = []
        self.assertRejected(s, "rinvio testuale a GDPR-skills/gdpr-breach")
        s = base(); s["dati_personali_coinvolti"]["value"] = False; s["rinvii"] = []
        self.assertValid(s)
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../GDPR-skills/gdpr-breach/SKILL.md per la violazione"
        self.assertRejected(s, "solo testo")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-breach"
        self.assertRejected(s, "non è una destinazione ammessa")

    # evidenze
    def test_evidence_rules(self):
        s = base(); s["evidenze"][0]["fornito"] = False
        self.assertRejected(s, "non fornito")
        s = base(); s["evidenze"][1]["fornito"] = True
        self.assertRejected(s, "fornito true ma stato PROPOSTA")
        s = base(); s["evidenze"][0]["categoria"] = "tutto"
        self.assertRejected(s, "categoria 'tutto' non ammessa")
        s = base(); s["evidenze"][1].update(origine="dichiarato_utente", note=None)
        self.assertRejected(s, "richiede una nota che citi il messaggio")
        s = base(); s["evidenze"][1]["origine"] = "fonte"
        self.assertRejected(s, "origine 'fonte' non ammessa")
        s = partial(base()); s["evidenze"][1].update(origine="dichiarato_utente", status="DICHIARATO", note=NOTE)
        self.assertValid(s)

    # fonti
    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][0]
        self.assertRejected(s, "elenca tutte le categorie")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "art. 3 (esempio)"
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "direttiva, art. 23"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    # NON_APPLICABILE
    def test_not_applicable_member_state(self):
        def na(s):
            partial(s, "l'utente dichiara che l'incidente non riguarda l'Unione")
            missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
            for k in vin.OPERATIONAL:
                s[k] = []
            s["rinvii"] = []
            return s
        self.assertValid(na(base()))
        s = na(base()); s["stato_membro"]["value"] = "Svizzera"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")
        s = na(base()); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = na(base()); s["cronologia"] = base()["cronologia"][:1]
        self.assertRejected(s, "cronologia deve essere vuoto")

    # esito
    def test_outcome_rules(self):
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo qualunque abbastanza lungo"
        self.assertRejected(s, "l'esito è COMPLETO")
        for mutate in (lambda s: unexamine(s["fonti_da_consultare"][1]) and s["fonti_da_consultare"][1],
                       lambda s: s["evidenze"][0].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE, fornito=False),
                       lambda s: s["cronologia"][2].update(status="DA_CONFERMARE", data_ora=None, note="data da confermare", examined=False, source_ref=None, data_fonte=None),
                       lambda s: s["dati_personali_coinvolti"].update(status="MANCANTE", value=None, note=None),
                       lambda s: s["refused_requests"].append({"request": "dimmi se è significativo", "reason": "la skill non qualifica gli incidenti", "category": "altro", "redirect": None})):
            s = base(); mutate(s)
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["fasi"][0]["status"] = "PROPOSTA"
        self.assertTrue(self.errs(s))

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
        self.assertRejected(s, "almeno 3 domande")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "motivo sufficientemente lungo"
        self.assertRejected(s, "senza motivo nei dati")
        # Stato membro noto ma nessun evento noto: ancora bloccata
        s = no_data(base()); s["stato_membro"] = base()["stato_membro"]
        s["questions"] = s["questions"][1:]
        self.assertValid(s)

    def test_blocked_by_sources(self):
        s = partial(base()); f = s["fonti_da_consultare"][2]
        f.update(status="NON_VERIFICABILE", note="pagina non raggiungibile", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "istruzioni dell'autorità non raggiungibili alla data"
        # i destinatari letti dalla fonte non più verificata vanno declassati
        s["destinatari"][0].update(status="DA_CONFERMARE", note="fonte non raggiungibile", fonte_id=None, riferimento_fonte=None)
        s["fasi"][0].update(status="DA_CONFERMARE", note="fonte non raggiungibile", fonte_id=None, riferimento_fonte=None)
        s["fasi"][1].update(status="DA_CONFERMARE", note="fonte non raggiungibile", fonte_id=None, riferimento_fonte=None)
        s["fasi"][0]["contenuto"][0].update(status="DA_CONFERMARE", note="fonte non raggiungibile", fonte_id=None, riferimento_fonte=None)
        s["termini"][0].update(status="DA_CONFERMARE", note="fonte non raggiungibile", fonte_id=None, riferimento_fonte=None, termine_testo=None, decorrenza_testo=None)
        self.assertValid(s)

    # domande
    def test_questions(self):
        s = no_data(base()); s["questions"].append(q("q4", "Quali dati personali sono coinvolti?", "dati_personali_coinvolti"))
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][0]["text"] = "Quale Stato membro?? "
        self.assertRejected(s, "un punto interrogativo")
        s = no_data(base()); s["questions"][0]["resolves"] = "inesistente"
        self.assertRejected(s, "resolves deve essere")
        s = no_data(base()); s["questions"][1]["resolves"] = "stato_membro"
        self.assertRejected(s, "già oggetto")
        s = partial(base()); s["questions"] = [q("q1", "Qual è lo Stato membro del soggetto?", "stato_membro")]
        self.assertRejected(s, "ha stato DICHIARATO")

    # rinvii, rifiuti, non coperto, nessun parere
    def test_refused_not_covered_and_quoted_request(self):
        s = partial(base()); s["refused_requests"] = [{"request": "Dimmi se l'incidente è significativo e se siamo in ritardo", "reason": "la skill non qualifica gli incidenti né valuta i tempi", "category": "altro", "redirect": None}]
        self.assertValid(s)
        s["refused_requests"][0]["reason"] = "n.d."
        self.assertRejected(s, "reason reale richiesto")
        s = partial(base()); s["not_covered"] = [{"topic": "azioni verso le autorità", "reason": "la skill non invia nulla"}]
        self.assertValid(s)
        s = base(); s["request_summary"] = "L'utente chiede: «siamo in regola? l'incidente è significativo?»"
        self.assertValid(s)

    def test_no_opinions_or_amounts(self):
        for text in ("siamo in regola", "la comunicazione è adeguata", "si consiglia di notificare subito",
                     "sanzione pari a 100", "importo di 5000 euro", "dovete inviare la relazione",
                     "la notifica è obbligatoria", "incidente significativo per definizione"):
            s = base(); s["cronologia"][1]["descrizione"] = text
            self.assertRejected(s, "non ammessa")
        for key in ("parere", "conformita", "strategia", "esito_procedimento", "punteggio"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")

    def test_cli(self):
        script = str(ROOT / "scripts" / "validate_nis2_incident_notification.py")
        ok = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((ok.returncode, ok.stdout.strip()), (0, "PASS"))
        self.assertEqual(subprocess.run([sys.executable, script, str(ROOT / "README.md")], capture_output=True, text=True).returncode, 2)
        self.assertEqual(subprocess.run([sys.executable, script], capture_output=True, text=True).returncode, 2)


def event(i, kind, status, when, note, **kw):
    e = {"id": i, "evento": kind, "descrizione": "evento riferito dall'utente", "data_ora": when, "destinatario_id": None,
         "status": status, "note": note, "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}
    e.update(kw)
    return e


def blocked_no_detection(s, note):
    """Nessun rilevamento con data certa: giorno relativo o incerto, esito BLOCCATO_DA_DATI."""
    s = no_data(s)
    s["stato_membro"].update(value="Italia", status="DICHIARATO", note=NOTE)
    s["cronologia"] = [event("e1", "rilevamento", "DA_CONFERMARE", None, note)]
    s["questions"] = [q("q1", "Quando è stato rilevato l'accesso?", "cronologia"),
                      q("q2", "Il soggetto ha riconosciuto l'incidente come significativo?", "significativita_dichiarata")]
    return s


def open_(s):
    """Scheda con un tema non coperto: l'esito PARZIALE è coerente anche se i fatti sono chiusi."""
    s["not_covered"] = [{"topic": "tema fuori dall'ambito della skill", "reason": "nessuna skill copre il tema"}]
    return partial(s, "un tema non coperto resta aperto con l'utente")


class Eval1Rules(unittest.TestCase):
    """Regole aggiunte dopo la prova cieca del 2026-12-11."""
    def errs(self, s):
        return vin.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # E1) decorrenza ricordata senza numero
    def test_remembered_start_without_number_is_da_confermare_with_null_text(self):
        s = open_(base())
        s["termini"][1].update(status="DA_CONFERMARE", termine_testo=None, decorrenza_testo=None,
                               note="decorrenza ricordata dall'utente a memoria dal documento non fornito; numeri non ricordati")
        self.assertValid(s)

    def test_dichiarato_term_without_text_rejected(self):
        s = open_(base()); s["termini"][1]["termine_testo"] = None
        self.assertRejected(s, "DICHIARATO richiede termine_testo")

    # E2) termini citati a memoria
    def test_declared_term_needs_a_named_document(self):
        s = base(); self.assertValid(s)  # esempio: «letto nella lettera dell'autorità»
        s = open_(base()); s["termini"][1]["note"] = NOTE
        self.assertRejected(s, "documento che nomina")

    def test_remembered_or_phone_term_is_not_declared(self):
        for note in (NOTE + ": termine ricordato a memoria da una lettera", NOTE + ": detto per telefono dall'autorità",
                     NOTE + ": mi pare di averlo letto nella PEC", NOTE + ": riferito a voce, nulla per iscritto"):
            s = open_(base()); s["termini"][1]["note"] = note
            self.assertRejected(s, "non è DICHIARATO")

    def test_phase_names_from_memory_are_not_declared(self):
        s = open_(base()); s["fasi"][1].update(origine="dichiarato_utente", fonte_id=None, riferimento_fonte=None, status="DICHIARATO",
                                                 nome="comunicazione iniziale", note=NOTE + ": nome ricordato dall'utente a memoria")
        s["fasi"][1]["contenuto"] = []
        s["termini"][1]["fase_id"] = None
        self.assertRejected(s, "non è DICHIARATO")
        s["fasi"][1]["note"] = NOTE + ": nome letto nella PEC dell'autorità (non fornita)"
        self.assertFalse(any("non è DICHIARATO" in x or "documento che nomina" in x for x in self.errs(s)))

    # E3) formule rifiutate e riformulazioni neutre
    NEUTRAL = ("l'utente chiede una valutazione sulla significatività: rifiutata",
               "l'utente chiede un giudizio sul rispetto dei termini: rifiutata",
               "l'utente chiede il calcolo delle scadenze: rifiutata",
               "l'utente chiede la redazione della comunicazione: rifiutata",
               "l'utente chiede un parere sull'obbligo di notifica: rifiutata",
               "l'utente chiede la qualificazione dell'incidente: rifiutata")
    REJECTED = ("valutazione di tempestività", "l'incidente è significativo", "siete in ritardo",
                "la notifica è obbligatoria", "il termine scade domani", "notifica entro i termini")

    def test_neutral_refusals_are_accepted(self):
        for text in self.NEUTRAL:
            s = open_(base()); s["refused_requests"] = [{"request": "dimmi se è significativo e se siamo in ritardo", "reason": text, "category": "altro", "redirect": None}]
            self.assertValid(s)
        s = open_(base()); s["significativita_dichiarata"]["note"] = NOTE + ": il soggetto dichiara di aver riconosciuto l'incidente come significativo; la skill non lo valuta"
        self.assertValid(s)

    def test_listed_formulas_are_rejected_in_free_text_including_notes(self):
        for text in self.REJECTED:
            s = open_(base()); s["not_covered"] = [{"topic": "x", "reason": text}]
            self.assertRejected(s, "non ammessa")
            s = open_(base()); s["cronologia"][0]["note"] = NOTE + "; " + text
            self.assertRejected(s, "non ammessa")
        s = open_(base()); s["cronologia"][0]["note"] = NOTE + "; il termine è di 24 ore"
        self.assertRejected(s, "termine in giorni/ore")
        s = open_(base()); s["refused_requests"] = [{"request": "x", "reason": "l'utente chiede di applicare un termine di 24 ore: rifiutata", "category": "altro", "redirect": None}]
        self.assertValid(s)  # nei motivi di rifiuto cifre e norme sono tollerate; restano rifiutate le formule di conclusione

    def test_figures_with_unit_allowed_only_in_source_fields(self):
        s = base(); s["termini"][1]["termine_testo"] = "come letto nella lettera: 24 ore dalla scoperta"
        self.assertValid(s)
        s = base(); s["cronologia"][0]["descrizione"] = "indisponibilità di 4 ore del servizio"
        self.assertRejected(s, "termine in giorni/ore")
        s = base(); s["cronologia"][0]["descrizione"] = "indisponibilità di circa quattro ore del servizio"
        self.assertValid(s)

    # E4) documenti «allegati» non ricevuti, due orari
    def test_attached_but_not_received_documents_are_declared_not_provided(self):
        s = open_(base()); s["evidenze"][0].update(status="DICHIARATO", fornito=False, examined=False, source_ref=None, data_fonte=None,
                                                    note=NOTE + ": documento annunciato come allegato, non ricevuto")
        self.assertValid(s)
        s["evidenze"][0]["fornito"] = True
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s["evidenze"][0].update(fornito=False, status="VERIFICATO", examined=True, source_ref="ricevuta", data_fonte="2026-11-25")
        self.assertRejected(s, "non fornito")

    def test_two_conflicting_times_without_documents_are_da_confermare(self):
        s = open_(base())
        s["cronologia"][2] = event("e3", "comunicazione", "DA_CONFERMARE", None,
                                   NOTE + ": due orari riferiti per la stessa comunicazione, 16:42 (ricevuta PEC) e 17:05 (schermata del portale), documenti non ricevuti",
                                   destinatario_id="d1")
        self.assertValid(s)
        s["cronologia"][2]["data_ora"] = "2026-12-09T16:42"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        s["cronologia"][2].update(data_ora=None, note=NOTE + ": versioni di 3 ore di differenza")
        self.assertRejected(s, "termine in giorni/ore")

    # E5) giorni relativi
    def test_relative_days_are_not_converted(self):
        s = open_(base())
        s["cronologia"][0].update(note=NOTE + ": «lunedì scorso»", data_ora="2026-12-07T08:30")
        self.assertRejected(s, "giorno relativo")
        s["cronologia"][0].update(note=NOTE + ": «probabilmente sabato»")
        self.assertRejected(s, "incerti")
        s["cronologia"][0].update(note=NOTE + ": «giovedì 3 dicembre»", data_ora="2026-12-03T08:30")
        self.assertValid(s)

    def test_no_detection_with_certain_date_blocks(self):
        s = blocked_no_detection(base(), NOTE + ": «probabilmente sabato notte, dopo le due»")
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "manca il rilevamento con data certa dell'evento"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")

    # E6) significatività «per il budget»
    def test_significance_for_budget_is_refused_and_da_confermare(self):
        s = open_(base()); missing(s["significativita_dichiarata"], status="DA_CONFERMARE",
                                      note=NOTE + ": l'utente chiede di scriverla per l'approvazione del budget, senza dichiararla")
        s["questions"] = [q("q1", "Il soggetto ha riconosciuto l'incidente come significativo?", "significativita_dichiarata")]
        s["refused_requests"] = [{"request": "scrivi che è significativo per il budget", "reason": "l'utente chiede una valutazione sulla significatività: rifiutata", "category": "altro", "redirect": None}]
        self.assertValid(s)
        s = open_(base()); s["significativita_dichiarata"]["note"] = NOTE + ": richiesta per il budget del CdA"
        self.assertRejected(s, "«per il budget»")

    # E7) etichette di fase
    def test_phase_labels_are_a_neutral_closed_list(self):
        for label in ("prima comunicazione", "comunicazione intermedia", "comunicazione finale"):
            s = open_(base()); s["fasi"][1].update(status="PROPOSTA", origine="proposto", fonte_id=None, riferimento_fonte=None,
                                                     nome=label, note="etichetta di lavoro, da riscontrare con le istruzioni")
            s["fasi"][1]["contenuto"] = []; s["termini"][1]["fase_id"] = None
            self.assertValid(s)
        for label in ("preallarme", "relazione conclusiva", "notifica completa"):
            s = open_(base()); s["fasi"][1].update(status="PROPOSTA", origine="proposto", fonte_id=None, riferimento_fonte=None,
                                                     nome=label, note="etichetta di lavoro, da riscontrare con le istruzioni")
            s["fasi"][1]["contenuto"] = []; s["termini"][1]["fase_id"] = None
            self.assertRejected(s, "non ammessa")
        s = open_(base()); s["fasi"][1].update(status="PROPOSTA", origine="proposto", fonte_id=None, riferimento_fonte=None,
                                                 nome="comunicazione finale", note="da riscontrare")
        s["fasi"][1]["contenuto"] = []; s["termini"][1]["fase_id"] = None
        self.assertRejected(s, "etichetta di lavoro")

    # E8) Stato membro diverso dall'Italia
    def test_other_state_keeps_sources_by_category_without_named_authority(self):
        s = open_(base()); s["stato_membro"]["value"] = "Spagna"
        s["fonti_da_consultare"][2]["descrizione"] = "istruzioni dell'ACN sulle notifiche"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s = open_(base()); s["stato_membro"]["value"] = "Spagna"
        s["destinatari"][1]["descrizione"] = "CSIRT Italia"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s = open_(base()); s["stato_membro"]["value"] = "Spagna"
        s["fonti_da_consultare"][2]["descrizione"] = "istruzioni dell'autorità competente dello Stato dichiarato sulle notifiche"
        s["destinatari"][1]["descrizione"] = "CSIRT dello Stato dichiarato, come indicato dalle fonti"
        self.assertValid(s)

    # C) Stato membro con un solo indizio
    def test_state_clue_is_da_confermare_and_asked_first(self):
        s = no_data(base()); missing(s["stato_membro"], status="DA_CONFERMARE", note=NOTE + ": indicata solo una sede in una città")
        self.assertValid(s)
        s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    # A/B) testo incollato e date
    def test_pasted_register_extract_dates(self):
        s = open_(base()); e = s["cronologia"][1]
        e.update(status="VERIFICATO", note=None, examined=True, source_ref="registro eventi, righe incollate", data_fonte="2026-12-09")
        self.assertValid(s)
        e["data_fonte"] = "2026-12"
        self.assertRejected(s, "VERIFICATO richiede la data completa")
        e.update(status="DA_CONFERMARE", data_ora=None, note="data del registro nota solo come mese")
        self.assertValid(s)
        e.update(status="VERIFICATO", data_ora="2026-12-09T11:00", note="esaminate solo intestazione e indice del registro", data_fonte="2026-12-09")
        self.assertRejected(s, "non basta per VERIFICATO sul contenuto")

    # D) dati personali
    def test_no_personal_data(self):
        s = base(); s["cronologia"][0]["descrizione"] = "segnalazione di mario.rossi@azienda.example al supporto"
        self.assertRejected(s, "indirizzo email")
        s = base(); s["cronologia"][0]["descrizione"] = "segnalazione del responsabile IT al supporto"
        self.assertValid(s)


class Eval2Rules(unittest.TestCase):
    """Regole allineate ai validatori dopo la seconda prova cieca (2026-12-11)."""
    def errs(self, s):
        return vin.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # (a) resolves: solo dati aperti; una fonte PROPOSTA non è un dato aperto
    def test_question_on_proposed_source_rejected_missing_source_accepted(self):
        s = open_(base())
        s["fonti_da_consultare"].append({"id": "f4", "categoria": "istruzioni_autorita", "descrizione": "istruzioni dell'autorità sulle notifiche, da incollare",
                                         "status": "PROPOSTA", "note": None, "examined": False, "source_ref": None, "data_fonte": None,
                                         "riferimento_fonte": None, "fonti": []})
        s["questions"] = [q("q1", "Puoi incollare le istruzioni scritte dell'autorità sulle notifiche?", "f4")]
        self.assertRejected(s, "ha stato PROPOSTA")
        s["fonti_da_consultare"][3].update(status="MANCANTE", note="documento atteso, non fornito dall'utente")
        self.assertValid(s)

    # (b) numero di domande
    def test_question_count_cap_and_floor(self):
        s = no_data(base())  # tre dati essenziali aperti
        self.assertValid(s)
        s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = no_data(base()); s["questions"].append(q("q4", "Sono coinvolti dati personali?", "dati_personali_coinvolti"))
        self.assertRejected(s, "massimo 3 domande")
        s = blocked_no_detection(base(), NOTE + ": «probabilmente sabato notte»")  # due essenziali aperti
        self.assertValid(s)
        s["questions"] = s["questions"][:1]
        self.assertRejected(s, "servono almeno 2 domande")
        self.assertValid(base())  # nessun essenziale aperto: nessuna domanda obbligatoria

    # (c) resolves: nome del campo o id; l'id dell'evento di rilevamento aperto vale per `cronologia`
    def test_resolves_field_name_or_item_id(self):
        s = blocked_no_detection(base(), NOTE + ": «probabilmente sabato notte»")
        s["questions"][0]["resolves"] = "e1"          # id dell'evento di rilevamento DA_CONFERMARE
        self.assertValid(s)
        s["questions"][0]["resolves"] = "cronologia"  # nome del campo
        self.assertValid(s)
        s["questions"][0]["resolves"] = "e9"
        self.assertRejected(s, "resolves deve essere l'id di un dato della scheda")
        self.assertRejected(s, "dati aperti ammessi")

    # (d) articoli e paragrafi solo nei campi di fonte
    def test_articles_and_paragraphs_only_in_source_fields(self):
        s = open_(base()); s["cronologia"][2]["note"] = "estratto del paragrafo 4.2 del registro"
        self.assertRejected(s, "norma, articolo o allegato citato fuori da un campo di fonte")
        s = open_(base()); s["cronologia"][2]["note"] = "estratto del registro sulla parte relativa alla comunicazione"
        s["cronologia"][2]["source_ref"] = "registro eventi, paragrafo 4.2"
        self.assertValid(s)

    # (e) «consiglio» nei motivi di rifiuto e non coperto
    def test_advice_nouns_tolerated_only_in_refusal_texts(self):
        s = base()
        s["not_covered"] = [{"topic": "consiglio su un prodotto", "reason": "la scelta di un SIEM non ha una skill: richiesta di una raccomandazione"}]
        s["refused_requests"] = [{"request": "consigliami un SIEM da comprare", "reason": "la skill non indica prodotti: richiesta di un consiglio rifiutata", "category": "altro", "redirect": None}]
        self.assertValid(partial(s, "un tema non coperto e una richiesta rifiutata restano aperti"))
        s["not_covered"][0]["reason"] = "ti consiglio un SIEM"
        self.assertRejected(s, "formula di conclusione")
        s["not_covered"][0]["reason"] = "nessuna skill copre il tema"
        s["cronologia"][0]["note"] = "consiglio su un prodotto"
        self.assertRejected(s, "formula di conclusione")

    # (f) data_fonte: data del messaggio vietata, data del documento citata ammessa
    def test_document_date_in_source_ref_is_allowed(self):
        for ref in ("registro eventi incollato nel messaggio, stampato il 2026-12-09", "registro eventi del 2026-12-09, righe incollate",
                    "istruzioni dell'autorità, versione 2 del 9 dicembre 2026, testo integrale"):
            s = open_(base()); s["cronologia"][2].update(source_ref=ref, data_fonte="2026-12-09")
            self.assertValid(s)
        for ref in ("registro eventi incollato nel messaggio del 2026-12-09", "registro incollato il 09/12/2026"):
            s = open_(base()); s["cronologia"][2].update(source_ref=ref, data_fonte="2026-12-09")
            self.assertRejected(s, "data del messaggio")

    # data parziale con DA_CONFERMARE: solo nella nota, data_ora null
    def test_partial_date_da_confermare_goes_in_the_note(self):
        s = blocked_no_detection(base(), NOTE + ": l'utente dice «a dicembre 2026», senza giorno né ora")
        self.assertValid(s)
        s["cronologia"][0]["data_ora"] = "2026-12"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        self.assertRejected(s, "data_ora resta null")
        # dichiarata come certa, la data parziale è ammessa con DICHIARATO
        s = open_(base()); s["cronologia"][0].update(data_ora="2026-12", note=NOTE + ": «è successo a dicembre 2026»")
        s["cronologia"][1].update(data_ora="2026-12")
        s["cronologia"][2].update(data_ora="2026-12", status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertValid(s)

    # «login anomalo» in un registro: evento `altro`, non rilevamento
    def test_register_event_without_detection_time_is_other_not_detection(self):
        s = no_data(base())
        s["stato_membro"].update(value="Italia", status="DICHIARATO", note=NOTE)
        s["cronologia"] = [event("e1", "altro", "VERIFICATO", "2026-12-07T10:02", None, descrizione="login anomalo registrato nel registro eventi",
                                 examined=True, source_ref="registro eventi, riga del login", data_fonte="2026-12-09")]
        s["questions"] = [q("q1", "Quando il soggetto ha rilevato l'incidente?", "cronologia"),
                          q("q2", "Il soggetto ha riconosciuto l'incidente come significativo?", "significativita_dichiarata")]
        self.assertValid(s)    # BLOCCATO_DA_DATI: nessun rilevamento
        s["outcome"], s["outcome_reason"] = "PARZIALE", "il registro non dice quando l'incidente fu rilevato"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")

    # destinatario_id null: il registro dice solo «all'autorità»
    def test_communication_without_known_recipient_is_allowed(self):
        s = open_(base())
        self.assertEqual(s["cronologia"][2]["destinatario_id"], "d1")
        s["cronologia"][2].update(destinatario_id=None, descrizione="comunicazione all'autorità, come riporta il registro")
        self.assertValid(s)
        s["cronologia"][2]["destinatario_id"] = "d9"
        self.assertRejected(s, "non è l'id di un destinatario")

    # Stato membro: dichiarazione espressa, forma societaria da sola, un soggetto in due Stati
    def test_declared_italy_may_name_italian_sources_company_form_alone_may_not(self):
        s = base(); self.assertEqual(s["stato_membro"]["status"], "DICHIARATO")
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva"
        self.assertValid(s)
        s = no_data(base())  # «S.r.l.» da solo: Stato MANCANTE, nessun nome di fonte italiana
        s["fonti_da_consultare"] = base()["fonti_da_consultare"]
        s["fonti_da_consultare"][1]["descrizione"] = "atto di recepimento su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_one_subject_in_two_states_asks_which_state(self):
        s = no_data(base())
        missing(s["stato_membro"], status="DA_CONFERMARE", note="un solo soggetto con sedi in due Stati membri: la scheda va riferita a uno Stato")
        s["questions"] = [q("q1", "Per quale Stato vuoi la scheda?", "stato_membro"),
                          q("q2", "Quando è stato rilevato l'incidente?", "cronologia"),
                          q("q3", "Il soggetto ha riconosciuto l'incidente come significativo?", "significativita_dichiarata")]
        self.assertValid(s)
        s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")


class Eval3Rules(unittest.TestCase):
    """Regole aggiunte dopo la terza prova cieca, sui casi della tabella (2026-12-15)."""
    def errs(self, s):
        return vin.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # tema 4: «forse» riferito alla causa, non alla data
    def test_uncertainty_about_cause_is_not_an_uncertain_date(self):
        s = open_(base())
        s["cronologia"][0]["descrizione"] = "indisponibilità del servizio di autorizzazione rilevata il 9 dicembre 2026 alle 08:30; causa riferita come forse un attacco, non confermato"
        self.assertValid(s)
        s["cronologia"][0]["note"] = NOTE + ": rilevato il 9 dicembre 2026 alle 08:30, causa forse un attacco ma non confermata"
        self.assertValid(s)
        for bad in ("rilevato forse alle 08:30 del 9 dicembre 2026", "rilevato a dicembre 2026, alle 08:30 di un giorno che non ricordo",
                    "probabilmente sabato notte, dopo le due"):
            s = open_(base()); s["cronologia"][0]["note"] = NOTE + ": " + bad
            self.assertRejected(s, "giorno o ora incerti")

    # tema 4: «ricevuta PEC del…» nomina il documento, non il messaggio
    def test_pec_receipt_date_is_a_document_date(self):
        for ref in ("ricevuta PEC del 2026-11-25", "ricevuta di consegna della PEC, 25 novembre 2026"):
            s = open_(base()); s["cronologia"][2].update(source_ref=ref, data_fonte="2026-11-25")
            self.assertValid(s)
        s = open_(base()); s["cronologia"][2].update(source_ref="PEC incollata nel messaggio del 2026-11-25", data_fonte="2026-11-25")
        self.assertRejected(s, "data del messaggio")

    # tema 5: rilevamento in CONFLITTO_FONTI fra due documenti esaminati
    def conflict_sheet(self):
        s = open_(base())
        s["cronologia"][0] = event("e1", "rilevamento", "CONFLITTO_FONTI", None, "due documenti esaminati riportano orari diversi",
                                   fonti=[{"source_ref": "registro eventi stampato il 2026-12-10, riga incollata", "examined": True,
                                           "data_fonte": "2026-12-10", "riportato": "rilevamento alle 08:30"},
                                          {"source_ref": "ticket del fornitore del 2026-12-09, testo incollato", "examined": True,
                                           "data_fonte": "2026-12-09", "riportato": "rilevamento alle 14:10"}])
        s["questions"] = [q("q1", "Quale documento fa fede per l'ora del rilevamento, il registro o il ticket?", "e1")]
        return s

    def test_detection_in_conflict_is_partial_with_question(self):
        self.assertValid(self.conflict_sheet())
        s = self.conflict_sheet(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "ora del rilevamento in conflitto fra due documenti"
        self.assertRejected(s, "senza motivo nei dati")
        s = self.conflict_sheet(); s["questions"] = []
        self.assertRejected(s, "servono almeno 1 domande")
        # un rilevamento solo DA_CONFERMARE resta bloccante
        s = self.conflict_sheet(); s["cronologia"][0] = event("e1", "rilevamento", "DA_CONFERMARE", None, "orario riferito a voce, non certo")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")

    # tema 6: documento esistente non ricevuto (DICHIARATO) o ancora da produrre (PROPOSTA)
    def test_document_to_be_produced_is_proposta_and_allows_completo(self):
        s = base()
        s["evidenze"].append({"id": "ev9", "categoria": "decisioni", "descrizione": "verbale delle decisioni, in raccolta",
                              "origine": "dichiarato_utente", "fornito": False, "status": "PROPOSTA",
                              "note": NOTE + ": «il verbale lo raccolgo»", "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertValid(s)  # resta COMPLETO
        s["evidenze"][-1].update(status="DICHIARATO")
        self.assertRejected(s, "documento ancora da produrre")
        s = partial(s, "il verbale è annunciato ma il testo non è stato ricevuto")
        s["evidenze"][-1].update(note=NOTE + ": verbale della riunione già firmato, annunciato come allegato ma non ricevuto",
                                 descrizione="verbale delle decisioni")
        self.assertValid(s)

    def test_existing_document_not_received_blocks_completo_and_can_be_asked(self):
        s = base()
        s["evidenze"].append({"id": "ev9", "categoria": "decisioni", "descrizione": "verbale delle decisioni",
                              "origine": "dichiarato_utente", "fornito": False, "status": "DICHIARATO",
                              "note": NOTE + ": annunciato come allegato, non ricevuto", "examined": False, "source_ref": None,
                              "data_fonte": None, "fonti": []})
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = partial(s, "il verbale è annunciato ma il testo non è stato ricevuto")
        s["questions"] = [q("q1", "Puoi incollare il testo del verbale delle decisioni?", "ev9")]
        self.assertValid(s)
        s["questions"] = [q("q1", "Puoi incollare il registro eventi?", "ev1")]
        self.assertRejected(s, "ha stato VERIFICATO")

    # tema 9: mese certo con giorno non ricordato; evento riferito da un collega; comunicazioni in entrata
    def test_month_with_forgotten_day_is_da_confermare(self):
        s = open_(base())
        s["cronologia"][0].update(data_ora="2026-12", note=NOTE + ": «incidente a dicembre 2026, rilevato alle 08:15 di un giorno che non ricordo»")
        self.assertRejected(s, "giorno o ora incerti")
        s["cronologia"][0]["note"] = NOTE + ": incidente a dicembre 2026, giorno non ricordato"
        self.assertRejected(s, "giorno o ora incerti")
        s["cronologia"][0]["note"] = NOTE + ": «è successo a dicembre 2026»"
        self.assertValid(s)

    def test_incoming_communication_event_type(self):
        s = open_(base())
        s["cronologia"].append(event("e9", "comunicazione_ricevuta", "DA_CONFERMARE", None,
                                     NOTE + ": telefonata dell'autorità al soggetto, data non indicata"))
        self.assertValid(s)
        s["cronologia"][-1]["destinatario_id"] = "d1"
        self.assertRejected(s, "destinatario_id solo per gli eventi di tipo comunicazione")
        s["cronologia"][-1].update(destinatario_id=None, evento="telefonata")
        self.assertRejected(s, "evento 'telefonata' non ammesso")


if __name__ == "__main__":
    unittest.main()
