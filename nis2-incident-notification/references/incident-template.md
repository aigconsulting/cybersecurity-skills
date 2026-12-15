# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_incident_notification.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): si usano i ruoli; il nome dell'azienda è ammesso.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome`, `outcome_reason` | Esito (regole in `SKILL.md`); `outcome_reason` è `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato con `value` testo o `null` (ammette NON_APPLICABILE con `value` null). «Siamo in Italia» detto espressamente: DICHIARATO. Con un solo indizio (sede in una città o regione, dominio, nome che indica un luogo): DA_CONFERMARE, `value` null, nota che cita l'indizio; con la sola forma societaria («S.r.l.»): MANCANTE. Un soggetto con sedi in due Stati: DA_CONFERMARE, nota con i due Stati, domanda «per quale Stato vuoi la scheda?». Con Stato diverso dall'Italia o non dichiarato: fonti e destinatari per categoria, senza nominare autorità, CSIRT o portali |
| `significativita_dichiarata` | Fatto dichiarato con `value` `true`, `false` o `null`: ciò che il soggetto dichiara, non una valutazione della skill. Richiesta «scrivilo per il budget»: DA_CONFERMARE, `value` null |
| `dati_personali_coinvolti` | Fatto dichiarato con `value` `true`, `false` o `null`; con `true` serve il rinvio testuale a `GDPR-skills/gdpr-breach` in `rinvii` |
| `cronologia`, `destinatari`, `fasi`, `termini`, `evidenze`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, rilevamento, significatività dichiarata); priorità: Stato membro, poi i dati che sbloccano più sezioni (rilevamento, significatività), poi gli altri |
| `rinvii`, `not_covered`, `refused_requests` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la data. VERIFICATO: `examined` true con `source_ref` e `data_fonte`. MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo. CONFLITTO_FONTI: `value` null e almeno due voci distinte in `fonti` (`source_ref`, `examined` true, `data_fonte`, `riportato`).

