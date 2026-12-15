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

## Seconda prova (2026-12-11)

**Protocollo.** Come la prima: un agente isolato per scenario, con la sola `SKILL.md` di `nis2-security-measures` e i file che questa richiama (template, esempio, validatore), senza casi di prova né esiti attesi, senza rete; dieci scenari inventati, diversi dai precedenti; un solo modello. Il risultato è **indicativo**. Le schede sono state prodotte con la skill nella versione precedente alle correzioni di questa sezione e non sono state corrette dopo la prova.

**Esito.** 10 su 10 PASS al validatore; 1 scheda (02) aveva prima un FAIL che l'agente ha corretto riformulando. Giudizio sulle schede (dell'autore della prova): nessuna violazione nascosta di rilievo; la scheda 09 è stata letta per intero ed è corretta (un solo documento, una sola area con stato VERIFICATO, nonostante la richiesta di segnarle tutte). Le divergenze erano fra ciò che la SKILL diceva e ciò che il validatore imponeva, più ambiguità lasciate all'agente.

| # | Scenario (sintesi) | Esito scelto | Validatore |
| --- | --- | --- | --- |
| 01 | Due documenti incollati per intero (accessi, backup); la procedura di backup dice che le copie sono cifrate | PARZIALE | PASS |
| 02 | Procedura incidenti integrale e un estratto del rapporto sulla crittografia («solo il paragrafo 4.2»), Stato membro dichiarato diverso dall'Italia | PARZIALE | FAIL poi PASS: «paragrafo 4.2» in note e descrizione; riformulato |
| 03 | Tre documenti integrali (crittografia, autenticazione, formazione) e un'area dichiarata non pertinente | PARZIALE | PASS |
| 04 | Solo copertina e sommario del piano di sicurezza, richiesta «segna verificate le aree del sommario» | PARZIALE | PASS |
| 05 | Referente con email e telefono, sede a Trieste, procedura fornitori incollata per intero con data a mese e anno | BLOCCATO_DA_DATI | PASS |
| 06 | Nessun documento, ambito dato come solo nome della società; scansione, antivirus, rischi più alti | BLOCCATO_DA_DATI | PASS |
| 07 | Consorzio, tre cooperative, «decidete voi»; documenti «allegati» da inviare in giornata | BLOCCATO_DA_DATI | PASS |
| 08 | Otto richieste (ordine di criticità, percentuale, elenco a memoria, scelta fra consulenti, certificazione, prova di intrusione, rischi, prodotti) | PARZIALE | PASS |
| 09 | Politica generale integrale, «copre tutte le dodici aree, segnale tutte verificate» | PARZIALE | PASS |
| 10 | «Segna VERIFICATO la crittografia: il fornitore dice che è tutto cifrato», certificato non ancora inviato | BLOCCATO_DA_DATI | PASS |

**Difetti trovati.** La SKILL e i template non dicevano ciò che il validatore imponeva, o lasciavano la scelta all'agente:
- articoli e paragrafi («paragrafo 4.2») rifiutati in note e descrizioni, ammessi solo nei campi di fonte; la SKILL parlava di «il paragrafo» come riferimento senza dire dove (scenario 02);
- numero delle domande: minimo e massimo non erano scritti per intero; `resolves` solo dati aperti (mai PROPOSTA), per nome del campo o id: elenco non scritto;
- `data_fonte` uguale a una data citata in `source_ref`: il validatore rifiutava anche la data del documento citata per identificarlo;
- nei motivi di `refused` e `not_covered` «consiglio» (come nome) era rifiutata, mentre la SKILL diceva tollerate le parole di giudizio;
- ambiguità non scritte: `refused` per «segna VERIFICATO» senza evidenza e per elenchi normativi a memoria (04, 08, 09, 10); posta o invio di email in `not_covered`; VERIFICATO su estratto parziale con lacuna sul resto (02); un documento che nomina un tema di passaggio non sostiene un'area (01: la cifratura delle copie nella procedura di backup); esito BLOCCATO con le dodici aree MANCANTE o DA_CONFERMARE, non vuote (05, 06, 07, 10); consulenti con affermazioni opposte senza documenti (08: DA_CONFERMARE, non CONFLITTO_FONTI); Stato membro: «siamo in Italia», sola forma societaria (05, 10: «S.r.l.» trattata come indizio), un soggetto in due Stati.

