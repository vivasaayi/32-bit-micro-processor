#!/usr/bin/env python3
"""Validate the generated HTML report and its machine-readable result set."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


QA = Path(__file__).resolve().parent
REPORT = QA / "report.html"
RESULTS = QA / "evidence" / "test-results.json"


def main() -> int:
    errors: list[str] = []
    if not REPORT.is_file() or not RESULTS.is_file():
        print("FAIL: report.html or evidence/test-results.json is missing", file=sys.stderr)
        return 1
    report = REPORT.read_text(encoding="utf-8")
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    tests = payload["results"]
    ids = [item["test_id"] for item in tests]
    if len(ids) != len(set(ids)):
        errors.append("test IDs are not unique")
    for item in tests:
        if item["status"] not in {"PASS", "CONDITIONAL", "OPEN", "FAIL"}:
            errors.append(f"invalid status for {item['test_id']}")
        if item["test_id"] not in report:
            errors.append(f"{item['test_id']} missing from HTML")
    hrefs = re.findall(r'href="([^"]+)"', report)
    for href in hrefs:
        if href.startswith(("http://", "https://", "#")):
            continue
        target = (QA / href).resolve()
        if not target.exists():
            errors.append(f"broken local link: {href}")
    image_sources = re.findall(r'src="([^"]+)"', report)
    for source in image_sources:
        if source.startswith(("http://", "https://", "data:")):
            continue
        if not (QA / source).resolve().exists():
            errors.append(f"broken local image: {source}")
    if "NOT CERTIFIED" not in report:
        errors.append("certification disclaimer missing")
    if payload["counts"].get("FAIL", 0):
        errors.append("machine-readable result set contains FAIL")
    if errors:
        print("FAIL: " + "; ".join(errors), file=sys.stderr)
        return 1
    print(
        f"PASS: validated {len(tests)} unique tests, {len(hrefs)} links, "
        f"{len(image_sources)} images, "
        "certification disclaimer, and zero automated failures"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
