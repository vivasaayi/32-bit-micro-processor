#!/usr/bin/env python3
"""Validate the generated 5 V HTML report and machine-readable evidence."""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path


BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports"
REPORT = REPORTS / "validation-report.html"
RESULTS = REPORTS / "qa-results.json"
VALID_STATUSES = {"PASS", "CONDITIONAL", "OPEN", "FAIL"}


def main() -> int:
    errors: list[str] = []
    if not REPORT.is_file() or not RESULTS.is_file():
        print("FAIL: validation-report.html or qa-results.json is missing", file=sys.stderr)
        return 1

    report = REPORT.read_text(encoding="utf-8")
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    checks = payload.get("checks", [])
    identities = [(item.get("group"), item.get("name")) for item in checks]
    if len(identities) != len(set(identities)):
        errors.append("check group/name identities are not unique")
    for item in checks:
        status = item.get("status")
        if status not in VALID_STATUSES:
            errors.append(f"invalid status for {item.get('group')}/{item.get('name')}")
        if html.escape(str(item.get("name"))) not in report:
            errors.append(f"check missing from HTML: {item.get('group')}/{item.get('name')}")

    expected_counts = {
        "pass": sum(item.get("status") == "PASS" for item in checks),
        "conditional": sum(item.get("status") == "CONDITIONAL" for item in checks),
        "open": sum(item.get("status") == "OPEN" for item in checks),
        "fail": sum(item.get("status") == "FAIL" for item in checks),
    }
    if payload.get("counts") != expected_counts:
        errors.append(f"count mismatch: payload={payload.get('counts')} expected={expected_counts}")

    hrefs = re.findall(r'href="([^"]+)"', report)
    for href in hrefs:
        if href.startswith(("http://", "https://", "#")):
            continue
        if not (REPORTS / href).resolve().exists():
            errors.append(f"broken local link: {href}")
    image_sources = re.findall(r'src="([^"]+)"', report)
    for source in image_sources:
        if source.startswith(("http://", "https://", "data:")):
            continue
        if not (REPORTS / source).resolve().exists():
            errors.append(f"broken local image: {source}")
    if "NOT CERTIFIED" not in report:
        errors.append("certification disclaimer missing")
    if expected_counts["fail"]:
        errors.append("machine-readable result set contains FAIL")

    if errors:
        print("FAIL: " + "; ".join(errors), file=sys.stderr)
        return 1
    print(
        f"PASS: validated {len(checks)} unique checks, {len(hrefs)} links, "
        f"{len(image_sources)} images, status counts, certification disclaimer, "
        "and zero automated failures"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
