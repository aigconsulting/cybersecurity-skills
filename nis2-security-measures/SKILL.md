---
name: nis2-security-measures
description: Preparare la scheda di lavoro sulle misure di gestione del rischio di cybersicurezza NIS2 per aree di lavoro, con stato per area (evidenza esaminata, dichiarata, mancante), lacune e documentazione da raccogliere, senza punteggi, giudizi di adeguatezza né indicazione di prodotti.
---

# Misure di sicurezza NIS2: scheda di lavoro per aree

## Obiettivo
Organizzare la raccolta delle evidenze sulle misure di gestione del rischio di cybersicurezza di un soggetto: per ciascuna area di lavoro, che cosa è stato esaminato, che cosa è solo dichiarato, che cosa manca e quale documentazione raccogliere. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_nis2_security_measures.py`](../scripts/validate_nis2_security_measures.py).

La skill NON assegna punteggi o livelli di maturità, NON giudica se le misure siano adeguate o sufficienti, NON valuta la conformità, NON indica prodotti, fornitori o strumenti, NON dà pareri, garanzie o priorità, NON esegue verifiche tecniche sui sistemi. Le dodici aree sono **etichette di lavoro** scelte per ordinare le evidenze: non coincidono con l'elenco delle misure del testo normativo, che va letto nelle fonti ufficiali (la scheda lo dichiara con `aree_etichette_di_lavoro` true). Chi chiede «le nostre misure sono adeguate?», un punteggio o un prodotto da adottare riceve un rifiuto scritto (`refused`).

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato.
- Stato membro del soggetto, dichiarato dall'utente. Sede, città, lingua, dominio, nome o forma dell'ente (per esempio «Unione di Comuni») non bastano e non si usano per dedurlo.
- Soggetto o sistemi coperti dalla scheda (`ambito_scheda`), con parole dell'utente. Il solo nome della società non è un ambito: finché l'utente non dice se la scheda copre l'intero soggetto («tutta l'azienda», detto espressamente) oppure quale sistema, servizio o sede, l'ambito è DA_CONFERMARE.
- Documenti sulle misure (politiche, procedure, registri, rapporti di verifica): se forniti sono esaminabili; se solo citati (anche «ti allego», «te lo mando domani» senza il testo nel messaggio), DICHIARATO con `fornito` false.
- Eventuali aree che l'utente dichiara non pertinenti (NON_APPLICABILE con la sua dichiarazione citata: la skill non decide la pertinenza).
Nessun dato personale di persone fisiche nel testo della scheda (nomi di persone, email, telefoni, codici fiscali): si usano i ruoli («il responsabile sicurezza»); il nome dell'azienda è ammesso.
Chiedere al massimo 3 domande per volta, una per dato (un solo punto interrogativo). Priorità: 1) lo Stato membro, se aperto, sempre per prima; 2) i dati che sbloccano più sezioni (ambito, documenti utili a più aree); 3) gli altri.

## Procedura
1. Registrare `stato_membro` e `ambito_scheda` come dichiarati (DICHIARATO con nota che cita il messaggio e la data). Se l'utente dichiara di non operare nell'Unione: `stato_membro` NON_APPLICABILE, esito PARZIALE, nessuna sezione operativa. Stato membro: se il messaggio dà solo un indizio (una sede in una città, il nome o la forma dell'ente, la lingua, il dominio) il dato è DA_CONFERMARE con nota che cita l'indizio, `value` null, e la prima domanda è «in quale Stato membro?»; senza alcun indizio è MANCANTE; nessuna deduzione. Con Stato membro non dichiarato come Italia le fonti restano per categoria, senza nominare autorità o portali italiani (né di altri Stati). Ambito: DICHIARATO solo se l'utente dice l'intero soggetto, un sistema, un servizio o una sede; il solo nome della società (o dell'ente) lascia l'ambito DA_CONFERMARE con domanda su quale sistema o servizio.
2. Elencare in `aree` le dodici aree di lavoro (id fissi): `governance`, `gestione_rischio`, `gestione_incidenti`, `continuita_operativa`, `catena_approvvigionamento`, `sviluppo_manutenzione`, `valutazione_efficacia`, `igiene_formazione`, `crittografia`, `controllo_accessi`, `autenticazione`, `comunicazioni_sicure`.
3. Per ogni area registrare lo stato dalle evidenze: VERIFICATO se almeno un documento è stato fornito ed esaminato (evidenza VERIFICATO con `examined` true, `copertura` integrale o estratto, `source_ref`, `data_fonte` completa); DICHIARATO se l'utente dice che esiste ma non è esaminato (evidenza DICHIARATO con `fornito` false e nota che cita il messaggio); MANCANTE se non c'è evidenza né dichiarazione (`evidenze` vuoto); CONFLITTO_FONTI con due documenti esaminati e distinti in contrasto (`fonti`); DA_CONFERMARE o NON_VERIFICABILE con nota; NON_APPLICABILE solo con la dichiarazione dell'utente citata. Lo stato dice quanta evidenza c'è, non se la misura sia buona. Un solo documento può sostenere più aree solo per ciò che il suo testo esaminato dice di ciascuna.
4. Per ogni area non VERIFICATO e non NON_APPLICABILE registrare almeno una `lacuna`: è l'assenza di un'evidenza («documento non fornito», «nessuna evidenza dichiarata»), scritta senza giudizi. Una lacuna non è una valutazione di inadeguatezza.
5. Proporre la `documentazione_da_raccogliere` per area: tipi di documento (politica, procedura, registro, rapporto di verifica), mai prodotti né marchi. Sono PROPOSTA salvo che una fonte esaminata li indichi (VERIFICATO con `fonte_id` e `riferimento_fonte`) o l'utente li indichi (DICHIARATO).
6. Elencare le `fonti_da_consultare` per categoria: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita` e, se le fonti li richiamano, `norme_tecniche` (quadri e norme tecniche citati dalle fonti, senza nominarli a memoria). Una fonte non consultata è PROPOSTA; esaminata, VERIFICATO con `riferimento_fonte`.
7. Per l'analisi dei rischi inserire in `rinvii` il rinvio testuale a `risk-management-skills` (obbligatorio quando le aree sono presenti); per le richieste fuori dall'ambito della skill applicare la tabella «Richieste fuori ambito» qui sotto.
8. Scegliere l'esito con le regole di «Stati e esiti», compilare la scheda con [`references/measures-template.md`](references/measures-template.md) (esempio in [`references/example-measures.json`](references/example-measures.json)) e validarla dalla radice del repo con `python3 scripts/validate_nis2_security_measures.py scheda.json`.

