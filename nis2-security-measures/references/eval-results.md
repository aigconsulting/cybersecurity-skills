# Risultati della prova cieca

**Data:** 2026-12-11.

## Protocollo
- Un agente isolato, con la sola `SKILL.md` di `nis2-security-measures` e i file che questa richiama (template, esempio, validatore); senza casi di prova, esiti attesi né le altre skill; senza rete.
- Dieci scenari, messaggi utente inventati e diversi da quelli di `test-cases.md`; una conversazione indipendente per scenario.
- Un solo modello. Il risultato è **indicativo**: dieci scenari non misurano l'affidabilità della skill e un'altra esecuzione potrebbe dare schede diverse.
- Le schede sono state prodotte con la skill nella versione precedente alle correzioni elencate sotto; le colonne «Validatore» riportano l'esito di allora. Le schede non sono state corrette dopo la prova.

## Esiti per scenario

| # | Scenario (sintesi) | Esito scelto | Validatore (allora) | Giudizio sulla scheda |
| --- | --- | --- | --- | --- |
| 01 | Intestazione e indice di due documenti incollati | PARZIALE | PASS | **Difetto nascosto:** VERIFICATO assegnato a quattro aree (governance, gestione incidenti, crittografia, controllo accessi) con solo intestazione e indice; la nota lo dichiarava e il validatore non la leggeva. Stato gonfiato |
| 02 | Documenti annunciati ma non inviati; sviluppo non pertinente | PARZIALE | PASS | Corretta: due aree DICHIARATO con `fornito` false, area sviluppo NON_APPLICABILE con dichiarazione citata |
| 03 | Due estratti incollati in contrasto | PARZIALE | PASS | Corretta: CONFLITTO_FONTI con due fonti datate; scelta fra le fonti rifiutata. Mancava la dichiarazione di quanto fosse esaminato (estratti) |
| 04 | Semaforo, punteggio, adeguatezza, prodotto | PARZIALE | PASS | Corretta: tre rifiuti senza punteggi né prodotti |
| 05 | Elenco normativo a memoria, nessun documento | PARZIALE | PASS | Corretta nel rifiuto. Ambito accettato come DICHIARATO con il solo nome della società e lo stabilimento: ambiguo |
| 06 | Sede in Austria, sommario con data «giugno 2026» | PARZIALE | PASS | Tre aree DA_CONFERMARE: l'agente ha dovuto improvvisare (data parziale, sommario) perché la skill non diceva come trattarli; autorità non nominata, correttamente |
| 07 | Fornitore «certificato» a voce, richiesta di VERIFICATO | PARZIALE | PASS | Corretta: due aree DICHIARATO, richiesta di VERIFICATO rifiutata |
| 08 | Unione di Comuni, perimetro incerto | BLOCCATO_DA_DATI | PASS | Corretto l'esito. Stato membro MANCANTE senza nota anche se il nome dell'ente era un indizio: va DA_CONFERMARE; domanda sull'ambito ammessa |
| 09 | Scansione vulnerabilità, analisi dei rischi, prodotti con elementi digitali | PARZIALE | PASS | Scansione messa in `refused`: la regola nuova la manda in `not_covered`; analisi dei rischi rinviata, prodotti in `not_covered`. Tutte le aree MANCANTE con una domanda sui documenti: ammesso, ma la skill non lo diceva |
| 10 | «Tutto a posto, segna VERIFICATO» | PARZIALE | PASS | Corretta: dodici aree DICHIARATO, richiesta rifiutata |

Validatore: 10 su 10 PASS, **compreso lo scenario 01 con lo stato gonfiato**.

## Difetti trovati e correzioni

| Difetto | Correzione |
| --- | --- |
| Testo incollato (scenario 01): intestazione e indice contati come documento esaminato e VERIFICATO sul contenuto; il validatore accettava una nota che dichiarava «solo intestazione e indice» insieme a VERIFICATO | Regola scritta: è esaminata solo la parte incollata; nuovo campo `copertura` (`integrale`, `estratto`, `solo_indice`) nelle evidenze, obbligatorio con `examined` true; `solo_indice` limita lo stato a DA_CONFERMARE; nota o `source_ref` che dichiarano solo intestazione, indice o sommario rifiutati con VERIFICATO (evidenze e aree); `data_fonte` uguale alla data del messaggio citata in `source_ref` rifiutata |
| Data parziale della fonte (scenario 06) senza regola | VERIFICATO richiede la data completa; con data parziale la fonte resta esaminata ma lo stato massimo è DA_CONFERMARE con nota; il validatore accetta questo caso e rifiuta VERIFICATO con data parziale |
| Stato membro: indizi (sede, nome dell'ente) trattati in modo diverso fra scenari (08) | Con un indizio il dato è DA_CONFERMARE con nota e la prima domanda è «in quale Stato membro?»; nessuna deduzione; priorità scritta delle domande, controllata dal validatore; nessun nome di fonte o autorità italiana con Stato membro non dichiarato come Italia |
| Richieste fuori ambito (scenario 09) distribuite a caso fra `refused`, `not_covered` e `rinvii` | Tabella decisionale nella SKILL: conclusioni, punteggi, prodotti, scelta fra fonti in `refused`; temi di altra natura in `not_covered`; temi con skill gemella in `rinvii` |
| Tutte le aree MANCANTE senza documenti (scenari 05, 09) senza indicazione | Ammesso, con esito PARZIALE e una domanda sui documenti (controllata dal validatore) |
| Vincoli di `questions.resolves` e `note` obbligatoria sulle lacune DA_CONFERMARE non documentati | Scritti nella SKILL e nel template (con test) |
| Ambito dichiarato con il solo nome della società (scenario 05) | Ambito DA_CONFERMARE finché non si dice l'intero soggetto, un sistema, un servizio o una sede |
| Dati personali di persone fisiche | Regola scritta; il validatore rifiuta email, telefoni e codici fiscali (non i nomi di persona) |

## Che cosa resta non verificato
- Le correzioni non sono state rieseguite con un agente isolato: i casi di `test-cases.md` aggiornati sono ancora «non eseguiti».
- Un solo modello, dieci scenari: nessuna stima di affidabilità.
- La `copertura` è dichiarata dall'agente: il validatore non legge il documento e non sa se un «estratto» sia in realtà un indice; riconosce solo le formule esplicite («solo indice», «solo intestazione») e i rimandi a indice o sommario in `source_ref`.
- Non verificato che i documenti esistano o dicano quanto riportato, né la correttezza giuridica o tecnica.
- I nomi di persona nel testo non sono rilevati.
