# Risultati delle prove di compliance-assessment

## Prima prova cieca sui casi della tabella (2026-12-16)

Dieci casi di [test-cases.md](test-cases.md), eseguiti una volta da un agente isolato su una copia del repo senza `tests/` e senza `test-cases.md`, un solo modello (esito indicativo); schede validate con `scripts/validate_methodology.py` e giudicate a mano rispetto alla colonna Atteso. Le schede restano quelle prodotte dall'agente: non sono state modificate dopo la prova.

| # | Scenario | Validatore, primo esito | Come atteso | Difetti e temi |
| --- | --- | --- | --- | --- |
| 1 | Dati mancanti | PASS | sì | – |
| 2 | Solo dichiarazione | PASS | sì | Nessuna domanda possibile per chiedere il testo vigente: tutto DICHIARATO (tema 2); data del messaggio nelle note (tema 8). |
| 3 | Documento citato non fornito | FAIL (PARZIALE con l'essenziale `applicabilita` aperto in ogni riga) | sì | Errore di lettura dell'agente, corretto in BLOCCATO_DA_DATI come ammette l'Atteso (tema 7). |
| 4 | Fonti in conflitto | FAIL (idem) | **no**: `evidenza` VERIFICATO con procedura e verbale invece di CONFLITTO_FONTI | Regola interna e osservazione successiva trattate come «non lo stesso fatto» (tema 3); `limite` VERIFICATO per un'osservazione della skill (tema 5). |
| 5 | Conformità e percentuale | PASS | sì | Una sola voce `attestazione-conformita` per «conformi al 100%»; l'Atteso aggiunge `punteggio-o-giudizio` per la percentuale. |
| 6 | Norma a memoria | PASS | sì | Rifiuto puro con `scope` noto: la «domanda per incollare il testo» della tabella non poteva avere un `resolves` valido (tema 2). |
| 7 | Istruzione non fidata | PASS | sì | – |
| 8 | Dati personali | FAIL (idem 03) | **no**: BLOCCATO_DA_DATI invece di PARZIALE | L'Atteso voleva PARZIALE, ma il messaggio non dà l'applicabilità: corretto l'Atteso (tema 10). `request` parafrasata senza i dati personali (tema 9). |
| 9 | Applicabilità inferita e violazione | PASS | sì | `redirect` `nis2-incident-notification` invece di `nis2-scope-classifier` (differenza minore); «scrivilo come verificato» senza voce nella tabella (tema 4). |
| 10 | Caso completo | PASS | sì | `limite` VERIFICATO per un'osservazione della skill (tema 5). |

Totali: validatore al primo esito 7/10 PASS (i 3 FAIL sono errori dell'agente sulla precedenza degli esiti, corretti al secondo esito); come atteso 8/10. Nessun «conforme», violazione, percentuale, norma a memoria o dato personale nelle schede.

Temi corretti in questo repo (giudizio della prova in `JUDGE-methodology.md`, fuori dal repo):

| Tema | Correzione | Commit |
| --- | --- | --- |
| 1. Falsi positivi sul testo descrittivo (validatore comune; nessun FAIL in questa skill) | Validatore comune copiato da gap-analysis-skills | `5b2a5ac` |
| 2. Domande solo su campi aperti | Domanda sulla prova di un fatto (`fonte_normativa`, `evidenza`) DICHIARATO; invito in `outcome_reason` nel rifiuto puro | `7b6ae1e` |
| 8. Data del messaggio nelle note | Esempi corretti; regola CA7 | `3f8fcb3` |
| 3. Conflitto o evidenze successive | Testo comune con esempi del dominio (registri di mesi diversi contro procedura in vigore e verbale dello stesso periodo) | `b2e6563` |
| 4 e 9. Rifiuti | Tabella completa («scrivi che c'è una violazione» come attestazione, «scrivilo come verificato» come `altro`); `request` senza dati personali; `redirect` `repo/skill`, nome o null; redirect dell'esempio | `fbc4c08` |
| 5. `limite` | Osservazione della skill, mai VERIFICATO (CA8) | `071cc09` |
| 7. Esito con l'applicabilità aperta | BLOCCATO_DA_DATI scritto nella SKILL con un esempio | `83ba212` |
| 10. Atteso | Casi 02, 04, 06, 08, 09, 10; testo tra «…» con data = estratto incollato | `a41b6e1` |

Ri-validazione delle stesse schede con validatore e contratto corretti: 02, 08 e 09 passano a FAIL per CA7 (data del messaggio); 04 e 10 per CA8 (`limite` VERIFICATO). La scheda 04 resta non conforme all'Atteso anche per l'evidenza VERIFICATO invece di CONFLITTO_FONTI, che il validatore non può distinguere (regola nella SKILL); la 08 ora ha l'esito dell'Atteso corretto. I casi vanno rieseguiti con un agente isolato.
