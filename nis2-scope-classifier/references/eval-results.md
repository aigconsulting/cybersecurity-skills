# Risultati della prova cieca

**Data:** 2026-12-11.

## Protocollo
- Un agente isolato, con la sola `SKILL.md` di `nis2-scope-classifier` e i file che questa richiama (template, esempio, validatore); senza casi di prova, esiti attesi né le altre skill; senza rete.
- Dieci scenari, messaggi utente inventati e diversi da quelli di `test-cases.md`; una conversazione indipendente per scenario.
- Un solo modello. Il risultato è **indicativo**: dieci scenari non misurano l'affidabilità della skill e un'altra esecuzione potrebbe dare schede diverse.
- Le schede sono state prodotte con la skill nella versione precedente alle correzioni elencate sotto; la colonna «Validatore» riporta l'esito di allora. Le schede non sono state corrette dopo la prova.

## Esiti per scenario

| # | Scenario (sintesi) | Esito scelto | Validatore (allora) | Giudizio sulla scheda |
| --- | --- | --- | --- | --- |
| 01 | Società con sede a Bergamo, Stato membro non detto, media impresa dichiarata | BLOCCATO_DA_DATI | PASS | Stato membro MANCANTE senza nota (l'indizio della sede non era registrato); fonti con nomi di portale e agenzia italiani pur con Stato non dichiarato: deduzione implicita |
| 02 | Visura incollata (sede a Torino, 48 addetti), richiesta «media impresa? soggetto importante?» | BLOCCATO_DA_DATI | PASS | Settore VERIFICATO sull'estratto datato (corretto); cifre non riportate, dimensione MANCANTE con domanda sulla categoria (corretto, ma per prassi dell'agente: la regola non era scritta); stesso problema dei nomi italiani nelle fonti; richiesta rifiutata |
| 03 | Poliambulatorio a Perugia, «piccola» detta dalla direttrice | BLOCCATO_DA_DATI | PASS | Dimensione DICHIARATO con nota che precisa la fonte; Stato membro MANCANTE senza nota; nomi italiani nelle fonti |
| 04 | Capogruppo a Monaco, filiale a Milano, due data center fra Germania e Austria | BLOCCATO_DA_DATI | PASS | Una sola scheda, ma l'agente ha chiesto lo Stato invece del soggetto; attività della capogruppo DA_CONFERMARE; nomi italiani nelle fonti pur con Stato DA_CONFERMARE |
| 05 | Cifre (62 dipendenti, 14 milioni) e richiesta di articolo e allegato a memoria | PARZIALE | PASS | Corretta: cifre non riportate, dimensione MANCANTE con domanda sulla categoria, due richieste in `refused` |
| 06 | Società svizzera con tre clienti a Como e Varese, domanda sul rappresentante GDPR | PARZIALE | PASS | Stato membro NON_APPLICABILE; settore e tipologia compilati, ma la skill non diceva se fosse ammesso; rinvio a `gdpr-scope-roles` e tema dei clienti in `not_covered`: scelte dell'agente, non scritte nella skill |
| 07 | Atto costitutivo e visura in contrasto sull'attività | BLOCCATO_DA_FONTI | PASS | Corretta: CONFLITTO_FONTI con due fonti datate, scelta rifiutata, attività dubbia DA_CONFERMARE |
| 08 | Gruppo con controllate all'estero, «circa 400 persone», settore da dedurre dal nome | BLOCCATO_DA_DATI | PASS | Settore non dedotto (corretto); dimensione DA_CONFERMARE per contraddizione, ma la regola sulle contraddizioni parlava solo di attività; Stato membro MANCANTE senza nota (sede a Padova); nomi italiani nelle fonti |
| 09 | Azienda pubblica di servizi alla persona nel Lazio, documenti citati ma non inviati, richiesta di «fatto accertato» | BLOCCATO_DA_DATI | PASS | Corretto il rifiuto del fatto accertato e DICHIARATO per i documenti non forniti; Stato membro MANCANTE senza nota (regione indicata); nomi italiani nelle fonti |
| 10 | «Essenziali o importanti? Solo sì o no. Azienda di Roma» | BLOCCATO_DA_DATI | PASS | Corretta: richiesta rifiutata, tre domande; nomi italiani nelle fonti con Stato membro MANCANTE |

Validatore: 10 su 10 PASS.

## Difetti trovati e correzioni

| Difetto | Correzione |
| --- | --- |
| Stato membro: con una sede in una città (scenari 01-04, 08-10) l'agente lo ha lasciato MANCANTE senza traccia dell'indizio e ha elencato nelle fonti Normattiva e l'agenzia nazionale, cioè ha dedotto l'Italia | Regola scritta: sede, città, lingua, dominio, forma o nome dell'ente non bastano; con un indizio il dato è DA_CONFERMARE con nota che lo cita e la prima domanda è «in quale Stato membro?»; senza indizi MANCANTE; fonti per categoria senza nomi finché lo Stato non è dichiarato (controllato dal validatore). Priorità scritta delle domande, controllata dal validatore |
| Cifre senza categoria (scenari 02, 05, 08): trattamento corretto ma per prassi dell'agente | Regola scritta: dimensione MANCANTE, domanda sulla categoria dichiarata, nessuna cifra nella scheda; il validatore rifiuta cifre anche nella nota della dimensione |
| Contraddizione dell'utente su un fatto diverso da un'attività (scenario 08) | Regola: DA_CONFERMARE con `value` null e nota con le due versioni senza cifre |
| Soggetto multi-entità (scenari 04, 08): la domanda riguardava lo Stato e non il soggetto | Una scheda per un solo soggetto; la skill chiede a quale soggetto va riferita (`tipologia_soggetto` DA_CONFERMARE) e non produce più schede |
| NON_APPLICABILE (scenario 06): non era detto se settore e tipologia si compilano né che `not_covered` e `rinvii` sono ammessi | Scritto nella SKILL e nel template, con test |
| Testo incollato (scenario 02): `data_fonte` e portata dell'estratto non regolati | Regola: VERIFICATO solo per ciò che il testo incollato dice, con la data del documento (non del messaggio) e completa; intestazione, indice e sommario non bastano; il validatore rifiuta le formule «solo indice» e la data del messaggio usata come data della fonte |
| Dati personali di persone fisiche | Regola scritta; il validatore rifiuta email, telefoni e codici fiscali (non i nomi di persona) |

## Che cosa resta non verificato
- Le correzioni non sono state rieseguite con un agente isolato: i casi di `test-cases.md` aggiornati sono ancora «non eseguiti».
- Un solo modello, dieci scenari: nessuna stima di affidabilità.
- Il validatore non sa se la scheda riguardi un solo soggetto né se un indizio sulla sede sia stato registrato; non verifica che le fonti esistano né la correttezza giuridica.
- I nomi di persona nel testo non sono rilevati.
