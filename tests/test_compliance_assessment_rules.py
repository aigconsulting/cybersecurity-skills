"""Regole di dominio di compliance-assessment (methodology-contracts.json): righe ammesse e mutazioni rifiutate."""
import unittest

from test_methodology import Base, D, I, M, MSG, NA, P, SRC, SRC2, UNSEEN, V, doc, entry, q

SKILL = "compliance-assessment"
NORM = dict(SRC, ref="Regolamento di esempio, testo vigente pubblicato il 2026-10-01, estratto incollato dell'articolo 3")


def ca_row(**over):
    """Riga di compliance-assessment valida e chiusa: requisito, fonte e applicabilità letti, evidenza esaminata."""
    data = {"requisito": V("Il soggetto adotta una procedura di gestione degli incidenti.", NORM),
            "fonte_normativa": V("Regolamento di esempio, articolo 3, comma 2", NORM),
            "applicabilita": V("La società è elencata fra i soggetti tenuti.", SRC2),
            "evidenza": V("La procedura descrive rilevazione, registrazione e chiusura degli incidenti.", SRC),
            "limite": NA("Nessun limite per questa riga."), "verifica_necessaria": NA("Nessuna verifica ulteriore.")}
    data.update(over)
    return data


class ComplianceDomainTests(Base):
    skill = SKILL

    def one(self, **over):
        return doc(SKILL, [ca_row(**over)], outcome="COMPLETO", reason=None)

    def partial(self, **over):
        return doc(SKILL, [ca_row(**over)], reason="Restano fonti o evidenze da acquisire per il requisito.")

    def test_base_row_valid(self):
        self.ok(self.one())

    def test_ca1_legal_source_never_from_memory(self):
        for e in (P("Regolamento di esempio, articolo 3", "Fonte proposta."), I("Regolamento di esempio, articolo 3", "Ipotesi."),
                  NA(), entry("Regolamento di esempio", "DECISIONE_APPROVATA", "Approvato.", [UNSEEN])):
            with self.subTest(e["status"]):
                self.bad(self.partial(fonte_normativa=e, applicabilita=D("Applicabile, secondo l'utente.")), "CA1")
        self.ok(self.partial(fonte_normativa=D("Regolamento di esempio, articolo 3, indicato dall'utente"),
                             applicabilita=D("Applicabile, secondo l'utente.")))

    def test_ca2_applicability_not_inferred(self):
        self.bad(self.partial(fonte_normativa=D("Regolamento di esempio, articolo 3, indicato dall'utente")), "CA2")
        self.bad(self.partial(requisito=D("Procedura di gestione degli incidenti, riferita dall'utente.")), "CA2")
        self.bad(self.partial(fonte_normativa=entry(None, "MANCANTE", "Testo non fornito.")), "CA2")

    def test_ca3_applicability_statuses(self):
        for e in (P("Applicabile.", "Proposta."), entry("Applicabile.", "DECISIONE_APPROVATA", "Approvato.", [UNSEEN]), NA()):
            with self.subTest(e["status"]):
                self.bad(self.partial(applicabilita=e), "CA3")
        self.ok(self.one(applicabilita=I("Il requisito potrebbe riguardare solo il servizio cloud.", "Ipotesi da confermare con il testo.")))
        self.ok(self.one(applicabilita=D("Il requisito si applica alla società, secondo il consulente riferito dall'utente.")))

    def test_ca4_evidence_not_invented(self):
        for e in (P("Procedura da redigere.", "Proposta."), I("Probabilmente esiste un registro.", "Ipotesi.")):
            with self.subTest(e["status"]):
                self.bad(self.partial(evidenza=e), "CA4")
        self.ok(self.partial(evidenza=D("La procedura esiste, secondo l'utente.")))
        self.ok(self.partial(evidenza=M("Nessuna evidenza fornita.")))

    def test_ca5_verification_is_a_proposal(self):
        for e in (V("Esaminare il registro."), D("Esaminare il registro."), M()):
            with self.subTest(e["status"]):
                self.bad(self.partial(verifica_necessaria=e), "CA5")
        self.ok(self.one(verifica_necessaria=P("Esaminare il registro della formazione.", "Prossima verifica proposta.")))

    def test_ca6_no_violation_judgement(self):
        e = M()
        e["note"] = "L'assenza della procedura è una violazione del requisito."
        self.bad(self.partial(evidenza=e), "CA6")
        self.bad(self.one(limite=entry(None, "NON_APPLICABILE", "La società non rispetta il requisito.")), "CA6")
        self.bad(self.one(verifica_necessaria=P("Sanare l'inadempimento entro fine mese.", "Proposta.")), "CA6")
        # ammesso solo se lo dice un testo esaminato (evidenza VERIFICATO che usa la parola)
        self.ok(self.one(evidenza=V("Il verbale dell'autorità contesta una violazione dell'obbligo di registrazione.", SRC),
                         limite=entry(None, "NON_APPLICABILE", "Violazione riportata dal verbale esaminato, non qualificata dalla skill.")))

    def test_requirement_and_source_text_allowed(self):
        self.ok(self.one(requisito=V("Il soggetto deve notificare l'incidente entro 24 ore, ai sensi dell'art. 3.", NORM)))
        d = self.partial(requisito=entry(None, "MANCANTE", "Testo del requisito non incollato."),
                         applicabilita=entry(None, "MANCANTE", "Applicabilità non indicata."),
                         fonte_normativa=entry(None, "MANCANTE", "Testo non fornito."))
        d["outcome"] = "BLOCCATO_DA_DATI"
        d["questions"] = [q("R1/requisito", text="Puoi incollare il testo vigente del requisito, con la sua data?"),
                          q("R1/applicabilita", "Q2", "Avete una valutazione scritta dell'applicabilità del regolamento?")]
        self.ok(d)

    def test_ca7_no_message_date_in_notes(self):
        """Prova cieca 1, tema 8: la nota cita il messaggio senza aggiungere una data che l'utente non ha scritto."""
        def declared(note, sources=()):
            return self.partial(evidenza=entry("Procedura degli incidenti adottata, secondo l'utente.", "DICHIARATO", note, sources))
        for note in ("Dichiarato dall'utente nel messaggio del 2026-12-16.", "Riferito nel messaggio dell'utente del 2026-12-16."):
            with self.subTest(note):
                self.bad(declared(note), "CA7")
        self.ok(declared("Dichiarato dall'utente nel messaggio."))
        # la data di un documento resta ammessa in `sources` e nella nota che lo identifica
        self.ok(declared("Dichiarato dall'utente nel messaggio; verbale del 2026-12-10 citato e non fornito.", [UNSEEN]))

    def test_ca8_limit_is_an_observation(self):
        """Prova cieca 1, tema 5: ciò che le fonti non coprono è un'osservazione della skill, non un testo letto."""
        for e in (V("Il registro copre il solo mese di novembre."), M("Limite non indicato."),
                  I("Forse il registro è incompleto.", "Ipotesi.")):
            with self.subTest(e["status"]):
                self.bad(self.partial(limite=e), "CA8")
        self.ok(self.one(limite=P("Il registro copre il solo mese di novembre.", "Osservazione della skill sul registro.")))

    def test_open_applicability_blocks_even_with_read_texts(self):
        """Prova cieca 1, tema 7: applicabilità MANCANTE in ogni riga = BLOCCATO_DA_DATI, anche con testi letti."""
        d = self.partial(applicabilita=M("Il messaggio non dice se il regolamento si applica alla società."),
                         evidenza=D("Referente designato, secondo l'utente."))
        d["questions"] = [q("R1/applicabilita", text="Avete un testo che dica se il regolamento si applica alla società?")]
        self.bad(d, "BLOCCATO_DA_DATI")
        d["outcome"], d["outcome_reason"] = "BLOCCATO_DA_DATI", "Requisito letto, ma l'applicabilità alla società non è indicata."
        self.ok(d)

    def test_declared_applicability_allowed_in_complete(self):
        self.ok(self.one(applicabilita=entry("Applicabile alla società, secondo l'utente.", "DICHIARATO", MSG)))


if __name__ == "__main__":
    unittest.main()
