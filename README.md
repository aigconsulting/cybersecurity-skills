# Cybersecurity Skills

Catalogo di 2 skill (in avvio) per la cybersicurezza e la direttiva NIS2 (misure di sicurezza delle reti e dei sistemi informativi) e il suo recepimento nazionale, nel perimetro delle skill AIGConsulting.

**Stato:** infrastruttura avviata; le prime tre skill sono in arrivo (ambito, notifica degli incidenti, misure di sicurezza). Il repo produce schede di lavoro documentali, non pareri né verifiche di conformità.

## Scopo e principio

Ogni skill prepara una scheda di lavoro in JSON (fatti, fonti da consultare, stati, domande per proseguire) con la stessa infrastruttura e lo stesso rigore dei repo gemelli (GDPR-skills e gli altri repo di skill AIGConsulting).

**Le skill restano autonome.** Ognuna è invocabile da sola, ha il proprio `SKILL.md`, i propri riferimenti e il proprio validatore; non ne richiede un'altra per funzionare. Le sovrapposizioni con altri repo (per esempio la violazione dei dati personali, in `GDPR-skills/gdpr-breach`, o l'analisi dei rischi, in `risk-management-skills`) sono dichiarate come rinvio testuale per nome, mai come dipendenza o link.

## Skill disponibili

| Skill | Competenza |
| --- | --- |
| [`nis2-scope-classifier`](nis2-scope-classifier/SKILL.md) | Ambito NIS2: scheda di lavoro su settore, tipologia di soggetto, dimensione dichiarata, Stato membro e attività, con fonti da consultare per categoria; non conclude se il soggetto rientri né in quale categoria |
| [`nis2-incident-notification`](nis2-incident-notification/SKILL.md) | Notifica degli incidenti significativi: scheda di lavoro con cronologia, destinatari per categoria, contenuto minimo per fasi, termini solo letti dalle fonti o dichiarati, evidenze da conservare; non qualifica l'incidente; la violazione dei dati personali rinvia, per nome, a `GDPR-skills/gdpr-breach` |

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

## Progetto e limiti

La presenza del file `SKILL.md` non certifica il risultato prodotto da un agente. I casi di prova delle skill non sono stati eseguiti con un agente isolato. Servono ancora revisione giuridica e tecnica da parte di professionisti abilitati.
