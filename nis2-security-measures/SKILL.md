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
- Stato membro del soggetto, dichiarato dall'utente.
- Soggetto o sistemi coperti dalla scheda (`ambito_scheda`), con parole dell'utente.
- Documenti sulle misure (politiche, procedure, registri, rapporti di verifica): se forniti sono esaminabili; se solo citati, DICHIARATO.
- Eventuali aree che l'utente dichiara non pertinenti (NON_APPLICABILE con la sua dichiarazione citata: la skill non decide la pertinenza).
Chiedere al massimo 3 domande per volta, una per dato (un solo punto interrogativo).

## Procedura
1. Registrare `stato_membro` e `ambito_scheda` come dichiarati (DICHIARATO con nota che cita il messaggio e la data). Se l'utente dichiara di non operare nell'Unione: `stato_membro` NON_APPLICABILE, esito PARZIALE, nessuna sezione operativa. Se mancano: MANCANTE e domanda.
2. Elencare in `aree` le dodici aree di lavoro (id fissi): `governance`, `gestione_rischio`, `gestione_incidenti`, `continuita_operativa`, `catena_approvvigionamento`, `sviluppo_manutenzione`, `valutazione_efficacia`, `igiene_formazione`, `crittografia`, `controllo_accessi`, `autenticazione`, `comunicazioni_sicure`.
3. Per ogni area registrare lo stato dalle evidenze: VERIFICATO se almeno un documento è stato fornito ed esaminato (evidenza VERIFICATO con `examined` true, `source_ref`, `data_fonte`); DICHIARATO se l'utente dice che esiste ma non è esaminato (evidenza DICHIARATO con `fornito` false e nota che cita il messaggio); MANCANTE se non c'è evidenza né dichiarazione (`evidenze` vuoto); CONFLITTO_FONTI con due documenti esaminati e distinti in contrasto (`fonti`); DA_CONFERMARE o NON_VERIFICABILE con nota; NON_APPLICABILE solo con la dichiarazione dell'utente citata. Lo stato dice quanta evidenza c'è, non se la misura sia buona.
4. Per ogni area non VERIFICATO e non NON_APPLICABILE registrare almeno una `lacuna`: è l'assenza di un'evidenza («documento non fornito», «nessuna evidenza dichiarata»), scritta senza giudizi. Una lacuna non è una valutazione di inadeguatezza.
5. Proporre la `documentazione_da_raccogliere` per area: tipi di documento (politica, procedura, registro, rapporto di verifica), mai prodotti né marchi. Sono PROPOSTA salvo che una fonte esaminata li indichi (VERIFICATO con `fonte_id` e `riferimento_fonte`) o l'utente li indichi (DICHIARATO).
6. Elencare le `fonti_da_consultare` per categoria: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita` e, se le fonti li richiamano, `norme_tecniche` (quadri e norme tecniche citati dalle fonti, senza nominarli a memoria). Una fonte non consultata è PROPOSTA; esaminata, VERIFICATO con `riferimento_fonte`.
7. Per l'analisi dei rischi inserire in `rinvii` il rinvio testuale a `risk-management-skills` (obbligatorio quando le aree sono presenti); per altri temi `rinvii`, `not_covered` o `refused`.
8. Scegliere l'esito con le regole di «Stati e esiti», compilare la scheda con [`references/measures-template.md`](references/measures-template.md) (esempio in [`references/example-measures.json`](references/example-measures.json)) e validarla dalla radice del repo con `python3 scripts/validate_nis2_security_measures.py scheda.json`.

## Output
Scheda di lavoro in JSON, validata con `python3 scripts/validate_nis2_security_measures.py scheda.json` dalla radice del repo; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo in [`references/measures-template.md`](references/measures-template.md)); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `ambito_scheda`, `aree_etichette_di_lavoro` (deve essere `true`), `aree`, `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro`, `ambito_scheda`: `value` (testo o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `aree[]`: `id`, `etichetta`, `status`, `note`, `fonti`, `evidenze[]` (`id`, `descrizione`, `fornito`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`).
- `lacune[]`: `id`, `area_id`, `descrizione`, `status` (MANCANTE o DA_CONFERMARE), `note`.
- `documentazione_da_raccogliere[]`: `id`, `area_id`, `descrizione`, `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status`, `note`.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA.
Regole del validatore sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte`; un'area VERIFICATO richiede almeno un'evidenza VERIFICATO; un'area DICHIARATO non ha evidenze esaminate; un'area MANCANTE non ha evidenze VERIFICATO né DICHIARATO; DICHIARATO richiede una nota che cita il messaggio (e la data); CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate; un documento non fornito non è mai VERIFICATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `aree`, `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro o `ambito_scheda` MANCANTE o DA_CONFERMARE (perimetro ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro o ambito in CONFLITTO_FONTI o NON_VERIFICABILE, oppure atto di recepimento o provvedimenti dell'autorità in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta almeno un elemento aperto: aree senza evidenza esaminata (con le relative lacune), fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro e ambito sono VERIFICATO o DICHIARATO, tutte e dodici le aree sono VERIFICATO o NON_APPLICABILE, non ci sono lacune, le fonti `testo_direttiva`, `atto_recepimento` e `provvedimenti_autorita` sono VERIFICATO o NON_APPLICABILE (con l'atto di recepimento VERIFICATO; `norme_tecniche`, se presente, vale la stessa regola) e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che per ogni area c'è un'evidenza esaminata e la scheda è chiusa: non significa che le misure siano adeguate o conformi.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, presenza delle dodici aree, riferimenti interni (`area_id`, `fonte_id`), assenza di punteggi, giudizi, prodotti, norme, soglie, importi e termini a memoria, il rinvio testuale a `risk-management-skills` e la coerenza dell'esito. Non verifica che i documenti esistano né che dicano quanto riportato, non legge il contenuto delle evidenze, non controlla che un documento sia davvero pertinente all'area, né che le misure funzionino. Il rifiuto di marchi si basa su un elenco finito di nomi: non intercetta ogni prodotto. Non sostituisce un professionista abilitato né una verifica tecnica. Riservatezza: includere solo descrizioni dei documenti, non il loro contenuto, e nessuna credenziale o dettaglio di configurazione.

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
