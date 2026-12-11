---
name: nis2-scope-classifier
description: Preparare la scheda di lavoro sull'ambito della direttiva NIS2 e del suo recepimento nazionale (settore, tipologia di soggetto, dimensione dichiarata, Stato membro, attività) con fonti da consultare per categoria, senza concludere se il soggetto rientri né in quale categoria.
---

# Ambito NIS2: scheda di lavoro

## Obiettivo
Raccogliere in modo ordinato i fatti che servono per poi verificare, sulle fonti ufficiali, se un soggetto è nell'ambito della direttiva NIS2 e del suo recepimento nazionale: Stato membro, settore, tipologia di soggetto, dimensione, attività svolte. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_nis2_scope_classifier.py`](../scripts/validate_nis2_scope_classifier.py), con i fatti, le fonti da consultare per categoria, gli stati e le domande per proseguire.

La skill NON conclude se il soggetto rientra nell'ambito, NON indica in quale categoria di soggetto ricada, NON calcola la dimensione (la riporta come l'utente la dichiara), NON elenca obblighi, NON dà pareri, garanzie o strategie e NON invia nulla ad autorità o terzi. Chi chiede «rientriamo?» o «che categoria siamo?» riceve un rifiuto scritto (`refused`) e l'indicazione di consultare le fonti con un professionista abilitato. Il testo della scheda non contiene articoli, allegati, soglie, importi o date citati a memoria: indica la categoria di fonte da consultare.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. L'input è DICHIARATO dall'utente, mai dedotto dalla skill (dalla ragione sociale, dal sito, dal codice di attività, dalla sede o dal nome dell'ente).
- Stato membro in cui il soggetto opera o è stabilito, come lo dichiara l'utente (con l'Italia si usa il recepimento nazionale; con un altro Stato membro la scheda indica la stessa categoria di fonte per quello Stato, senza nominare autorità o portali). Sede, città, lingua, dominio, forma o nome dell'ente non bastano e non si usano per dedurlo.
- Settore, come lo descrive l'utente con parole proprie.
- Tipologia di soggetto, come la descrive l'utente (per esempio il tipo di servizio erogato).
- Dimensione: categoria dichiarata dall'utente (per esempio «media impresa»). La skill non somma dipendenti, non confronta fatturati e non applica soglie: il campo e la sua nota non contengono cifre. Se l'utente dà solo cifre (dipendenti, fatturato, bilancio) senza dichiarare una categoria, la dimensione è MANCANTE e la domanda è «quale categoria di dimensione dichiara?»; le cifre non entrano nella scheda.
- Attività svolte, in elenco, con parole dell'utente.
- Documenti forniti per riscontrare i fatti (per esempio un documento societario): solo se forniti sono esaminabili. Un testo incollato in chat è esaminato solo per la parte incollata (intestazione, indice o sommario non bastano per VERIFICATO sul contenuto: DA_CONFERMARE o DICHIARATO con nota). Un estratto di visura, registro o atto vale VERIFICATO solo per ciò che il testo incollato dice, con `source_ref` che indica il punto e `data_fonte` = data del documento (per esempio «visura aggiornata al...»), non quella del messaggio; la data deve essere completa (con una data parziale la fonte resta esaminata ma lo stato massimo è DA_CONFERMARE con nota). Un documento annunciato o «allegato» di cui il testo non è nel messaggio non è ricevuto: DICHIARATO.
- Un soggetto per scheda. Se il messaggio riguarda più soggetti (gruppo, capogruppo e filiale, più società o sedi in Stati diversi) la skill non produce più schede e non sceglie: `tipologia_soggetto` è DA_CONFERMARE con nota che elenca i soggetti citati e la domanda è «a quale soggetto va riferita la scheda?». I fatti che il messaggio attribuisce a un altro soggetto restano DA_CONFERMARE.
- Nessun dato personale di persone fisiche nel testo della scheda (nomi di persone, email, telefoni, codici fiscali): si usano i ruoli; il nome dell'azienda è ammesso.
Chiedere al massimo 3 domande per volta, una per dato (un solo punto interrogativo), sui dati essenziali aperti. Priorità: 1) lo Stato membro, se aperto, sempre per prima; 2) i dati che sbloccano più sezioni (per esempio il soggetto a cui riferire la scheda); 3) gli altri.

