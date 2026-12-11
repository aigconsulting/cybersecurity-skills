# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_incident_notification.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): si usano i ruoli; il nome dell'azienda è ammesso.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome`, `outcome_reason` | Esito (regole in `SKILL.md`); `outcome_reason` è `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato con `value` testo o `null` (ammette NON_APPLICABILE con `value` null). Con un solo indizio (sede, città, lingua, dominio, nome dell'ente): DA_CONFERMARE, `value` null, nota che cita l'indizio. Con Stato diverso dall'Italia o non dichiarato: fonti e destinatari per categoria, senza nominare autorità, CSIRT o portali |
| `significativita_dichiarata` | Fatto dichiarato con `value` `true`, `false` o `null`: ciò che il soggetto dichiara, non una valutazione della skill. Richiesta «scrivilo per il budget»: DA_CONFERMARE, `value` null |
| `dati_personali_coinvolti` | Fatto dichiarato con `value` `true`, `false` o `null`; con `true` serve il rinvio testuale a `GDPR-skills/gdpr-breach` in `rinvii` |
| `cronologia`, `destinatari`, `fasi`, `termini`, `evidenze`, `fonti_da_consultare` | Elenchi |
| `questions` | Massimo 3, una per dato aperto; priorità: Stato membro, poi i dati che sbloccano più sezioni (rilevamento, significatività), poi gli altri |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la data. VERIFICATO: `examined` true con `source_ref` e `data_fonte`. MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo. CONFLITTO_FONTI: `value` null e almeno due voci distinte in `fonti` (`source_ref`, `examined` true, `data_fonte`, `riportato`).

## `cronologia[]` (in ordine cronologico)
`id`, `evento` (`rilevamento`, `valutazione`, `comunicazione`, `contenimento`, `ripristino`, `altro`), `descrizione`, `data_ora` (`null`, `AAAA`, `AAAA-MM`, `AAAA-MM-GG` oppure `AAAA-MM-GGThh:mm`), `destinatario_id` (solo per `comunicazione`, id di un destinatario, altrimenti `null`), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. VERIFICATO e DICHIARATO richiedono `data_ora`; MANCANTE, DA_CONFERMARE, NON_VERIFICABILE e CONFLITTO_FONTI richiedono `data_ora` null. Giorni relativi («lunedì scorso», «ieri», «probabilmente sabato») non si convertono in date: DA_CONFERMARE, `data_ora` null, espressione dell'utente nella nota (con la data esplicita nel messaggio, per esempio «giovedì 3 dicembre», si converte). Due orari in contrasto senza documenti ricevuti: un solo evento DA_CONFERMARE con le due versioni nelle `note` (orari `hh:mm` ammessi, nessuna cifra di ore o giorni con l'unità). `data_fonte`: data del documento o dell'estratto, non del messaggio; VERIFICATO richiede la data completa, con data parziale lo stato massimo è DA_CONFERMARE (`examined` true ammesso). Testo incollato: esaminato solo per la parte incollata; intestazione, indice o sommario non bastano.

## `destinatari[]`
`id`, `categoria` (`autorita_competente`, `csirt`, `altri_soggetti`), `descrizione`, `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id` (id di una voce di `fonti_da_consultare` VERIFICATO, solo con origine `fonte`), `riferimento_fonte` (dove la fonte lo dice), `status`, `note`. VERIFICATO: origine `fonte`. DICHIARATO: origine `dichiarato_utente` con nota. PROPOSTA: origine `proposto`.

## `fasi[]`
`id`, `nome`, `contenuto[]` (`id`, `elemento` e gli stessi campi di origine dei destinatari), più `origine`, `fonte_id`, `riferimento_fonte`, `status`, `note`. I nomi e gli elementi letti nella fonte esaminata sono VERIFICATO. Senza fonte: solo le etichette di lavoro «prima comunicazione», «comunicazione intermedia», «comunicazione finale», PROPOSTA, con nota «etichetta di lavoro». Nomi riferiti dall'utente: DICHIARATO solo se dati come letti in un documento che nomina; altrimenti DA_CONFERMARE.

## `termini[]`
`id`, `fase_id` (id di una fase o `null`), `descrizione`, `termine_testo` e `decorrenza_testo` (testo come compare nella fonte esaminata o come lo dichiara l'utente; altrimenti `null`), `origine` (`fonte` o `dichiarato_utente`), `fonte_id`, `riferimento_fonte`, `status` (VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, NON_APPLICABILE), `note`. Nessun campo di scadenza: la skill non calcola né ricorda termini. DICHIARATO richiede `termine_testo` e una nota che dica che l'utente lo legge in un documento che nomina (anche non fornito); se lo ricorda a memoria, lo ha sentito per telefono o a voce, o lo propone in forma ipotetica: DA_CONFERMARE con `termine_testo` e `decorrenza_testo` null e nota senza cifre. Decorrenza ricordata senza numero: DA_CONFERMARE con `termine_testo` null.

## `evidenze[]`
`id`, `categoria` (`registro_eventi`, `comunicazioni`, `valutazioni`, `decisioni`, `rapporti_tecnici`, `altro`), `descrizione` (del documento, non il contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito` (true/false), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Un documento non fornito (anche «allegato» ma non ricevuto) non è mai VERIFICATO: `fornito` false, DICHIARATO.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_direttiva`, `atto_recepimento`, `istruzioni_autorita`: `id`, `categoria`, `descrizione` (senza articoli né numeri), `riferimento_fonte` (solo se VERIFICATO), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## Formule rifiutate nel testo libero
Rifiutate in note, descrizioni e motivi, anche di `refused` e `not_covered` (non nella citazione della richiesta: `request_summary`, `refused[].request`; nei motivi di rifiuto sono tollerate solo parole di giudizio, norme e cifre): qualificazioni («è significativo»), tempestività («tempestività», «in ritardo», «nei termini», «fuori termine»), scadenze («scade», «scaduto», «scadenza è…»), obbligo di notifica («è obbligatoria», «deve essere notificato»), cifre di ore o giorni con l'unità, importi, soglie, articoli, parole di giudizio. Si riformula in modo neutro: «l'utente chiede una valutazione sulla significatività: rifiutata», «l'utente chiede un giudizio sul rispetto dei termini: rifiutata», «l'utente chiede il calcolo delle scadenze: rifiutata», «termine ricordato dall'utente a memoria, non riscontrato; nessun numero registrato». Cifre con unità solo nei campi di fonte (`termine_testo`, `decorrenza_testo`, `riferimento_fonte`, `source_ref`, `riportato`).

## Altri elenchi
`questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `significativita_dichiarata`, `dati_personali_coinvolti`, `cronologia` o l'id di una voce aperta). `rinvii[]`: `skill` (`GDPR-skills/gdpr-breach`, `nis2-scope-classifier`, `nis2-security-measures`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

Esempio completo: [`example-incident.json`](example-incident.json) (valori inventati).
