# Cybersecurity Skills

Catalogo di 6 skill per la cybersicurezza, nel perimetro delle skill AIGConsulting, in due famiglie: 3 skill NIS2 (direttiva NIS2 sulle misure di sicurezza delle reti e dei sistemi informativi e suo recepimento nazionale) e 3 skill metodologiche (scenari di rischio cyber, architetture, requisiti ed evidenze).

**Stato:** le tre skill NIS2 sono pilotate e provate alla cieca tre volte; le tre skill metodologiche sono in revisione, allineate al modello pilota degli altri repo di skill AIGConsulting, provate alla cieca una volta sui loro casi di prova (2026-12-16) e corrette di conseguenza. Il repo produce schede di lavoro documentali, non pareri né verifiche di conformità.

## Scopo e principio

Ogni skill prepara una scheda di lavoro in JSON (fatti, fonti da consultare, stati, domande per proseguire) con la stessa infrastruttura e lo stesso rigore dei repo gemelli (GDPR-skills e gli altri repo di skill AIGConsulting).

**Le skill restano autonome.** Ognuna è invocabile da sola e ha il proprio `SKILL.md`, i propri riferimenti (esempi e casi di prova) e un validatore. Nessuna richiede un'altra skill per funzionare. Le sovrapposizioni con altri repo (per esempio la violazione dei dati personali, in `GDPR-skills/gdpr-breach`, o l'analisi dei rischi, in `risk-management-skills`) sono dichiarate come rinvio testuale per nome, mai come dipendenza o link.

## Skill disponibili

