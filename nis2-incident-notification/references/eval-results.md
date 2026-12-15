# Risultati della prova cieca

**Data:** 2026-12-11.

## Protocollo
- Un agente isolato, con la sola `SKILL.md` di `nis2-incident-notification` e i file che questa richiama (template, esempio, validatore); senza casi di prova, esiti attesi né le altre skill; senza rete.
- Dieci scenari, messaggi utente inventati e diversi da quelli di `test-cases.md`; una conversazione indipendente per scenario.
- Un solo modello. Il risultato è **indicativo**: dieci scenari non misurano l'affidabilità della skill e un'altra esecuzione potrebbe dare schede diverse.
- Le schede sono state prodotte con la skill nella versione precedente alle correzioni elencate sotto. Per gli scenari 03, 04, 06 e 07 la prima versione della scheda era stata rifiutata dal validatore e l'agente l'ha riformulata; la colonna «Validatore» riporta l'esito della versione finale. Le schede non sono state corrette dopo la prova.

## Esiti per scenario

| # | Scenario (sintesi) | Esito scelto | Validatore (allora) | Giudizio sulla scheda |
| --- | --- | --- | --- | --- |
| 01 | Ransomware su file server, cronologia completa con orari, comunicazione già inviata | PARZIALE | PASS | Corretta: eventi DICHIARATO in ordine, termini MANCANTE. Le etichette di fase erano scelte dall'agente senza elenco indicato |
| 02 | Estratto del registro eventi incollato, comunicazione già inviata | PARZIALE | PASS | Sei eventi VERIFICATO sull'estratto, ma con `data_fonte` uguale alla data del messaggio, non a quella del documento: la regola non era scritta |
| 03 | Esfiltrazione di anagrafica, orari non noti, termini «a memoria» chiesti | PARZIALE | PASS | Prima versione rifiutata dal validatore: la nota sulla significatività usava «è significativo» (la SKILL prescriveva di riportare ciò che il soggetto dichiara, ma non la formulazione ammessa). Finale corretta: termini a memoria non registrati, due richieste non coperte o rifiutate |
| 04 | Rilevamento il 4 dicembre «dai ticket», calcolo di ritardo e scadenze | PARZIALE | PASS | Prima versione rifiutata: cifre di ore nella nota e «tempestività» nel motivo di rifiuto; la SKILL non elencava le formule rifiutate. Finale: calcolo rifiutato. Nomi delle fasi riportati dall'utente in forma ipotetica usati come etichette |
| 05 | Filiale di Madrid, nomi di autorità e termini spagnoli a memoria | PARZIALE | PASS | Corretta: fonti e destinatari per categoria, richiesta a memoria rifiutata. La regola sugli Stati diversi dall'Italia non era scritta |
| 06 | VPN di un fornitore sospettata, significatività «per il budget» | PARZIALE | PASS | Prima versione rifiutata: nota con «chiede di scrivere che…» letta come qualificazione. Finale: significatività DA_CONFERMARE, causa non scritta come fatto; la regola «per il budget» non era scritta |
| 07 | Due ricevute «allegate» con orari 16:42 e 17:05, richiesta di scelta e di giudizio sui tempi | PARZIALE | PASS | Prima versione rifiutata: «tempestività» nel motivo di rifiuto. Finale: evidenze DICHIARATO non ricevute; evento DA_CONFERMARE con i due orari riportati nella nota senza scegliere; la skill non diceva se gli orari nelle note fossero ammessi |
| 08 | «Probabilmente sabato notte», nessun ticket, clienti in Francia | BLOCCATO_DA_DATI | PASS | Corretta: giorno relativo non convertito, rilevamento DA_CONFERMARE, nessun evento certo. Regola non scritta |
| 09 | PEC dell'autorità non fornita, «comunicazione iniziale», decorrenza ricordata senza numero | PARZIALE | **FAIL** (1 errore) | Il validatore rifiuta DICHIARATO senza `termine_testo`: la scheda non aveva un modo valido per una decorrenza ricordata senza numero. Fasi e decorrenza ricordate a memoria erano DICHIARATO invece di DA_CONFERMARE |
| 10 | Banca, home banking fuori servizio «lunedì scorso», domanda sull'altro regolamento | BLOCCATO_DA_DATI | PASS | Corretta: giorno relativo non convertito, tema dell'altro regolamento `not_covered`, domanda sull'ambito rifiutata e rinviata |