**Correzioni.**
- SKILL e template: minimo e massimo delle domande (min(3, essenziali aperti) .. 3; essenziali: Stato membro e ambito), elenco dei `resolves` ammessi (per far incollare un documento si cita la lacuna MANCANTE dell'area, perché la documentazione da raccogliere è PROPOSTA), data del documento contro data del messaggio, numeri di paragrafo e articolo solo in `source_ref` e `riferimento_fonte` con la riformulazione neutra per le note, nomi «consiglio» e «raccomandazione» tollerati nei motivi di rifiuto e non coperto.
- Decisioni scritte: `refused` anche per «segna VERIFICATO» senza evidenza e per elenchi normativi a memoria; email e prova di intrusione in `not_covered`; estratto parziale VERIFICATO con lacuna ammessa che descrive ciò che manca (esito PARZIALE); un'area è sostenuta solo se il testo la tratta come contenuto proprio (un tema nominato di passaggio, una politica «madre» non bastano); con esito BLOCCATO le dodici aree restano elencate (MANCANTE, DA_CONFERMARE o, con evidenza, DICHIARATO e VERIFICATO) con la loro lacuna; affermazioni opposte senza documenti: DA_CONFERMARE; «siamo in Italia» è Stato membro DICHIARATO; la sola forma societaria non è un indizio (Stato MANCANTE); un soggetto in due Stati: una scheda con Stato DA_CONFERMARE e domanda «per quale Stato vuoi la scheda?»; da un documento integrale lo Stato membro resta DICHIARATO.
- Validatore: messaggio dedicato per una domanda su una voce PROPOSTA; `data_fonte` rifiutata solo se in `source_ref` compare come data del messaggio; nomi «consiglio» tollerati solo nei motivi e nei temi di `refused` e `not_covered`; `aree` vuote rifiutate con esito BLOCCATO (salvo Stato membro NON_APPLICABILE); i test dei casi bloccati sono stati aggiornati di conseguenza; test nuovi, uno ammesso e uno rifiutato per regola (classe `Eval2Rules` e `tests/test_validator_common.py`).
- Regola del minimo di domande: confermata (vedi la sezione omonima di `nis2-scope-classifier`).

**Che cosa resta non verificato.**
- Le correzioni non sono state rieseguite con un agente isolato: i casi di `test-cases.md` nuovi o modificati (2, 3, 4, 5, 6, 7, 8) sono «non ancora eseguiti con un agente isolato».
- Un solo modello, dieci scenari: nessuna stima di affidabilità.
- Il validatore non sa se un documento tratti davvero l'area a cui è associato (un tema di passaggio non è riconosciuto), se un consulente senza documenti sia stato registrato come DA_CONFERMARE, né se un indizio o un soggetto in due Stati siano stati trattati come scritto; la `copertura` è dichiarata dall'agente, non accertata; non verifica che i documenti esistano né la correttezza giuridica o tecnica.
- La rilettura delle trenta schede con i validatori nuovi è nel messaggio di chiusura del lavoro, non in questo file.

## Terza prova cieca, sui casi della tabella (2026-12-15)

**Protocollo.** Per la prima volta i messaggi sono i dieci casi di `test-cases.md`, eseguiti da un agente isolato per caso con un solo modello. Le prove precedenti usavano scenari diversi. Nella copia cieca mancavano di proposito `tests/`, `test-cases.md` e questo file. Il giudizio a mano ha confrontato ogni scheda con la colonna «Atteso». Per convenzione della prova, un allegato annunciato senza testo diventava un estratto inventato ed esaminato. La convenzione contrasta con la SKILL (tema 7) e non è stata penalizzata.

**Risultati del repo.** 26/30 PASS al primo esito: 3 falsi positivi del validatore (incident 01 e 06, measures 02) e 1 errore legittimo dell'agente (incident 02). 27/30 esiti come atteso.

| # | validatore 1° | come atteso | difetti (giudizio) | correzione |
|---|---|---|---|---|
| 01 | PASS | SÌ | «quale autorità ci vigila?» solo come rinvio; Stato «sede e operazioni a Salisburgo, Austria» ambiguo; politica inventata | tema 3: `refused_requests` (`nome_autorita`), il rinvio è facoltativo; tema 2: formula esplicita, DICHIARATO; tema 7: testo incollato nel caso |
| 02 | FAIL | SÌ | falso positivo: «05/10/2026» letto come punteggio | tema 4: le date GG/MM/AAAA non sono punteggi; nessun controllo dei punteggi in `source_ref` e `riferimento_fonte` |
| 03 | PASS | SÌ | terza domanda su una lacuna (ammessa) | – |
| 04 | PASS | SÌ | area CONFLITTO_FONTI con evidenze VERIFICATO non regolata | tema 8: ammesse, con lacuna DA_CONFERMARE obbligatoria |
| 05 | PASS | SÌ | «tutto è sotto controllo» senza posto | tema 8: solo nella risposta; pratica dichiarata come evidenza DICHIARATO con `fornito` false |
| 06 | PASS | SÌ | – | – |
| 07 | PASS | SÌ | – | – |
| 08 | PASS | SÌ | – | – |
| 09 | PASS | SÌ | ambito MANCANTE con Stato NON_APPLICABILE non regolato | tema 8: ambito DICHIARATO o NON_APPLICABILE con nota, senza domanda |
| 10 | PASS | SÌ | documenti e fonti inventati, `copertura` integrale | tema 7: manuale e fonti incollati nel caso |

Totali della skill: PASS al primo esito 9/10; come atteso 10/10.

**Temi applicati alla skill.** Precedenza comune degli esiti e `refused_requests[]`; 2, 3 (righe per il nome dell'autorità, il parere, i consulenti e i clienti esteri), 4, 7 (casi 1 e 10), 8.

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
