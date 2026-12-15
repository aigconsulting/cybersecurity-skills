#!/usr/bin/env python3
"""Validatore della scheda di lavoro di nis2-incident-notification (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_nis2_incident_notification.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata; DICHIARATO con
riferimento; CONFLITTO_FONTI con due fonti distinte), cronologia in ordine, termini SOLO letti da una
fonte esaminata (VERIFICATO, con fonte_id esistente) o dichiarati dall'utente (mai calcolati: la scheda
non ha campi di scadenza), significatività solo dichiarata, rinvio testuale a GDPR-skills/gdpr-breach
se sono coinvolti dati personali, esito determinato dalle regole, assenza di qualificazioni,
conclusioni, pareri, norme, importi e termini a memoria; le domande sono da min(3, dati essenziali aperti) a 3 (una sull'id di un
evento di rilevamento aperto vale come domanda su `cronologia`) e `resolves` indica un dato aperto, mai una voce PROPOSTA. Un termine o il nome di una fase riferiti
dall'utente sono DICHIARATO solo se dati come letti in un documento che nomina (altrimenti
DA_CONFERMARE, senza testo); i giorni relativi («lunedì scorso», «probabilmente sabato») non si
convertono in date; le etichette di fase proposte dalla skill sono un elenco neutro chiuso. NON qualifica l'incidente, NON valuta la
conformità e NON verifica che fonti, termini o fatti esistano o dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "nis2-incident-notification"
GDPR_BREACH = "GDPR-skills/gdpr-breach"
RINVII = {GDPR_BREACH, "nis2-scope-classifier", "nis2-security-measures"}
CATEGORIE = {"testo_direttiva", "atto_recepimento", "istruzioni_autorita"}
ESSENZIALI_FONTI = ("atto_recepimento", "istruzioni_autorita")
# comunicazione: inviata dal soggetto (destinatario_id); comunicazione_ricevuta: in entrata, dall'autorità o da terzi (senza destinatario_id)
EVENTI = {"rilevamento", "valutazione", "comunicazione", "comunicazione_ricevuta", "contenimento", "ripristino", "altro"}
DEST_CATEGORIE = {"autorita_competente", "csirt", "altri_soggetti"}
EVID_CATEGORIE = {"registro_eventi", "comunicazioni", "valutazioni", "decisioni", "rapporti_tecnici", "altro"}
ORIGINI = {"fonte", "dichiarato_utente", "proposto"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro",
            "significativita_dichiarata", "dati_personali_coinvolti", "cronologia", "destinatari", "fasi",
            "termini", "evidenze", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused_requests"}
LISTS = ("cronologia", "destinatari", "fasi", "termini", "evidenze", "fonti_da_consultare", "questions",
         "rinvii", "not_covered", "refused_requests")
OPERATIONAL = ("cronologia", "destinatari", "fasi", "termini", "evidenze", "fonti_da_consultare", "questions")
FACT_KEYS = vc.META | {"value"}
FACT_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
CRON_KEYS = {"id", "evento", "descrizione", "data_ora", "destinatario_id"} | vc.META
CRON_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
DERIVED = {"origine", "fonte_id", "riferimento_fonte", "status", "note"}
DEST_KEYS = {"id", "categoria", "descrizione"} | DERIVED
DEST_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}
FASE_KEYS = {"id", "nome", "contenuto"} | DERIVED
CONT_KEYS = {"id", "elemento"} | DERIVED
FASE_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE"}
TERM_KEYS = {"id", "fase_id", "descrizione", "termine_testo", "decorrenza_testo"} | DERIVED
TERM_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}
EVID_KEYS = {"id", "categoria", "descrizione", "origine", "fornito"} | vc.META
EVID_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}

# Etichette di lavoro ammesse per le fasi PROPOSTA (neutre: i nomi veri si leggono nelle istruzioni dell'autorità).
FASE_LABELS = {"prima comunicazione", "comunicazione intermedia", "comunicazione finale"}
# Dichiarato dall'utente: «letto in un documento che nomina» oppure ricordato (quindi da confermare).
READ_VERB_RE = re.compile(r"\b(letto|letta|letti|lette|riportat\w+|scritt\w+|indicat\w+|previst\w+|contenut\w+)\b", re.I)
DOC_NOUN_RE = re.compile(r"\b(documento|pec|e-?mail|istruzion\w+|circolare|comunicazione|provvediment\w+|lettera|modulo|verbale|portale|atto)\b", re.I)
MEMORY_RE = re.compile(r"\b(a memoria|mi pare|mi sembra|se ricordo|ricordo|ricordat\w+|credo|forse|probabilmente|dovrebbe|pare che|"
                       r"non ricordo|per telefono|al telefono|a voce|sentito dire)\b", re.I)
UNCERTAIN_RE = re.compile(r"\b(probabilmente|forse|mi pare|mi sembra|credo|non so con certezza|non so|non ricordo|non lo ricordo|non ricordat\w*|"
                          r"non (?:è|e'|sono) ricordat\w*|non (?:è|e'|sono) not[oaie]|incert\w*)\b", re.I)
WEEKDAY = r"(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)"
RELATIVE_RE = re.compile(rf"\b(?:{WEEKDAY}(?!\s+\d)|scors[oa]|prossim[oa]|ieri|l'altro ieri|domani|stamattin\w+|stanotte|stasera)\b", re.I)
EXPLICIT_DATE_RE = re.compile(r"\b\d{1,2}\s+(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b"
                              r"|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", re.I)
CITATION_DATE_RE = re.compile(r"\bdel\s+\d{4}-\d{2}-\d{2}\b")
# Espressioni di data o ora: l'incertezza («forse», «probabilmente») conta solo nella proposizione che ne contiene una.
MONTHS = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)"
DATE_HINT_RE = re.compile(rf"\b\d{{1,2}}[:.]\d{{2}}\b|\balle\s+\d|\b{MONTHS}\b|\b{WEEKDAY}\b|\b\d{{4}}(?:-\d{{2}})?\b|\b\d{{1,2}}/\d{{1,2}}\b"
                          r"|\b(?:giorno|giorni|data|ora|orario|orari|notte|mattin\w*|pomeriggio|sera|ieri|oggi|stanotte|stamattin\w*|stasera)\b", re.I)
CLAUSE_SPLIT_RE = re.compile(r"[;,]|\.(?!\d)|\s(?:ma|però|mentre)\s", re.I)


def uncertain_date(text):
    """True se una proposizione contiene insieme un'espressione di data o ora e una parola di incertezza:
    «rilevato forse sabato» sì, «il 7 dicembre alle 10; causa forse un attacco» no (l'incertezza riguarda la causa)."""
    return any(UNCERTAIN_RE.search(c) and DATE_HINT_RE.search(c) for c in CLAUSE_SPLIT_RE.split(text))
# Documento ancora da produrre o in raccolta: PROPOSTA, non DICHIARATO (che è il documento esistente non ricevuto).
TO_PRODUCE_RE = re.compile(r"\b(?:lo|la|li|le|l')\s*(?:raccolgo|raccogliamo|preparo|prepariamo|redigo|redigiamo|scrivo|scriviamo|produco|produciamo|faccio|facciamo)\b"
                           r"|\bin\s+(?:raccolta|preparazione|redazione|corso\s+di\s+redazione)\b|\bda\s+(?:produrre|redigere|preparare|raccogliere)\b"
                           r"|\bnon\s+ancora\s+(?:redatt\w+|prodott\w+|pronto|pronta|esistent\w+)", re.I)
BUDGET_RE = re.compile(r"\b(budget|bilancio|approvazion\w+|finanziament\w+|cda|consiglio di amministrazione)\b", re.I)

# Qualificazione dell'incidente, obblighi e tempestività: mai prodotte dalla skill.
EXTRA_KEY_PARTS = ("qualificaz", "gravit", "severit", "notificabil", "notifica_dovuta", "e_significativ",
                   "incidente_significativ", "tempestiv", "ritardo", "scadenza", "data_limite", "scade")
EXTRA_ASSERTIVE = [
    r"\b(è|risulta|sarebbe|appare|va considerat\w+|si qualifica|qualifichiamo)\s+(come\s+)?(un\s+)?(incident\w+\s+|evento\s+)?(non\s+)?significativ\w*",
    r"\b(incident\w+|evento)\s+(è\s+|risulta\s+|sarebbe\s+)?(non\s+)?significativ\w+",
    r"\bnotifica\s+(è\s+|risulta\s+)?(obbligatori\w+|dovuta|non dovuta|necessaria|non necessaria)\b",
    r"\b(è|risulta|sarebbe)\s+(non\s+)?(obbligatori\w+|dovut\w+)\b",
    r"\b(deve|devono|dovete|va)\s+(essere\s+)?notificat\w+|\bda\s+notificare\s+(entro|subito|immediatamente)",
    r"\b(scade|scadr[àa]|scaduto|scadono)\b|\bscadenza\s+(è|sarà|il|al|del)\b",
    r"\bentro\s+(il|le|l'|i)\s*\d",
    r"\b(in\s+ritardo|fuori\s+termine|nei\s+termini|entro\s+i\s+termini|tempestiv\w+)\b",
]


def check_declared_read(it, lab, errs):
    """DICHIARATO riferito dall'utente: solo se dato come letto in un documento che nomina; altrimenti DA_CONFERMARE."""
    if it.get("status") != "DICHIARATO" or not isinstance(it.get("note"), str):
        return
    n = it["note"]
    if MEMORY_RE.search(n):
        errs.append(f"{lab}: riferito a memoria, a voce o per telefono: non è DICHIARATO; usare DA_CONFERMARE con testo null "
                    "(DICHIARATO solo se l'utente lo dà come letto in un documento che nomina)")
    elif not (READ_VERB_RE.search(n) and DOC_NOUN_RE.search(n)):
        errs.append(f"{lab}: DICHIARATO richiede una nota che dica che l'utente lo dà come letto in un documento che nomina "
                    "(per esempio la PEC o la lettera dell'autorità, anche se non fornita); altrimenti DA_CONFERMARE")


def validate(doc):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]

    # --- fatti dichiarati ---
    facts = {}
    for k in ("stato_membro", "significativita_dichiarata", "dati_personali_coinvolti"):
        o = doc[k]
        if not vc.keys_exact(o, FACT_KEYS, k, errs):
            return errs
        facts[k] = o
        v = o.get("value")
        allowed = FACT_STATUSES | ({"NON_APPLICABILE"} if k == "stato_membro" else set())
        if k == "stato_membro":
            if v is not None and vc.is_placeholder(v):
                errs.append(f"{k}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")
        elif v is not None and not isinstance(v, bool):
            errs.append(f"{k}: value deve essere true, false o null (come dichiarato; la skill non lo stabilisce)")
        vc.check_meta(o, k, errs, allowed, v is not None)
        if (k == "significativita_dichiarata" and o.get("status") == "DICHIARATO" and isinstance(o.get("note"), str)
                and BUDGET_RE.search(o["note"])):
            errs.append(f"{k}: dichiarata «per il budget» o per un'approvazione: non è la dichiarazione del soggetto di aver riconosciuto l'incidente; DA_CONFERMARE con value null")
        if o.get("status") == "NON_APPLICABILE" and v is not None:
            errs.append(f"{k}: NON_APPLICABILE richiede value null (nota che cita il messaggio)")

    # --- fonti ---
    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = {}
    for f in doc["fonti_da_consultare"]:
        if isinstance(f, dict):
            cats.setdefault(f.get("categoria"), []).append(f.get("status"))

    # --- destinatari ---
    dest_ids = set()
    for i, d in enumerate(doc["destinatari"], 1):
        lab = f"destinatario {i}"
        if not vc.keys_exact(d, DEST_KEYS, lab, errs):
            continue
        if d.get("categoria") not in DEST_CATEGORIE:
            errs.append(f"{lab}: categoria '{d.get('categoria')}' non ammessa (ammesse: {', '.join(sorted(DEST_CATEGORIE))})")
        if vc.is_placeholder(d.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (categoria di destinatario, come indicata dalla fonte o dall'utente)")
        vc.check_derived(d, lab, errs, by_id, DEST_STATUSES, ORIGINI)
    dest_ids = vc.unique_ids(doc["destinatari"], "destinatari", errs)

    # --- cronologia ---
    previous = None  # (istante, con ora): data e ora si confrontano solo alla precisione comune
    for i, c in enumerate(doc["cronologia"], 1):
        lab = f"evento {i}"
        if not vc.keys_exact(c, CRON_KEYS, lab, errs):
            continue
        if c.get("evento") not in EVENTI:
            errs.append(f"{lab}: evento '{c.get('evento')}' non ammesso (ammessi: {', '.join(sorted(EVENTI))})")
        if vc.is_placeholder(c.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa è accaduto o è stato comunicato)")
        vc.opt_date(c.get("data_ora"), f"{lab}: data_ora", errs, partial=True)
        vc.check_meta(c, lab, errs, CRON_STATUSES, c.get("data_ora") is not None,
                      null_hint=" (una data parziale incerta, per esempio il solo mese, non va in data_ora: la nota la riporta con le parole "
                                "dell'utente, senza giorno né ora; data_ora resta null)")
        if c.get("status") in ("VERIFICATO", "DICHIARATO"):
            txt = CITATION_DATE_RE.sub("", f"{c.get('descrizione') or ''} {c.get('note') or ''}")
            if uncertain_date(txt):
                errs.append(f"{lab}: giorno o ora incerti («probabilmente», «forse», «non so con certezza»): DA_CONFERMARE con data_ora null, non una data")
            elif RELATIVE_RE.search(txt) and not EXPLICIT_DATE_RE.search(txt):
                errs.append(f"{lab}: giorno relativo («lunedì scorso», «ieri», «sabato») senza data esplicita nel messaggio: non si converte in data, DA_CONFERMARE con data_ora null")
        dest = c.get("destinatario_id")
        if dest is not None:
            if c.get("evento") != "comunicazione":
                errs.append(f"{lab}: destinatario_id solo per gli eventi di tipo comunicazione")
            if dest not in dest_ids:
                errs.append(f"{lab}: destinatario_id '{dest}' non è l'id di un destinatario")
        ok, when = vc.parse_when(c.get("data_ora"), partial=True)
        if ok and when is not None:
            cur = (when, "T" in c["data_ora"])
            if previous is not None:
                exact = cur[1] and previous[1]
                if (when < previous[0]) if exact else (when.date() < previous[0].date()):
                    errs.append(f"{lab}: la cronologia deve essere in ordine (evento precedente a quello che lo precede)")
            if previous is None or when >= previous[0]:
                previous = cur
    vc.unique_ids(doc["cronologia"], "cronologia", errs)

    # --- fasi e contenuto minimo ---
    fase_ids, cont_ids = set(), []
    for i, f in enumerate(doc["fasi"], 1):
        lab = f"fase {i}"
        if not vc.keys_exact(f, FASE_KEYS, lab, errs):
            continue
        if vc.is_placeholder(f.get("nome")):
            errs.append(f"{lab}: nome reale richiesto (come compare nella fonte, oppure etichetta di lavoro)")
        vc.check_derived(f, lab, errs, by_id, FASE_STATUSES, ORIGINI)
        check_declared_read(f, lab, errs)
        if f.get("origine") == "proposto" and isinstance(f.get("nome"), str):
            if f["nome"].strip().casefold() not in FASE_LABELS:
                errs.append(f"{lab}: etichetta di fase proposta '{f['nome']}' non ammessa: le etichette di lavoro sono "
                            + ", ".join(sorted(FASE_LABELS)) + " (i nomi veri si leggono nelle istruzioni dell'autorità)")
            if not (isinstance(f.get("note"), str) and re.search(r"etichett\w+\s+di\s+lavoro", f["note"], re.I)):
                errs.append(f"{lab}: una fase proposta dichiara nella nota di essere un'etichetta di lavoro")
        if not isinstance(f.get("contenuto"), list):
            errs.append(f"{lab}: contenuto deve essere un elenco")
            continue
        for j, e in enumerate(f["contenuto"], 1):
            elab = f"{lab}, elemento {j}"
            if not vc.keys_exact(e, CONT_KEYS, elab, errs):
                continue
            if vc.is_placeholder(e.get("elemento")):
                errs.append(f"{elab}: elemento reale richiesto (contenuto minimo della comunicazione)")
            vc.check_derived(e, elab, errs, by_id, FASE_STATUSES, ORIGINI)
            cont_ids.append(e)
            if f.get("status") != "VERIFICATO" and e.get("status") == "VERIFICATO":
                errs.append(f"{elab}: elemento VERIFICATO in una fase senza stato VERIFICATO: la fase si legge dalla fonte esaminata")
    fase_ids = vc.unique_ids(doc["fasi"], "fasi", errs)
    vc.unique_ids(cont_ids, "contenuto delle fasi", errs)

    # --- termini: solo letti o dichiarati, mai calcolati ---
    for i, t in enumerate(doc["termini"], 1):
        lab = f"termine {i}"
        if not vc.keys_exact(t, TERM_KEYS, lab, errs):
            continue
        if vc.is_placeholder(t.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta")
        if t.get("fase_id") is not None and t["fase_id"] not in fase_ids:
            errs.append(f"{lab}: fase_id '{t['fase_id']}' non è l'id di una fase")
        for k in ("termine_testo", "decorrenza_testo"):
            vc.opt_text(t.get(k), f"{lab}: {k}", errs)
        vc.check_derived(t, lab, errs, by_id, TERM_STATUSES, {"fonte", "dichiarato_utente"})
        check_declared_read(t, lab, errs)
        st, has = t.get("status"), t.get("termine_testo") is not None
        if st in ("VERIFICATO", "DICHIARATO") and not has:
            errs.append(f"{lab}: {st} richiede termine_testo (come letto nella fonte o come dichiarato)")
        if st not in ("VERIFICATO", "DICHIARATO") and (has or t.get("decorrenza_testo") is not None):
            errs.append(f"{lab}: termine e decorrenza solo con VERIFICATO (letti da una fonte esaminata) o DICHIARATO; mai calcolati o ricordati a memoria")
        if st == "NON_APPLICABILE" and t.get("origine") != "dichiarato_utente":
            errs.append(f"{lab}: NON_APPLICABILE richiede origine 'dichiarato_utente' con nota")
    vc.unique_ids(doc["termini"], "termini", errs)

    # --- evidenze da conservare ---
    for i, e in enumerate(doc["evidenze"], 1):
        lab = f"evidenza {i}"
        if not vc.keys_exact(e, EVID_KEYS, lab, errs):
            continue
        if e.get("categoria") not in EVID_CATEGORIE:
            errs.append(f"{lab}: categoria '{e.get('categoria')}' non ammessa (ammesse: {', '.join(sorted(EVID_CATEGORIE))})")
        if vc.is_placeholder(e.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (descrizione del documento, non il suo contenuto)")
        og, st = e.get("origine"), e.get("status")
        if og not in {"dichiarato_utente", "proposto"}:
            errs.append(f"{lab}: origine '{og}' non ammessa (ammesse: dichiarato_utente, proposto)")
        if not isinstance(e.get("fornito"), bool):
            errs.append(f"{lab}: fornito deve essere true o false")
        vc.check_meta(e, lab, errs, EVID_STATUSES, True, value_needs_value=False)
        if og == "proposto" and st not in ("PROPOSTA", "NON_APPLICABILE"):
            errs.append(f"{lab}: un'evidenza 'proposto' è solo PROPOSTA (da riscontrare con l'utente e con la fonte)")
        if st == "PROPOSTA" and og == "dichiarato_utente" and e.get("note") is None:
            errs.append(f"{lab}: PROPOSTA annunciata dall'utente (documento ancora da produrre) richiede una nota che citi il messaggio")
        if st == "DICHIARATO" and e.get("fornito") is False and TO_PRODUCE_RE.search(f"{e.get('descrizione') or ''} {e.get('note') or ''}"):
            errs.append(f"{lab}: documento ancora da produrre o in raccolta («lo raccolgo», «lo preparo»): è PROPOSTA "
                        "(DICHIARATO con fornito false è il documento esistente annunciato e non ricevuto)")
        if e.get("fornito") is True and st in ("DICHIARATO", "MANCANTE", "PROPOSTA"):
            errs.append(f"{lab}: fornito true ma stato {st}: un documento fornito si esamina (VERIFICATO, DA_CONFERMARE o NON_VERIFICABILE)")
        if e.get("fornito") is False and (st == "VERIFICATO" or e.get("examined") is True):
            errs.append(f"{lab}: documento non fornito: non può essere esaminato né VERIFICATO")
    vc.unique_ids(doc["evidenze"], "evidenze", errs)

    # --- domande, rinvii ---
    cr = [c for c in doc["cronologia"] if isinstance(c, dict)]
    cron_known = any(c.get("evento") == "rilevamento" and c.get("status") in vc.KNOWN for c in cr)
    # Un rilevamento in CONFLITTO_FONTI fra due documenti esaminati rende noto il perimetro: esito PARZIALE,
    # con domanda su quale documento fa fede (la cronologia resta un dato essenziale aperto).
    cron_conflict = any(c.get("evento") == "rilevamento" and c.get("status") == "CONFLITTO_FONTI" for c in cr)
    targets = {"stato_membro": facts["stato_membro"].get("status"),
               "significativita_dichiarata": facts["significativita_dichiarata"].get("status"),
               "dati_personali_coinvolti": facts["dati_personali_coinvolti"].get("status"),
               "cronologia": "DICHIARATO" if cron_known else ("CONFLITTO_FONTI" if cron_conflict else "MANCANTE")}
    for coll in ("cronologia", "destinatari", "fasi", "termini", "evidenze", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                st_it = it.get("status")
                # documento esistente annunciato e non ricevuto: il suo testo manca, si può chiedere di incollarlo
                if coll == "evidenze" and st_it == "DICHIARATO" and it.get("fornito") is False:
                    st_it = "MANCANTE"
                targets.setdefault(it["id"], st_it)
    st = {k: facts[k].get("status") for k in facts}
    na_state = st["stato_membro"] == "NON_APPLICABILE"
    aliases = {c["id"]: "cronologia" for c in cr if c.get("evento") == "rilevamento" and isinstance(c.get("id"), str)}
    vc.check_questions(doc["questions"], targets,
                       [] if na_state else ["stato_membro", "cronologia", "significativita_dichiarata"], errs, aliases=aliases)
    vc.check_aux(doc, RINVII, SELF, errs)
    vc.check_state_names(facts["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)] +
                         [(f"destinatario {i}: descrizione", d.get("descrizione")) for i, d in enumerate(doc["destinatari"], 1) if isinstance(d, dict)],
                         errs)
    if facts["dati_personali_coinvolti"].get("value") is True and facts["stato_membro"].get("status") != "NON_APPLICABILE" and not any(
            isinstance(r, dict) and r.get("skill") == GDPR_BREACH for r in doc["rinvii"]):
        errs.append(f"rinvii: con dati personali coinvolti serve il rinvio testuale a {GDPR_BREACH} (violazione dei dati personali)")

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara che l'incidente non riguarda l'Unione)" if na_state else None
    blocked_data = None
    if st["stato_membro"] in unknown:
        blocked_data = "Stato membro non noto: non si sa quale atto di recepimento e quale autorità consultare"
    elif not cron_known and not cron_conflict:
        blocked_data = ("nessun fatto sull'incidente (rilevamento) dichiarato, verificato o in conflitto fra due documenti esaminati: "
                        "soggetto dell'incidente ignoto")
    stuck_what = ([k for k in ("stato_membro",) if st[k] in stuck] +
                  [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))])
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    ds = [d for d in doc["destinatari"] if isinstance(d, dict)]
    fs = [f for f in doc["fasi"] if isinstance(f, dict)]
    ts = [t for t in doc["termini"] if isinstance(t, dict)]
    ev = [e for e in doc["evidenze"] if isinstance(e, dict)]
    blockers = []
    if st["stato_membro"] not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if st["significativita_dichiarata"] not in vc.KNOWN or facts["significativita_dichiarata"].get("value") is not True:
        blockers.append("significatività non dichiarata dall'utente come riconosciuta dal soggetto")
    if st["dati_personali_coinvolti"] not in vc.KNOWN:
        blockers.append("coinvolgimento di dati personali non noto")
    if any(c.get("status") not in vc.KNOWN for c in cr):
        blockers.append("eventi della cronologia mancanti, da confermare o in conflitto")
    if not any(d.get("status") == "VERIFICATO" for d in ds) or any(d.get("status") in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE") for d in ds):
        blockers.append("destinatari non letti da fonte esaminata o ancora aperti")
    if (not any(f.get("status") == "VERIFICATO" for f in fs) or any(f.get("status") not in ("VERIFICATO", "PROPOSTA") for f in fs)
            or any(e.get("status") not in ("VERIFICATO", "PROPOSTA") for f in fs for e in f["contenuto"] if isinstance(e, dict))):
        blockers.append("fasi o contenuto minimo non letti da fonte esaminata")
    for f in fs:
        if f.get("status") == "VERIFICATO" and not any(
                t.get("fase_id") == f.get("id") and t.get("status") in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE") for t in ts):
            blockers.append("fase senza termine letto, dichiarato o non applicabile")
            break
    if any(t.get("status") in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE") for t in ts):
        blockers.append("termini ancora aperti")
    if not any(e.get("status") == "VERIFICATO" for e in ev) or any(e.get("status") not in ("VERIFICATO", "PROPOSTA", "NON_APPLICABILE") for e in ev):
        blockers.append("evidenze assenti, non fornite (DICHIARATO con fornito false) o mancanti")
    for c in sorted(CATEGORIE):
        if not cats.get(c) or any(s not in ("VERIFICATO", "NON_APPLICABILE") for s in cats[c]):
            blockers.append(f"fonti '{c}' non esaminate")
            break
    if "VERIFICATO" not in cats.get("atto_recepimento", []):
        blockers.append("nessuna fonte 'atto_recepimento' esaminata")
    if doc["questions"] or doc["refused_requests"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        missing = sorted(CATEGORIE - set(cats))
        if missing:
            errs.append("fonti_da_consultare: la scheda operativa elenca tutte le categorie (mancano: " + ", ".join(missing) + ")")
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_nis2_incident_notification.py", validate))
