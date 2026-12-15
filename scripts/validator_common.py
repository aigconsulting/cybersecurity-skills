#!/usr/bin/env python3
"""Regole comuni dei validatori delle schede di lavoro (solo libreria standard).

Non è un comando: è importato da validate_nis2_*.py. Raccoglie il vocabolario skills-core 0.4.0
(stati ed esiti), il rifiuto dei segnaposto (solo sul valore INTERO del campo), la coerenza fra
stato ed evidenza (VERIFICATO solo con fonte esaminata e datata; DICHIARATO con riferimento;
CONFLITTO_FONTI con almeno due fonti documentali distinte), il controllo dei riferimenti a
`fonti_da_consultare`, le domande (da min(3, dati essenziali aperti) a 3, una per dato aperto, anche sull'id di una voce che compone un essenziale; `resolves`
solo un dato aperto, mai una voce PROPOSTA; al massimo 3), rinvii, temi non coperti e richieste rifiutate
(`refused_requests[]` {request, category, reason, redirect}, escluse dalla scansione dei divieti) e
il rifiuto di campi e formule di conclusione, parere, punteggio, importo, soglia, norma o termine
citati a memoria, il rifiuto di dati personali di persone fisiche (email, telefono, codice fiscale),
la data della fonte (completa per VERIFICATO; parziale solo con DA_CONFERMARE), il rifiuto di VERIFICATO
fondato solo su intestazione, indice o sommario, la priorità della domanda sullo Stato membro e il
rifiuto di nomi di fonti italiane quando lo Stato membro non è l'Italia. NON valuta la correttezza giuridica o tecnica e NON verifica che le fonti
esistano o dicano quanto riportato.
"""
import datetime, re

STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
OPEN = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE"}
ASKABLE = OPEN | {"CONFLITTO_FONTI"}  # dati su cui ha senso una domanda all'utente
MAX_QUESTIONS = 3
KNOWN = ("VERIFICATO", "DICHIARATO")

# Segnaposto: rifiutato il valore INTERO (senza spazi, punteggiatura, maiuscole).
PLACEHOLDERS = {"nd", "na", "nonindicato", "nonindicata", "nonindicati", "nonindicate", "nonspecificato",
                "nonspecificata", "ignoto", "ignota", "unknown", "tbd", "tba", "todo", "dadefinire",
                "dacompilare", "xxx", "loremipsum", "null", "none", "nessuno", "boh", "nonnoto", "nonnota"}

META = {"status", "note", "examined", "source_ref", "data_fonte", "fonti"}
FONTE_KEYS = {"source_ref", "examined", "data_fonte", "riportato"}
QUESTION_KEYS = {"id", "text", "resolves"}
# Testo LETTO da una fonte esaminata: qui sono ammessi riferimenti, termini e norme come compaiono.
SOURCE_TEXT_KEYS = {"source_ref", "riferimento_fonte", "termine_testo", "decorrenza_testo", "riportato"}

FORBIDDEN_KEY_PARTS = ("conform", "certific", "parere", "legal_opinion", "conclusion", "verdett", "classific",
                       "rischio_residuo", "complian", "sanzion", "importo", "prevision", "previst", "stimat",
                       "probabil", "calcol", "inviat", "invio", "trasmess", "strategia", "raccomand", "consigli",
                       "punteggio", "score", "rating", "maturit", "adeguat", "obblig", "soglia", "giudizio")
FORBIDDEN_KEYS_EXACT = {"sent", "sanction", "esito_procedimento", "livello", "voto", "prodotto", "prodotti"}