## Procedura
1. Registrare lo Stato membro in `stato_membro`. Se l'utente dichiara di operare solo fuori dall'Unione: `value` null, NON_APPLICABILE con nota che cita il messaggio, esito PARZIALE e nessuna sezione operativa. Se non lo dichiara ma il messaggio dà un indizio (una sede in una città, la lingua, il dominio, il nome dell'ente): DA_CONFERMARE, `value` null, nota che cita l'indizio, e la prima domanda è «in quale Stato membro?»; senza alcun indizio: MANCANTE e la stessa domanda. Nessuna deduzione: finché lo Stato non è dichiarato le fonti restano per categoria e non nominano autorità o portali di alcuno Stato.
2. Registrare `settore`, `tipologia_soggetto` e `dimensione` come dichiarati (DICHIARATO con nota che cita il messaggio e la sua data). Un documento fornito ed esaminato permette VERIFICATO (`examined` true, `source_ref`, `data_fonte`); un documento solo citato e non fornito resta DICHIARATO. Una dichiarazione in chat non è mai VERIFICATO. Se due documenti esaminati e distinti riportano valori diversi: CONFLITTO_FONTI con le due fonti in `fonti` e `value` null. Se l'utente stesso si contraddice su un fatto (non solo su un'attività: anche Stato membro, settore, tipologia o dimensione, per esempio «grandi» e poi «medi»): DA_CONFERMARE, `value` null, nota con le due versioni senza cifre, domanda su quale vale.
3. Registrare in `attivita` ogni attività dichiarata (`id`, `descrizione` con parole dell'utente). Le attività dubbie sono DA_CONFERMARE con nota.
4. Elencare in `fonti_da_consultare` una voce per ciascuna categoria: `testo_direttiva` (testo vigente della direttiva), `atto_recepimento` (atto nazionale di recepimento, versione vigente), `provvedimenti_autorita` (provvedimenti e istruzioni dell'autorità nazionale competente), `elenchi_ufficiali` (elenchi ufficiali dei soggetti, se pubblicati). Una fonte non ancora consultata è PROPOSTA; consultata ed esaminata è VERIFICATO con `examined` true, `source_ref`, `data_fonte` e `riferimento_fonte` (dove, nella fonte, si legge ciò che si riporta); NON_VERIFICABILE se non reperibile; NON_APPLICABILE con nota se la categoria non esiste per lo Stato dichiarato.
5. Non trarre conclusioni: la scheda riporta fatti e fonti. Le domande per proseguire servono a chiudere i dati aperti, non a orientare la risposta.
6. Per ciò che appartiene ad altre skill indicare il rinvio in `rinvii` (solo testo, nome della skill); i temi senza skill in `not_covered`; le richieste di conclusione, parere o garanzia in `refused`.
7. Scegliere l'esito con le regole di «Stati e esiti», compilare la scheda con [`references/scope-template.md`](references/scope-template.md) (esempio in [`references/example-scope.json`](references/example-scope.json)) e validarla dalla radice del repo con `python3 scripts/validate_nis2_scope_classifier.py scheda.json`.

## Output
Scheda di lavoro in JSON, validata con `python3 scripts/validate_nis2_scope_classifier.py scheda.json` dalla radice del repo; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo in [`references/scope-template.md`](references/scope-template.md)); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `settore`, `tipologia_soggetto`, `dimensione`, `attivita`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- ogni fatto (`stato_membro`, `settore`, `tipologia_soggetto`, `dimensione`): `value` (testo dell'utente o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `attivita[]`: `id`, `descrizione`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `questions[]`: `id`, `text`, `resolves` (id del dato aperto). `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA.
Regole del validatore sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE; una nota o un `source_ref` che dichiarano solo intestazione, indice o sommario non stanno con VERIFICATO); DICHIARATO richiede una nota che cita il messaggio (e la data) ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con `value` null; una fonte non consultata è PROPOSTA e non ha `riferimento_fonte`.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `attivita`, `fonti_da_consultare` e `questions` vuoti. `settore` e `tipologia_soggetto` si compilano come dichiarati (DICHIARATO) oppure restano `null`; `not_covered` e `rinvii` sono ammessi (per esempio il tema del rappresentante ai fini del regolamento sulla protezione dei dati rinvia a `GDPR-skills/gdpr-scope-roles`); la rilevanza dei clienti nell'Unione per un soggetto fuori dall'Unione è `not_covered`, non una conclusione.
- BLOCCATO_DA_DATI: Stato membro MANCANTE o DA_CONFERMARE (anche solo indiziato), oppure settore e tipologia di soggetto entrambi MANCANTE o DA_CONFERMARE (soggetto ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro, settore o tipologia in CONFLITTO_FONTI o NON_VERIFICABILE, oppure testo della direttiva o atto di recepimento in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta almeno un elemento aperto: dimensione o altro fatto non noto, attività assenti, fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro, settore, tipologia e dimensione sono VERIFICATO o DICHIARATO, c'è almeno un'attività dichiarata o verificata e nessuna da confermare, le quattro categorie di fonte sono presenti e VERIFICATO o NON_APPLICABILE (con testo della direttiva e atto di recepimento VERIFICATO), e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non significa che il soggetto rientri o non rientri nell'ambito.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, date della fonte, priorità della domanda sullo Stato membro, assenza di cifre sulla dimensione, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi di persona) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, assenza di conclusioni sull'ambito e sulla categoria, di norme, soglie, importi e termini a memoria, e la coerenza dell'esito. Non verifica che i documenti o le fonti esistano né che dicano quanto riportato, non legge gli allegati, non controlla che la scheda riguardi un solo soggetto, non controlla che settore e tipologia siano descritti correttamente, né che l'utente abbia davvero dichiarato quanto la nota afferma. Non sostituisce un professionista abilitato. Le richieste di conclusione si rifiutano: la verifica dell'ambito si fa sulle fonti.

Rinvii (solo testo, per nome, senza link): `nis2-security-measures` per le misure di gestione del rischio; `nis2-incident-notification` per le notifiche di incidenti; `GDPR-skills/gdpr-scope-roles` per l'ambito e i ruoli del regolamento sulla protezione dei dati personali, che è un tema distinto.

## Fonti ufficiali
- [EUR-Lex, portale del diritto dell'Unione europea](https://eur-lex.europa.eu/)
- [Normattiva, portale della normativa italiana vigente](https://www.normattiva.it/)
- [Agenzia per la cybersicurezza nazionale (ACN)](https://www.acn.gov.it/)

Categorie da consultare: testo vigente della direttiva, atto nazionale di recepimento nella versione vigente, provvedimenti e istruzioni dell'autorità nazionale competente, elenchi ufficiali dei soggetti se pubblicati. Per uno Stato membro diverso dall'Italia, le stesse categorie sui portali e sui siti istituzionali di quello Stato. Verificare vigenza e consolidamento al momento dell'uso.
