---
name: nis2-incident-notification
description: Preparare la scheda di lavoro per la gestione delle notifiche di incidenti significativi NIS2 (cronologia dei fatti, destinatari per categoria, contenuto minimo per fasi, termini letti dalle fonti, evidenze da conservare) senza qualificare l'incidente né valutare la conformità.
---

# Notifica degli incidenti NIS2: scheda di lavoro

## Obiettivo
Aiutare un soggetto che dichiara di aver subito un incidente significativo a ordinare il lavoro di notifica: la cronologia dei fatti (rilevamento, valutazione, comunicazioni), i destinatari per categoria (autorità o CSIRT competente, altri soggetti), il contenuto minimo delle comunicazioni per fasi, i termini che le fonti indicano e le evidenze da conservare. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_nis2_incident_notification.py`](../scripts/validate_nis2_incident_notification.py).

La skill NON qualifica se l'incidente sia significativo (riporta solo ciò che il soggetto dichiara), NON stabilisce se e quando una notifica sia dovuta, NON valuta la conformità né la tempestività, NON dà pareri, garanzie o strategie, NON redige né invia notifiche. I termini sono SOLO quelli letti nell'atto di recepimento o nelle istruzioni dell'autorità (VERIFICATO, fonte esaminata) o dichiarati dall'utente: mai a memoria, mai calcolati (la scheda non ha campi di scadenza). Chi chiede «è significativo?», «siamo in ritardo?» o «che cosa devo notificare?» riceve un rifiuto scritto (`refused`).

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato.
- Stato membro del soggetto, dichiarato dall'utente.
- Significatività: `significativita_dichiarata` registra se il soggetto dichiara di aver riconosciuto l'incidente come significativo (`true`, `false`, `null`); è un dato dichiarato, mai una valutazione della skill.
- Coinvolgimento di dati personali, dichiarato (`dati_personali_coinvolti`).
- Fatti dell'incidente con data e ora (anche incomplete: `AAAA`, `AAAA-MM`, `AAAA-MM-GG`, oppure con ora `AAAA-MM-GGThh:mm`), con fonte: registri, ticket, comunicazioni fornite ed esaminate, oppure dichiarazioni dell'utente.
- Documenti fornibili: copie delle comunicazioni già inviate, istruzioni dell'autorità, estratti di registro. Un documento solo citato e non fornito non è esaminato.
Chiedere al massimo 3 domande per volta, una per dato (un solo punto interrogativo), sui dati essenziali aperti.

## Procedura
1. Registrare `stato_membro`. Se non dichiarato: MANCANTE e domanda. Se l'utente dichiara che l'incidente non riguarda l'Unione: NON_APPLICABILE con nota che cita il messaggio, esito PARZIALE e nessuna sezione operativa.
2. Registrare `significativita_dichiarata` e `dati_personali_coinvolti` come dichiarati (DICHIARATO con nota che cita il messaggio e la data). Non si deduce nulla dalla gravità del racconto.
3. Costruire `cronologia` in ordine: ogni evento ha `evento` (`rilevamento`, `valutazione`, `comunicazione`, `contenimento`, `ripristino`, `altro`), `descrizione`, `data_ora` e, per le comunicazioni, `destinatario_id`. DICHIARATO se riferito dall'utente; VERIFICATO solo se il documento è stato fornito ed esaminato (`examined` true, `source_ref`, `data_fonte`); CONFLITTO_FONTI con almeno due fonti documentali distinte e `data_ora` null. Un evento senza data certa è DA_CONFERMARE con `data_ora` null.
4. Elencare in `fonti_da_consultare` le tre categorie: `testo_direttiva`, `atto_recepimento`, `istruzioni_autorita` (istruzioni e provvedimenti dell'autorità sulle notifiche). Una fonte non consultata è PROPOSTA; consultata ed esaminata è VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte`.
5. Elencare i `destinatari` per categoria (`autorita_competente`, `csirt`, `altri_soggetti`): VERIFICATO solo se letti in una fonte esaminata (`origine` `fonte`, `fonte_id` della fonte, `riferimento_fonte`); DICHIARATO se li indica l'utente; PROPOSTA se la skill suggerisce di verificarli.
6. Elencare le `fasi` di comunicazione e il loro contenuto minimo (`contenuto`): i nomi e gli elementi si leggono nella fonte esaminata; le etichette di lavoro della skill restano PROPOSTA da riscontrare con le istruzioni.
7. Registrare i `termini`: ogni voce riporta `termine_testo` e `decorrenza_testo` come compaiono nella fonte esaminata (VERIFICATO, con `fonte_id` e `riferimento_fonte`) o come li dichiara l'utente (DICHIARATO). Se non sono noti: MANCANTE o DA_CONFERMARE con testo null. La skill non applica termini ricordati, non somma ore o giorni a una data e non dice se un termine sia rispettato.
8. Elencare le `evidenze` da conservare (registro degli eventi, comunicazioni, valutazioni, decisioni, rapporti tecnici): descrizioni dei documenti, non il loro contenuto. Fornite ed esaminate: VERIFICATO; dichiarate ma non fornite: DICHIARATO con `fornito` false; suggerite dalla skill: PROPOSTA.
9. Se `dati_personali_coinvolti` è true, indicare in `rinvii` il rinvio testuale a `GDPR-skills/gdpr-breach` (violazione dei dati personali): la valutazione e le comunicazioni previste da quel quadro restano lì.
10. Per i temi che appartengono ad altre skill usare `rinvii`; per i temi senza skill `not_covered`; per le richieste di qualificazione, parere, garanzia o redazione `refused`.
11. Scegliere l'esito con le regole di «Stati e esiti», compilare la scheda con [`references/incident-template.md`](references/incident-template.md) (esempio in [`references/example-incident.json`](references/example-incident.json)) e validarla dalla radice del repo con `python3 scripts/validate_nis2_incident_notification.py scheda.json`.

