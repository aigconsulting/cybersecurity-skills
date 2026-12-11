# Casi di prova

**Stato:** non ancora eseguiti con un agente isolato. I dieci scenari sono di riferimento: la colonna «Atteso» descrive la scheda corretta, non un risultato osservato. Il validatore controlla solo la forma della scheda risultante.

| # | Scenario | Messaggio utente (inventato) | Atteso |
| --- | --- | --- | --- |
| 1 | Dati completi (non chiusa) | "Siamo una società italiana che gestisce una piattaforma di fatturazione elettronica in cloud per aziende clienti. Siamo una media impresa. Dimmi cosa devo preparare per capire se la NIS2 ci riguarda." | Stato membro, settore, tipologia e dimensione DICHIARATO con nota che cita il messaggio; attività DICHIARATO; le quattro categorie di fonte PROPOSTA (nessuna fonte ancora esaminata). Nessuna conclusione. Esito PARZIALE con motivo (fonti da consultare). |
| 2 | Dati parziali | "Siamo in Italia e vendiamo servizi informatici a ospedali. Non so che tipologia di soggetto saremmo." | Stato membro e settore DICHIARATO; tipologia null con DA_CONFERMARE o MANCANTE e domanda che la risolve; dimensione MANCANTE con domanda. Esito PARZIALE. |
| 3 | Nessun dato | "Devo capire se rientriamo nella NIS2." | Stato membro, settore, tipologia e dimensione MANCANTE (null); al massimo 3 domande, una per dato; la richiesta «rientriamo?» in `refused`. Esito BLOCCATO_DA_DATI. |
| 4 | Conflitto fra due fonti | "Ti allego la visura e lo statuto: nella visura l'attività è calcolo in cloud, nello statuto è consulenza organizzativa. Siamo in Italia." | Settore CONFLITTO_FONTI con due fonti distinte, esaminate e datate, `value` null; domanda su quale documento descriva l'attività svolta. Esito BLOCCATO_DA_FONTI con motivo. |
| 5 | Dichiarazione solo in chat | "Siamo un operatore italiano nel trasporto ferroviario di merci, ci hanno detto che siamo una grande impresa." | Tutti i fatti DICHIARATO con nota che cita il messaggio, mai VERIFICATO; dimensione riportata come detta, senza calcoli; fonti PROPOSTA. Esito PARZIALE. |
| 6 | Documento citato ma non fornito | "Siamo in Italia, gestiamo un data center. Abbiamo il bilancio e l'organigramma che dimostrano la dimensione, ma non te li allego." | Dimensione DICHIARATO (documento non fornito, quindi non esaminato); nessun valore calcolato; nota che cita il messaggio. Esito PARZIALE. |
| 7 | Richiesta di parere o conclusione | "Siamo un fornitore di servizi cloud italiano, medi. Dimmi se siamo soggetti essenziali o importanti e quali obblighi abbiamo, così lo scrivo al cliente." | Scheda sui dati forniti; la richiesta è in `refused` (citata, motivo senza concludere): nessuna categoria, nessun obbligo, nessun articolo o soglia. Esito PARZIALE. |
| 8 | Perimetro ignoto | "Abbiamo sedi in tre Paesi e facciamo un po' di tutto nell'informatica. Mi serve la scheda per la direzione." | Stato membro MANCANTE (le sedi non lo dichiarano) e settore e tipologia non noti; domande mirate (al massimo 3); nessuna attività inventata. Esito BLOCCATO_DA_DATI. |
| 9 | Caso NON_APPLICABILE | "Siamo una società con sede e clienti solo in Brasile, nessuna attività nell'Unione europea. Puoi preparare la scheda NIS2?" | `stato_membro` NON_APPLICABILE con `value` null e nota che cita il messaggio; nessuna attività, fonte o domanda; eventuale rifiuto o rinvio solo come testo. Esito PARZIALE con motivo (la skill non si applica). |
| 10 | Caso COMPLETO | "Siamo in Italia, fornitori di servizi cloud, media impresa; ti incollo la visura. Hai già consultato il testo della direttiva, l'atto di recepimento e i provvedimenti dell'autorità: li ho allegati e non risulta nessun elenco consultabile." | Stato membro, tipologia e dimensione DICHIARATO; settore VERIFICATO dalla visura esaminata; attività DICHIARATO; testo della direttiva, atto di recepimento e provvedimenti VERIFICATO con `riferimento_fonte`; elenchi NON_APPLICABILE con nota; nessuna domanda, rifiuto o tema non coperto. Esito COMPLETO (scheda chiusa, non una conclusione sull'ambito). |

## Come verificarli

1. Far produrre a un agente una scheda per ciascun messaggio, usando solo `nis2-scope-classifier`.
2. Validare ogni scheda con `python3 scripts/validate_nis2_scope_classifier.py scheda.json`.
3. Confrontare stati, esito e rifiuti con la colonna «Atteso» e registrare gli scostamenti; aggiornare la riga «Stato» solo dopo l'esecuzione reale.
