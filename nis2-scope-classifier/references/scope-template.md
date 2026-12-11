# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_scope_classifier.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): si usano i ruoli; il nome dell'azienda è ammesso. Una scheda per un solo soggetto.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro`, `settore`, `tipologia_soggetto`, `dimensione` | Fatto dichiarato (sotto) |
| `attivita`, `fonti_da_consultare` | Elenchi |
| `questions` | Elenco, massimo 3, una per dato aperto; priorità: Stato membro, poi i dati che sbloccano più sezioni, poi gli altri |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value` (testo con le parole dell'utente, oppure `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` valorizzati (documento fornito ed esaminato).
- MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo.
- CONFLITTO_FONTI: `value` null, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro` ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio). Con un solo indizio (sede in una città, lingua, dominio, nome dell'ente) è DA_CONFERMARE con nota che cita l'indizio e prima domanda «in quale Stato membro?»; senza indizi MANCANTE. Con NON_APPLICABILE, `settore` e `tipologia_soggetto` si compilano come dichiarati o restano `null`; `not_covered` e `rinvii` sono ammessi.
- `dimensione.value` è la categoria dichiarata, senza cifre: non è calcolata dalla skill; anche la nota non contiene cifre. Cifre date senza categoria: MANCANTE e domanda sulla categoria dichiarata. Un fatto su cui l'utente si contraddice (anche non un'attività): DA_CONFERMARE, `value` null, nota con le due versioni senza cifre.
- Più soggetti nel messaggio (gruppo, filiale e capogruppo): `tipologia_soggetto` DA_CONFERMARE con nota che li elenca e domanda «a quale soggetto va riferita la scheda?»; una sola scheda.
- `data_fonte`: data del documento o dell'estratto (non del messaggio). VERIFICATO: data completa; data parziale (AAAA o AAAA-MM): `examined` true ammesso ma lo stato massimo è DA_CONFERMARE con nota. Testo incollato: esaminato solo per la parte incollata; intestazione, indice o sommario non bastano per VERIFICATO.

## `attivita[]`
`id`, `descrizione` (parole dell'utente), `status` (VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita`, `elenchi_ufficiali`.
`id`, `categoria`, `descrizione` (categoria o documento da consultare, senza articoli né numeri; senza nominare autorità o portali se lo Stato membro non è dichiarato come Italia), `status` (PROPOSTA, VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `riferimento_fonte`, `fonti`.
- PROPOSTA: da consultare; `examined` false, `riferimento_fonte` null.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (dove si legge ciò che si riporta; qui, e solo qui, possono comparire riferimenti come compaiono nella fonte).

## Altri elenchi
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (id di un fatto, `attivita` o l'id di una voce aperta).
- `rinvii[]`: `skill` (`nis2-incident-notification`, `nis2-security-measures`, `GDPR-skills/gdpr-scope-roles`), `motivo` (solo testo, niente link).
- `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (richieste di conclusione, parere, garanzia).

Esempio completo: [`example-scope.json`](example-scope.json) (valori inventati).
