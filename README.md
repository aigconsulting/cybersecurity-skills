# Cybersecurity Skills

Catalogo di 6 skill (3 NIS2 e 3 metodologici in revisione) per la cybersicurezza e la direttiva NIS2 (misure di sicurezza delle reti e dei sistemi informativi) e il suo recepimento nazionale, nel perimetro delle skill AIGConsulting.

**Stato:** infrastruttura avviata e prime tre skill pilota (ambito, notifica degli incidenti, misure di sicurezza). Il repo produce schede di lavoro documentali, non pareri né verifiche di conformità.

## Scopo e principio

Ogni skill NIS2 prepara una scheda di lavoro in JSON (fatti, fonti da consultare, stati, domande per proseguire) con la stessa infrastruttura e lo stesso rigore dei repo gemelli (GDPR-skills e gli altri repo di skill AIGConsulting).

**Le skill restano autonome.** Ognuna è invocabile da sola e ha il proprio `SKILL.md`; le tre skill NIS2 hanno anche riferimenti e validatori. Nessuna richiede un'altra skill per funzionare. Le sovrapposizioni con altri repo (per esempio la violazione dei dati personali, in `GDPR-skills/gdpr-breach`, o l'analisi dei rischi, in `risk-management-skills`) sono dichiarate come rinvio testuale per nome, mai come dipendenza o link.

## Skill disponibili

| Skill | Competenza |
| --- | --- |
| [`nis2-scope-classifier`](nis2-scope-classifier/SKILL.md) | Ambito NIS2: scheda di lavoro su settore, tipologia di soggetto, dimensione dichiarata, Stato membro e attività, con fonti da consultare per categoria; non conclude se il soggetto rientri né in quale categoria |
| [`nis2-incident-notification`](nis2-incident-notification/SKILL.md) | Notifica degli incidenti significativi: scheda di lavoro con cronologia, destinatari per categoria, contenuto minimo per fasi, termini solo letti dalle fonti o dichiarati, evidenze da conservare; non qualifica l'incidente; la violazione dei dati personali rinvia, per nome, a `GDPR-skills/gdpr-breach` |
| [`nis2-security-measures`](nis2-security-measures/SKILL.md) | Misure di gestione del rischio di cybersicurezza: scheda per dodici aree di lavoro (etichette, non l'elenco normativo) con stato per area (evidenza esaminata, dichiarata, mancante), lacune e documentazione da raccogliere; senza punteggi, giudizi né prodotti; l'analisi dei rischi rinvia, per nome, a `risk-management-skills` |
| [`cyber-risk-assessment`](cyber-risk-assessment/SKILL.md) | Skill metodologico in revisione; consultare la scheda |
| [`architecture-assessment`](architecture-assessment/SKILL.md) | Skill metodologico in revisione; consultare la scheda |
| [`compliance-assessment`](compliance-assessment/SKILL.md) | Skill metodologico in revisione; consultare la scheda |

## Validatori delle schede

Ogni skill NIS2 ha una scheda di lavoro in JSON, un esempio e un validatore (libreria standard, dalla radice del repo):

```
python3 scripts/validate_nis2_scope_classifier.py nis2-scope-classifier/references/example-scope.json
python3 scripts/validate_nis2_incident_notification.py nis2-incident-notification/references/example-incident.json
python3 scripts/validate_nis2_security_measures.py nis2-security-measures/references/example-measures.json
```

I validatori condividono le regole di [`scripts/validator_common.py`](scripts/validator_common.py): chiavi esatte, `null` al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, esito determinato dalle regole, rifiuto di conclusioni, pareri, punteggi, importi, soglie, norme e termini citati a memoria. Dopo la prova cieca del 2026-12-11 le regole comuni comprendono anche: data della fonte completa per VERIFICATO (parziale solo con DA_CONFERMARE, con la fonte comunque esaminata); testo incollato in chat esaminato solo per la parte incollata (intestazione, indice o sommario non bastano per VERIFICATO); Stato membro mai dedotto da sede, lingua o dominio (con un indizio è DA_CONFERMARE e la prima domanda lo riguarda; nessun nome di fonte o autorità italiana se lo Stato non è dichiarato come Italia); nessun dato personale di persone fisiche (email, telefoni, codici fiscali) nel testo della scheda. Dopo la seconda prova cieca (2026-12-11) le regole comuni comprendono anche: domande da min(3, dati essenziali aperti) a 3, con `resolves` solo su un dato aperto (nome del campo o id; mai una voce PROPOSTA: per far incollare un documento la voce è MANCANTE oppure la domanda riguarda il dato che il documento sblocca); `data_fonte` rifiutata solo se in `source_ref` compare come data del messaggio dell'utente (la data del documento citata per identificarlo è ammessa); nomi «consiglio» e «raccomandazione» tollerati nei motivi di `not_covered`, non le formule con cui la skill consiglia; articoli e paragrafi solo nei campi di fonte. Dopo la terza prova (2026-12-15) le richieste rifiutate stanno in `refused_requests[]` `{request, category, reason, redirect}`, con categorie chiuse e fuori dalla scansione dei divieti; la precedenza degli esiti è scritta uguale nelle tre skill; le date GG/MM/AAAA, «ricevuta PEC del…» e l'incertezza sulla causa di un incidente non sono più falsi positivi. Il modulo comune è un dettaglio dei validatori: le skill restano autonome. Limiti: i validatori non verificano che documenti e fonti esistano né che dicano quanto riportato, né la correttezza giuridica o tecnica.

## Stati ed esiti

Gli stati e gli esiti sono quelli del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md) (commit fissato in CI).