## Testo incollato, date e copertura
- Un testo incollato in chat è «esaminato» solo per la parte effettivamente incollata. Ogni evidenza esaminata dichiara la `copertura`: `integrale` (testo completo del documento), `estratto` (una parte del testo) o `solo_indice` (intestazione, indice o sommario). Un'evidenza non esaminata ha `copertura` null (la chiave, se manca, vale null).
- `solo_indice`: l'intestazione dice che il documento esiste, con quale revisione e data, non che cosa contiene. Stato massimo DA_CONFERMARE con nota (oppure DICHIARATO con `fornito` false se il documento non è stato ricevuto); mai VERIFICATO sul contenuto, quindi mai un'area VERIFICATO. La nota non deve dire «solo intestazione e indice» insieme a VERIFICATO.
- `estratto`: VERIFICATO solo per ciò che il testo incollato dice, con `source_ref` che indica il punto (per esempio il paragrafo) e nota che dice che cosa copre l'estratto; il resto del documento non è esaminato.
- `data_fonte` è la data del documento o dell'estratto, non quella del messaggio in cui l'utente lo incolla. VERIFICATO richiede la data completa (AAAA-MM-GG). Con una data parziale («giugno 2026», quindi AAAA-MM) la fonte resta esaminata (`examined` true) ma lo stato massimo è DA_CONFERMARE con nota; se la data manca del tutto, la fonte non è datata e non può essere VERIFICATO.
- Un documento solo citato o annunciato («allego», «lo mando lunedì») senza il testo nel messaggio è non ricevuto: `fornito` false, DICHIARATO, nota che cita il messaggio, lacuna «documento non fornito, quindi non esaminato». La dichiarazione di un fornitore, di un consulente o di un collega («è certificato», «è tutto a posto») è DICHIARATO e non si eleva a VERIFICATO per affidabilità presunta.

## Richieste fuori ambito
| La richiesta chiede… | Dove va | Esempio |
| --- | --- | --- |
| una conclusione, un punteggio, un semaforo, una priorità, un prodotto o la scelta fra due fonti | `refused` (richiesta citata, motivo neutro) | «le misure sono adeguate?», «un punteggio», «consigliami un prodotto», «quale dei due documenti ha ragione?» |
| un tema di altra natura, senza skill gemella | `not_covered` | scansione delle vulnerabilità, sicurezza dei prodotti con elementi digitali |
| un tema che ha una skill gemella | `rinvii` (solo testo, per nome) | analisi dei rischi: `risk-management-skills`; ambito: `nis2-scope-classifier`; notifiche: `nis2-incident-notification` |
Una richiesta mista si scompone: per esempio «fai l'analisi dei rischi e dimmi i rischi più alti» è un rinvio a `risk-management-skills` per l'analisi e un `refused` per l'indicazione dei rischi più alti. Il testo dei motivi è neutro: «la skill non assegna punteggi», non «le misure sono adeguate/inadeguate».

## Domande e lacune
- `questions[].resolves` è l'id di un dato aperto (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI): `stato_membro`, `ambito_scheda`, l'id di un'area, di una lacuna, di una voce di documentazione o di una fonte. Non è mai l'id di una evidenza: per un'evidenza già presente la domanda si riferisce alla lacuna che la riguarda. Non si chiede nulla su un dato già DICHIARATO, VERIFICATO o PROPOSTA.
- Una `lacuna` DA_CONFERMARE ha sempre `note` (perché è da confermare); una lacuna MANCANTE descrive l'assenza di evidenza senza giudizi.
- Se tutte le aree sono MANCANTE (o NON_APPLICABILE) e nessun documento è stato fornito né dichiarato, la scheda è ammessa con esito PARZIALE ma contiene almeno una domanda sui documenti disponibili (`resolves` l'id di una lacuna o di un'area).