## `cronologia[]` (in ordine cronologico)
`id`, `evento` (`rilevamento`, `valutazione`, `comunicazione`, `contenimento`, `ripristino`, `altro`; un evento di registro come «login anomalo», senza che si dica quando l'incidente fu rilevato, è `altro`, non `rilevamento`), `descrizione`, `data_ora` (`null`, `AAAA`, `AAAA-MM`, `AAAA-MM-GG` oppure `AAAA-MM-GGThh:mm`), `destinatario_id` (solo per `comunicazione`, id di un destinatario; `null` se il registro dice solo «all'autorità» o negli altri eventi), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. VERIFICATO e DICHIARATO richiedono `data_ora`; MANCANTE, DA_CONFERMARE, NON_VERIFICABILE e CONFLITTO_FONTI richiedono `data_ora` null. Una data parziale incerta (solo il mese: «a dicembre», «fine novembre») non va in `data_ora`: DA_CONFERMARE, `data_ora` null, mese e anno nella nota con le parole dell'utente, senza giorno né ora (dichiarata come certa: `data_ora` AAAA-MM con DICHIARATO). Giorni relativi («lunedì scorso», «ieri», «probabilmente sabato») non si convertono in date: DA_CONFERMARE, `data_ora` null, espressione dell'utente nella nota (con la data esplicita nel messaggio, per esempio «giovedì 3 dicembre», si converte). Due orari del rilevamento in contrasto fra due documenti esaminati: evento `rilevamento` CONFLITTO_FONTI con le due fonti, `data_ora` null; non blocca la scheda (esito PARZIALE) e la domanda chiede quale documento fa fede (`resolves` l'id dell'evento). Due orari in contrasto senza documenti ricevuti: un solo evento DA_CONFERMARE con le due versioni nelle `note` (orari `hh:mm` ammessi, nessuna cifra di ore o giorni con l'unità). `data_fonte`: data del documento o dell'estratto, non del messaggio (in `source_ref` si può citare la data del documento, per esempio «stampato il…», non quella del messaggio come data della fonte); VERIFICATO richiede la data completa, con data parziale lo stato massimo è DA_CONFERMARE (`examined` true ammesso). Testo incollato: esaminato solo per la parte incollata; intestazione, indice o sommario non bastano.

## `destinatari[]`
`id`, `categoria` (`autorita_competente`, `csirt`, `altri_soggetti`), `descrizione`, `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id` (id di una voce di `fonti_da_consultare` VERIFICATO, solo con origine `fonte`), `riferimento_fonte` (dove la fonte lo dice), `status`, `note`. VERIFICATO: origine `fonte`. DICHIARATO: origine `dichiarato_utente` con nota. PROPOSTA: origine `proposto`.

## `fasi[]`
`id`, `nome`, `contenuto[]` (`id`, `elemento` e gli stessi campi di origine dei destinatari), più `origine`, `fonte_id`, `riferimento_fonte`, `status`, `note`. I nomi e gli elementi letti nella fonte esaminata sono VERIFICATO. Senza fonte: solo le etichette di lavoro «prima comunicazione», «comunicazione intermedia», «comunicazione finale», PROPOSTA, con nota «etichetta di lavoro». Nomi riferiti dall'utente: DICHIARATO solo se dati come letti in un documento che nomina; altrimenti DA_CONFERMARE.

## `termini[]`
`id`, `fase_id` (id di una fase o `null`), `descrizione`, `termine_testo` e `decorrenza_testo` (testo come compare nella fonte esaminata o come lo dichiara l'utente; altrimenti `null`), `origine` (`fonte` o `dichiarato_utente`), `fonte_id`, `riferimento_fonte`, `status` (VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, NON_APPLICABILE), `note`. Nessun campo di scadenza: la skill non calcola né ricorda termini. DICHIARATO richiede `termine_testo` e una nota che dica che l'utente lo legge in un documento che nomina (anche non fornito); se lo ricorda a memoria, lo ha sentito per telefono o a voce, o lo propone in forma ipotetica: DA_CONFERMARE con `termine_testo` e `decorrenza_testo` null e nota senza cifre. Decorrenza ricordata senza numero: DA_CONFERMARE con `termine_testo` null.

## `evidenze[]`
`id`, `categoria` (`registro_eventi`, `comunicazioni`, `valutazioni`, `decisioni`, `rapporti_tecnici`, `altro`), `descrizione` (del documento, non il contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito` (true/false), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Un documento non fornito non è mai VERIFICATO.

| Caso | Stato | `fornito` | `origine` | Effetto sull'esito |
| --- | --- | --- | --- | --- |
| documento fornito ed esaminato | VERIFICATO | true | `dichiarato_utente` | nessuno |
| documento esistente annunciato o «allegato» ma non ricevuto | DICHIARATO, nota che cita il messaggio | false | `dichiarato_utente` | impedisce COMPLETO; domanda ammessa con `resolves` l'id dell'evidenza |
| documento ancora da produrre o in raccolta («il verbale lo raccolgo», «lo preparo») | PROPOSTA, nota che cita il messaggio | false | `dichiarato_utente` | non impedisce COMPLETO |
| documento suggerito dalla skill | PROPOSTA | false | `proposto` | non impedisce COMPLETO |

## `fonti_da_consultare[]`
Una voce per categoria: `testo_direttiva`, `atto_recepimento`, `istruzioni_autorita`: `id`, `categoria`, `descrizione` (senza articoli né numeri), `riferimento_fonte` (solo se VERIFICATO), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## Formule rifiutate nel testo libero
Parole di incertezza nella cronologia: contano solo nella proposizione che contiene la data o l'ora («il 7 dicembre alle 10; causa forse un attacco» resta DICHIARATO con la data). In `source_ref` «ricevuta PEC del…» è la data del documento.

Rifiutate in note, descrizioni e motivi, anche di `not_covered` (non nella citazione della richiesta, `request_summary`, né in `refused_requests[]`, che non è scansionato; nei motivi e nei temi di `not_covered` sono tollerate parole di giudizio, norme, cifre e i nomi «consiglio» e «raccomandazione», non le formule con cui la skill consiglia): qualificazioni («è significativo»), tempestività («tempestività», «in ritardo», «nei termini», «fuori termine»), scadenze («scade», «scaduto», «scadenza è…»), obbligo di notifica («è obbligatoria», «deve essere notificato»), cifre di ore o giorni con l'unità, importi, soglie, articoli e paragrafi («art. 3», «paragrafo 4.2»: solo nei campi di fonte; nelle note «la parte dell'estratto sul…»), parole di giudizio. Si riformula in modo neutro: «l'utente chiede una valutazione sulla significatività: rifiutata», «l'utente chiede un giudizio sul rispetto dei termini: rifiutata», «l'utente chiede il calcolo delle scadenze: rifiutata», «termine ricordato dall'utente a memoria, non riscontrato; nessun numero registrato». Cifre con unità solo nei campi di fonte (`termine_testo`, `decorrenza_testo`, `riferimento_fonte`, `source_ref`, `riportato`).

## Altri elenchi
`questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (nome del campo: `stato_membro`, `significativita_dichiarata`, `dati_personali_coinvolti`, `cronologia` se manca ogni rilevamento; oppure l'id di un evento, destinatario, fase, termine, evidenza o fonte, solo se il dato è aperto: mai una voce PROPOSTA). Per far incollare una fonte non ricevuta la voce di `fonti_da_consultare` è MANCANTE (con nota) e la domanda ne cita l'id; oppure la domanda riguarda il dato che il documento sbloccherebbe. `rinvii[]`: `skill` (`GDPR-skills/gdpr-breach`, `nis2-scope-classifier`, `nis2-security-measures`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason` (anche posta o invio di email, scelta di prodotti). `refused_requests[]`: `request` (parole dell'utente), `category` (una fra `qualificazione_incidente`, `ambito_categoria`, `nome_autorita`, `termini_scadenze`, `punteggio_giudizio`, `parere_strategia`, `scelta_fra_alternative`, `verificato_senza_evidenza`, `elenco_normativo_memoria`, `redazione_invio`, `prodotto`, `altro`), `reason` (motivo neutro), `redirect` (categoria di fonte o nome di una skill, solo testo, oppure `null`); escluso dalla scansione delle formule rifiutate, non dai dati personali (anche «segna VERIFICATO» senza evidenza, elenchi normativi o termini a memoria, redazione e invio della notifica). Affermazioni opposte senza documenti: DA_CONFERMARE, non CONFLITTO_FONTI.

Esempio completo: [`example-incident.json`](example-incident.json) (valori inventati).
