"""Document comparison service.

Compares two analyses and identifies added, removed, and modified clauses.
Clauses are matched within the same legal category using text similarity
instead of database IDs (analysis-scoped IDs are never comparable across
analyses). The result includes risk-level changes so users can see whether a
revision made the agreement better or worse.
"""

from difflib import SequenceMatcher
from typing import Dict, List, Optional, Tuple

# Similarity at or above this value counts as the "same" clause, lightly edited.
MATCH_THRESHOLD = 0.55
# Below this value a matched pair is still different enough to report as modified.
UNCHANGED_THRESHOLD = 0.97

RISK_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


def compare(analysis_a: dict, analysis_b: dict) -> dict:
    clauses_a = list(analysis_a.get("clauses", []))
    clauses_b = list(analysis_b.get("clauses", []))

    added: List[dict] = []
    removed: List[dict] = []
    modified: List[dict] = []

    by_category_a = _group_by_category(clauses_a)
    by_category_b = _group_by_category(clauses_b)

    for category in sorted(set(by_category_a) | set(by_category_b)):
        group_a = by_category_a.get(category, [])
        group_b = by_category_b.get(category, [])

        pairs, unmatched_a, unmatched_b = _match_category(group_a, group_b)

        for clause_a, clause_b, similarity in pairs:
            if similarity < UNCHANGED_THRESHOLD:
                modified.append(_modified_entry(clause_a, clause_b, similarity))

        for clause in unmatched_a:
            removed.append(_diff_entry(clause, "removed"))
        for clause in unmatched_b:
            added.append(_diff_entry(clause, "added"))

    # Stable, useful ordering: most severe change first.
    added.sort(key=lambda item: RISK_ORDER.get(item.get("risk_level_b"), 0), reverse=True)
    removed.sort(key=lambda item: RISK_ORDER.get(item.get("risk_level_a"), 0), reverse=True)
    modified.sort(
        key=lambda item: (
            RISK_ORDER.get(item.get("risk_level_b"), 0),
            abs(item.get("risk_delta", 0)),
        ),
        reverse=True,
    )

    impact_summary = _summarize_impact(added, removed, modified)

    return {
        "analysis_id_a": analysis_a.get("id"),
        "analysis_id_b": analysis_b.get("id"),
        "added": added,
        "removed": removed,
        "modified": modified,
        "impact_summary": impact_summary,
        "counts": {
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
            "total": len(added) + len(removed) + len(modified),
        },
        "risk_changes": {
            "escalated": sum(1 for item in modified if item.get("risk_delta", 0) > 0),
            "reduced": sum(1 for item in modified if item.get("risk_delta", 0) < 0),
            "unchanged": sum(1 for item in modified if item.get("risk_delta", 0) == 0),
        },
    }


def _group_by_category(clauses: List[dict]) -> Dict[str, List[dict]]:
    grouped: Dict[str, List[dict]] = {}
    for clause in clauses:
        grouped.setdefault(clause.get("category") or "uncategorized", []).append(clause)
    return grouped


def _match_category(
    group_a: List[dict], group_b: List[dict]
) -> Tuple[List[Tuple[dict, dict, float]], List[dict], List[dict]]:
    """Greedily pair the most similar clauses in a category.

    Returns (pairs, unmatched_a, unmatched_b). Every possible pair is scored,
    then consumed from highest similarity down. This keeps the matching stable
    and avoids depending on response ordering.
    """
    candidates: List[Tuple[float, int, int]] = []
    for index_a, clause_a in enumerate(group_a):
        text_a = _normalize(clause_a.get("original_text", ""))
        for index_b, clause_b in enumerate(group_b):
            text_b = _normalize(clause_b.get("original_text", ""))
            score = _similarity(text_a, text_b)
            if score >= MATCH_THRESHOLD:
                candidates.append((score, index_a, index_b))

    candidates.sort(reverse=True)

    used_a: set[int] = set()
    used_b: set[int] = set()
    pairs: List[Tuple[dict, dict, float]] = []
    for score, index_a, index_b in candidates:
        if index_a in used_a or index_b in used_b:
            continue
        used_a.add(index_a)
        used_b.add(index_b)
        pairs.append((group_a[index_a], group_b[index_b], score))

    unmatched_a = [clause for i, clause in enumerate(group_a) if i not in used_a]
    unmatched_b = [clause for i, clause in enumerate(group_b) if i not in used_b]
    return pairs, unmatched_a, unmatched_b