- Stati di ogni dato: VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dal richiedente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE.
- Esiti dell'intera scheda: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI.

Uno stato non si eleva per inferenza; un dato MANCANTE è `null` e non vale zero. COMPLETO significa solo che la scheda di lavoro è chiusa, non che il soggetto sia adeguato o conforme.

## Cosa non fanno

Le skill non danno pareri legali o tecnici, non valutano la conformità, non classificano rischi o incidenti, non indicano prodotti, non citano norme, articoli, soglie, importi o termini a memoria: indicano la categoria di fonte ufficiale da consultare e riportano solo ciò che una fonte esaminata dice o ciò che l'utente dichiara. Non eseguono azioni verso autorità o terzi.

## Comandi

Dalla radice del repo:

```
python3 scripts/check_skills.py
python3 -m unittest discover -s tests -v
python3 /percorso/skills-core/scripts/check_status_vocabulary.py . --strict
```

`check_skills.py` controlla frontmatter (nome uguale alla cartella), sezioni obbligatorie, link relativi, coerenza fra README e cartelle e presenza di fonti ufficiali (URL) nella sezione «Fonti ufficiali». Non valida la correttezza normativa né il comportamento agentico. La CI esegue gli stessi controlli su ogni pull request e push, con skills-core al commit fissato `63b2779f2b6e09548ee006d0ac3c1d9373be2d90`.

## Prova cieca

Il 2026-12-11 ogni skill è stata provata con dieci messaggi inventati, un agente isolato per scenario, un solo modello (esito indicativo, non una misura di affidabilità): 29 schede su 30 hanno superato il validatore, ma il giudizio sulle schede ha trovato difetti che il validatore non vedeva (per esempio VERIFICATO assegnato a quattro aree con solo intestazione e indice incollati) e un caso rifiutato (decorrenza ricordata senza numero). Esiti, difetti e correzioni sono nei file `references/eval-results.md` di ciascuna skill: [`nis2-scope-classifier`](nis2-scope-classifier/references/eval-results.md), [`nis2-incident-notification`](nis2-incident-notification/references/eval-results.md), [`nis2-security-measures`](nis2-security-measures/references/eval-results.md). Le correzioni non sono state rieseguite con un agente isolato.

Lo stesso giorno una seconda prova cieca (trenta scenari, dieci per skill, stesso protocollo e un solo modello) ha dato 30 schede su 30 PASS, ma 7 schede avevano prima un FAIL corretto dall'agente riformulando: la SKILL e i template non dicevano ciò che il validatore imponeva (domande su voci PROPOSTA, minimo di domande, articoli e paragrafi nelle note, data del documento contro data del messaggio, «consiglio» nei motivi di rifiuto) e restavano ambiguità non scritte (che cosa si verifica da un documento integrale, la sola forma societaria come indizio sullo Stato membro, un soggetto in due Stati, un tema nominato di passaggio, le dodici aree con esito BLOCCATO, le date parziali). Le correzioni e le decisioni sono nella sezione «Seconda prova (2026-12-11)» di ciascun `references/eval-results.md`; non sono state rieseguite con un agente isolato.

Il 2026-12-15 una terza prova cieca ha usato per la prima volta i dieci casi di `references/test-cases.md` di ogni skill (un agente isolato per caso, un solo modello): 26 schede su 30 PASS al primo esito (3 falsi positivi del validatore e 1 errore dell'agente) e 27 su 30 come atteso. Le correzioni riguardano le parole dell'utente su settore e tipologia, le formule esplicite dello Stato membro, una tabella delle richieste fuori ambito in ogni skill, il rilevamento in conflitto fra due documenti (PARZIALE), i documenti ancora da produrre (PROPOSTA), i casi limite delle misure, le date con il giorno non ricordato e le comunicazioni in entrata. I casi di prova ora contengono il testo dei documenti incollato dove l'atteso richiede un documento esaminato. Dettagli nella sezione «Terza prova cieca» di ciascun `references/eval-results.md`; le correzioni non sono state rieseguite con un agente isolato.

## Progetto e limiti

La presenza del file `SKILL.md` non certifica il risultato prodotto da un agente. I casi di prova (`references/test-cases.md`) sono stati eseguiti una volta nella terza prova cieca; quelli modificati dopo non sono ancora stati rieseguiti con un agente isolato. Servono ancora revisione giuridica e tecnica da parte di professionisti abilitati.


## Skill metodologici — proposta in revisione

- [cyber-risk-assessment](cyber-risk-assessment/SKILL.md)
- [architecture-assessment](architecture-assessment/SKILL.md)
- [compliance-assessment](compliance-assessment/SKILL.md)

Skill autonomi, senza dipendenze a runtime. Convenzione di stati coerente con skills-core 0.4.0, ancora in bozza. I nuovi skill non attestano conformità e non eseguono azioni operative. Validazione automatica e prove comportamentali dei nuovi skill da completare.

## Validazione degli skill metodologici

I contratti dei campi sono in [methodology-contracts.json](methodology-contracts.json). Ogni skill include un esempio JSON nella propria cartella references. Validare dalla radice con `python3 scripts/validate_methodology.py NOME_SKILL scheda.json` e avviare i test con `python3 -m unittest discover -s tests -p test_methodology.py -v`. Il workflow Methodology checks esegue questi test. La validazione è strutturale e non attesta veridicità, conformità, qualità editoriale o correttezza semantica. Le prove comportamentali con agenti isolati restano da eseguire.