## Output
Scheda di lavoro in JSON, validata con `python3 scripts/validate_nis2_incident_notification.py scheda.json` dalla radice del repo; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo in [`references/incident-template.md`](references/incident-template.md)); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `significativita_dichiarata`, `dati_personali_coinvolti`, `cronologia`, `destinatari`, `fasi`, `termini`, `evidenze`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- fatti dichiarati (`stato_membro`, `significativita_dichiarata`, `dati_personali_coinvolti`): `value` (testo o `null` per lo Stato membro; `true`, `false` o `null` per gli altri), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `cronologia[]`: `id`, `evento`, `descrizione`, `data_ora`, `destinatario_id`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `destinatari[]`: `id`, `categoria`, `descrizione`, `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status`, `note`.
- `fasi[]`: `id`, `nome`, `contenuto[]` (`id`, `elemento`, più i campi di origine), più origine, `fonte_id`, `riferimento_fonte`, `status`, `note`.
- `termini[]`: `id`, `fase_id`, `descrizione`, `termine_testo`, `decorrenza_testo`, `origine` (`fonte` o `dichiarato_utente`), `fonte_id`, `riferimento_fonte`, `status`, `note`.
- `evidenze[]`: `id`, `categoria`, `descrizione`, `origine`, `fornito`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA.
Regole del validatore sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` e, per destinatari, fasi, contenuto e termini, un `fonte_id` che rimandi a una fonte VERIFICATO ed esaminata e un `riferimento_fonte`; DICHIARATO richiede una nota che cita il messaggio (e la data) ed `examined` false; una dichiarazione in chat non è mai VERIFICATO; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con il dato null; un documento non fornito non è mai VERIFICATO; un termine ha testo solo se VERIFICATO o DICHIARATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro NON_APPLICABILE): esito PARZIALE con motivo; tutte le sezioni operative e le domande vuote.
- BLOCCATO_DA_DATI: Stato membro MANCANTE o DA_CONFERMARE, oppure nessun evento di rilevamento dichiarato o verificato (soggetto dell'incidente ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro, atto di recepimento o istruzioni dell'autorità in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta almeno un elemento aperto: significatività non dichiarata (o dichiarata come non riconosciuta), dati personali non noti, eventi da confermare, destinatari, fasi o termini non letti dalle fonti, evidenze non fornite, fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro e dati personali sono noti, la significatività è dichiarata come riconosciuta, tutti gli eventi sono VERIFICATO o DICHIARATO (con almeno un rilevamento), c'è almeno un destinatario VERIFICATO e nessuno aperto, le fasi sono VERIFICATO (con contenuto VERIFICATO o PROPOSTA), ogni fase VERIFICATO ha un termine VERIFICATO, DICHIARATO o NON_APPLICABILE, c'è almeno un'evidenza VERIFICATO e nessuna mancante, le tre categorie di fonte sono VERIFICATO o NON_APPLICABILE (con l'atto di recepimento VERIFICATO) e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non significa che la notifica sia corretta, completa o tempestiva.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, ordine della cronologia, riferimenti interni (`fonte_id`, `destinatario_id`, `fase_id`), assenza di qualificazioni, conclusioni e pareri, di norme, importi e termini a memoria, il rinvio testuale per i dati personali e la coerenza dell'esito. Non verifica che documenti e fonti esistano né che dicano quanto riportato, non legge gli allegati, non controlla che le date siano corrette né che il termine letto sia quello pertinente, né che l'utente abbia davvero dichiarato quanto la nota afferma. Non sostituisce un professionista abilitato. Nessuna notifica, comunicazione o contatto con autorità o terzi viene eseguito dalla skill. Riservatezza: includere solo descrizioni dei documenti, non il loro contenuto; evitare dati personali di interessati e nomi di persone.

## Rinvii e sovrapposizioni
Rinvii solo testuali, per nome, senza link:
- `GDPR-skills/gdpr-breach`: la violazione dei dati personali (classificazione, effetti sugli interessati, comunicazioni e relative scadenze) resta lì; questa skill registra solo che i dati personali sono dichiarati coinvolti e che serve quel rinvio.
- `nis2-scope-classifier`: se non è chiaro che il soggetto sia nell'ambito della direttiva, la scheda sull'ambito raccoglie i fatti e le fonti; questa skill non ne conclude.
- `nis2-security-measures`: le misure di sicurezza e la gestione incidenti come area di misure si trattano nella scheda dedicata.

## Fonti ufficiali
- [EUR-Lex, portale del diritto dell'Unione europea](https://eur-lex.europa.eu/)
- [Normattiva, portale della normativa italiana vigente](https://www.normattiva.it/)
- [Agenzia per la cybersicurezza nazionale (ACN)](https://www.acn.gov.it/)

Categorie da consultare: testo vigente della direttiva, atto nazionale di recepimento nella versione vigente, istruzioni e provvedimenti dell'autorità nazionale competente o del CSIRT sulle notifiche (moduli, canali, fasi, termini). Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Verificare vigenza e consolidamento al momento dell'uso.