def _normalize(text: str) -> str:
    return " ".join((text or "").lower().split())


def _similarity(text_a: str, text_b: str) -> float:
    if not text_a and not text_b:
        return 1.0
    if not text_a or not text_b:
        return 0.0
    # SequenceMatcher is O(n*m) in the worst case. Very long clauses are
    # trimmed to a representative prefix to keep comparisons responsive.
    return SequenceMatcher(None, text_a[:4000], text_b[:4000]).ratio()


def _diff_entry(clause: dict, change_type: str) -> dict:
    risk = clause.get("risk_level")
    return {
        "clause_id": clause.get("id"),
        "analysis_id": clause.get("analysis_id"),
        "category": clause.get("category"),
        "change_type": change_type,
        "text_a": clause.get("original_text") if change_type == "removed" else None,
        "text_b": clause.get("original_text") if change_type == "added" else None,
        "risk_level_a": risk if change_type == "removed" else None,
        "risk_level_b": risk if change_type == "added" else None,
        "risk_delta": 0,
        "impact": _impact(clause.get("category"), None, clause.get("original_text")),
    }


def _modified_entry(clause_a: dict, clause_b: dict, similarity: float) -> dict:
    risk_a = clause_a.get("risk_level")
    risk_b = clause_b.get("risk_level")
    delta = RISK_ORDER.get(risk_b, 0) - RISK_ORDER.get(risk_a, 0)
    return {
        "clause_id": clause_b.get("id"),
        "analysis_id": clause_b.get("analysis_id"),
        "category": clause_b.get("category"),
        "change_type": "modified",
        "text_a": clause_a.get("original_text"),
        "text_b": clause_b.get("original_text"),
        "similarity": round(similarity, 3),
        "risk_level_a": risk_a,
        "risk_level_b": risk_b,
        "risk_delta": delta,
        "impact": _impact(
            clause_b.get("category"),
            clause_a.get("original_text"),
            clause_b.get("original_text"),
        ),
    }


def _impact(category: str, text_a: Optional[str], text_b: Optional[str]) -> str:
    cat = (category or "").lower()
    if "automatic_subscription_renewal" in cat or "payment" in cat:
        return "May affect billing and renewal obligations."
    if "third_party_data_sharing" in cat or "data_collection" in cat:
        return "May change how your data is collected or shared."
    if "termination" in cat or "account_suspension" in cat:
        return "May affect account access and termination rights."
    if "liability" in cat or "indemnification" in cat:
        return "May affect your legal exposure."
    if "unilateral_modification" in cat:
        return "Terms may change more freely in the future."
    if "arbitration" in cat or "dispute_resolution" in cat or "jurisdiction" in cat:
        return "May affect where and how disputes are resolved."
    if "license" in cat or "content_ownership" in cat or "intellectual_property" in cat:
        return "May affect ownership of and rights to your content."
    return "Review the change for practical impact."


def _summarize_impact(
    added: List[dict], removed: List[dict], modified: List[dict]
) -> str:
    total = len(added) + len(removed) + len(modified)
    if total == 0:
        return "No significant clause differences detected."

    parts = []
    if added:
        parts.append(f"{len(added)} new clause(s) added")
    if removed:
        parts.append(f"{len(removed)} clause(s) removed")
    if modified:
        parts.append(f"{len(modified)} clause(s) modified")

    escalated = sum(1 for item in modified if item.get("risk_delta", 0) > 0)
    reduced = sum(1 for item in modified if item.get("risk_delta", 0) < 0)
    risk_note = ""
    if escalated:
        risk_note = f" {escalated} change(s) increased risk."
    elif reduced:
        risk_note = f" {reduced} change(s) reduced risk."

    return "; ".join(parts) + "." + risk_note + " Review for impact on your rights and obligations."