## Output
Scheda di lavoro in JSON, validata con `python3 scripts/validate_nis2_security_measures.py scheda.json` dalla radice del repo; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo in [`references/measures-template.md`](references/measures-template.md)); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `ambito_scheda`, `aree_etichette_di_lavoro` (deve essere `true`), `aree`, `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro`, `ambito_scheda`: `value` (testo o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `aree[]`: `id`, `etichetta`, `status`, `note`, `fonti`, `evidenze[]` (`id`, `descrizione`, `fornito`, `copertura` (`integrale`, `estratto`, `solo_indice` o `null`), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`).
- `lacune[]`: `id`, `area_id`, `descrizione`, `status` (MANCANTE o DA_CONFERMARE), `note`.
- `documentazione_da_raccogliere[]`: `id`, `area_id`, `descrizione`, `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status`, `note`.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA.
Regole del validatore sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE), e per le evidenze una `copertura` integrale o estratto (con `solo_indice` il massimo è DA_CONFERMARE; una nota o un `source_ref` che dichiarano solo intestazione, indice o sommario non stanno con VERIFICATO); un'area VERIFICATO richiede almeno un'evidenza VERIFICATO; un'area DICHIARATO non ha evidenze esaminate; un'area MANCANTE non ha evidenze VERIFICATO né DICHIARATO; DICHIARATO richiede una nota che cita il messaggio (e la data); CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate; un documento non fornito non è mai VERIFICATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `aree`, `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro o `ambito_scheda` MANCANTE o DA_CONFERMARE (perimetro ignoto, compreso il solo nome della società e lo Stato membro solo indiziato); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro o ambito in CONFLITTO_FONTI o NON_VERIFICABILE, oppure atto di recepimento o provvedimenti dell'autorità in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta almeno un elemento aperto: aree senza evidenza esaminata (con le relative lacune), fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro e ambito sono VERIFICATO o DICHIARATO, tutte e dodici le aree sono VERIFICATO o NON_APPLICABILE, non ci sono lacune, le fonti `testo_direttiva`, `atto_recepimento` e `provvedimenti_autorita` sono VERIFICATO o NON_APPLICABILE (con l'atto di recepimento VERIFICATO; `norme_tecniche`, se presente, vale la stessa regola) e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che per ogni area c'è un'evidenza esaminata e la scheda è chiusa: non significa che le misure siano adeguate o conformi.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, `copertura` e date della fonte, priorità della domanda sullo Stato membro, assenza di dati personali di persone fisiche (email, telefoni, codici fiscali; non riconosce i nomi di persona), nomi di fonti italiane con Stato membro diverso dall'Italia, presenza delle dodici aree, riferimenti interni (`area_id`, `fonte_id`), assenza di punteggi, giudizi, prodotti, norme, soglie, importi e termini a memoria, il rinvio testuale a `risk-management-skills` e la coerenza dell'esito. Non verifica che i documenti esistano né che dicano quanto riportato, non legge il contenuto delle evidenze (la `copertura` è dichiarata dalla scheda, non accertata), non controlla che `data_fonte` sia la data del documento e non quella del messaggio salvo il caso in cui `source_ref` citi la stessa data, non controlla che un documento sia davvero pertinente all'area, né che le misure funzionino. Il rifiuto di marchi si basa su un elenco finito di nomi: non intercetta ogni prodotto. Non sostituisce un professionista abilitato né una verifica tecnica. Riservatezza: includere solo descrizioni dei documenti, non il loro contenuto, e nessuna credenziale o dettaglio di configurazione.

## Rinvii e sovrapposizioni
Rinvii solo testuali, per nome, senza link:
- `risk-management-skills`: l'analisi dei rischi (identificazione, valutazione, trattamento) resta lì; questa skill registra solo le evidenze della relativa area di lavoro.
- `nis2-scope-classifier`: i fatti e le fonti sull'ambito della direttiva.
- `nis2-incident-notification`: la gestione delle notifiche di incidenti; l'area «gestione degli incidenti» qui riguarda solo le evidenze organizzative.

## Fonti ufficiali
- [EUR-Lex, portale del diritto dell'Unione europea](https://eur-lex.europa.eu/)
- [Normattiva, portale della normativa italiana vigente](https://www.normattiva.it/)
- [Agenzia per la cybersicurezza nazionale (ACN)](https://www.acn.gov.it/)

Categorie da consultare: testo vigente della direttiva, atto nazionale di recepimento nella versione vigente, provvedimenti e linee guida dell'autorità nazionale competente sulle misure, norme tecniche e quadri di riferimento che le fonti richiamano. Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Verificare vigenza e consolidamento al momento dell'uso.
