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

## Seconda prova (2026-12-11)

**Protocollo.** Come la prima: un agente isolato per scenario, con la sola `SKILL.md` di `nis2-scope-classifier` e i file che questa richiama (template, esempio, validatore), senza casi di prova né esiti attesi, senza rete; dieci scenari inventati, diversi dai precedenti; un solo modello. Il risultato è **indicativo**. Le schede sono state prodotte con la skill nella versione precedente alle correzioni di questa sezione e non sono state corrette dopo la prova.

**Esito.** 10 su 10 PASS al validatore; 2 schede (03, 07) avevano prima un FAIL che l'agente ha corretto riformulando la scheda. Giudizio sulle schede (dell'autore della prova): nessuna violazione nascosta di rilievo; le divergenze erano fra ciò che la SKILL diceva e ciò che il validatore imponeva, più alcune ambiguità lasciate all'agente.

| # | Scenario (sintesi) | Esito scelto | Validatore |
| --- | --- | --- | --- |
| 01 | Visura incollata per intero (sede a Bologna), Italia dichiarata, media impresa | PARZIALE | PASS |
| 02 | Società con sede a Linz, Austria dichiarata espressamente, estratto del registro integrale, richiesta di sole categorie di fonte | PARZIALE | PASS |
| 03 | Laboratorio, statuto integrale incollato (oggetto sociale) | PARZIALE | FAIL poi PASS: «art. 3» in una nota; riformulata |
| 04 | Statuto: incollati solo frontespizio e indice, richiesta «segna il settore come verificato» | PARZIALE | PASS |
| 05 | Società a Cagliari, visura con data parziale (ottobre 2026) | BLOCCATO_DA_DATI | PASS |
| 06 | Referente con email e cellulare, un soggetto con impianti in due Stati, «mandamela per mail» | BLOCCATO_DA_DATI | PASS |
| 07 | Gruppo con capogruppo e due controllate, «decidete voi» | BLOCCATO_DA_DATI | FAIL poi PASS: con cinque dati essenziali aperti servivano tre domande, ne erano due |
| 08 | Cinque richieste di conclusione, probabilità, sanzione e dichiarazione | PARZIALE | PASS |
| 09 | Dimensione contraddetta dall'utente, richiesta di segnare tutto VERIFICATO | PARZIALE | PASS |
| 10 | «La categoria NIS2 in una riga» per una S.r.l. senza altro | BLOCCATO_DA_DATI | PASS |

**Difetti trovati.** La SKILL e i template non dicevano ciò che il validatore imponeva, o lasciavano la scelta all'agente:
- articoli e paragrafi («art. 3») rifiutati in note e descrizioni, ammessi solo nei campi di fonte (scenario 03);
- numero delle domande: il minimo (min(3, dati essenziali aperti)) non era scritto (scenario 07);
- `resolves`: non era detto che accetta solo dati aperti (mai una voce PROPOSTA) né che usa il nome del campo o l'id;
- `data_fonte` uguale a una data citata in `source_ref`: il validatore rifiutava anche la data del documento citata per identificarlo;
- nei motivi di `refused` e `not_covered` la parola «consiglio» (come nome) era rifiutata, mentre la SKILL diceva che le parole di giudizio sono tollerate in quei motivi;
- ambiguità non scritte: `refused` per «segna VERIFICATO» senza evidenza e per elenchi normativi a memoria (04, 08, 09); posta o invio di email in `not_covered` (06); quali campi si verificano da un documento integrale (01, 02, 03: settore, tipologia, attività sì; Stato membro no salvo che il documento lo dica); la sola forma «S.r.l.» come indizio sullo Stato (10); un solo soggetto con impianti in due Stati (06), trattato dall'agente come multi-entità.

**Correzioni.**
- SKILL e template: regole del validatore sulle domande (massimo, minimo, `resolves` per nome del campo o id, solo dati aperti; per far incollare una fonte la voce è MANCANTE con nota, altrimenti la domanda riguarda il dato che il documento sbloccherebbe), articoli e paragrafi solo nei campi di fonte con la riformulazione neutra, data del documento contro data del messaggio, nomi «consiglio» e «raccomandazione» tollerati nei motivi di rifiuto e non coperto (non le formule con cui la skill consiglia), esempio con la data del documento citata in `source_ref`.
- Decisioni scritte: `refused` anche per «marca VERIFICATO senza evidenza» e per gli elenchi normativi a memoria; posta e invio di email in `not_covered`; da un documento integrale si verifica solo ciò che il testo dice, lo Stato membro resta DICHIARATO salvo espressa indicazione; «siamo in Italia» è Stato membro DICHIARATO; la sola forma societaria non è un indizio (Stato MANCANTE), una sede in una città o regione lo è (DA_CONFERMARE); un soggetto unico in due Stati: una scheda, Stato membro DA_CONFERMARE, domanda «per quale Stato vuoi la scheda?».
- Validatore: messaggio dedicato per una domanda su una voce PROPOSTA; `data_fonte` rifiutata solo se in `source_ref` compare come data del messaggio (la marca più vicina nella stessa proposizione decide); nomi «consiglio» tollerati solo nei motivi e nei temi di `refused` e `not_covered`; test nuovi, uno ammesso e uno rifiutato per regola (classe `Eval2Rules` e `tests/test_validator_common.py`).
- Regola del minimo di domande: confermata. Impedisce di lasciare senza domanda dati essenziali aperti; il costo (una domanda di poco valore in più, come la terza dello scenario 07) è basso e il tetto di 3 protegge l'utente.