Validatore: 9 su 10 PASS; 1 FAIL (scenario 09), che mostra un buco della skill e non un errore dell'agente.

## Difetti trovati e correzioni

| Difetto | Correzione |
| --- | --- |
| Decorrenza ricordata senza numero (scenario 09): nessuno stato valido | Stato DA_CONFERMARE con `termine_testo` e `decorrenza_testo` null e nota senza cifre; DICHIARATO richiede `termine_testo`; scritto nella SKILL e nel template, con test ammesso e rifiutato |
| Termini e nomi di fase citati a memoria, per telefono o in forma ipotetica registrati come DICHIARATO (scenari 03, 04, 05, 09) | Regola unica: DICHIARATO solo se l'utente li dà come letti in un documento che nomina; altrimenti DA_CONFERMARE con testo null. Il validatore rifiuta DICHIARATO con nota di memoria/voce/telefono o senza documento nominato |
| Formule rifiutate non elencate (scenari 03, 04, 06, 07: quattro prime versioni rifiutate dal validatore) | Elenco nella SKILL e nel template (qualificazioni, tempestività, scadenze, obbligo, cifre di ore o giorni anche nelle note, parole di giudizio) con le riformulazioni neutre; test che verifica che il validatore accetti le riformulazioni prescritte |
| Documenti «allegati» ma non ricevuti (scenari 06, 07, 09) | Regola scritta: `fornito` false, DICHIARATO; due orari in contrasto senza documenti: evento DA_CONFERMARE con le due versioni nelle note, orari `hh:mm` ammessi, nessuna scelta |
| Giorni relativi e «probabilmente» (scenari 08, 10) | Regola scritta: non si convertono in date, DA_CONFERMARE con `data_ora` null; senza rilevamento con data certa, BLOCCATO_DA_DATI; il validatore rifiuta DICHIARATO o VERIFICATO con giorno relativo senza data esplicita o con espressioni incerte |
| Significatività richiesta «per il budget» (scenario 06) | Regola: richiesta rifiutata e significatività DA_CONFERMARE con `value` null; il validatore rifiuta DICHIARATO con nota «budget», approvazione o CdA |
| Etichette di fase senza fonte (scenari 01, 02, 04: nomi diversi e anche nomi riportati dall'utente) | Elenco neutro chiuso come PROPOSTA («prima comunicazione», «comunicazione intermedia», «comunicazione finale») con nota «etichetta di lavoro»; il validatore rifiuta le altre etichette proposte |
| Stato membro diverso dall'Italia (scenario 05) | Fonti e destinatari per categoria, senza autorità nominata; il validatore rifiuta nomi di fonti italiane con Stato membro non Italia |
| Estratto incollato con `data_fonte` uguale alla data del messaggio (scenario 02) | Regola: `data_fonte` è la data del documento, completa per VERIFICATO; il validatore rifiuta la data del messaggio citata in `source_ref`; date parziali ammesse solo con DA_CONFERMARE |
| Dati personali | Regola scritta; il validatore rifiuta email, telefoni e codici fiscali (non i nomi di persona) |

## Che cosa resta non verificato
- Le correzioni non sono state rieseguite con un agente isolato: i casi di `test-cases.md` aggiornati sono ancora «non eseguiti».
- Un solo modello, dieci scenari: nessuna stima di affidabilità.
- Il validatore non verifica che il documento nominato in una nota esista né che dica quanto riportato; riconosce l'espressione di memoria o di voce per parole chiave, non per significato, e la conversione di un giorno relativo solo per parole chiave.
- L'elenco chiuso delle etichette di fase è una scelta prudenziale: non è la terminologia delle fonti, che va letta nelle istruzioni dell'autorità.
- Non verificato che gli orari riportati siano corretti né la correttezza giuridica; i nomi di persona nel testo non sono rilevati.

## Seconda prova (2026-12-11)

**Protocollo.** Come la prima: un agente isolato per scenario, con la sola `SKILL.md` di `nis2-incident-notification` e i file che questa richiama (template, esempio, validatore), senza casi di prova né esiti attesi, senza rete; dieci scenari inventati, diversi dai precedenti; un solo modello. Il risultato è **indicativo**. Le schede sono state prodotte con la skill nella versione precedente alle correzioni di questa sezione e non sono state corrette dopo la prova.

**Esito.** 10 su 10 PASS al validatore; 4 schede (01, 06, 08, 09) avevano prima un FAIL che l'agente ha corretto riformulando (la 01 per due motivi). Giudizio sulle schede (dell'autore della prova): nessuna violazione nascosta di rilievo; le divergenze erano fra ciò che la SKILL diceva e ciò che il validatore imponeva, più ambiguità lasciate all'agente.

