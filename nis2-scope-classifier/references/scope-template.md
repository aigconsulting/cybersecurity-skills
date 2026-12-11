# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_scope_classifier.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro`, `settore`, `tipologia_soggetto`, `dimensione` | Fatto dichiarato (sotto) |
| `attivita`, `fonti_da_consultare` | Elenchi |
| `questions` | Elenco, massimo 3, una per dato aperto |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value` (testo con le parole dell'utente, oppure `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` valorizzati (documento fornito ed esaminato).
- MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo.
- CONFLITTO_FONTI: `value` null, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro` ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio).
- `dimensione.value` è la categoria dichiarata, senza cifre: non è calcolata dalla skill.

## `attivita[]`
`id`, `descrizione` (parole dell'utente), `status` (VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita`, `elenchi_ufficiali`.
`id`, `categoria`, `descrizione` (categoria o documento da consultare, senza articoli né numeri), `status` (PROPOSTA, VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `riferimento_fonte`, `fonti`.
- PROPOSTA: da consultare; `examined` false, `riferimento_fonte` null.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (dove si legge ciò che si riporta; qui, e solo qui, possono comparire riferimenti come compaiono nella fonte).

## Altri elenchi
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (id di un fatto, `attivita` o l'id di una voce aperta).
- `rinvii[]`: `skill` (`nis2-incident-notification`, `nis2-security-measures`, `GDPR-skills/gdpr-scope-roles`), `motivo` (solo testo, niente link).
- `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (richieste di conclusione, parere, garanzia).

Esempio completo: [`example-scope.json`](example-scope.json) (valori inventati).