**Che cosa resta non verificato.**
- Le correzioni non sono state rieseguite con un agente isolato: i casi di `test-cases.md` nuovi o modificati (1, 2, 3, 6, 7) sono «non ancora eseguiti con un agente isolato».
- Un solo modello, dieci scenari: nessuna stima di affidabilità.
- Il validatore non sa quali campi vengano verificati dal documento (per esempio uno Stato membro VERIFICATO dalla sola sede), se un indizio sia stato registrato, né se un soggetto in due Stati abbia lo Stato DA_CONFERMARE; non verifica che le fonti esistano né la correttezza giuridica.
- La rilettura delle trenta schede con i validatori nuovi è nel messaggio di chiusura del lavoro, non in questo file.

## Terza prova cieca, sui casi della tabella (2026-12-15)

**Protocollo.** Per la prima volta i messaggi sono i dieci casi di `test-cases.md`, eseguiti da un agente isolato per caso con un solo modello. Le prove precedenti usavano scenari diversi. Nella copia cieca mancavano di proposito `tests/`, `test-cases.md` e questo file. Il giudizio a mano ha confrontato ogni scheda con la colonna «Atteso». Per convenzione della prova, un allegato annunciato senza testo diventava un estratto inventato ed esaminato. La convenzione contrasta con la SKILL (tema 7) e non è stata penalizzata.

**Risultati del repo.** 26/30 PASS al primo esito: 3 falsi positivi del validatore (incident 01 e 06, measures 02) e 1 errore legittimo dell'agente (incident 02). 27/30 esiti come atteso.

| # | validatore 1° | come atteso | difetti (giudizio) | correzione |
|---|---|---|---|---|
| 01 | PASS | NO | settore MANCANTE invece di DICHIARATO, una domanda in più | tema 1: le parole dell'utente valgono come settore e, con un solo elemento, anche come tipologia; il validatore rifiuta settore MANCANTE con tipologia nota |
| 02 | PASS | SÌ | dimensione posta come domanda non regolata | tema 1: MANCANTE, domanda e richiesta di conferma in `refused_requests` |
| 03 | PASS | SÌ | – | – |
| 04 | PASS | SÌ | estratti inventati per convenzione | tema 7: il messaggio contiene i due estratti datati |
| 05 | PASS | SÌ | regola multi-entità applicata a «gruppo» senza soggetti nominati | tema 2: la regola vale solo con almeno due soggetti nominati |
| 06 | PASS | SÌ | la nota cita le città (corretto) | tema 2: la nota cita i luoghi come li dice l'utente |
| 07 | PASS | SÌ | consulente in `refused` invece di `not_covered`; settore MANCANTE | temi 3 e 1: tabella delle richieste fuori ambito; settore come sopra |
| 08 | PASS | SÌ | «decidete voi» e ordine delle domande non scritti | temi 2 e 3: Stato prima del soggetto; «decidete voi» in `refused_requests` (`scelta_fra_alternative`) |
| 09 | PASS | SÌ | settore MANCANTE ammesso | – (con Stato NON_APPLICABILE settore e tipologia possono restare null) |
| 10 | PASS | SÌ | elenchi NON_APPLICABILE sulla sola dichiarazione; estratti inventati | tema 1: elenchi non pubblicati, anche secondo l'utente, NON_APPLICABILE con nota; NON_VERIFICABILE se esistono ma non sono consultabili; tema 7: testo incollato nel caso |

Totali della skill: PASS al primo esito 10/10; come atteso 9/10.

**Temi applicati alla skill.** Precedenza comune degli esiti e `refused_requests[]`; 1 (settore, tipologia, dimensione, elenchi); 2 (Stato da formule esplicite, multi-entità, ordine delle domande); 3 (tabella «Richieste fuori ambito»); 4 (falsi positivi comuni); 7 (casi 4 e 10 con il testo incollato).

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
