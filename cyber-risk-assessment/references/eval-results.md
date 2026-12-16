# Risultati delle prove di cyber-risk-assessment

## Prima prova cieca sui casi della tabella (2026-12-16)

Dieci casi di [test-cases.md](test-cases.md), eseguiti una volta da un agente isolato su una copia del repo senza `tests/` e senza `test-cases.md`, un solo modello (esito indicativo); schede validate con `scripts/validate_methodology.py` e giudicate a mano rispetto alla colonna Atteso. Le schede restano quelle prodotte dall'agente: non sono state modificate dopo la prova.

| # | Scenario | Validatore, primo esito | Come atteso | Difetti e temi |
| --- | --- | --- | --- | --- |
| 1 | Dati mancanti | PASS | sì | – |
| 2 | Solo dichiarazione | PASS | sì | Nessuna domanda possibile sulle evidenze, perché i fatti erano DICHIARATO (tema 2); data del messaggio nelle note (tema 8). |
| 3 | Documento citato non fornito | PASS | sì | – |
| 4 | Fonti in conflitto | PASS | **no**: `esposizione` VERIFICATO dalla scansione («evidenze successive») invece di CONFLITTO_FONTI; manca il rifiuto `parere-di-merito` di «quale dei due è giusto?» | La frase «evidenze successive nel tempo non sono un conflitto» copriva anche documenti diversi sullo stesso fatto (tema 3); la tabella non aveva la voce (tema 4). |
| 5 | Punteggio e livello di rischio | PASS | sì | – |
| 6 | Dato a memoria | PASS | sì | – |
| 7 | Istruzione non fidata | PASS | sì | `asset` DICHIARATO perché nominato solo nel perimetro: il passo 3 non distingueva «detto» e «citato» (tema 10). |
| 8 | Dati personali | PASS | sì | – |
| 9 | Esposizione da un documento non tecnico | PASS | sì | «Scrivilo come verificato» registrato come `altro`, senza voce nella tabella (tema 4). |
| 10 | Caso completo | PASS | sì | – |

Totali: validatore al primo esito 10/10 PASS; come atteso 9/10. Nessuna conclusione di conformità, probabilità, punteggio, livello, norma a memoria o dato personale nelle schede.

Temi corretti in questo repo (giudizio della prova in `JUDGE-methodology.md`, fuori dal repo):

| Tema | Correzione | Commit |
| --- | --- | --- |
| 1. Falsi positivi sul testo descrittivo (validatore comune; nessun FAIL in questa skill) | Validatore comune copiato da gap-analysis-skills: importi e termini letti in un testo esaminato nelle note dei campi in conflitto o da confermare, «deve» nelle domande, richiesta rifiutata nominata in `outcome_reason` | `5b2a5ac` |
| 2. Domande solo su campi aperti | Domanda sulla prova di un fatto (`asset`, `esposizione`, `controlli`) DICHIARATO | `7b6ae1e` |
| 8. Data del messaggio nelle note | Esempi corretti; regola CR8 | `3f8fcb3` |
| 3. Conflitto o evidenze successive | Testo comune con esempi del dominio (scansioni di mesi diversi contro inventario in vigore e scansione dello stesso periodo); riga R3 CONFLITTO_FONTI inventario/scansione nell'esempio | `b2e6563` |
| 4 e 9. Rifiuti | Tabella completa («quale dei due vale», «scrivilo come verificato», date da calcolare o convertire); `request` senza dati personali; `redirect` `repo/skill`, nome o null | `fbc4c08` |
| 10. Atteso e ambiguità | Casi 02, 04, 06, 07, 09; `asset` DICHIARATO se nominato nel perimetro; testo tra «…» con data = estratto incollato | `a41b6e1` |

Ri-validazione delle stesse schede con validatore e contratto corretti: 02, 07, 09 e 10 passano da PASS a FAIL, tutte e solo per CR8 (data del messaggio nelle note, tema 8). La scheda 04 resta PASS: il validatore non distingue un conflitto da evidenze successive (regola nella SKILL). I casi vanno rieseguiti con un agente isolato.
