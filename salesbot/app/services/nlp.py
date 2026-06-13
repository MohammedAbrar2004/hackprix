"""spaCy NLP service for SalesBot — entity extraction and follow-up detection."""

import re
import difflib
from dataclasses import dataclass, field

_nlp = None

_MONTH_NAMES = {
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
}

_FOLLOWUP_PRONOUNS = {"it", "that", "this", "those", "them", "they", "same"}


@dataclass
class QueryParseResult:
    entities: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    quantities: list[float] = field(default_factory=list)
    is_followup: bool = False


def _get_nlp():
    global _nlp
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load("en_core_web_sm")
        except (ImportError, OSError):
            _nlp = None
    return _nlp


def _extract_dates_regex(text: str) -> list[str]:
    dates = []
    month_re = re.compile(
        r"\b(january|february|march|april|may|june|july|august|september|october|"
        r"november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec"
        r"|q[1-4])(?:\s+\d{4})?\b",
        re.I,
    )
    for m in month_re.finditer(text):
        dates.append(m.group(0))
    return dates


def parse_query(text: str) -> QueryParseResult:
    result = QueryParseResult()
    nlp = _get_nlp()

    if nlp is None:
        result.dates = _extract_dates_regex(text)
        words = text.lower().split()
        result.is_followup = len(words) <= 8 and bool(_FOLLOWUP_PRONOUNS.intersection(words[:3]))
        return result

    doc = nlp(text)

    for ent in doc.ents:
        if ent.label_ in {"PRODUCT", "ORG", "PERSON", "GPE", "NORP"}:
            result.entities.append(ent.text)
        elif ent.label_ == "DATE":
            result.dates.append(ent.text)
        elif ent.label_ == "CARDINAL":
            try:
                result.quantities.append(float(ent.text.replace(",", "")))
            except ValueError:
                pass

    for chunk in doc.noun_chunks:
        if len(chunk) > 1:
            chunk_text = chunk.text
            if any(t.pos_ == "PROPN" or t.text[0].isupper() for t in chunk if t.text.isalpha()):
                if chunk_text not in result.entities:
                    result.entities.append(chunk_text)

    for d in _extract_dates_regex(text):
        if not any(d.lower() in existing.lower() for existing in result.dates):
            result.dates.append(d)

    words = [t.text.lower() for t in doc]
    result.is_followup = len(words) <= 8 and bool(_FOLLOWUP_PRONOUNS.intersection(words[:3]))

    return result


def fuzzy_match_entity(entity: str, known_names: list[str], threshold: float = 0.75) -> str | None:
    if not known_names:
        return None
    entity_lower = entity.lower()
    best_match, best_ratio = None, 0.0
    for name in known_names:
        ratio = difflib.SequenceMatcher(None, entity_lower, name.lower()).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_match = name
    return best_match if best_ratio >= threshold else None
