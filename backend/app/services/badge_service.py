"""Embeddable SVG grade badge for shared Decision Briefs.

The badge is intentionally self-contained: no external fonts, scripts, or
images, so it can be embedded in a README, blog post, or policy page.
"""

from __future__ import annotations

from xml.sax.saxutils import escape

GRADE_COLORS = {
    "A": "#16a34a",
    "B": "#2563eb",
    "C": "#d97706",
    "D": "#ea580c",
    "E": "#dc2626",
}

GRADE_LABELS = {
    "A": "Balanced",
    "B": "Mostly standard",
    "C": "Review needed",
    "D": "Significant concerns",
    "E": "High risk",
}


def render_grade_badge(grade: str, score: int, verdict: str | None = None) -> str:
    """Render a 280x72 SVG badge for a ClauseClear grade.

    The visible subtitle is the short grade label so it always fits the fixed
    badge width; the verdict is kept in the accessible description.
    """
    normalized = ((grade or "?").strip().upper() or "?")[:1]
    color = GRADE_COLORS.get(normalized, "#475569")
    label = GRADE_LABELS.get(normalized, "Policy grade")
    title = f"ClauseClear grade {normalized}: {int(score)}/100"
    description = f"{label} — {verdict}" if verdict else label
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="280" height="72" viewBox="0 0 280 72" role="img" aria-labelledby="cc-title cc-desc">
  <title id="cc-title">{escape(title)}</title>
  <desc id="cc-desc">{escape(description)}</desc>
  <rect width="280" height="72" rx="12" fill="#0f172a"/>
  <rect x="0.5" y="0.5" width="279" height="71" rx="11.5" fill="none" stroke="#1e293b"/>
  <circle cx="40" cy="36" r="23" fill="{color}"/>
  <text x="40" y="43" text-anchor="middle" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="25" font-weight="800" fill="#ffffff">{escape(normalized)}</text>
  <text x="76" y="27" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="1.6" fill="#94a3b8">CLAUSECLEAR</text>
  <text x="76" y="46" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="14" font-weight="700" fill="#f8fafc">{escape(label)}</text>
  <text x="76" y="62" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="11" font-weight="600" fill="#cbd5e1">Grade {escape(normalized)} · {int(score)}/100</text>
</svg>
"""