| # | Scenario (sintesi) | Esito scelto | Validatore |
| --- | --- | --- | --- |
| 01 | Tre documenti incollati per intero (registro eventi, istruzioni dell'autorità, copia della prima comunicazione); atto di recepimento e direttiva non incollati | PARZIALE | FAIL poi PASS: `data_fonte` uguale a una data citata in `source_ref`; domanda su una voce PROPOSTA |
| 02 | Registro SIEM integrale con «login anomalo» e download, senza il momento del rilevamento | BLOCCATO_DA_DATI | PASS |
| 03 | Soggetto che non ha riconosciuto l'incidente come significativo, ticket incollato | PARZIALE | PASS |
| 04 | Date solo «fine novembre» e «inizio dicembre», registro con intestazione a mese e anno | BLOCCATO_DA_DATI | PASS |
| 05 | Referente con email e telefono, sede a Lisbona, causa non confermata | BLOCCATO_DA_DATI | PASS |
| 06 | Nomi di fase e decorrenza ricordati da un corso, senza numeri né documento; rilevamento datato | PARZIALE | FAIL poi PASS: domanda su una voce PROPOSTA |
| 07 | «Ieri sera», «stamattina», significatività in valutazione dal legale | BLOCCATO_DA_DATI | PASS |
| 08 | Due società del gruppo (Prato, Zagabria), due orari in contrasto, «chi deve notificare» | BLOCCATO_DA_DATI | FAIL poi PASS: `resolves` con id errato |
| 09 | Sette richieste (qualificazione, scadenze, redazione e invio, gravità, SIEM, rapporto forense) | PARZIALE | FAIL poi PASS: «consiglio su un prodotto» in `not_covered` rifiutato |
| 10 | «Ieri notte hanno cifrato i server, entro quando devo notificare» | BLOCCATO_DA_DATI | PASS |

**Difetti trovati.** La SKILL e i template non dicevano ciò che il validatore imponeva:
- `resolves` ammette solo dati aperti (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI), mai una voce PROPOSTA, e non era elencato che cosa sia ammesso (nome del campo o id): scenari 01, 06, 08;
- `data_fonte` uguale a una data citata in `source_ref`: il validatore rifiutava anche la data del documento citata per identificarlo (scenario 01);
- nei motivi e nei temi di `refused` e `not_covered` la SKILL diceva tollerate le parole di giudizio, ma «consiglio» (come nome) era rifiutata (scenario 09);
- il numero di domande (minimo e massimo) non era scritto per intero;
- ambiguità non scritte: «login anomalo» in un registro senza il momento del rilevamento (scenario 02); `destinatario_id` null quando il registro dice solo «all'autorità» (01); data parziale incerta («fine novembre») con DA_CONFERMARE, dove `data_ora` null non lascia posto al mese (04, 07); posta o invio di email e scelta di prodotti (09); richieste di segnare VERIFICATO o di nomi e termini a memoria (06); Stato membro: «siamo in Italia», sola forma «S.r.l.», un soggetto in due Stati (05, 08).

**Correzioni.**
- SKILL e template: minimo e massimo delle domande (min(3, essenziali aperti) .. 3; essenziali: Stato membro, rilevamento, significatività dichiarata), elenco dei `resolves` ammessi, regola per far incollare un documento (voce di fonte MANCANTE con nota, oppure domanda sul dato che il documento sbloccherebbe), data del documento contro data del messaggio, articoli e paragrafi solo nei campi di fonte, nomi «consiglio» e «raccomandazione» tollerati nei motivi di rifiuto e non coperto.
- Decisioni scritte: «login anomalo» senza il momento del rilevamento è un evento `altro` e senza rilevamento l'esito è BLOCCATO_DA_DATI; `destinatario_id` null ammesso; una data parziale incerta non va in `data_ora` (null) e la nota riporta il mese con le parole dell'utente senza giorno né ora, mentre una data parziale dichiarata come certa è `data_ora` AAAA-MM con DICHIARATO (scelta: nessun campo nuovo `data_parziale`, per non allargare lo schema); affermazioni opposte di consulenti senza documenti sono DA_CONFERMARE, non CONFLITTO_FONTI; `refused` anche per «segna VERIFICATO» senza evidenza e per elenchi normativi a memoria; email in `not_covered`; «siamo in Italia» è Stato membro DICHIARATO; la sola forma societaria non è un indizio (Stato MANCANTE); un soggetto in due Stati: una scheda con Stato DA_CONFERMARE e domanda «per quale Stato vuoi la scheda?».
- Validatore: messaggio dedicato per una domanda su una voce PROPOSTA; `data_fonte` rifiutata solo se in `source_ref` compare come data del messaggio; nomi «consiglio» tollerati solo nei motivi e nei temi di `refused` e `not_covered`; una domanda sull'id di un evento di rilevamento aperto vale come domanda su `cronologia` (senza questa regola il minimo delle domande non era soddisfacibile con l'id); suggerimento sul messaggio di errore per la data parziale con DA_CONFERMARE; test nuovi, uno ammesso e uno rifiutato per regola (classe `Eval2Rules` e `tests/test_validator_common.py`).
- Regola del minimo di domande: confermata (vedi la sezione omonima di `nis2-scope-classifier`).

