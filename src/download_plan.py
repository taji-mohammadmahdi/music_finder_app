"""Utilities for ordering selected download candidates and safe fallbacks."""

from src.config import MAX_FALLBACK_SCORE_GAP, MIN_FALLBACK_SCORE


def build_download_order(candidates: list[dict], selected_index: int) -> list[dict]:
    """Try the user's selection first, then only sufficiently close matches."""
    if not candidates:
        return []
    if not 0 <= selected_index < len(candidates):
        raise IndexError("Selected candidate index is out of range.")

    selected = candidates[selected_index]
    selected_score = int(selected.get("score", 0))
    fallback_floor = max(MIN_FALLBACK_SCORE, selected_score - MAX_FALLBACK_SCORE_GAP)

    ordered = [selected]
    for index, candidate in enumerate(candidates):
        if index == selected_index:
            continue
        if int(candidate.get("score", 0)) >= fallback_floor:
            ordered.append(candidate)
    return ordered
