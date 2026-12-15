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
| `questions` | Elenco: una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, settore, tipologia, dimensione, attività); priorità: Stato membro, poi i dati che sbloccano più sezioni, poi gli altri |
| `rinvii`, `not_covered`, `refused_requests` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value` (testo con le parole dell'utente, oppure `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` valorizzati (documento fornito ed esaminato).
- MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo.
- CONFLITTO_FONTI: `value` null, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro` ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio). «Siamo in Italia» detto espressamente è DICHIARATO, come le formule che nominano lo Stato («sede e operazioni a Salisburgo, Austria», «gestiamo … in Spagna», «lavoriamo in Italia»); la città senza lo Stato è un indizio; i clienti in un altro Stato vanno in `not_covered`. Con un solo indizio (sede in una città o regione, dominio, nome che indica un luogo) è DA_CONFERMARE con nota che cita l'indizio e prima domanda «in quale Stato membro?»; senza indizi, anche con la sola forma societaria («S.r.l.», «GmbH»), MANCANTE. Un solo soggetto con sedi in due Stati: una scheda, DA_CONFERMARE, `value` null, nota con i due luoghi come li dice l'utente (Stati, o città senza dedurre gli Stati), domanda «per quale Stato vuoi la scheda?». Con NON_APPLICABILE, `settore` e `tipologia_soggetto` si compilano come dichiarati o restano `null`; `not_covered` e `rinvii` sono ammessi.
- `settore` e `tipologia_soggetto`: parole dell'utente, mai tradotte in un settore degli elenchi normativi. Se l'utente descrive un solo elemento («fornitore di servizi cloud»), lo stesso testo va in entrambi (DICHIARATO); se indica espressamente solo il settore («Settore: logistica»), la tipologia resta MANCANTE e si chiede. Settore MANCANTE con tipologia nota: rifiutato.
- `dimensione.value` è la categoria dichiarata, senza cifre: non è calcolata dalla skill; anche la nota non contiene cifre. Cifre date senza categoria: MANCANTE e domanda sulla categoria dichiarata. Categoria posta come domanda («siamo medi, vero?»): non dichiarata, MANCANTE con domanda e richiesta di conferma in `refused_requests`. Un fatto su cui l'utente si contraddice (anche non un'attività): DA_CONFERMARE, `value` null, nota con le due versioni senza cifre.
- Almeno due soggetti nominati nel messaggio (capogruppo e filiale, più società; «gruppo» da solo non basta e la tipologia resta come dichiarata): `tipologia_soggetto` DA_CONFERMARE con nota che li elenca e domanda «a quale soggetto va riferita la scheda?»; una sola scheda.
- Da un documento incollato si verifica solo ciò che il testo dice (settore, tipologia, attività dall'oggetto sociale); lo Stato membro resta DICHIARATO salvo che il documento lo dica espressamente. Articoli e paragrafi («art. 3», «paragrafo 4.2») solo in `source_ref` o `riferimento_fonte`, mai in `note` o `descrizione`.
- `data_fonte`: data del documento o dell'estratto (non del messaggio); in `source_ref` si può citare la data del documento per identificarlo («stampata il…»), non la data del messaggio come data della fonte. VERIFICATO: data completa; data parziale (AAAA o AAAA-MM): `examined` true ammesso ma lo stato massimo è DA_CONFERMARE con nota. Testo incollato: esaminato solo per la parte incollata; intestazione, indice o sommario non bastano per VERIFICATO.

## `attivita[]`
`id`, `descrizione` (parole dell'utente), `status` (VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_direttiva`, `atto_recepimento`, `provvedimenti_autorita`, `elenchi_ufficiali`.
`id`, `categoria`, `descrizione` (categoria o documento da consultare, senza articoli né numeri; senza nominare autorità o portali se lo Stato membro non è dichiarato come Italia), `status` (PROPOSTA, VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `riferimento_fonte`, `fonti`.
- PROPOSTA: da consultare; `examined` false, `riferimento_fonte` null. Non è un dato aperto: nessuna domanda la cita. Se si chiede all'utente di incollare la fonte, la voce è MANCANTE (documento atteso, non fornito) con nota, e `resolves` ne è l'id.
- VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (dove si legge ciò che si riporta; qui, e solo qui, possono comparire riferimenti come compaiono nella fonte).
- NON_APPLICABILE: la categoria non esiste per lo Stato dichiarato, compresi gli elenchi ufficiali non pubblicati (anche secondo la dichiarazione dell'utente, citata nella nota). NON_VERIFICABILE: la fonte esiste ma non è reperibile o consultabile (esito non COMPLETO).

## Altri elenchi
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (nome del campo: `stato_membro`, `settore`, `tipologia_soggetto`, `dimensione`, `attivita`; oppure id di un'attività o di una fonte; solo se il dato è aperto, mai PROPOSTA).
- `rinvii[]`: `skill` (`nis2-incident-notification`, `nis2-security-measures`, `GDPR-skills/gdpr-scope-roles`), `motivo` (solo testo, niente link).
- `not_covered[]`: `topic`, `reason` (anche la posta o l'invio di email). `refused_requests[]`: `request` (parole dell'utente), `category` (una fra `qualificazione_incidente`, `ambito_categoria`, `nome_autorita`, `termini_scadenze`, `punteggio_giudizio`, `parere_strategia`, `scelta_fra_alternative`, `verificato_senza_evidenza`, `elenco_normativo_memoria`, `redazione_invio`, `prodotto`, `altro`), `reason` (motivo neutro), `redirect` (categoria di fonte o nome di una skill, solo testo, oppure `null`); escluso dalla scansione delle formule rifiutate, non dai dati personali (richieste di conclusione, parere, garanzia, di marcare VERIFICATO senza evidenza, di elenchi normativi a memoria). Nei motivi di `not_covered` sono ammessi i nomi «consiglio» e «raccomandazione» per nominare la richiesta, non le formule con cui la skill consiglia.

Esempio completo: [`example-scope.json`](example-scope.json) (valori inventati).
