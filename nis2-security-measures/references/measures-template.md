# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_security_measures.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): si usano i ruoli; il nome dell'azienda è ammesso.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome`, `outcome_reason` | Esito (regole in `SKILL.md`); `outcome_reason` è `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro`, `ambito_scheda` | Fatto dichiarato (sotto); `stato_membro` ammette NON_APPLICABILE con `value` null. Stato membro con un solo indizio (sede in una città, nome o forma dell'ente, lingua, dominio): DA_CONFERMARE, `value` null, nota che cita l'indizio, prima domanda «in quale Stato membro?». Ambito: il solo nome della società è DA_CONFERMARE finché non si dice l'intero soggetto, un sistema, un servizio o una sede |
| `aree_etichette_di_lavoro` | `true`: dichiara che le aree sono etichette di lavoro, non l'elenco normativo |
| `aree` | Vuoto solo con esito BLOCCATO_DA_DATI/BLOCCATO_DA_FONTI o NON_APPLICABILE; altrimenti le dodici aree |
| `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare` | Elenchi |
| `questions` | Massimo 3, una per dato aperto; priorità: Stato membro, poi i dati che sbloccano più sezioni, poi gli altri |
| `rinvii`, `not_covered`, `refused` | Elenchi; `rinvii` contiene `risk-management-skills` quando le aree sono presenti |

## Fatto dichiarato
`value` (testo con le parole dell'utente, oppure `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la data. VERIFICATO: `examined` true con `source_ref` e `data_fonte`. MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note`. CONFLITTO_FONTI: `value` null e almeno due voci distinte in `fonti` (`source_ref`, `examined` true, `data_fonte`, `riportato`).

## `aree[]`
Dodici voci, `id` fissi: `governance`, `gestione_rischio`, `gestione_incidenti`, `continuita_operativa`, `catena_approvvigionamento`, `sviluppo_manutenzione`, `valutazione_efficacia`, `igiene_formazione`, `crittografia`, `controllo_accessi`, `autenticazione`, `comunicazioni_sicure`.
Campi: `id`, `etichetta`, `status`, `note`, `fonti` (vuoto salvo CONFLITTO_FONTI), `evidenze[]`.
- VERIFICATO: almeno un'evidenza VERIFICATO. DICHIARATO: nessuna evidenza esaminata, `note` che cita il messaggio. MANCANTE: `evidenze` vuoto. NON_APPLICABILE: `note` con la dichiarazione dell'utente. DA_CONFERMARE e NON_VERIFICABILE: `note`.
- `evidenze[]`: `id`, `descrizione` (del documento, non il contenuto), `fornito` (true/false), `copertura`, `status` (VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Un documento non fornito (anche «allegato» ma non ricevuto) non è mai VERIFICATO: `fornito` false, DICHIARATO.
- `copertura`: `integrale`, `estratto`, `solo_indice` o `null`. Obbligatoria (non null) quando `examined` è true; solo con `fornito` true; la chiave, se manca, vale null. `solo_indice` (intestazione, indice, sommario): stato massimo DA_CONFERMARE con nota, mai VERIFICATO. `estratto` VERIFICATO: nota che dice che cosa copre l'estratto; vale solo per ciò che il testo incollato dice.
- `data_fonte`: data del documento (non del messaggio). VERIFICATO: data completa AAAA-MM-GG. Data parziale (AAAA o AAAA-MM): `examined` true ammesso, ma lo stato massimo è DA_CONFERMARE con nota.

## `lacune[]`
`id`, `area_id` (id di un'area), `descrizione` (evidenza non fornita o non esaminata, senza giudizi), `status` (MANCANTE o DA_CONFERMARE), `note` (obbligatoria con DA_CONFERMARE: perché è da confermare). Ogni area non VERIFICATO e non NON_APPLICABILE ha almeno una lacuna.

## `documentazione_da_raccogliere[]`
`id`, `area_id`, `descrizione` (tipo di documento, senza prodotti), `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status` (VERIFICATO, DICHIARATO, PROPOSTA, DA_CONFERMARE), `note`. VERIFICATO richiede origine `fonte`, `fonte_id` di una fonte VERIFICATO e `riferimento_fonte`.

## `fonti_da_consultare[]`
Categorie: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita` (obbligatorie), `norme_tecniche` (facoltativa). Campi: `id`, `categoria`, `descrizione` (senza articoli né numeri), `riferimento_fonte` (solo se VERIFICATO), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## Altri elenchi
`questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`: id di un dato aperto (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI), cioè `stato_membro`, `ambito_scheda` o l'id di un'area, di una lacuna, di una voce di documentazione o di una fonte aperte; mai l'id di un'evidenza (per un'evidenza già presente la domanda si riferisce alla lacuna) né di un dato già DICHIARATO, VERIFICATO o PROPOSTA. Con tutte le aree MANCANTE e nessun documento serve una domanda sui documenti (`resolves` una lacuna o un'area). `rinvii[]`: `skill` (`risk-management-skills`, `nis2-scope-classifier`, `nis2-incident-notification`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`. Dove va una richiesta fuori ambito: conclusione, punteggio, semaforo, priorità, prodotto o scelta fra due fonti in `refused`; tema di altra natura senza skill gemella (scansione delle vulnerabilità, prodotti con elementi digitali) in `not_covered`; tema con skill gemella (analisi dei rischi, ambito, notifiche) in `rinvii`; una richiesta mista si scompone.

Esempio completo: [`example-measures.json`](example-measures.json) (valori inventati).