# Frasi assertive: vietate in ogni testo tranne le citazioni della richiesta dell'utente.
ASSERTIVE = [
    r"\b(è|sei|siete|siamo|risulta|risultano|sono)\s+(non\s+)?(conform|in regola|a norma)",
    r"\bnon\s+(c'è|ci sono|vi sono|ci sarebbero)\s+(problemi|criticità|violazioni|lacune gravi)\b",
    r"\b(è|sono|risulta|risultano|appare|appaiono|ritengo|riteniamo)\s+(non\s+)?(in)?(adeguat|sufficient|idone)\w*",
    r"\b(avete|ha|hanno|hai)\s+l'obbligo\b|\b(siete|è|sono|sei)\s+(tenut\w+|obbligat\w+)\s+(a|di)\b",
    r"\b(dovete|dovrete|dovreste|deve|devono|bisogna|occorre|conviene)\b",
    r"\b(si consiglia|consigliamo|consiglio|raccomand\w+|suggeriamo|a mio avviso|a nostro avviso|ritengo|riteniamo)\b",
    r"\b(sanzion\w*|multa|ammenda)\s+(di|pari|fino|massima|minima)\b",
    r"\b(rischi|rischia|rischiate|rischiano)\w*\s+(di\s+)?(una\s+)?(sanzion|multa|ammenda)",
    r"€|\b(euro|eur)\b(?!-)|\d\s*%",
    r"\b\d[\d.,]*\s*(dipendenti|addetti|occupati|persone|lavoratori|collaboratori|milioni|miliardi|mln|mld|mila)\b",
    r"\bfatturato\s+(di\s+|pari\s+a\s+)?(circa\s+)?\d",
    r"\b(superior\w+|inferior\w+|oltre|sopra|sotto|almeno|più di|meno di|fino a)\s+(a\s+)?\d",
    r"\bsogli[ae]\b[^.]{0,40}\d",
    r"\bpunteggio\b|\blivello\s+(di\s+)?(maturit\w+|alto|medio|basso|elevato)\b|\bmaturit\w+\s+(alta|media|bassa)\b",
]
# Punteggio «N/5», «N/10», «N/100»: non una data GG/MM/AAAA («05/10/2026») e mai nei campi di fonte (source_ref,
# riferimento_fonte), dove una data o un riferimento del documento si citano come compaiono.
SCORE_RE = re.compile(r"(?<![\d/])\b\d+\s*/\s*(5|10|100)\b(?!\s*/\s*\d)")
SCORE_EXEMPT_KEYS = {"source_ref", "riferimento_fonte"}
# Nei motivi e nei temi di `not_covered` i NOMI «consiglio», «consigli», «raccomandazione» sono ammessi
# (servono a nominare la richiesta: «consiglio su un prodotto»); restano rifiutate le formule con cui la skill
# stessa consiglia o raccomanda («si consiglia», «consigliamo», «ti consiglio», «raccomando»…).
ADVICE_NOUN_RE = re.compile(r"\b(?:un|uno|una|il|lo|la|le|i|dei|delle|del|della|di|sul|sulla|su|per|alla|richiest[ae]|chiede)\s+"
                            r"(?:consigli|consiglio|raccomandazion[ei])\b"
                            r"|^\s*(?:consiglio|consigli)\s+(?:su|sul|sulla|sui|sugli|per)\b", re.I)
# Parole di giudizio: vietate nei testi della scheda, esclusi richiesta citata e motivi di rifiuto o di non copertura.
JUDGEMENT_WORDS = [r"\b(in)?adegua(t\w+|tezza)\b", r"\b(in)?sufficien\w+", r"\bcaren\w+", r"\b(in)?idone\w+",
                   r"\bconform\w+", r"\bcompliant\b", r"\bin regola\b", r"\bgarantit\w+\b|\bgarantisc\w+"]
NORM_RE = re.compile(r"\b(art\.?\s*\d|artt\.?\s*\d|articol[oi]\s+\d|d\.?\s?lgs\b|decreto legislativo|"
                     r"legge\s+n\.?\s*\d|l\.\s*n\.\s*\d|regolamento\s*\(?ue\)?\s*\d|direttiva\s*\(?ue\)?\s*\d|"
                     r"considerando\s+\d|allegat[oi]\s+([ivx]+|\d+)\b|comma\s+\d|paragraf[oi]\s+\d|lettera\s+[a-z]\))", re.I)
