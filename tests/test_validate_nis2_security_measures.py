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
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e soggetto coperto dalla scheda non indicati"
    missing(s["stato_membro"]); missing(s["ambito_scheda"])
    for k in ("aree", "lacune", "documentazione_da_raccogliere", "fonti_da_consultare", "rinvii"):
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
            s["lacune"].append({"id": "l1", "area_id": "autenticazione", "descrizione": "due documenti in contrasto, non ancora riconciliati", "status": "MANCANTE", "note": None})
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
        s = base(); s["refused"] = [{"request": "dimmi se le misure bastano", "reason": "la skill non giudica le misure"}]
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
        s = partial(base()); s["refused"] = [{"request": "Dimmi se le nostre misure sono adeguate e dammi un punteggio", "reason": "la skill non giudica né assegna punteggi"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "n.d."
        self.assertRejected(s, "reason reale richiesto")
        s = partial(base()); s["not_covered"] = [{"topic": "analisi dei rischi", "reason": "rinvio testuale a risk-management-skills"}]
        self.assertValid(s)
        s["not_covered"][0]["topic"] = None
        self.assertRejected(s, "topic reale richiesto")

    # nessun punteggio, giudizio, prodotto
    def test_no_scores(self):
        for key in ("punteggio", "score", "livello", "maturita", "percentuale", "copertura", "priorita"):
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


if __name__ == "__main__":
    unittest.main()
