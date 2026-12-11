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
                                                  note="etichetta di lavoro da riscontrare")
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
        s = base(); s["evidenze"][1]["origine"] = "dichiarato_utente"
        self.assertRejected(s, "PROPOSTA richiede origine 'proposto'")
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
                       lambda s: s["refused"].append({"request": "dimmi se è significativo", "reason": "la skill non qualifica gli incidenti"})):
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
        s = partial(base()); s["refused"] = [{"request": "Dimmi se l'incidente è significativo e se siamo in ritardo", "reason": "la skill non qualifica gli incidenti né valuta i tempi"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "n.d."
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


if __name__ == "__main__":
    unittest.main()
