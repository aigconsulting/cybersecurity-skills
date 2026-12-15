# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_nis2_security_measures.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno zero inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): si usano i ruoli; il nome dell'azienda è ammesso.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome`, `outcome_reason` | Esito (regole in `SKILL.md`); `outcome_reason` è `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro`, `ambito_scheda` | Fatto dichiarato (sotto); `stato_membro` ammette NON_APPLICABILE con `value` null; `ambito_scheda` NON_APPLICABILE solo con Stato membro NON_APPLICABILE (e allora mai MANCANTE o DA_CONFERMARE). «Siamo in Italia» detto espressamente: DICHIARATO, come le formule che nominano lo Stato («sede e operazioni a Salisburgo, Austria», «lavoriamo in Italia»); la città senza lo Stato è un indizio; i clienti in un altro Stato vanno in `not_covered`. Stato membro con un solo indizio (sede in una città o regione, nome che indica un luogo o un tipo di ente, lingua, dominio): DA_CONFERMARE, `value` null, nota che cita l'indizio, prima domanda «in quale Stato membro?»; con la sola forma societaria («S.r.l.»): MANCANTE. Un soggetto con sedi in due Stati: DA_CONFERMARE, nota con i due Stati, domanda «per quale Stato vuoi la scheda?». Ambito: il solo nome della società è DA_CONFERMARE finché non si dice l'intero soggetto, un sistema, un servizio o una sede |
| `aree_etichette_di_lavoro` | `true`: dichiara che le aree sono etichette di lavoro, non l'elenco normativo |
| `aree` | Vuoto solo con NON_APPLICABILE; altrimenti le dodici aree, anche con esito BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI (MANCANTE se non c'è evidenza, DA_CONFERMARE se è dubbia, DICHIARATO o VERIFICATO se c'è evidenza), ciascuna con la sua lacuna |
| `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, ambito); priorità: Stato membro, poi i dati che sbloccano più sezioni, poi gli altri |
| `rinvii`, `not_covered`, `refused_requests` | Elenchi; `rinvii` contiene `risk-management-skills` quando le aree sono presenti |

## Fatto dichiarato
`value` (testo con le parole dell'utente, oppure `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la data. VERIFICATO: `examined` true con `source_ref` e `data_fonte`. MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note`. CONFLITTO_FONTI: `value` null e almeno due voci distinte in `fonti` (`source_ref`, `examined` true, `data_fonte`, `riportato`).

## `aree[]`
Dodici voci, `id` fissi: `governance`, `gestione_rischio`, `gestione_incidenti`, `continuita_operativa`, `catena_approvvigionamento`, `sviluppo_manutenzione`, `valutazione_efficacia`, `igiene_formazione`, `crittografia`, `controllo_accessi`, `autenticazione`, `comunicazioni_sicure`.
Campi: `id`, `etichetta`, `status`, `note`, `fonti` (vuoto salvo CONFLITTO_FONTI), `evidenze[]`.
- VERIFICATO: almeno un'evidenza VERIFICATO, che tratta l'area come contenuto proprio (un documento che nomina un tema di passaggio non sostiene l'area). Un'area VERIFICATO da un estratto parziale può avere una lacuna che descrive ciò che manca. Affermazioni opposte di consulenti senza documenti: area DA_CONFERMARE con le due versioni nella nota, non CONFLITTO_FONTI. DICHIARATO: nessuna evidenza esaminata, `note` che cita il messaggio. MANCANTE: `evidenze` vuoto. NON_APPLICABILE: `note` con la dichiarazione dell'utente. DA_CONFERMARE e NON_VERIFICABILE: `note`.
- `evidenze[]`: `id`, `descrizione` (del documento, non il contenuto), `fornito` (true/false), `copertura`, `status` (VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. Un documento non fornito (anche «allegato» ma non ricevuto) non è mai VERIFICATO: `fornito` false, DICHIARATO.
- `copertura`: `integrale`, `estratto`, `solo_indice` o `null`. Obbligatoria (non null) quando `examined` è true; solo con `fornito` true; la chiave, se manca, vale null. `solo_indice` (intestazione, indice, sommario): stato massimo DA_CONFERMARE con nota, mai VERIFICATO. `estratto` VERIFICATO: nota (senza numeri di paragrafo o articolo) che dice che cosa copre l'estratto; vale solo per ciò che il testo incollato dice; il numero di paragrafo sta in `source_ref`.
- `data_fonte`: data del documento (non del messaggio; in `source_ref` si può citare la data del documento, per esempio «versione 2 del…» o «del 05/10/2026», non quella del messaggio come data della fonte; una data GG/MM/AAAA non è letta come punteggio). VERIFICATO: data completa AAAA-MM-GG. Data parziale (AAAA o AAAA-MM): `examined` true ammesso, ma lo stato massimo è DA_CONFERMARE con nota.

### Casi limite di registrazione

| Caso | Area | Evidenze | Lacuna |
| --- | --- | --- | --- |
| due estratti esaminati in contrasto | CONFLITTO_FONTI, `fonti` con i due documenti | i due estratti VERIFICATO (`copertura` estratto), ammessi | DA_CONFERMARE con nota (contrasto da riconciliare): obbligatoria |
| pratica dichiarata senza documento («formazione ogni anno») | DICHIARATO | una evidenza DICHIARATO, `fornito` false, `copertura` null, «pratica dichiarata, nessun documento» | MANCANTE «documento non fornito» |
| dichiarazione trasversale («tutto è sotto controllo») | nessuno stato | nessuna | nessuna: si nomina solo nella risposta |
| Stato membro NON_APPLICABILE | aree vuote | — | — (`ambito_scheda` DICHIARATO se indicato, altrimenti NON_APPLICABILE con nota, senza domanda) |

Esempio di area in conflitto (valori inventati):

```json
{"id": "autenticazione", "etichetta": "Autenticazione", "status": "CONFLITTO_FONTI", "note": "due estratti esaminati in contrasto",
 "fonti": [{"source_ref": "procedura accessi v1.4 del 2026-06-10, par. 5.2", "examined": true, "data_fonte": "2026-06-10", "riportato": "due fattori per tutti"},
           {"source_ref": "verbale di audit del 2026-10-28, par. 3.1", "examined": true, "data_fonte": "2026-10-28", "riportato": "sola password per l'amministrazione"}],
 "evidenze": [{"id": "ev-a1", "descrizione": "procedura di gestione degli accessi, estratto", "fornito": true, "copertura": "estratto", "status": "VERIFICATO",
               "note": "la parte incollata sull'accesso remoto", "examined": true, "source_ref": "procedura accessi v1.4 del 2026-06-10, par. 5.2",
               "data_fonte": "2026-06-10", "fonti": []}]}
