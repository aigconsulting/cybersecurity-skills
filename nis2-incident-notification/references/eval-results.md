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
