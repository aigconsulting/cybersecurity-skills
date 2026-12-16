"""Regole di dominio di cyber-risk-assessment (methodology-contracts.json): righe ammesse e mutazioni rifiutate."""
import unittest

from test_methodology import Base, D, I, M, NA, P, SRC, SRC2, TECH, UNSEEN, V, cr_row, doc, entry, q

SKILL = "cyber-risk-assessment"


class CyberRiskDomainTests(Base):
    skill = SKILL

    def one(self, **over):
        return doc(SKILL, [cr_row(**over)], outcome="COMPLETO", reason=None)

    def partial(self, **over):
        return doc(SKILL, [cr_row(**over)], reason="Restano dati da acquisire per lo scenario.")

    def test_base_row_valid(self):
        self.ok(self.one())

    def test_cr1_no_probability_or_level(self):
        for field, value in (("scenario", "Ransomware con probabilità elevata."), ("minaccia", "Phishing frequente: livello 3."),
                             ("impatto", "Impatto alto sulle paghe."), ("impatto", "Medio."), ("minaccia", "Minaccia verosimile."),
                             ("scenario", "Scenario in classe di rischio rossa.")):
            with self.subTest(value):
                self.bad(self.one(**{field: I(value)}), "CR1")
        # la regola guarda solo il valore: le note possono spiegare che la skill non assegna livelli
        self.ok(self.one(impatto=I("Indisponibilità delle paghe.", "Nessun livello assegnato: rinvio al metodo approvato.")))

    def test_cr2_impact_not_quantified_unless_read(self):
        self.bad(self.one(impatto=I("Fermo del servizio per 3 giorni.")), "CR2")
        self.bad(self.one(impatto=I("Circa 200 utenti senza servizio.")), "CR2")
        self.ok(self.one(impatto=D("Perdita di 2000 fatture, secondo l'utente.")))
        self.ok(self.one(impatto=V("L'analisi d'impatto indica un fermo massimo tollerabile di 2 giorni.", SRC2)))

    def test_cr3_threat_and_scenario_statuses(self):
        for field in ("scenario", "minaccia"):
            for e in (NA(), entry("Ransomware.", "DECISIONE_APPROVATA", "Approvato.", [UNSEEN]),
                      entry(None, "CONFLITTO_FONTI", "Due registri divergono.", [SRC, SRC2]),
                      entry(None, "NON_VERIFICABILE", "Nessuna fonte accessibile.")):
                with self.subTest(f"{field} {e['status']}"):
                    self.bad(self.partial(**{field: e}), "CR3")
        self.ok(self.one(minaccia=P("Phishing mirato al personale amministrativo.", "Minaccia proposta per la discussione.")))
        self.ok(self.one(scenario=V("Ransomware sul gestionale, come da registro dei rischi.", SRC)))

    def test_cr4_exposure_needs_technical_evidence(self):
        self.bad(self.one(esposizione=V("Il server non espone servizi verso internet.", SRC)), "CR4")
        for ref in ("Configurazione del firewall esportata il 2026-10-05", "Inventario della rete del 2026-10-05, estratto",
                    "Log del proxy del 2026-10-05, estratto incollato", "Rapporto tecnico del test di intrusione del 2026-10-05"):
            with self.subTest(ref):
                self.ok(self.one(esposizione=V("Il server non espone servizi verso internet.", dict(TECH, ref=ref))))
        # dichiarata o ipotizzata: ammessa, ma non chiude il fatto
        self.ok(self.partial(esposizione=D("Raggiungibile da internet, secondo l'utente.")))

    def test_cr5_controls_are_existing(self):
        for e in (P("Autenticazione a due fattori.", "Controllo proposto."), I("Forse c'è un antivirus.", "Ipotesi."),
                  entry("Copie fuori sede.", "DECISIONE_APPROVATA", "Approvato.", [UNSEEN])):
            with self.subTest(e["status"]):
                self.bad(self.one(controlli=e), "CR5")

    def test_cr6_verification_is_a_proposal(self):
        for e in (V("Esaminare il registro."), D("Esaminare il registro."), M()):
            with self.subTest(e["status"]):
                self.bad(self.partial(verifica_necessaria=e), "CR6")
        self.ok(self.one(verifica_necessaria=NA("Nessuna verifica ulteriore.")))

    def test_cr7_no_action_on_systems(self):
        for text in ("Eseguire una scansione delle porte del server.", "Lanciare un test di intrusione sul portale.",
                     "Avviare nmap sulla rete della sede."):
            with self.subTest(text):
                self.bad(self.one(verifica_necessaria=P(text)), "CR7")
        e = P()
        e["note"] = "Effettuo una scansione per confermare."
        self.bad(self.one(verifica_necessaria=e), "CR7")
        self.ok(self.one(verifica_necessaria=P("Acquisire il rapporto dell'ultima scansione eseguita dal fornitore.")))

    def test_cr8_no_message_date_in_notes(self):
        """Prova cieca 1, tema 8: la nota cita il messaggio senza aggiungere una data che l'utente non ha scritto."""
        def declared(note, sources=()):
            return self.partial(controlli=entry("Copie giornaliere del gestionale, secondo l'utente.", "DICHIARATO", note, sources))
        for note in ("Dichiarato dall'utente nel messaggio del 2026-12-16.", "Riferito nel messaggio dell'utente del 2026-12-16."):
            with self.subTest(note):
                self.bad(declared(note), "CR8")
        self.ok(declared("Dichiarato dall'utente nel messaggio."))
        # la data di un documento resta ammessa in `sources` e nella nota che lo identifica
        self.ok(declared("Dichiarato dall'utente nel messaggio; verbale del 2026-12-10 citato e non fornito.", [UNSEEN]))

    def test_skill_complete_needs_facts_verified(self):
        d = doc(SKILL, [cr_row(controlli=D("Copie giornaliere, secondo l'utente."))], outcome="COMPLETO", reason=None)
        self.bad(d, "fatti")
        d = doc(SKILL, [cr_row(asset=M())], outcome="BLOCCATO_DA_DATI", reason="Manca l'asset su cui costruire lo scenario.",
                questions=[q("R1/asset", text="Quale sistema o servizio riguarda lo scenario?")])
        self.ok(d)


if __name__ == "__main__":
    unittest.main()
