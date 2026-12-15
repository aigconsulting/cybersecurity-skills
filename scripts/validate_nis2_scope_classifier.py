#!/usr/bin/env python3
"""Validatore della scheda di lavoro di nis2-scope-classifier (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_nis2_scope_classifier.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata; DICHIARATO con
riferimento; CONFLITTO_FONTI con due fonti distinte), fonti da consultare per CATEGORIA, dimensione
solo dichiarata (mai calcolata), esito determinato dalle regole, assenza di conclusioni sull'ambito,
sulla categoria di soggetto, di norme, soglie, importi e termini citati a memoria, di cifre sulla
dimensione e di dati personali di persone fisiche. Con Stato membro non dichiarato come Italia le fonti
restano per categoria, senza nominare fonti o autorità italiane. Le domande sono da min(3, dati essenziali aperti) a 3 e `resolves` indica
un dato aperto (nome del campo o id), mai una voce PROPOSTA. NON valuta se il
soggetto rientri nella direttiva e NON verifica che le fonti esistano o dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "nis2-scope-classifier"
RINVII = {"nis2-incident-notification", "nis2-security-measures", "GDPR-skills/gdpr-scope-roles"}
CATEGORIE = {"testo_direttiva", "atto_recepimento", "provvedimenti_autorita", "elenchi_ufficiali"}
ESSENZIALI_FONTI = ("testo_direttiva", "atto_recepimento")
FATTI = ("stato_membro", "settore", "tipologia_soggetto", "dimensione")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "settore",
            "tipologia_soggetto", "dimensione", "attivita", "fonti_da_consultare", "questions", "rinvii",
            "not_covered", "refused_requests"}
LISTS = ("attivita", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused_requests")
FACT_KEYS = vc.META | {"value"}
ATT_KEYS = {"id", "descrizione"} | vc.META
FACT_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
ATT_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}

# Conclusioni sull'ambito o sulla categoria del soggetto: mai prodotte dalla skill.
QUESTION_TAG_RE = re.compile(r"\b(vero|giusto|corretto|esatto|no|confermi|confermate)\s*\?", re.I)
EXTRA_KEY_PARTS = ("categoria_nis", "esito_ambito", "rientra", "essenzial", "important", "in_ambito", "fuori_ambito", "applicabil", "esclus")
EXTRA_ASSERTIVE = [
    r"\b(è|siete|sei|sono|risulta|risulterebbe|sarebbe|rientr\w+|ricad\w+)\s+(un\s+|una\s+)?(soggett\w+|ent\w+)\s+(essenzial|important)\w*",
    r"\b(rientr\w+|ricad\w+)\s+(nell|nel|in|tra|fra|negli|nella)\b",
    r"\b(fuori|esclus\w+|esent\w+)\s+(dall'|dal|da|dalla)\s*(ambito|campo|nis2|direttiva)",
    r"\b(è|siete|sei|sono|risulta|non è|non siete)\s+(non\s+)?soggett\w+\s+(alla|a)\b",
    r"\b(in ambito|fuori ambito)\s+nis2\b|\bnis2\s+si\s+applica\b|\bnon\s+si\s+applica\b",
    r"\b(la\s+)?(dimensione|taglia)\s+(è|risulta)\s+(grande|media|piccola|micro)\b",
]


def validate(doc):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]

    facts = {}
    for k in FATTI:
        o = doc[k]
        if not vc.keys_exact(o, FACT_KEYS, k, errs):
            return errs
        facts[k] = o
        allowed = FACT_STATUSES | ({"NON_APPLICABILE"} if k == "stato_membro" else set())
        v = o.get("value")
        if v is not None and vc.is_placeholder(v):
            errs.append(f"{k}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")
        vc.check_meta(o, k, errs, allowed, v is not None)
        if o.get("status") == "NON_APPLICABILE" and v is not None:
            errs.append(f"{k}: NON_APPLICABILE richiede value null (nota che cita il messaggio)")
    dim = facts["dimensione"].get("value")
    if isinstance(dim, str) and re.search(r"\d", dim):
        errs.append("dimensione: value è la categoria dichiarata dall'utente, senza cifre: la skill non calcola né confronta la dimensione")
    dnote = facts["dimensione"].get("note")
    if isinstance(dnote, str) and re.search(r"\d", re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", dnote)):
        errs.append("dimensione: note senza cifre (la scheda non contiene numeri di dipendenti, fatturato o bilancio: se l'utente dà cifre senza categoria, "
                    "la dimensione è MANCANTE e si chiede la categoria dichiarata)")

    # settore e tipologia: le parole dell'utente sul campo in cui opera valgono come settore
    if (facts["stato_membro"].get("status") != "NON_APPLICABILE" and facts["settore"].get("status") == "MANCANTE"
            and facts["tipologia_soggetto"].get("status") in vc.KNOWN):
        errs.append("settore: MANCANTE con tipologia_soggetto nota: le parole con cui l'utente descrive il campo in cui opera valgono come "
                    "settore DICHIARATO (se descrive un solo elemento, lo stesso testo va in settore e in tipologia_soggetto)")
    # dimensione posta come domanda («siamo medi, vero?»): non è dichiarata
    if facts["dimensione"].get("status") in vc.KNOWN and (
            (isinstance(dim, str) and "?" in dim)
            or (isinstance(dnote, str) and QUESTION_TAG_RE.search(dnote))):
        errs.append("dimensione: una categoria posta come domanda («siamo medi, vero?») non è dichiarata: MANCANTE, domanda sulla "
                    "categoria e richiesta di conferma in refused_requests")

    # attività dichiarate
    for i, a in enumerate(doc["attivita"], 1):
        lab = f"attività {i}"
        if not vc.keys_exact(a, ATT_KEYS, lab, errs):
            continue
        if vc.is_placeholder(a.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (parole dell'utente)")
        vc.check_meta(a, lab, errs, ATT_STATUSES, True, value_needs_value=False)
    vc.unique_ids(doc["attivita"], "attivita", errs)

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = {}
    for f in doc["fonti_da_consultare"]:
        if isinstance(f, dict):
            cats.setdefault(f.get("categoria"), []).append(f.get("status"))

    # domande
    att_known = any(isinstance(a, dict) and a.get("status") in vc.KNOWN for a in doc["attivita"])
    targets = {k: facts[k].get("status") for k in FATTI}
    targets["attivita"] = "DICHIARATO" if att_known else "MANCANTE"
    for coll in ("attivita", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    na_state = facts["stato_membro"].get("status") == "NON_APPLICABILE"
    aliases = {a["id"]: "attivita" for a in doc["attivita"] if isinstance(a, dict) and isinstance(a.get("id"), str)}
    vc.check_questions(doc["questions"], targets, [] if na_state else list(FATTI) + ["attivita"], errs, aliases=aliases)
    vc.check_aux(doc, RINVII, SELF, errs)
    vc.check_state_names(facts["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)],
                         errs)

    # esito
    st = {k: facts[k].get("status") for k in FATTI}
    unknown = {"MANCANTE", "DA_CONFERMARE"}
    stuck = {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if st["stato_membro"] == "NON_APPLICABILE" else None
    blocked_data = None
    if st["stato_membro"] in unknown:
        blocked_data = "Stato membro non noto: non si sa quale atto di recepimento consultare"
    elif st["settore"] in unknown and st["tipologia_soggetto"] in unknown:
        blocked_data = "settore e tipologia di soggetto non noti: soggetto ignoto"
    stuck_facts = [k for k in ("stato_membro", "settore", "tipologia_soggetto") if st[k] in stuck]
    stuck_fonti = [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = None
    if stuck_facts or stuck_fonti:
        blocked_fonti = "dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_facts + stuck_fonti) + ")"
    blockers = []
    if any(st[k] not in vc.KNOWN for k in FATTI):
        blockers.append("stato membro, settore, tipologia di soggetto o dimensione non noti")
    if not att_known or any(isinstance(a, dict) and a.get("status") in vc.OPEN for a in doc["attivita"]):
        blockers.append("attività assenti o da confermare")
    for c in sorted(CATEGORIE):
        ss = cats.get(c, [])
        if not ss or any(s not in ("VERIFICATO", "NON_APPLICABILE") for s in ss):
            blockers.append(f"fonti '{c}' non esaminate")
            break
    for c in ESSENZIALI_FONTI:
        if "VERIFICATO" not in cats.get(c, []):
            blockers.append(f"nessuna fonte '{c}' esaminata")
            break
    if doc["questions"] or doc["refused_requests"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        missing = sorted(CATEGORIE - set(cats))
        if missing:
            errs.append("fonti_da_consultare: la scheda operativa elenca tutte le categorie (mancano: " + ", ".join(missing) + ")")
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=("attivita", "fonti_da_consultare", "questions"), doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_nis2_scope_classifier.py", validate))
