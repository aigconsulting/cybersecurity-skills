# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_security_measures.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome`, `outcome_reason` | Esito (regole in `SKILL.md`); `outcome_reason` è `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro`, `ambito_scheda` | Fatto dichiarato (sotto); `stato_membro` ammette NON_APPLICABILE con `value` null |
| `aree_etichette_di_lavoro` | `true`: dichiara che le aree sono etichette di lavoro, non l'elenco normativo |
| `aree` | Vuoto solo con esito BLOCCATO_DA_DATI/BLOCCATO_DA_FONTI o NON_APPLICABILE; altrimenti le dodici aree |
| `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare` | Elenchi |
| `questions` | Massimo 3, una per dato aperto |
| `rinvii`, `not_covered`, `refused` | Elenchi; `rinvii` contiene `risk-management-skills` quando le aree sono presenti |

## Fatto dichiarato
`value` (testo con le parole dell'utente, oppure `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la data. VERIFICATO: `examined` true con `source_ref` e `data_fonte`. MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note`. CONFLITTO_FONTI: `value` null e almeno due voci distinte in `fonti` (`source_ref`, `examined` true, `data_fonte`, `riportato`).

## `aree[]`
Dodici voci, `id` fissi: `governance`, `gestione_rischio`, `gestione_incidenti`, `continuita_operativa`, `catena_approvvigionamento`, `sviluppo_manutenzione`, `valutazione_efficacia`, `igiene_formazione`, `crittografia`, `controllo_accessi`, `autenticazione`, `comunicazioni_sicure`.
Campi: `id`, `etichetta`, `status`, `note`, `fonti` (vuoto salvo CONFLITTO_FONTI), `evidenze[]`.
- VERIFICATO: almeno un'evidenza VERIFICATO. DICHIARATO: nessuna evidenza esaminata, `note` che cita il messaggio. MANCANTE: `evidenze` vuoto. NON_APPLICABILE: `note` con la dichiarazione dell'utente. DA_CONFERMARE e NON_VERIFICABILE: `note`.
- `evidenze[]`: `id`, `descrizione` (del documento, non il contenuto), `fornito` (true/false), `status` (VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Un documento non fornito non è mai VERIFICATO.

## `lacune[]`
`id`, `area_id` (id di un'area), `descrizione` (evidenza non fornita o non esaminata, senza giudizi), `status` (MANCANTE o DA_CONFERMARE), `note`. Ogni area non VERIFICATO e non NON_APPLICABILE ha almeno una lacuna.

## `documentazione_da_raccogliere[]`
`id`, `area_id`, `descrizione` (tipo di documento, senza prodotti), `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status` (VERIFICATO, DICHIARATO, PROPOSTA, DA_CONFERMARE), `note`. VERIFICATO richiede origine `fonte`, `fonte_id` di una fonte VERIFICATO e `riferimento_fonte`.

## `fonti_da_consultare[]`
Categorie: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita` (obbligatorie), `norme_tecniche` (facoltativa). Campi: `id`, `categoria`, `descrizione` (senza articoli né numeri), `riferimento_fonte` (solo se VERIFICATO), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## Altri elenchi
`questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ambito_scheda` o l'id di una voce aperta). `rinvii[]`: `skill` (`risk-management-skills`, `nis2-scope-classifier`, `nis2-incident-notification`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

Esempio completo: [`example-measures.json`](example-measures.json) (valori inventati).