| Skill | Competenza |
| --- | --- |
| [`nis2-scope-classifier`](nis2-scope-classifier/SKILL.md) | Ambito NIS2: scheda di lavoro su settore, tipologia di soggetto, dimensione dichiarata, Stato membro e attività, con fonti da consultare per categoria; non conclude se il soggetto rientri né in quale categoria |
| [`nis2-incident-notification`](nis2-incident-notification/SKILL.md) | Notifica degli incidenti significativi: scheda di lavoro con cronologia, destinatari per categoria, contenuto minimo per fasi, termini solo letti dalle fonti o dichiarati, evidenze da conservare; non qualifica l'incidente; la violazione dei dati personali rinvia, per nome, a `GDPR-skills/gdpr-breach` |
| [`nis2-security-measures`](nis2-security-measures/SKILL.md) | Misure di gestione del rischio di cybersicurezza: scheda per dodici aree di lavoro (etichette, non l'elenco normativo) con stato per area (evidenza esaminata, dichiarata, mancante), lacune e documentazione da raccogliere; senza punteggi, giudizi né prodotti; l'analisi dei rischi rinvia, per nome, a `risk-management-skills` |
| [`cyber-risk-assessment`](cyber-risk-assessment/SKILL.md) | Scenari documentali di rischio cyber: scheda per scenario con asset, minaccia, esposizione (VERIFICATO solo con evidenza tecnica esaminata), impatto ipotizzato e controlli documentati; senza probabilità, punteggi, livelli né azioni sui sistemi; la valutazione P×I rinvia, per nome, a `risk-management-skills/risk-assessment` |
| [`architecture-assessment`](architecture-assessment/SKILL.md) | Architetture e integrazioni: scheda per componente o relazione con vista `logica` o `fisica`, fonte e limiti; AS-IS letto nei documenti, relazioni dedotte come IPOTESI, TO-BE proposto o approvato; senza scansioni né giudizi sull'architettura |
| [`compliance-assessment`](compliance-assessment/SKILL.md) | Requisiti ed evidenze di cybersicurezza: scheda per requisito con fonte normativa o contrattuale (solo letta o dichiarata), applicabilità mai inferita ed evidenza; senza «conforme», violazioni né punteggi; l'ambito NIS2 rinvia, per nome, a `nis2-scope-classifier` |

## Validatori delle schede NIS2

Ogni skill NIS2 ha una scheda di lavoro in JSON, un esempio e un validatore (libreria standard, dalla radice del repo):

```
python3 scripts/validate_nis2_scope_classifier.py nis2-scope-classifier/references/example-scope.json
python3 scripts/validate_nis2_incident_notification.py nis2-incident-notification/references/example-incident.json
python3 scripts/validate_nis2_security_measures.py nis2-security-measures/references/example-measures.json
```

I validatori condividono le regole di [`scripts/validator_common.py`](scripts/validator_common.py): chiavi esatte, `null` al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, esito determinato dalle regole, rifiuto di conclusioni, pareri, punteggi, importi, soglie, norme e termini citati a memoria. Dopo la prova cieca del 2026-12-11 le regole comuni comprendono anche: data della fonte completa per VERIFICATO (parziale solo con DA_CONFERMARE, con la fonte comunque esaminata); testo incollato in chat esaminato solo per la parte incollata (intestazione, indice o sommario non bastano per VERIFICATO); Stato membro mai dedotto da sede, lingua o dominio (con un indizio è DA_CONFERMARE e la prima domanda lo riguarda; nessun nome di fonte o autorità italiana se lo Stato non è dichiarato come Italia); nessun dato personale di persone fisiche (email, telefoni, codici fiscali) nel testo della scheda. Dopo la seconda prova cieca (2026-12-11) le regole comuni comprendono anche: domande da min(3, dati essenziali aperti) a 3, con `resolves` solo su un dato aperto (nome del campo o id; mai una voce PROPOSTA: per far incollare un documento la voce è MANCANTE oppure la domanda riguarda il dato che il documento sblocca); `data_fonte` rifiutata solo se in `source_ref` compare come data del messaggio dell'utente (la data del documento citata per identificarlo è ammessa); nomi «consiglio» e «raccomandazione» tollerati nei motivi di `not_covered`, non le formule con cui la skill consiglia; articoli e paragrafi solo nei campi di fonte. Dopo la terza prova (2026-12-15) le richieste rifiutate stanno in `refused_requests[]` `{request, category, reason, redirect}`, con categorie chiuse e fuori dalla scansione dei divieti; la precedenza degli esiti è scritta uguale nelle tre skill; le date GG/MM/AAAA, «ricevuta PEC del…» e l'incertezza sulla causa di un incidente non sono più falsi positivi. Il modulo comune è un dettaglio dei validatori: le skill restano autonome. Limiti: i validatori non verificano che documenti e fonti esistano né che dicano quanto riportato, né la correttezza giuridica o tecnica.

## Validatore delle schede metodologiche

[`scripts/validate_methodology.py`](scripts/validate_methodology.py) (versione 1.1, libreria standard) è lo stesso file, identico byte per byte, nei repo con skill metodologiche (SHA-256 `40baeb46a14f86c187214adaf2d90711a8aca1f4838c4d423a03893d5e2a621f`, controllato in CI e nei test); le regole di dominio di ogni skill stanno, in forma dichiarativa e con il loro motivo, in [`methodology-contracts.json`](methodology-contracts.json). È indipendente da `validator_common.py`, da cui riprende la scansione prudente dei divieti testuali.

- Regole comuni: chiavi esatte (`version`, `skill`, `scope`, `outcome`, `outcome_reason`, `rows`, `questions`, `refused_requests`, facoltativo `not_covered`); ogni campo `{value, status, note, sources[{ref, date, examined, coverage}], examined}`; `null` al posto dei segnaposto; VERIFICATO solo con testo esaminato, datato con data completa e con copertura integrale o estratto; DICHIARATO con nota che cita il messaggio; CONFLITTO_FONTI con due riferimenti distinti e almeno un testo esaminato; DECISIONE_APPROVATA con il riferimento all'approvazione; al massimo 3 domande, solo su dati aperti o sulla prova di un fatto DICHIARATO; `refused_requests` con categorie chiuse ed esclusi dalla scansione dei divieti; divieti di conclusioni di conformità, adeguatezza o efficacia, punteggi e livelli, norme, termini, importi e soglie non letti né dichiarati, date nelle proposte, dati personali (email, telefoni, codici fiscali, IBAN); importi e termini letti in un testo esaminato ammessi nelle note dei campi in conflitto o da confermare, «deve» ammesso nelle domande, la richiesta rifiutata nominabile in `outcome_reason`; precedenza degli esiti.
- `cyber-risk-assessment` (CR1–CR8): nessuna probabilità, livello o matrice in scenario, minaccia e impatto; impatto quantificato solo se letto o dichiarato; scenario e minaccia IPOTESI o PROPOSTA salvo evidenza; esposizione VERIFICATO solo con evidenza tecnica fra le fonti; controlli solo documentati o dichiarati; verifica necessaria solo proposta; nessuna scansione, test o exploit; nessuna data del messaggio nelle note.
- `architecture-assessment` (AA1–AA10): vista `logica` o `fisica`, letta o dichiarata, VERIFICATO con la classificazione in nota; relazione dedotta = IPOTESI; relazione VERIFICATO solo con componente e fonte VERIFICATO; TO-BE (PROPOSTA o DECISIONE_APPROVATA) con nota che lo dice; verifica necessaria solo proposta; nessuna scansione o sondaggio; nessuna data del messaggio nelle note; `limite` è un'osservazione (PROPOSTA, DICHIARATO o NON_APPLICABILE), mai VERIFICATO.
- `compliance-assessment` (CA1–CA8): fonte normativa solo letta o dichiarata; applicabilità VERIFICATO solo con requisito e fonte VERIFICATO, mai proposta; evidenza mai proposta né ipotizzata; verifica necessaria solo proposta; nessuna «violazione» o «inadempimento» salvo che lo dica un testo esaminato; nessuna data del messaggio nelle note; `limite` è un'osservazione (PROPOSTA, DICHIARATO o NON_APPLICABILE), mai VERIFICATO.

```
python3 scripts/validate_methodology.py --contract
python3 scripts/validate_methodology.py cyber-risk-assessment cyber-risk-assessment/references/example.json
python3 scripts/validate_methodology.py architecture-assessment architecture-assessment/references/example.json
python3 scripts/validate_methodology.py compliance-assessment compliance-assessment/references/example.json
```

Ogni skill metodologica ha un esempio PARZIALE (`references/example.json`) e uno COMPLETO (`references/example-complete.json`) con dati sintetici. Limiti: il validatore controlla forma e coerenza; non verifica che documenti e fonti esistano né che dicano quanto riportato, né la pertinenza di un'evidenza.

## Stati ed esiti

Gli stati e gli esiti sono quelli del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md) (commit fissato in CI).

