#!/usr/bin/env python3
"""Validate Compute Commons contributor-ready repository invariants."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "README.md",
    "ROADMAP.md",
    "CONTRIBUTING.md",
    "AGENTS.md",
    "PROGRESS.md",
    "BLOCKERS.md",
    "LICENSE",
    "tanduna/quests.json",
    ".github/review-models.json",
]

VALID_DIFFICULTIES = {"good-first-issue", "small", "medium", "hard"}
VALID_SIZES = {"S", "M", "L"}
MIN_QUESTS, MAX_QUESTS = 6, 100
MAX_WAVE = 7


def validate_license(errors: list[str]) -> None:
    license_path = ROOT / "LICENSE"
    if not license_path.is_file():
        return
    text = license_path.read_text(encoding="utf-8")
    first_line = text.splitlines()[0].strip() if text.splitlines() else ""
    if first_line != "GNU AFFERO GENERAL PUBLIC LICENSE":
        errors.append(f"LICENSE first line mismatch: {first_line!r}")
    if "Version 3, 19 November 2007" not in text[:200]:
        errors.append("LICENSE missing AGPL v3 version header")


def validate_quests(errors: list[str]) -> None:
    quests_path = ROOT / "tanduna/quests.json"
    if not quests_path.is_file():
        return
    try:
        data = json.loads(quests_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"tanduna/quests.json invalid JSON: {exc}")
        return

    if data.get("project") != "compute-commons":
        errors.append("tanduna/quests.json: project must be 'compute-commons'")
    if data.get("license") != "AGPL-3.0":
        errors.append("tanduna/quests.json: license must be 'AGPL-3.0'")

    quests = data.get("quests")
    if not isinstance(quests, list) or not (MIN_QUESTS <= len(quests) <= MAX_QUESTS):
        found = len(quests) if isinstance(quests, list) else type(quests).__name__
        errors.append(
            f"tanduna/quests.json: expected {MIN_QUESTS}-{MAX_QUESTS} quests, found {found}"
        )
        return

    ids: set[str] = set()
    deps_map: dict[str, list[str]] = {}
    for idx, q in enumerate(quests):
        prefix = f"quest[{idx}]"
        if not isinstance(q, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        qid = q.get("id")
        if not isinstance(qid, str) or not qid.strip():
            errors.append(f"{prefix}: missing non-empty id")
            continue
        if qid in ids:
            errors.append(f"{qid}: duplicate quest id")
        ids.add(qid)

        for field in ("title", "milestone", "objective", "test_command", "expected_deliverable"):
            val = q.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{qid}: missing non-empty string field {field!r}")

        criteria = q.get("acceptance_criteria")
        if (
            not isinstance(criteria, list)
            or len(criteria) < 2
            or not all(isinstance(c, str) and c.strip() for c in criteria)
        ):
            errors.append(f"{qid}: acceptance_criteria must be a list of >=2 non-empty strings")

        scope = q.get("scope_paths")
        if (
            not isinstance(scope, list)
            or len(scope) < 1
            or not all(isinstance(s, str) and s.strip() for s in scope)
        ):
            errors.append(f"{qid}: scope_paths must be a non-empty list of strings")

        diff = q.get("difficulty")
        if diff not in VALID_DIFFICULTIES:
            errors.append(f"{qid}: difficulty {diff!r} not in {sorted(VALID_DIFFICULTIES)}")

        if "wave" in q:
            wave = q["wave"]
            if isinstance(wave, bool) or not isinstance(wave, int) or not 1 <= wave <= MAX_WAVE:
                errors.append(f"{qid}: wave must be an integer from 1 to {MAX_WAVE}")
        if "size" in q and (not isinstance(q["size"], str) or q["size"] not in VALID_SIZES):
            errors.append(f"{qid}: size {q['size']!r} not in {sorted(VALID_SIZES)}")

        labels = q.get("labels")
        if not isinstance(labels, list) or "quest" not in labels:
            errors.append(f"{qid}: labels must include 'quest'")

        deps = q.get("depends_on")
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            errors.append(f"{qid}: depends_on must be a list of strings")
        else:
            deps_map[qid] = deps

    for qid, deps in deps_map.items():
        for dep in deps:
            if dep == qid:
                errors.append(f"{qid}: depends on itself")
            elif dep not in ids:
                errors.append(f"{qid}: unknown dependency {dep!r}")

    # Detect dependency cycles via DFS
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> None:
        if node in visiting:
            errors.append(f"Dependency cycle involving {node!r}")
            return
        if node in visited:
            return
        visiting.add(node)
        for dep in deps_map.get(node, []):
            if dep in deps_map:
                dfs(dep)
        visiting.remove(node)
        visited.add(node)

    for qid in deps_map:
        dfs(qid)


def validate_review_models(errors: list[str]) -> None:
    path = ROOT / ".github/review-models.json"
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f".github/review-models.json invalid JSON: {exc}")
        return
    models = data.get("models")
    if not isinstance(models, dict) or not models:
        errors.append(".github/review-models.json: 'models' must be a non-empty object")
        return
    for model_id, family in models.items():
        if (
            not isinstance(model_id, str)
            or not model_id.strip()
            or not isinstance(family, str)
            or not family.strip()
        ):
            errors.append(f".github/review-models.json: invalid entry {model_id!r} -> {family!r}")
    required_families = {"anthropic", "openai", "google"}
    present_families = {v for v in models.values() if isinstance(v, str)}
    missing_families = sorted(required_families - present_families)
    if missing_families:
        errors.append(
            f".github/review-models.json: missing required review families {missing_families}"
        )


def validate_existing_json(errors: list[str]) -> None:
    for rel in ("project-plan.json", "task-contracts.json"):
        p = ROOT / rel
        if p.is_file():
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON: {exc}")


def main() -> int:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        p = ROOT / rel
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"Missing or empty required file: {rel}")

    validate_license(errors)
    validate_quests(errors)
    validate_review_models(errors)
    validate_existing_json(errors)

    if errors:
        print("VALIDATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("VALIDATION PASSED: all contributor-ready invariants satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
