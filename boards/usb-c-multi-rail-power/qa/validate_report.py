#!/usr/bin/env python3
"""Validate the generated HTML report structure and local evidence links."""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


QA = Path(__file__).resolve().parent
REPORT = QA / "report.html"
RESULTS = QA / "evidence" / "preflight-results.json"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Validator(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            if element_id in self.ids:
                self.errors.append(f"duplicate id: {element_id}")
            self.ids.add(element_id)
        for name in ("href", "src"):
            if attributes.get(name):
                self.links.append(attributes[name] or "")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag: str) -> None:
        if not self.stack:
            self.errors.append(f"unexpected closing tag: {tag}")
            return
        if self.stack[-1] != tag:
            self.errors.append(f"closing tag {tag} while {self.stack[-1]} is open")
            return
        self.stack.pop()


def main() -> int:
    validator = Validator()
    validator.feed(REPORT.read_text(encoding="utf-8"))
    validator.close()
    if validator.stack:
        validator.errors.append("unclosed tags: " + ", ".join(validator.stack))

    for target in validator.links:
        parsed = urlsplit(target)
        if parsed.scheme in {"http", "https", "mailto"}:
            continue
        if not parsed.path:
            if parsed.fragment and parsed.fragment not in validator.ids:
                validator.errors.append(f"missing anchor: #{parsed.fragment}")
            continue
        local_path = (QA / unquote(parsed.path)).resolve()
        if not local_path.exists():
            validator.errors.append(f"missing local target: {target}")
        if parsed.fragment and parsed.fragment not in validator.ids:
            validator.errors.append(f"missing anchor in local report: {target}")

    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    summary = payload["summary"]
    if summary != {"PASS": 28, "CONDITIONAL": 5, "OPEN": 7, "FAIL": 0}:
        validator.errors.append(f"unexpected preflight summary: {summary}")
    if "AUTOMATED PREFLIGHT PASS - PROTOTYPE GATES OPEN" not in REPORT.read_text(encoding="utf-8"):
        validator.errors.append("missing prototype-only pass verdict")

    if validator.errors:
        print("Report validation FAIL")
        for error in validator.errors:
            print(f"- {error}")
        return 1
    print(
        f"Report validation PASS: {len(validator.ids)} unique anchors, "
        f"{len(validator.links)} links/assets, 28/5/7/0 status matrix"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
