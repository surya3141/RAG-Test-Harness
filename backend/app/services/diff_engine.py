"""
RAG Test Harness — Diff Engine Service
Computes diffs between expected and actual RAG outputs
to highlight changes, insertions, deletions, and failure points.
"""

import difflib
from typing import Any, Optional

import structlog

logger = structlog.get_logger()


class DiffEngine:
    """
    Generates unified diffs and structured diff data for comparing
    expected vs. actual RAG outputs.
    """

    @staticmethod
    def compute_diff(
        expected: Optional[str],
        actual: Optional[str],
        context_lines: int = 3,
    ) -> dict[str, Any]:
        """
        Compute a diff between expected and actual text.

        Returns:
            {
                "diff_text": str (unified diff),
                "diff_data": {
                    "additions": int,
                    "deletions": int,
                    "changes": list[dict],
                    "similarity_ratio": float,
                },
            }
        """
        if expected is None and actual is None:
            return {"diff_text": None, "diff_data": None}

        expected_lines = (expected or "").splitlines(keepends=True)
        actual_lines = (actual or "").splitlines(keepends=True)

        # Unified diff
        diff = list(difflib.unified_diff(
            expected_lines,
            actual_lines,
            fromfile="expected",
            tofile="actual",
            n=context_lines,
        ))
        diff_text = "".join(diff)

        # Compute structured changes
        matcher = difflib.SequenceMatcher(None, expected_lines, actual_lines)
        changes = []
        additions = 0
        deletions = 0

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            elif tag == "insert":
                additions += j2 - j1
                changes.append({
                    "type": "addition",
                    "expected_start": i1,
                    "expected_end": i2,
                    "actual_start": j1,
                    "actual_end": j2,
                    "content": "".join(actual_lines[j1:j2]),
                })
            elif tag == "delete":
                deletions += i2 - i1
                changes.append({
                    "type": "deletion",
                    "expected_start": i1,
                    "expected_end": i2,
                    "actual_start": j1,
                    "actual_end": j2,
                    "content": "".join(expected_lines[i1:i2]),
                })
            elif tag == "replace":
                additions += j2 - j1
                deletions += i2 - i1
                changes.append({
                    "type": "change",
                    "expected_start": i1,
                    "expected_end": i2,
                    "actual_start": j1,
                    "actual_end": j2,
                    "expected_content": "".join(expected_lines[i1:i2]),
                    "actual_content": "".join(actual_lines[j1:j2]),
                })

        similarity_ratio = matcher.ratio()

        return {
            "diff_text": diff_text if diff_text else None,
            "diff_data": {
                "additions": additions,
                "deletions": deletions,
                "similarity_ratio": round(similarity_ratio, 4),
                "total_changes": len(changes),
                "changes": changes,
            },
        }

    @staticmethod
    def compute_context_diff(
        expected_contexts: Optional[list[str]],
        actual_contexts: Optional[list[str]],
    ) -> dict[str, Any]:
        """
        Compare expected vs. retrieved contexts.
        Returns overlap statistics and missing/extra contexts.
        """
        expected_set = set(expected_contexts or [])
        actual_set = set(actual_contexts or [])

        overlap = expected_set & actual_set
        missing = expected_set - actual_set
        extra = actual_set - expected_set

        precision = len(overlap) / len(actual_set) if actual_set else 0.0
        recall = len(overlap) / len(expected_set) if expected_set else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

        return {
            "overlap_count": len(overlap),
            "missing_count": len(missing),
            "extra_count": len(extra),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "missing_contexts": list(missing),
            "extra_contexts": list(extra),
        }

    @staticmethod
    def compute_inline_diff(expected: Optional[str], actual: Optional[str]) -> list[dict[str, Any]]:
        """
        Character-level inline diff for side-by-side display.
        Returns a list of segments with type: 'equal', 'insert', 'delete'.
        """
        expected_text = expected or ""
        actual_text = actual or ""

        matcher = difflib.SequenceMatcher(None, expected_text, actual_text)
        segments = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                segments.append({"type": "equal", "text": expected_text[i1:i2]})
            elif tag == "insert":
                segments.append({"type": "insert", "text": actual_text[j1:j2]})
            elif tag == "delete":
                segments.append({"type": "delete", "text": expected_text[i1:i2]})
            elif tag == "replace":
                segments.append({"type": "delete", "text": expected_text[i1:i2]})
                segments.append({"type": "insert", "text": actual_text[j1:j2]})

        return segments


def get_diff_engine() -> DiffEngine:
    return DiffEngine()