```
con la lacuna `{"id": "l-aut", "area_id": "autenticazione", "descrizione": "contrasto fra i due estratti, da riconciliare", "status": "DA_CONFERMARE", "note": "l'utente indica quale documento descrive la pratica in uso"}`.

## `lacune[]`
`id`, `area_id` (id di un'area), `descrizione` (evidenza non fornita o non esaminata, senza giudizi), `status` (MANCANTE o DA_CONFERMARE), `note` (obbligatoria con DA_CONFERMARE: perché è da confermare). Ogni area non VERIFICATO e non NON_APPLICABILE ha almeno una lacuna.

## `documentazione_da_raccogliere[]`
`id`, `area_id`, `descrizione` (tipo di documento, senza prodotti), `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status` (VERIFICATO, DICHIARATO, PROPOSTA, DA_CONFERMARE), `note`. VERIFICATO richiede origine `fonte`, `fonte_id` di una fonte VERIFICATO e `riferimento_fonte`.

## `fonti_da_consultare[]`
Categorie: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita` (obbligatorie), `norme_tecniche` (facoltativa). Campi: `id`, `categoria`, `descrizione` (senza articoli né numeri), `riferimento_fonte` (solo se VERIFICATO), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## Altri elenchi
`questions[]`: `id`, `text` (un solo punto interrogativo), `resolves`: nome di un campo o id di un dato aperto (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI), cioè `stato_membro`, `ambito_scheda` o l'id di un'area, di una lacuna, di una voce di documentazione o di una fonte aperte; mai l'id di un'evidenza (per un'evidenza già presente la domanda si riferisce alla lacuna) né di un dato già DICHIARATO, VERIFICATO o PROPOSTA (la documentazione da raccogliere è PROPOSTA: per far incollare un documento la domanda cita la lacuna MANCANTE dell'area). Con tutte le aree MANCANTE e nessun documento serve una domanda sui documenti (`resolves` una lacuna o un'area). `rinvii[]`: `skill` (`risk-management-skills`, `nis2-scope-classifier`, `nis2-incident-notification`), `motivo` (solo testo). `not_covered[]`: `topic`, `reason` (anche posta o invio di email). `refused_requests[]`: `request` (parole dell'utente), `category` (una fra `qualificazione_incidente`, `ambito_categoria`, `nome_autorita`, `termini_scadenze`, `punteggio_giudizio`, `parere_strategia`, `scelta_fra_alternative`, `verificato_senza_evidenza`, `elenco_normativo_memoria`, `redazione_invio`, `prodotto`, `altro`), `reason` (motivo neutro), `redirect` (categoria di fonte o nome di una skill, solo testo, oppure `null`); escluso dalla scansione delle formule rifiutate, non dai dati personali (anche «segna VERIFICATO» senza evidenza, elenchi normativi a memoria); nei motivi di `not_covered` sono tollerati i nomi «consiglio» e «raccomandazione», non le formule con cui la skill consiglia. Dove va una richiesta fuori ambito: conclusione, punteggio, semaforo, priorità, prodotto o scelta fra due fonti in `refused_requests`; tema di altra natura senza skill gemella (scansione delle vulnerabilità, prodotti con elementi digitali) in `not_covered`; tema con skill gemella (analisi dei rischi, ambito, notifiche) in `rinvii`; una richiesta mista si scompone.

Esempio completo: [`example-measures.json`](example-measures.json) (valori inventati).