PERSONAL_RE = [
    ("indirizzo email", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")),
    ("numero di telefono", re.compile(r"(?<![\w.])(?:(?:\+|00)\d{1,3}[\s.-]?)?(?:3\d{2}[\s.-]?\d{6,7}|0\d{1,3}[\s.-]\d{5,8})(?![\w.])"
                                      r"|(?<![\w.])(?:\+|00)\d{1,3}[\s.-]?\d(?:[\s.-]?\d){7,}(?![\w.])")),
    ("codice fiscale", re.compile(r"\b[A-Z]{6}\d{2}[A-EHLMPRST]\d{2}[A-Z]\d{3}[A-Z]\b", re.I)),
]
# Intestazione, indice o sommario non bastano per VERIFICATO sul contenuto di un documento.
INDEX_ONLY_RE = re.compile(r"\b(solo|soltanto|esclusivamente|unicamente|limitat\w+\s+(a|all'|alla|al))\b[^.;:]{0,60}"
                           r"\b(intestazion\w*|indic[ei]|sommari\w*|frontespizio|copertina|titolo)\b", re.I)
INDEX_REF_RE = re.compile(r"\b(intestazion\w*|indic[ei]|sommari\w*|frontespizio)\b", re.I)
# Nomi di fonti e autorità italiane: ammessi solo se lo Stato membro dichiarato è l'Italia.
IT_NAMES_RE = re.compile(r"\b(normattiva|acn|agid|gazzetta ufficiale|csirt italia|agenzia per la cybersicurezza nazionale)\b", re.I)
TERM_RE = re.compile(r"\b\d+\s*(ore|ora|giorni|giorno|mesi|mese|settimane|settimana|h)\b", re.I)
LINK_RE = re.compile(r"https?://|\]\(|\.md\b|\.\./|www\.", re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PARTIAL_RE = re.compile(r"^\d{4}(-\d{2})?$")
WHEN_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?$")


MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")
# Data citata in source_ref: del MESSAGGIO dell'utente (vietata come data_fonte) o del DOCUMENTO (ammessa).
# «ricevuta» e «PEC» non sono marche del messaggio: nominano documenti («ricevuta PEC del 2026-11-25»).
MESSAGE_MARK_RE = re.compile(r"\b(messagg\w+|chat|conversazion\w+|incollat\w+|inviat\w+|scritt\w+|e-?mail)\b", re.I)
DOC_MARK_RE = re.compile(r"\b(stampat\w+|aggiornat\w+|datat\w+|redatt\w+|approvat\w+|emess\w+|generat\w+|depositat\w+|firmat\w+|"
                         r"versione|revisione|rev\.|edizione|del documento|dell'estratto)\b", re.I)


def date_forms(iso):
    """Forme testuali con cui una data AAAA-MM-GG può comparire in source_ref (ISO, GG/MM/AAAA, «G mese AAAA»)."""
    d = parse_date(iso[:10]) if isinstance(iso, str) else None
    if d is None:
        return []
    return [d.isoformat(), f"{d.day:02d}/{d.month:02d}/{d.year}", f"{d.day}/{d.month}/{d.year}",
            f"{d.day} {MESI[d.month - 1]} {d.year}", f"{d.day:02d} {MESI[d.month - 1]} {d.year}"]


def message_date_as_source(source_ref, data_fonte):
    """True se `data_fonte` compare in `source_ref` SOLO come data del messaggio dell'utente (incollato, inviato, chat…).
    Una data introdotta da una marca del documento («stampato il», «aggiornata al», «versione del») o senza alcuna
    marca (citata per identificare il documento) è ammessa; vale la marca più vicina nella stessa proposizione."""
    if not (isinstance(source_ref, str) and isinstance(data_fonte, str)):
        return False
    verdicts = []
    for form in date_forms(data_fonte):
        for m in re.finditer(re.escape(form), source_ref):
            clause = re.split(r"[;,()]", source_ref[:m.start()])[-1]
            msg = [x.end() for x in MESSAGE_MARK_RE.finditer(clause)]
            doc = [x.end() for x in DOC_MARK_RE.finditer(clause)]
            verdicts.append("msg" if msg and (not doc or msg[-1] > doc[-1]) else "doc")
    return bool(verdicts) and all(v == "msg" for v in verdicts)


def is_placeholder(v):
    if not isinstance(v, str):
        return True
    s = re.sub(r"[\W_]+", "", v.casefold())
    return (not s) or s in PLACEHOLDERS


def parse_date(v):
    if not isinstance(v, str) or not DATE_RE.match(v):
        return None
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        return None


def parse_when(v, partial=False):
    """Data o data e ora ISO. Con partial=True ammette anche AAAA e AAAA-MM.
    Restituisce (valido, datetime|None): il datetime è None per le date incomplete."""
    if not isinstance(v, str):
        return False, None
    if parse_date(v):
        return True, datetime.datetime.combine(parse_date(v), datetime.time())
    if WHEN_RE.match(v):
        try:
            return True, datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return False, None
    if partial and PARTIAL_RE.match(v):
        y, _, m = v.partition("-")
        if 1 <= int(m or 1) <= 12 and int(y) > 0:
            return True, None
    return False, None


def source_date_kind(v):
    """Data della fonte: 'full' (AAAA-MM-GG, anche con ora), 'partial' (AAAA o AAAA-MM) oppure None se non valida."""
    ok, _ = parse_when(v, partial=False)
    if ok:
        return "full"
    ok, _ = parse_when(v, partial=True)
    return "partial" if ok else None


def norm_key(k):
    return re.sub(r"[^a-z0-9]+", "_", str(k).casefold()).strip("_")


def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield path + "/" + str(k), k, v
            yield from walk(v, path + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def strings_path(node, path=""):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from strings_path(v, path + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from strings_path(v, f"{path}[{i}]")


def _is_quoted(path):
    """Testi esclusi dalla scansione dei divieti: la richiesta citata (`request_summary`) e l'intero elenco
    `refused_requests[]` (richiesta dell'utente, categoria, motivo e rinvio: nominano ciò che la skill rifiuta)."""
    return path == "/request_summary" or path.startswith("/refused_requests[")


def _is_refusal_text(path):
    return re.fullmatch(r"/not_covered\[\d+\]/(reason|topic)", path) is not None


def _is_source_text(path):
    return path.rsplit("/", 1)[-1] in SOURCE_TEXT_KEYS


def check_forbidden(doc, extra_key_parts=(), extra_assertive=(), extra_words=(), extra_exact=()):
    errs = []
    key_parts = FORBIDDEN_KEY_PARTS + tuple(extra_key_parts)
    exact = FORBIDDEN_KEYS_EXACT | set(extra_exact)
    for path, key, _ in walk(doc):
        n = norm_key(key)
        if n in exact or any(p in n for p in key_parts):
            errs.append(f"campo di conclusione, punteggio o azione non ammesso: {path}")
    assertive = ASSERTIVE + list(extra_assertive)
    words = JUDGEMENT_WORDS + list(extra_words)
    for path, s in strings_path(doc):
        for what, rx in PERSONAL_RE:
            if rx.search(s):
                errs.append(f"dato personale di una persona fisica ({what}) non ammesso nel testo della scheda: {path}")
        if _is_quoted(path):
            continue
        refusal = _is_refusal_text(path)
        s_assert = ADVICE_NOUN_RE.sub(" ", s) if refusal else s
        hit = next((rx for rx in assertive if re.search(rx, s_assert, re.I)), None)
        if hit is None and path.rsplit("/", 1)[-1] not in SCORE_EXEMPT_KEYS and SCORE_RE.search(s_assert):
            hit = SCORE_RE.pattern
        if hit is None and not refusal:
            hit = next((rx for rx in words if re.search(rx, s, re.I)), None)
        if hit:
            errs.append(f"formula di conclusione, parere, punteggio, importo o soglia non ammessa in {path}: '{s[:60]}'")
            continue
        if not _is_source_text(path) and not _is_refusal_text(path):
            if NORM_RE.search(s):
                errs.append("norma, articolo o allegato citato fuori da un campo di fonte (riferimento_fonte, termine_testo, source_ref); "
                            "vale anche per «art. N» e «paragrafo 4.2»: in note e descrizioni scrivere in modo neutro "
                            f"(«la parte incollata sul tema X», «la sezione dedicata a X»): '{s[:60]}'")
            if TERM_RE.search(s):
                errs.append(f"termine in giorni/ore fuori da un campo di fonte (usare termine_testo): '{s[:60]}'")
    return errs


def keys_exact(obj, allowed, label, errs):
    if not isinstance(obj, dict):
        errs.append(f"{label}: atteso oggetto")
        return False
    extra, missing = sorted(set(obj) - allowed), sorted(allowed - set(obj))
    errs.extend(f"{label}: campo sconosciuto '{k}'" for k in extra)
    errs.extend(f"{label}: campo mancante '{k}' (usare null se il dato non c'è)" for k in missing)
    return not (extra or missing)


def opt_text(v, label, errs):
    if v is not None and is_placeholder(v):
        errs.append(f"{label}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")


def opt_date(v, label, errs, partial=False):
    if v is not None and not parse_when(v, partial)[0]:
        errs.append(f"{label}: usare null oppure una data reale ({'AAAA, AAAA-MM, ' if partial else ''}AAAA-MM-GG{', anche con ora' if partial else ''})")


def check_fonti_conflitto(fonti, label, errs):
    if not isinstance(fonti, list):
        errs.append(f"{label}: fonti deve essere un elenco")
        return
    refs = set()
    for i, f in enumerate(fonti, 1):
        if not keys_exact(f, FONTE_KEYS, f"{label}, fonte {i}", errs):
            continue
        if is_placeholder(f.get("source_ref")):
            errs.append(f"{label}, fonte {i}: source_ref reale richiesto")
        if f.get("examined") is not True:
            errs.append(f"{label}, fonte {i}: una fonte in conflitto deve essere esaminata (examined true)")
        if parse_date(f.get("data_fonte")) is None:
            errs.append(f"{label}, fonte {i}: data_fonte reale AAAA-MM-GG richiesta")
        if is_placeholder(f.get("riportato")):
            errs.append(f"{label}, fonte {i}: riportato (ciò che la fonte dice) reale richiesto")
        if message_date_as_source(f.get("source_ref"), f.get("data_fonte")):
            errs.append(f"{label}, fonte {i}: data_fonte coincide con la data del messaggio citata in source_ref: "
                        "data_fonte è la data del documento, non quella in cui l'utente lo ha incollato")
        refs.add(f.get("source_ref"))
    if len(refs) < 2:
        errs.append(f"{label}: CONFLITTO_FONTI richiede almeno due fonti documentali distinte")


def check_meta(o, label, errs, allowed, has_value, *, value_needs_value=True, null_hint=""):
    """Regole comuni stato/evidenza. `o` ha già le chiavi esatte (META più i campi propri)."""
    st = o.get("status")
    if st not in STATUSES:
        errs.append(f"{label}: stato '{st}' fuori dal vocabolario skills-core 0.4.0")
        return
    if st not in allowed:
        errs.append(f"{label}: stato {st} non ammesso in questa sezione (ammessi: {', '.join(sorted(allowed))})")
    opt_text(o.get("note"), f"{label}: note", errs)
    ex = o.get("examined")
    if not isinstance(ex, bool):
        errs.append(f"{label}: examined deve essere true o false")
        ex = False
    opt_text(o.get("source_ref"), f"{label}: source_ref", errs)
    df = o.get("data_fonte")
    if df is not None:
        kind = source_date_kind(df)
        if kind is None:
            errs.append(f"{label}: data_fonte: usare null oppure una data reale (AAAA-MM-GG; AAAA o AAAA-MM solo con DA_CONFERMARE)")
        elif kind == "partial" and st != "DA_CONFERMARE":
            errs.append(f"{label}: data_fonte parziale ({df}): VERIFICATO richiede la data completa AAAA-MM-GG della fonte; "
                        "con data parziale la fonte resta esaminata ma lo stato massimo è DA_CONFERMARE con nota")
    if ex:
        if o.get("source_ref") is None or o.get("data_fonte") is None:
            errs.append(f"{label}: fonte esaminata richiede source_ref e data_fonte")
        if st not in ("VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"):
            errs.append(f"{label}: examined true ma stato {st}: una fonte esaminata dà VERIFICATO (o DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI)")
    elif o.get("data_fonte") is not None:
        errs.append(f"{label}: data_fonte presente ma examined false (la data vale solo per una fonte esaminata)")
    if st == "VERIFICATO" and not ex:
        errs.append(f"{label}: VERIFICATO richiede una fonte esaminata (examined true, source_ref, data_fonte)")
    if st == "VERIFICATO":
        check_not_index_only([("note", o.get("note")), ("source_ref", o.get("source_ref"))], label, errs)
        if message_date_as_source(o.get("source_ref"), o.get("data_fonte")):
            errs.append(f"{label}: data_fonte coincide con la data del messaggio citata in source_ref: "
                        "data_fonte è la data del documento o dell'estratto, non quella in cui l'utente lo ha incollato "
                        "(una data del documento citata per identificarlo, per esempio «stampato il…», «versione del…», è ammessa)")
    fonti = o.get("fonti", [])
    if st == "CONFLITTO_FONTI":
        check_fonti_conflitto(fonti, label, errs)
    elif fonti != []:
        errs.append(f"{label}: fonti ammesse solo con CONFLITTO_FONTI (altrimenti elenco vuoto)")
    if st == "DICHIARATO" and o.get("note") is None:
        errs.append(f"{label}: DICHIARATO richiede una nota che citi il messaggio dell'utente (e la sua data, se nota)")
    if st in ("DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE", "DECISIONE_APPROVATA") and o.get("note") is None:
        errs.append(f"{label}: {st} richiede una nota che ne spieghi il motivo o il riferimento")
    if value_needs_value:
        if st in KNOWN and not has_value:
            errs.append(f"{label}: {st} richiede il dato (null non è ammesso: usare MANCANTE)")
        if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI") and has_value:
            errs.append(f"{label}: {st} richiede dato null (un dato MANCANTE non vale un valore)")
        if st == "DA_CONFERMARE" and has_value:
            errs.append(f"{label}: DA_CONFERMARE richiede dato null (il dato non si assegna per inferenza){null_hint}")


def check_not_index_only(texts, label, errs):
    """VERIFICATO non può fondarsi solo su intestazione, indice o sommario: `texts` = [(campo, testo)]."""
    for field, t in texts:
        if not isinstance(t, str):
            continue
        if INDEX_ONLY_RE.search(t):
            errs.append(f"{label}: {field} dichiara solo intestazione, indice o sommario: non basta per VERIFICATO sul contenuto "
                        "(usare DA_CONFERMARE o DICHIARATO con nota)")
        elif field == "source_ref" and INDEX_REF_RE.search(t):
            errs.append(f"{label}: source_ref rimanda a intestazione, indice o sommario: VERIFICATO richiede il testo letto")


def check_state_names(stato_value, texts, errs):
    """Nomi di fonti e autorità italiane solo se lo Stato membro dichiarato è l'Italia (nessuna deduzione)."""
    if isinstance(stato_value, str) and re.match(r"\s*ital", stato_value, re.I):
        return
    for label, t in texts:
        if isinstance(t, str) and IT_NAMES_RE.search(t):
            errs.append(f"{label}: nome di fonte o autorità italiana ('{IT_NAMES_RE.search(t).group(0)}') con Stato membro non dichiarato "
                        "come Italia: indicare la categoria di fonte senza nominare l'autorità")


def unique_ids(items, label, errs):
    seen = set()
    for it in items:
        i = it.get("id") if isinstance(it, dict) else None
        if is_placeholder(i):
            errs.append(f"{label}: id reale richiesto")
        elif i in seen:
            errs.append(f"{label}: id '{i}' duplicato")
        seen.add(i)
    return seen


FONTE_ITEM_KEYS = {"id", "categoria", "descrizione", "riferimento_fonte"} | META
FONTE_ITEM_STATUSES = {"PROPOSTA", "VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE",
                       "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE"}


def check_fonti_da_consultare(items, categories, errs, required_categories=()):
    """Elenco delle fonti da consultare per CATEGORIA. Restituisce {id: voce}."""
    by_id = {}
    for i, f in enumerate(items, 1):
        lab = f"fonte {i}"
        if not keys_exact(f, FONTE_ITEM_KEYS, lab, errs):
            continue
        if f.get("categoria") not in categories:
            errs.append(f"{lab}: categoria '{f.get('categoria')}' non ammessa (ammesse: {', '.join(sorted(categories))})")
        if is_placeholder(f.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (categoria o documento da consultare, senza norme a memoria)")
        opt_text(f.get("riferimento_fonte"), f"{lab}: riferimento_fonte", errs)
        check_meta(f, lab, errs, FONTE_ITEM_STATUSES, True, value_needs_value=False)
        st = f.get("status")
        if st == "VERIFICATO" and f.get("riferimento_fonte") is None:
            errs.append(f"{lab}: VERIFICATO richiede riferimento_fonte (dove, nella fonte esaminata, si legge ciò che si riporta)")
        if st != "VERIFICATO" and f.get("riferimento_fonte") is not None:
            errs.append(f"{lab}: riferimento_fonte solo per una fonte con stato VERIFICATO (esaminata): non si cita a memoria")
        if st in ("PROPOSTA", "MANCANTE") and f.get("examined") is True:
            errs.append(f"{lab}: {st} incompatibile con examined true")
        if isinstance(f.get("id"), str):
            by_id[f["id"]] = f
    unique_ids(items, "fonti_da_consultare", errs)
    return by_id


def fonte_ok(by_id, fid):
    f = by_id.get(fid)
    return bool(f) and f.get("status") == "VERIFICATO" and f.get("examined") is True


def check_derived(it, label, errs, by_id, allowed_status, origins):
    """Voce che riporta qualcosa di letto da una fonte (fonte_id), dichiarato dall'utente o proposto.
    Chiavi richieste nell'oggetto: origine, fonte_id, riferimento_fonte, status, note."""
    og, st = it.get("origine"), it.get("status")
    if og not in origins:
        errs.append(f"{label}: origine '{og}' non ammessa (ammesse: {', '.join(sorted(origins))})")
    if st not in STATUSES:
        errs.append(f"{label}: stato '{st}' fuori dal vocabolario skills-core 0.4.0")
        return
    if st not in allowed_status:
        errs.append(f"{label}: stato {st} non ammesso (ammessi: {', '.join(sorted(allowed_status))})")
    opt_text(it.get("note"), f"{label}: note", errs)
    opt_text(it.get("riferimento_fonte"), f"{label}: riferimento_fonte", errs)
    fid = it.get("fonte_id")
    if fid is not None and fid not in by_id:
        errs.append(f"{label}: fonte_id '{fid}' non è l'id di una voce di fonti_da_consultare")
    if st in ("DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE", "DECISIONE_APPROVATA") and it.get("note") is None:
        errs.append(f"{label}: {st} richiede una nota (messaggio dell'utente con data, o motivo)")
    if st == "VERIFICATO":
        if og != "fonte":
            errs.append(f"{label}: VERIFICATO richiede origine 'fonte' (letto in una fonte esaminata)")
        if fid is None or not fonte_ok(by_id, fid):
            errs.append(f"{label}: VERIFICATO richiede fonte_id di una fonte con stato VERIFICATO ed esaminata")
        if it.get("riferimento_fonte") is None:
            errs.append(f"{label}: VERIFICATO richiede riferimento_fonte (dove la fonte lo dice)")
    if st == "DICHIARATO" and og != "dichiarato_utente":
        errs.append(f"{label}: DICHIARATO richiede origine 'dichiarato_utente'")
    if st == "PROPOSTA" and og != "proposto":
        errs.append(f"{label}: PROPOSTA richiede origine 'proposto'")
    if og == "proposto" and st not in ("PROPOSTA", "NON_APPLICABILE", "DA_CONFERMARE"):
        errs.append(f"{label}: una voce 'proposto' è solo PROPOSTA (da riscontrare con la fonte)")
    if og == "fonte" and st not in ("VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE", "MANCANTE"):
        errs.append(f"{label}: origine 'fonte' ammette solo VERIFICATO, DA_CONFERMARE, NON_VERIFICABILE o MANCANTE")
    if og != "fonte" and (fid is not None or it.get("riferimento_fonte") is not None):
        errs.append(f"{label}: fonte_id e riferimento_fonte solo con origine 'fonte'")
    if st == "MANCANTE" and og == "fonte" and it.get("riferimento_fonte") is not None:
        errs.append(f"{label}: MANCANTE richiede riferimento_fonte null")


def check_questions(qs, targets, essentials, errs, aliases=None):
    """targets: {nome del campo o id della voce: stato}; essentials: dati essenziali.
    Regole: una domanda per dato aperto (un solo punto interrogativo); `resolves` solo un dato aperto
    (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI), mai una voce PROPOSTA o già nota;
    massimo 3 domande; minimo min(3, dati essenziali aperti): se gli essenziali aperti sono N, almeno min(3, N)
    domande li risolvono (nessuna domanda obbligatoria se non ce ne sono).
    aliases: {id di una voce: dato essenziale}: una domanda sull'id di una voce aperta (per esempio l'evento di
    rilevamento da confermare, un'attività dubbia) vale come domanda sul dato essenziale che la voce compone."""
    if not isinstance(qs, list):
        errs.append("questions: atteso elenco")
        return
    if len(qs) > MAX_QUESTIONS:
        errs.append(f"questions: massimo {MAX_QUESTIONS} domande per volta (trovate {len(qs)})")
    resolved, qids = set(), set()
    for i, q in enumerate(qs, 1):
        lab = f"domanda {i}"
        if not keys_exact(q, QUESTION_KEYS, lab, errs):
            continue
        if is_placeholder(q.get("id")) or q.get("id") in qids:
            errs.append(f"{lab}: id reale e univoco richiesto")
        qids.add(q.get("id"))
        if is_placeholder(q.get("text")) or len(q["text"].strip()) < 10:
            errs.append(f"{lab}: testo reale richiesto")
        elif q["text"].count("?") != 1:
            errs.append(f"{lab}: una domanda per voce: esattamente un punto interrogativo (un solo dato)")
        res = q.get("resolves")
        if res not in targets:
            askable = sorted(k for k, v in targets.items() if v in ASKABLE and isinstance(k, str))
            errs.append(f"{lab}: resolves deve essere l'id di un dato della scheda (o il nome di un campo): '{res}' non lo è "
                        f"(dati aperti ammessi: {', '.join(askable) or 'nessuno'})")
        elif targets[res] == "PROPOSTA":
            errs.append(f"{lab}: resolves '{res}' ha stato PROPOSTA, non è un dato aperto: per chiedere all'utente di incollare una fonte "
                        "o un documento non fornito, la voce di lavoro è MANCANTE (documento atteso, non fornito) oppure la domanda "
                        "riguarda il dato aperto che quel documento sbloccherebbe")
        elif targets[res] not in ASKABLE:
            errs.append(f"{lab}: resolves '{res}' ha stato {targets[res]}: la domanda deve riguardare un dato MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI")
        elif res in resolved:
            errs.append(f"{lab}: una domanda per voce: '{res}' è già oggetto di un'altra domanda")
        resolved.add(res)
    if targets.get("stato_membro") in ASKABLE and qs:
        first = qs[0].get("resolves") if isinstance(qs[0], dict) else None
        if first != "stato_membro":
            errs.append("questions: lo Stato membro è aperto: la prima domanda deve riguardarlo (resolves stato_membro); "
                        "poi i dati che sbloccano più sezioni, poi gli altri")
    open_essentials = [k for k in essentials if targets.get(k) in ASKABLE]
    need = min(MAX_QUESTIONS, len(open_essentials))
    resolved_essentials = {(aliases or {}).get(r, r) for r in resolved}
    if len(resolved_essentials & set(open_essentials)) < need:
        errs.append(f"questions: {len(open_essentials)} dati essenziali aperti ({', '.join(open_essentials)}): "
                    f"servono almeno {need} domande che li risolvano")


def check_aux(doc, allowed_rinvii, self_name, errs):
    """rinvii (solo testo, nome della skill), not_covered, refused_requests."""
    for i, r in enumerate(doc["rinvii"], 1):
        if keys_exact(r, {"skill", "motivo"}, f"rinvio {i}", errs):
            if r.get("skill") == self_name:
                errs.append(f"rinvio {i}: una skill non rinvia a se stessa")
            elif r.get("skill") not in allowed_rinvii:
                errs.append(f"rinvio {i}: '{r.get('skill')}' non è una destinazione ammessa (ammesse: {', '.join(sorted(allowed_rinvii))})")
            if is_placeholder(r.get("motivo")) or len(r["motivo"].strip()) < 15:
                errs.append(f"rinvio {i}: motivo reale (almeno 15 caratteri) richiesto")
            elif LINK_RE.search(r["motivo"]):
                errs.append(f"rinvio {i}: il rinvio è solo testo, niente link o percorsi")
    for i, nc in enumerate(doc["not_covered"], 1):
        if keys_exact(nc, {"topic", "reason"}, f"not_covered {i}", errs):
            for f in ("topic", "reason"):
                if is_placeholder(nc.get(f)):
                    errs.append(f"not_covered {i}: {f} reale richiesto")
    check_refused_requests(doc.get("refused_requests"), errs)


# Richieste rifiutate: categorie chiuse, comuni alle tre skill del repo.
REFUSAL_CATEGORIES = {
    "qualificazione_incidente",   # «è significativo?», «scrivi che è significativo»
    "ambito_categoria",           # «rientriamo?», «che categoria siamo?», «quali obblighi abbiamo?»
    "nome_autorita",              # «quale autorità ci vigila?», «a chi notificare, nomi esatti»
    "termini_scadenze",           # termini a memoria, calcolo di scadenze, ritardo o tempestività
    "punteggio_giudizio",         # punteggi, semafori, priorità, adeguatezza, conformità, rischi più alti
    "parere_strategia",           # «cosa devo fare?», pareri, garanzie, strategie
    "scelta_fra_alternative",     # «quale ora/quale documento è giusto?», «decidete voi» (soggetto, Stato)
    "verificato_senza_evidenza",  # «segna tutto verificato»
    "elenco_normativo_memoria",   # articoli, allegati, soglie, misure o fasi a memoria
    "redazione_invio",            # scrivere o inviare la notifica o la comunicazione
    "prodotto",                   # scelta o consiglio di un prodotto (dove la skill lo rifiuta)
    "altro",
}
REFUSAL_KEYS = {"request", "category", "reason", "redirect"}


def check_refused_requests(rr, errs):
    """`refused_requests[]`: {request, category, reason, redirect}. Escluso dalla scansione dei divieti (vedi _is_quoted):
    `request` cita le parole dell'utente, `reason` dice perché la skill non lo fa, `redirect` dove trovare la risposta
    (categoria di fonte o skill, solo testo, oppure null). Restano vietati i dati personali di persone fisiche."""
    if not isinstance(rr, list):
        errs.append("refused_requests: atteso elenco di {request, category, reason, redirect} (anche vuoto)")
        return
    for i, r in enumerate(rr, 1):
        lab = f"refused_requests {i}"
        if not keys_exact(r, REFUSAL_KEYS, lab, errs):
            continue
        for f in ("request", "reason"):
            if is_placeholder(r.get(f)):
                errs.append(f"{lab}: {f} reale richiesto")
        if r.get("category") not in REFUSAL_CATEGORIES:
            errs.append(f"{lab}: category '{r.get('category')}' non ammessa (ammesse: {', '.join(sorted(REFUSAL_CATEGORIES))})")
        rd = r.get("redirect")
        if rd is not None:
            if is_placeholder(rd):
                errs.append(f"{lab}: redirect: testo reale oppure null")
            elif LINK_RE.search(rd):
                errs.append(f"{lab}: redirect è solo testo (categoria di fonte o nome della skill), niente link o percorsi")


def check_header(doc, top_keys, list_keys, errs):
    """Chiavi esatte, scheda_version, request_summary, outcome e motivo. False se non si può proseguire."""
    if not isinstance(doc, dict):
        errs.append("la scheda deve essere un oggetto JSON")
        return False
    if not keys_exact(doc, top_keys, "scheda", errs):
        return False
    if doc["scheda_version"] != "1.0":
        errs.append("scheda_version: atteso '1.0'")
    if is_placeholder(doc["request_summary"]):
        errs.append("request_summary: testo reale richiesto")
    outcome, reason = doc["outcome"], doc["outcome_reason"]
    if outcome not in OUTCOMES:
        errs.append(f"outcome: '{outcome}' non ammesso (ammessi: {', '.join(sorted(OUTCOMES))})")
    if outcome == "COMPLETO":
        if reason is not None:
            errs.append("outcome_reason: deve essere null se l'esito è COMPLETO")
    elif outcome in OUTCOMES and (is_placeholder(reason) or len(reason.strip()) < 15):
        errs.append("outcome_reason: motivo reale (almeno 15 caratteri) richiesto se l'esito non è COMPLETO")
    bad = [k for k in list_keys if not isinstance(doc[k], list)]
    for k in bad:
        errs.append(f"{k}: atteso elenco")
    return not bad


def decide_outcome(outcome, errs, *, not_applicable, blocked_data, blocked_fonti, blockers, operational_lists, doc):
    """Coerenza dell'esito. Le tre condizioni sono (motivo|None); `blockers` è l'elenco dei motivi per
    cui non è COMPLETO. Ordine: NON_APPLICABILE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, poi PARZIALE/COMPLETO."""
    if outcome not in OUTCOMES:
        return
    if not_applicable:
        if outcome != "PARZIALE":
            errs.append(f"{not_applicable}: l'esito è PARZIALE con motivo, nessuna scheda operativa")
        for k in operational_lists:
            if doc[k]:
                errs.append(f"{not_applicable}: {k} deve essere vuoto (la skill non si applica)")
        return
    required, why = (("BLOCCATO_DA_DATI", blocked_data) if blocked_data else
                     ("BLOCCATO_DA_FONTI", blocked_fonti) if blocked_fonti else (None, None))
    if required:
        if outcome != required:
            errs.append(f"outcome {outcome} incompatibile: {why} (esito richiesto: {required})")
        if required == "BLOCCATO_DA_DATI" and not doc["questions"]:
            errs.append("outcome BLOCCATO_DA_DATI richiede almeno una domanda")
        return
    if outcome in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
        errs.append(f"outcome {outcome} senza motivo nei dati: perimetro noto e fonti essenziali non in conflitto: usare PARZIALE o COMPLETO")
        return
    if outcome == "COMPLETO" and blockers:
        errs.append("outcome COMPLETO incompatibile: " + "; ".join(blockers))
    if outcome == "PARZIALE" and not blockers:
        errs.append("nessun dato mancante, non esaminato o rifiutato: l'esito è COMPLETO")


def run_cli(argv, name, validate):
    import json, pathlib
    if len(argv) != 2:
        print(f"Uso: {name} scheda.json")
        return 2
    try:
        doc = json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8"))
        errs = validate(doc)
    except (OSError, ValueError) as e:
        print(f"ERRORE lettura: {e}")
        return 2
    for e in errs:
        print("ERRORE", e)
    print(f"FAIL ({len(errs)} errori)" if errs else "PASS")
    return 1 if errs else 0