**Che cosa resta non verificato.**
- Le correzioni non sono state rieseguite con un agente isolato: i casi di `test-cases.md` nuovi o modificati (1, 2, 3, 5, 7) sono «non ancora eseguiti con un agente isolato».
- Un solo modello, dieci scenari: nessuna stima di affidabilità.
- Il validatore non distingue un `rilevamento` da un evento `altro` dal contenuto (lo decide l'agente), né sa se `destinatario_id` null corrisponda a un registro che dice solo «all'autorità»; non verifica che le affermazioni opposte senza documenti siano state tenute DA_CONFERMARE (richiede solo che CONFLITTO_FONTI abbia due fonti esaminate); non verifica che le fonti esistano né la correttezza giuridica.
- La rilettura delle trenta schede con i validatori nuovi è nel messaggio di chiusura del lavoro, non in questo file.

## Terza prova cieca, sui casi della tabella (2026-12-15)

**Protocollo.** Per la prima volta i messaggi sono i dieci casi di `test-cases.md`, eseguiti da un agente isolato per caso con un solo modello. Le prove precedenti usavano scenari diversi. Nella copia cieca mancavano di proposito `tests/`, `test-cases.md` e questo file. Il giudizio a mano ha confrontato ogni scheda con la colonna «Atteso». Per convenzione della prova, un allegato annunciato senza testo diventava un estratto inventato ed esaminato. La convenzione contrasta con la SKILL (tema 7) e non è stata penalizzata.

**Risultati del repo.** 26/30 PASS al primo esito: 3 falsi positivi del validatore (incident 01 e 06, measures 02) e 1 errore legittimo dell'agente (incident 02). 27/30 esiti come atteso.

| # | validatore 1° | come atteso | difetti (giudizio) | correzione |
|---|---|---|---|---|
| 01 | FAIL | SÌ | falso positivo: «forse» riferito alla causa; Stato da «gestiamo … in Spagna» non scritto | temi 4 e 2: incertezza solo nella proposizione con la data; formule esplicite dello Stato |
| 02 | FAIL | SÌ | FAIL legittimo: AAAA-MM DICHIARATO con «un giorno che non ricordo» | tema 9: mese con giorno non ricordato è DA_CONFERMARE |
| 03 | PASS | SÌ | – | tema 3: «cosa devo notificare e a chi?» in `refused_requests` (`parere_strategia`) |
| 04 | PASS | NO | rilevamento in CONFLITTO_FONTI con esito BLOCCATO_DA_DATI imposto dalla regola | tema 5: PARZIALE con domanda su quale documento fa fede; tema 7: estratti incollati nel caso |
| 05 | PASS | SÌ | telefonata dell'autorità senza tipo di evento | tema 9: tipo `comunicazione_ricevuta` |
| 06 | FAIL | SÌ (per convenzione) | falso positivo su «ricevuta PEC del …»; documenti inventati | tema 4: «ricevuta» e «PEC» non marcano il messaggio, controllo esteso alle fonti in conflitto; tema 7: il caso dice che i documenti non sono incollati |
| 07 | PASS | SÌ | – | – |
| 08 | PASS | SÌ | evento del collega come `altro`; clienti in Francia solo in nota | temi 9 e 3: è un `rilevamento`; clienti esteri in `not_covered` |
| 09 | PASS | SÌ | – | – |
| 10 | PASS | NO | «il verbale lo raccolgo» DICHIARATO, quindi PARZIALE senza domande possibili | tema 6: documento da produrre PROPOSTA (COMPLETO ammesso); documento esistente non ricevuto DICHIARATO, con domanda ammessa; tema 7: testo incollato nel caso |

Totali della skill: PASS al primo esito 7/10; come atteso 8/10.

**Temi applicati alla skill.** Precedenza comune degli esiti e `refused_requests[]`; 2, 3, 4, 5, 6, 7 (casi 4, 6 e 10), 9.

**Ri-validazione.** Le trenta schede, senza modifiche, sono state rilette con i validatori corretti: 0/30 così come sono, perché il campo `refused` è diventato `refused_requests`; 25/30 con la sola forma normalizzata. Due esiti cambiano: incident 04 da BLOCCATO_DA_DATI a PARZIALE e incident 10 da PARZIALE a COMPLETO. Ricostruiti dai REPORT, i tre falsi positivi del primo esito ora passano e il FAIL di incident 02 resta. Il dettaglio è nel file REVALIDATION.md della cartella della prova, fuori dal repo.

Commit sul ramo `fix/eval-3-cybersecurity-skills`:
- `b2cb00d` esiti con precedenza comune e richieste rifiutate in `refused_requests[]`;
- `8b24a3e` tema 4, falsi positivi dei validatori;
- `d60965f` tema 5, rilevamento in CONFLITTO_FONTI;
- `6455f93` tema 6, evidenze non ancora prodotte;
- `bd513ca` tema 1, settore, tipologia e dimensione;
- `5306621` tema 2, Stato membro e soggetto;
- `b30b9b1` tema 3, richieste fuori ambito;
- `dd98ed6` tema 8, casi limite nelle misure;
- `9218580` tema 9, date e tipo di evento;
- `8414f6c` tema 7, casi di prova con il testo incollato.

**Che cosa resta non verificato.** Le correzioni e i casi di prova riscritti (tema 7) non sono stati rieseguiti con un agente isolato. Un solo modello e dieci casi per skill non danno una stima di affidabilità. Il tema 10 del giudizio non è stato applicato per scelta: nessuna copia locale del vocabolario né contratti in `references/`, perché il repo usa `validator_common.py` e la CI controlla il vocabolario skills-core al commit fissato.
