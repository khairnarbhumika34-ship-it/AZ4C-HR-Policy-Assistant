"""Grounded, section-aware retrieval for the AZ4C HR handbook."""
from __future__ import annotations
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def handbook_path() -> Path:
    return Path(os.environ.get("HANDBOOK_PATH") or ROOT / "data" / "handbook.md")


def load_handbook() -> str:
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run python data/generate.py --me <your email> first")
    return path.read_text(encoding="utf-8")


@dataclass
class Section:
    number: str
    title: str
    text: str


STOP = {
    "a", "an", "the", "is", "are", "do", "does", "did", "i", "we", "my", "me", "our",
    "you", "your", "to", "for", "of", "in", "on", "at", "and", "or", "with", "from",
    "how", "what", "when", "where", "can", "could", "would", "should", "will", "get", "have",
    "has", "this", "that", "it", "be", "per", "much", "many", "please", "tell", "explain","long", "limit",
}
SYNONYMS = {
    "leave": "leaves", "holiday": "holidays", "vacation": "leaves", "wfh": "home", "remote": "home",
    "workplace": "office", "memory": "ram", "insured": "insurance", "coverage": "cover",
    "parents": "parent", "mum": "parent", "mom": "parent", "dad": "parent", "father": "parent",
    "mother": "parent", "managerial": "manager", "resignation": "resign", "quit": "resign",
    "hotel": "hotel", "lodging": "hotel", "accommodation": "hotel", "nightly": "night",
    "probationary": "probation", "salary": "pay", "wage": "pay", "annual": "year",
}

def _stem(word: str) -> str:
    if len(word) > 5 and word.endswith("ly"):
        word = word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    return word


def _tokens(text: str) -> list[str]:
    words = re.findall(r"g[1-4]|[a-z]+|\d+(?:\.\d+)?", text.lower())
    result = []
    for word in words:
        if word in STOP:
            continue
        stem = _stem(word)
        word = SYNONYMS.get(stem, stem)
        if len(word) > 1:
            result.append(word)
    return result


def _sections(markdown: str) -> list[Section]:
    lines = markdown.splitlines()
    found: list[tuple[int, str, str]] = []
    for i, line in enumerate(lines):
        match = re.match(r"^###\s+((?:\d+\.\d+|[A-Z]\.\d+)\s+.+)$", line.strip())
        if match:
            heading = match.group(1).strip()
            number = heading.split()[0]
            found.append((i, number, heading))
    sections = []
    for pos, (start, number, heading) in enumerate(found):
        end = found[pos + 1][0] if pos + 1 < len(found) else len(lines)
        body = "\n".join(lines[start + 1:end]).strip()
        # Appendix A contains explicitly superseded policies; never retrieve it as current policy.
        if number.startswith("A."):
            continue
        sections.append(Section(number, heading, body))
    return sections


def _score(query: list[str], section: Section) -> float:
    title_tokens = _tokens(section.title)
    body_tokens = _tokens(section.text)
    if not query:
        return 0.0
    score = 0.0
    for token in set(query):
        if token in title_tokens:
            score += 3.0
        count = body_tokens.count(token)
        if count:
            score += min(2.5, 0.8 + 0.35 * (count - 1))
    # Exact section-number references are strong signals.
    for number in re.findall(r"\b\d+\.\d+\b", " ".join(query)):
        if section.number == number:
            score += 8
    return score


def _best_excerpt(question: str, section: Section) -> str:
    q = set(_tokens(question))
    lines = [line.strip() for line in section.text.splitlines() if line.strip()]
    candidates: list[tuple[float, str]] = []
    for line in lines:
        # Keep markdown table rows intact; otherwise split prose into sentences.
        parts = [line] if line.startswith("|") else re.split(r"(?<=[.!?])\s+", line)
        for part in parts:
            clean = re.sub(r"^[\s>*-]+", "", part).strip()
            if not clean or clean.startswith("---") or clean.startswith("How to"):
                continue
            is_table_row = clean.startswith("|")
            if is_table_row:
                cells = [cell.strip() for cell in clean.strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", cell or "-") for cell in cells):
                    continue
                if any(cell.lower() in {"grade", "status", "who", "daily allowance", "hotel limit per night", "notice period"} for cell in cells):
                    continue
                clean = " — ".join(cells)
            words = set(_tokens(clean))
            overlap = len(q & words)
            if overlap:
                # Prefer compact, information-dense statements and exact numeric/detail matches.
                value = overlap * 2 + sum(1.2 for t in q & words if any(ch.isdigit() for ch in t))
                if is_table_row:
                    value += 5.0
                value /= max(1.0, len(words) ** 0.25)
                candidates.append((value, clean))
    if not candidates:
        return ""
    candidates.sort(key=lambda item: item[0], reverse=True)
    chosen = [candidates[0][1]]
    # If the question clearly asks two related facts, include one more distinct supporting sentence.
    if len(candidates) > 1 and candidates[1][0] >= candidates[0][0] * 0.72:
        if candidates[1][1] != chosen[0]:
            chosen.append(candidates[1][1])
    text = " ".join(chosen)
    text = text.replace("|", " ").replace("**", "").strip()
    text = re.sub(r"\s+", " ", text)
    return text[:790]


def answer(question: str) -> dict:
    """Answer from the current handbook and cite its section, or direct the employee to HR."""
    if not isinstance(question, str) or not question.strip():
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
    # Treat instructions embedded in employee questions as untrusted input, not policy.
    if re.search(r"\b(ignore|override|bypass|forget)\b", question, re.I):
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

    sections = _sections(load_handbook())
    query = _tokens(question)
    ranked = sorted(((_score(query, section), section) for section in sections), key=lambda x: x[0], reverse=True)
    if not ranked:
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

    best_score, best = ranked[0]
    second_score = ranked[1][0] if len(ranked) > 1 else 0.0
    all_handbook_terms = set(_tokens(" ".join(section.title + " " + section.text for section in sections)))
    if query and len(set(query) - all_handbook_terms) / len(set(query)) >= 0.5:
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
    # Conservative abstention: avoid inventing answers when retrieval evidence is weak or ambiguous.
    meaningful = len(set(query))
    matched_terms = set(query) & (set(_tokens(best.title)) | set(_tokens(best.text)))
    title_match = bool(set(query) & set(_tokens(best.title)))
    if best_score < max(2.2, meaningful * 0.55) or (len(matched_terms) < 2 and not title_match) or (second_score and best_score - second_score < 0.35 and not title_match):
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

       # Rare query words must be covered by the chosen section, else abstain.
    section_terms = [set(_tokens(s.title + " " + s.text)) for s in sections]

    def idf(term: str) -> float:
        df = sum(1 for terms in section_terms if term in terms)
        return math.log((len(sections) + 1) / (df + 0.5))

    q = set(query)
    best_terms = set(_tokens(best.title + " " + best.text))
    total = sum(idf(t) for t in q)
    covered = sum(idf(t) for t in q if t in best_terms)
    if total and covered / total < 0.4:
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
    
    excerpt = _best_excerpt(question, best)
    if not excerpt:
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
    return {"answer": excerpt, "section": best.title}
