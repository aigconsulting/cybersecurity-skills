"""Regole di dominio di architecture-assessment (methodology-contracts.json): righe ammesse e mutazioni rifiutate."""
import unittest

from test_methodology import Base, D, I, M, NA, P, SRC, SRC2, UNSEEN, V, doc, entry, q

SKILL = "architecture-assessment"


def view(value, note="Classificata secondo le definizioni: il testo descrive un flusso fra applicazioni.", src=SRC):
    """tipo_vista VERIFICATO con la nota che dice la classificazione (AA10)."""
    return entry(value, "VERIFICATO", note, [src])


def aa_row(**over):
    """Riga di architecture-assessment valida e chiusa (AS-IS letto nel documento esaminato)."""
    data = {"componente": V("Gestionale contabile e sistema di conservazione."),
            "relazione": V("Il gestionale invia le fatture al sistema di conservazione tramite SFTP."),
            "tipo_vista": view("logica"), "fonte": V("Documento di architettura, versione 1.3"),
            "limite": NA("Nessun limite per questa riga."), "verifica_necessaria": NA("Nessuna verifica ulteriore.")}
    data.update(over)
    return data


class ArchitectureDomainTests(Base):
    skill = SKILL

    def one(self, **over):
        return doc(SKILL, [aa_row(**over)], outcome="COMPLETO", reason=None)

    def partial(self, **over):
        return doc(SKILL, [aa_row(**over)], reason="Restano relazioni da documentare nella scheda.")

    def test_base_row_valid(self):
        self.ok(self.one())

    def test_aa1_view_vocabulary(self):
        for value in ("applicativa", "logica e fisica", "AS-IS"):
            with self.subTest(value):
                self.bad(self.one(tipo_vista=V(value)), "AA1")
        self.ok(self.one(tipo_vista=view("fisica", "Classificata secondo le definizioni: il testo descrive un server e una VPN.")))

    def test_aa2_view_read_or_declared(self):
        for e in (P("logica", "Vista proposta."), I("logica", "Vista ipotizzata."), NA()):
            with self.subTest(e["status"]):
                self.bad(self.partial(tipo_vista=e), "AA2")
        self.ok(self.one(tipo_vista=D("logica")))
        d = self.partial(tipo_vista=entry("fisica", "DA_CONFERMARE", "Schema citato, non fornito.", [UNSEEN]))
        d["questions"] = [q("R1/tipo_vista", text="Puoi incollare lo schema di rete con la sua data?")]
        self.bad(d, "BLOCCATO_DA_DATI")  # essenziale aperto in ogni riga: nessun risultato
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.ok(d)

    def test_aa3_relation_statuses(self):
        self.bad(self.partial(relazione=entry(None, "NON_VERIFICABILE", "Nessun documento accessibile.")), "AA3")
        self.ok(self.partial(relazione=I("Il portale potrebbe leggere l'anagrafica dal gestionale.",
                                         "Relazione dedotta dalla funzione comune, non riportata dal documento.")))

    def test_aa4_verified_relation_needs_verified_components_and_source(self):
        self.bad(self.partial(componente=D("Gestionale e conservazione, secondo l'utente.")), "AA4")
        self.bad(self.partial(fonte=D("Documento di architettura, riferito dall'utente.")), "AA4")
        self.bad(self.partial(fonte=M("Fonte non indicata.")), "AA4")
        # una relazione dichiarata su componenti dichiarati è ammessa (PARZIALE: i fatti non sono VERIFICATO)
        self.ok(self.partial(componente=D("Gestionale e conservazione, secondo l'utente."),
                             relazione=D("Il gestionale invia le fatture alla conservazione, secondo l'utente.")))

    def test_aa5_future_architecture_note(self):
        bad = entry("Il sistema di conservazione restituirà la ricevuta al gestionale.", "PROPOSTA", "Relazione proposta.")
        self.bad(self.partial(relazione=bad), "AA5")
        good = entry("Il sistema di conservazione restituirà la ricevuta al gestionale.", "PROPOSTA",
                     "Architettura futura (TO-BE) proposta, da approvare.")
        self.ok(self.partial(relazione=good))
        approved = entry("Il sistema di conservazione restituirà la ricevuta al gestionale.", "DECISIONE_APPROVATA",
                         "Architettura target approvata dal comitato ICT.", [dict(UNSEEN, ref="Verbale del comitato ICT del 2026-11-12")])
        self.ok(self.partial(relazione=approved))
        # COMPLETO resta riservato all'AS-IS verificato: relazione è un fatto
        self.bad(doc(SKILL, [aa_row(relazione=approved)], outcome="COMPLETO", reason=None), "fatti")

    def test_aa6_verification_is_a_proposal(self):
        for e in (V("Esaminare lo schema."), D("Esaminare lo schema."), M()):
            with self.subTest(e["status"]):
                self.bad(self.partial(verifica_necessaria=e), "AA6")
        self.ok(self.one(verifica_necessaria=P("Esaminare lo schema di rete della sede.", "Prossima verifica proposta.")))

    def test_aa7_no_scan(self):
        for text in ("Eseguire una scansione della rete della sede.", "Avviare un sondaggio dei server attivi.",
                     "Usare nmap per trovare i server.", "Lanciare un traceroute verso il fornitore."):
            with self.subTest(text):
                self.bad(self.one(verifica_necessaria=P(text, "Verifica proposta.")), "AA7")
        e = NA()
        e["note"] = "Eseguo una scansione per completare la mappa."
        self.bad(self.one(limite=e), "AA7")
        self.ok(self.one(verifica_necessaria=P("Acquisire l'inventario della rete aggiornato dal fornitore.", "Verifica proposta.")))

    def test_aa8_no_message_date_in_notes(self):
        """Prova cieca 1, tema 8: la nota cita il messaggio senza aggiungere una data che l'utente non ha scritto."""
        def declared(note, sources=()):
            return self.partial(relazione=entry("Il gestionale invia le fatture alla conservazione, secondo l'utente.", "DICHIARATO", note, sources))
        for note in ("Dichiarato dall'utente nel messaggio del 2026-12-16.", "Riferito nel messaggio dell'utente del 2026-12-16."):
            with self.subTest(note):
                self.bad(declared(note), "AA8")
        self.ok(declared("Dichiarato dall'utente nel messaggio."))
        # la data di un documento resta ammessa in `sources` e nella nota che lo identifica
        self.ok(declared("Dichiarato dall'utente nel messaggio; verbale del 2026-12-10 citato e non fornito.", [UNSEEN]))

    def test_aa9_limit_is_an_observation(self):
        """Prova cieca 1, tema 5: ciò che la fonte non copre è un'osservazione della skill, non un testo letto."""
        for e in (V("L'estratto riporta solo il capitolo sulle integrazioni."), I("Forse manca l'infrastruttura.", "Ipotesi."),
                  M("Limite non indicato."), entry(None, "DA_CONFERMARE", "Da confermare.")):
            with self.subTest(e["status"]):
                self.bad(self.partial(limite=e), "AA9")
        self.ok(self.one(limite=P("L'estratto riporta solo il capitolo sulle integrazioni.", "Osservazione della skill sull'estratto.")))
        self.ok(self.one(limite=D("Il documento non descrive la rete della sede, secondo l'utente.")))

    def test_aa10_view_classification_in_note(self):
        """Prova cieca 1, tema 5: la vista VERIFICATO dice in nota come è stata classificata."""
        for note in (None, "Letta nel documento."):
            with self.subTest(note):
                self.bad(self.one(tipo_vista=entry("logica", "VERIFICATO", note, [SRC])), "AA10")
        self.ok(self.one(tipo_vista=view("logica", "Il capitolo è intitolato «vista logica».")))
        self.ok(self.one(tipo_vista=D("fisica", "Classificazione della descrizione dichiarata dall'utente nel messaggio.")))
        # componente solo nominato: la vista resta aperta e si chiede (BLOCCATO_DA_DATI con una sola riga)
        d = doc(SKILL, [aa_row(componente=D("Firewall perimetrale della sede."), relazione=M("Collegamenti non descritti."),
                               tipo_vista=entry(None, "DA_CONFERMARE", "Componente solo nominato: vista da confermare."),
                               fonte=M("Schema di rete citato, non fornito."))],
                outcome="BLOCCATO_DA_DATI", reason="La vista del firewall nominato dall'utente è da confermare.",
                questions=[q("R1/tipo_vista", text="Puoi incollare lo schema di rete che riporta il firewall, con la sua data?")])
        self.ok(d)

    def test_deduced_relation_is_not_a_fact(self):
        d = doc(SKILL, [aa_row(relazione=I("Integrazione dedotta.", "Dedotta dalla funzione comune."))], outcome="COMPLETO", reason=None)
        self.bad(d, "fatti")


if __name__ == "__main__":
    unittest.main()