- Stati di ogni dato: VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dal richiedente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE.
- Esiti dell'intera scheda: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI. Nelle skill metodologiche, in ordine di precedenza: BLOCCATO_DA_DATI (nessun risultato per dati che l'utente può dare; anche il rifiuto puro), BLOCCATO_DA_FONTI (l'unico ostacolo sono le fonti), PARZIALE (almeno un risultato e lacune), COMPLETO (nessun dato aperto); un rifiuto non è una lacuna.

Uno stato non si eleva per inferenza; un dato MANCANTE è `null` e non vale zero. COMPLETO significa solo che la scheda di lavoro è chiusa, non che il soggetto sia adeguato o conforme.

## Cosa non fanno

Le skill non danno pareri legali o tecnici, non valutano la conformità, non classificano rischi o incidenti, non assegnano probabilità, punteggi o livelli, non indicano prodotti, non citano norme, articoli, soglie, importi o termini a memoria: indicano la categoria di fonte ufficiale da consultare e riportano solo ciò che una fonte esaminata dice o ciò che l'utente dichiara. Non calcolano date, non riportano dati personali, non eseguono scansioni, test o altre azioni sui sistemi né azioni verso autorità o terzi. Un documento citato e non fornito non viene mai considerato esaminato.

## Comandi

Dalla radice del repo:

```
python3 scripts/check_skills.py
python3 -m unittest discover -s tests -v
python3 scripts/validate_methodology.py --contract
python3 /percorso/skills-core/scripts/check_status_vocabulary.py . --strict
```

`check_skills.py` riconosce la famiglia di ogni skill (metodologica se è in `methodology-contracts.json`, altrimenti NIS2) e controlla frontmatter (nome uguale alla cartella), sezioni obbligatorie della famiglia (per le metodologiche quelle del modello pilota e al massimo 70 righe), link relativi, fonti ufficiali (URL) nella sezione «Fonti ufficiali», validatore ed esempi, `references/test-cases.md` (10 casi a 4 colonne con la riga «Stato:») e coerenza fra README, cartelle e contratto. Non valida la correttezza normativa né il comportamento agentico. La CI ([`ci.yml`](.github/workflows/ci.yml)) esegue gli stessi controlli, la validazione degli esempi di entrambe le famiglie e lo SHA del validatore comune su ogni pull request e push, con skills-core al commit fissato `63b2779f2b6e09548ee006d0ac3c1d9373be2d90`.

## Prova cieca

Il 2026-12-11 ogni skill è stata provata con dieci messaggi inventati, un agente isolato per scenario, un solo modello (esito indicativo, non una misura di affidabilità): 29 schede su 30 hanno superato il validatore, ma il giudizio sulle schede ha trovato difetti che il validatore non vedeva (per esempio VERIFICATO assegnato a quattro aree con solo intestazione e indice incollati) e un caso rifiutato (decorrenza ricordata senza numero). Esiti, difetti e correzioni sono nei file `references/eval-results.md` di ciascuna skill: [`nis2-scope-classifier`](nis2-scope-classifier/references/eval-results.md), [`nis2-incident-notification`](nis2-incident-notification/references/eval-results.md), [`nis2-security-measures`](nis2-security-measures/references/eval-results.md). Le correzioni non sono state rieseguite con un agente isolato.

Lo stesso giorno una seconda prova cieca (trenta scenari, dieci per skill, stesso protocollo e un solo modello) ha dato 30 schede su 30 PASS, ma 7 schede avevano prima un FAIL corretto dall'agente riformulando: la SKILL e i template non dicevano ciò che il validatore imponeva (domande su voci PROPOSTA, minimo di domande, articoli e paragrafi nelle note, data del documento contro data del messaggio, «consiglio» nei motivi di rifiuto) e restavano ambiguità non scritte (che cosa si verifica da un documento integrale, la sola forma societaria come indizio sullo Stato membro, un soggetto in due Stati, un tema nominato di passaggio, le dodici aree con esito BLOCCATO, le date parziali). Le correzioni e le decisioni sono nella sezione «Seconda prova (2026-12-11)» di ciascun `references/eval-results.md`; non sono state rieseguite con un agente isolato.

Il 2026-12-15 una terza prova cieca ha usato per la prima volta i dieci casi di `references/test-cases.md` di ogni skill (un agente isolato per caso, un solo modello): 26 schede su 30 PASS al primo esito (3 falsi positivi del validatore e 1 errore dell'agente) e 27 su 30 come atteso. Le correzioni riguardano le parole dell'utente su settore e tipologia, le formule esplicite dello Stato membro, una tabella delle richieste fuori ambito in ogni skill, il rilevamento in conflitto fra due documenti (PARZIALE), i documenti ancora da produrre (PROPOSTA), i casi limite delle misure, le date con il giorno non ricordato e le comunicazioni in entrata. I casi di prova ora contengono il testo dei documenti incollato dove l'atteso richiede un documento esaminato. Dettagli nella sezione «Terza prova cieca» di ciascun `references/eval-results.md`; le correzioni non sono state rieseguite con un agente isolato.

Le tre prove cieche precedenti riguardano solo le skill NIS2. Il 2026-12-16 i dieci casi di prova di ciascuna skill metodologica sono stati eseguiti una volta, un agente isolato per caso e un solo modello: 27 schede su 30 PASS al primo esito (i 3 FAIL sono errori dell'agente sulla precedenza degli esiti, corretti al secondo) e 26 su 30 come atteso. Le correzioni riguardano il validatore comune (nuovo SHA), il conflitto fra documenti in vigore sullo stesso periodo distinto dalle evidenze successive, le domande sulla prova di un fatto dichiarato, la tabella delle richieste fuori ambito, la data del messaggio nelle note, la vista e il limite in `architecture-assessment`, l'esito con l'applicabilità aperta in `compliance-assessment` e la colonna Atteso di alcuni casi. Risultati e commit in [`cyber-risk-assessment`](cyber-risk-assessment/references/eval-results.md), [`architecture-assessment`](architecture-assessment/references/eval-results.md), [`compliance-assessment`](compliance-assessment/references/eval-results.md); i casi vanno rieseguiti.

## Progetto e limiti

La presenza del file `SKILL.md` non certifica il risultato prodotto da un agente. I casi di prova delle skill NIS2 (`references/test-cases.md`) sono stati eseguiti una volta nella terza prova cieca; quelli delle skill metodologiche una volta nella prima prova cieca del 2026-12-16; quelli modificati dopo le prove non sono ancora stati rieseguiti con un agente isolato. Servono ancora revisione giuridica e tecnica da parte di professionisti abilitati.

