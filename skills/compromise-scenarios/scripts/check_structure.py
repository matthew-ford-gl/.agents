#!/usr/bin/env python3
"""Validate that a compromise-scenarios document matches the fixed structure.

Usage: python check_structure.py <path-to-compromise-scenarios.md>

Exit code 0 when the structure is valid, 1 when it is not, 2 on a usage error.
Checks structure and cross-references only. It cannot judge whether a claim is true.
"""

import re
import sys
from pathlib import Path

SECTIONS = [
    "How to read this document",
    "Trust map",
    "Key and secret inventory",
    "What already holds",
    "Cross-cutting findings",
    "What a valid credential lets an attacker do",
    "Scenarios",
    "Recovery order for the worst case",
    "Gap register",
    "Suggested first fixes",
    "Unverified assumptions",
    "Testing the answers",
    "Maintenance",
]

STATUSES = ["Holds", "Partial", "Gap"]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
GAP_TYPES = ["code", "infra", "runbook", "verify"]
GAP_STATUSES = ["Open", "Decided", "Done", "Accepted"]
EVIDENCE = ["Code", "Doc", "Inferred", "Unknown"]

SCENARIO_LABELS = [
    "Compromised",
    "Exposure",
    "Attacker capability",
    "What limits the attacker",
    "Detection today",
    "Recovery today",
    "Fix direction",
]
OPTIONAL_LABEL = "Interim runbook"

TABLES = {
    2: ["Relationship", "Trust anchor", "Where the secret or private key lives", "Where verifiers hold it", "Evidence"],
    3: ["Secret or key", "Purpose", "Used by", "Usable by today", "Rotation today"],
    4: ["Control", "Evidence", "Effect"],
    7: ["ID", "Scenario", "Status", "Severity"],
    9: ["ID", "Severity", "Type", "Gap", "Proposed fix", "Scenarios", "Status"],
    11: ["Item", "Why it matters", "How to verify"],
    12: ["Test", "Proves", "Pass criterion"],
}

errors = []


def err(message):
    errors.append(message)


def slug(heading):
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


def split_row(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def parse(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    in_fence = False
    headings = []
    body = []
    for index, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
        body.append((line, in_fence))
        if not in_fence and re.match(r"^#{1,6} ", line):
            level = len(line) - len(line.lstrip("#"))
            headings.append((index, level, line[level:].strip()))
    return lines, body, headings


def section_range(headings, lines, start_index):
    """Lines of a heading's body, up to the next heading of the same or higher level."""
    idx, level, _ = headings[start_index]
    end = len(lines)
    for jdx, jlevel, _ in headings[start_index + 1:]:
        if jlevel <= level:
            end = jdx
            break
    return idx + 1, end


def find_tables(lines, start, end):
    """Return a list of (header_cells, rows) for markdown tables in lines[start:end], skipping code fences."""
    tables = []
    i = start
    in_fence = False
    while i < end:
        line = lines[i]
        if line.startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("|") and i + 1 < end and re.match(r"^\|\s*:?-{3,}", lines[i + 1]):
            header = split_row(line)
            rows = []
            j = i + 2
            while j < end and lines[j].startswith("|"):
                rows.append(split_row(lines[j]))
                j += 1
            tables.append((header, rows))
            i = j
            continue
        i += 1
    return tables


def check_table(number, tables):
    want = TABLES[number]
    for header, rows in tables:
        if header == want:
            if not rows:
                err(f"Section {number}: the '{want[0]}' table has no rows")
            return rows
    err(f"Section {number}: missing table with columns: {' | '.join(want)}")
    return []


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"not a file: {path}")
        return 2

    lines, body, headings = parse(path)
    text = "\n".join(lines)
    if not headings:
        err("The document has no headings")
        return finish()

    h1 = [h for h in headings if h[1] == 1]
    if len(h1) != 1:
        err(f"Expected exactly one H1, found {len(h1)}")
    elif headings[0][1] != 1:
        err("The H1 must be the first heading")

    first_h2 = next((h[0] for h in headings if h[1] == 2), len(lines))
    top = "\n".join(lines[:first_h2])
    for label in ("Deliverable type", "Companion documents", "Last reviewed against source"):
        if f"**{label}:**" not in top:
            err(f"Top blockquote is missing '**{label}:**'")
    if not re.search(r"\*\*Last reviewed against source:\*\*\s*\d{4}-\d{2}-\d{2}", top):
        err("'Last reviewed against source' must be followed by a YYYY-MM-DD date")

    h2 = [(i, h) for i, h in enumerate(headings) if h[1] == 2]
    names = []
    numbers = []
    for _, (_, _, title) in h2:
        m = re.match(r"^(\d+)\. (.+)$", title)
        if not m:
            err(f"H2 '{title}' must be written as 'N. Title'")
            continue
        numbers.append(int(m.group(1)))
        names.append(m.group(2))
    if names != SECTIONS or numbers != list(range(1, len(SECTIONS) + 1)):
        err("H2 sections must be exactly, in order: " + "; ".join(f"{n}. {s}" for n, s in enumerate(SECTIONS, 1)))
        err("Found: " + "; ".join(f"{n}. {s}" for n, s in zip(numbers, names)))
        return finish()

    ranges = {}
    for number, (hi, _) in enumerate(h2, 1):
        ranges[number] = section_range(headings, lines, hi)

    def sec_text(number):
        s, e = ranges[number]
        return "\n".join(lines[s:e])

    # Section 1
    s1 = sec_text(1)
    for word in STATUSES + SEVERITIES + EVIDENCE:
        if not re.search(rf"\b{word}\b", s1):
            err(f"Section 1 must define '{word}'")
    for t in GAP_TYPES:
        if t not in s1:
            err(f"Section 1 must mention gap type '{t}'")

    # Section 2
    s, e = ranges[2]
    if not any(l.startswith("```mermaid") for l in lines[s:e]):
        err("Section 2 must contain a mermaid diagram")
    check_table(2, find_tables(lines, s, e))

    # Sections 3, 4
    for n in (3, 4):
        s, e = ranges[n]
        check_table(n, find_tables(lines, s, e))

    # Section 5
    if not re.search(r"^1\. ", sec_text(5), re.M):
        err("Section 5 must be a numbered list of findings")

    # Section 6
    s, e = ranges[6]
    sub6 = [h for h in headings if h[1] == 3 and s <= h[0] < e]
    if not sub6:
        err("Section 6 must have at least one '### 6.n' subsection")
    for _, _, title in sub6:
        if not re.match(r"^6\.\d+ ", title):
            err(f"Section 6 subsection '{title}' must start with '6.n '")

    # Section 7
    s, e = ranges[7]
    index_rows = check_table(7, find_tables(lines, s, e))
    scen_heads = [h for h in headings if h[1] == 3 and s <= h[0] < e]
    scen = []
    for idx_line, _, title in scen_heads:
        m = re.match(r"^S(\d+): (.+)$", title)
        if not m:
            err(f"Section 7 subsection '{title}' must be written as 'S<n>: Title'")
            continue
        scen.append((int(m.group(1)), m.group(2), idx_line))
    ids = [n for n, _, _ in scen]
    if ids != list(range(len(ids))):
        err(f"Scenarios must be numbered S0, S1, ... in order; found {ids}")
    if ids and ids[0] != 0:
        err("The first scenario must be S0 (the whole primary store is read)")
    if scen and scen[-1][1] != "Not yet assessed":
        err("The last scenario must be titled 'Not yet assessed'")

    index = {}
    for row in index_rows:
        if len(row) == 4 and re.match(r"^S\d+$", row[0]):
            index[int(row[0][1:])] = row
    if sorted(index) != ids:
        err(f"Scenario index IDs {sorted(index)} do not match scenario sections {ids}")

    scenario_gaps = {}
    for pos, (num, title, start) in enumerate(scen):
        end = scen[pos + 1][2] if pos + 1 < len(scen) else e
        chunk = lines[start + 1:end]
        chunk_text = "\n".join(chunk)
        head = re.search(
            r"^\*\*Status:\*\* (\w+) \| \*\*Severity:\*\* (\w+) \| \*\*Gaps:\*\* (none|G-\d+(?:, G-\d+)*)\s*$",
            chunk_text,
            re.M,
        )
        if not head:
            err(f"S{num}: needs a line '**Status:** X | **Severity:** Y | **Gaps:** G-nn, G-nn' (or 'none')")
            continue
        status, severity, gaps = head.groups()
        if status not in STATUSES:
            err(f"S{num}: status '{status}' must be one of {STATUSES}")
        if severity not in SEVERITIES:
            err(f"S{num}: severity '{severity}' must be one of {SEVERITIES}")
        if num in index and (index[num][2] != status or index[num][3] != severity):
            err(f"S{num}: index says {index[num][2]}/{index[num][3]} but the section says {status}/{severity}")
        if num in index and index[num][1] != title:
            err(f"S{num}: index title '{index[num][1]}' differs from section title '{title}'")
        scenario_gaps[num] = [] if gaps == "none" else gaps.split(", ")
        if title == "Not yet assessed":
            continue
        positions = []
        for label in SCENARIO_LABELS:
            m = re.search(rf"^\*\*{re.escape(label)}:\*\*", chunk_text, re.M)
            if not m:
                err(f"S{num}: missing '**{label}:**'")
                positions.append(None)
            else:
                positions.append(m.start())
        found = [p for p in positions if p is not None]
        if found != sorted(found):
            err(f"S{num}: labels are out of order; expected {' > '.join(SCENARIO_LABELS)}")
        opt = re.search(rf"^\*\*{OPTIONAL_LABEL}:\*\*", chunk_text, re.M)
        if opt and all(p is not None for p in positions):
            if not positions[5] < opt.start() < positions[6]:
                err(f"S{num}: '**{OPTIONAL_LABEL}:**' must sit between 'Recovery today' and 'Fix direction'")

    # Section 8
    s8 = sec_text(8)
    if not re.search(r"^1\. ", s8, re.M):
        err("Section 8 must be a numbered list of recovery steps")
    step_blocks = re.findall(r"^\d+\. .*(?:\n(?!\d+\. |\n).*)*", s8, re.M)
    for step in step_blocks:
        if re.search(r"\*\*blocked\*\*", step, re.I) and not re.search(r"G-\d+", step):
            err(f"Section 8: a 'blocked' step must name the gap that blocks it (G-nn): {step[:50]}")

    # Section 9
    s, e = ranges[9]
    gap_rows = check_table(9, find_tables(lines, s, e))
    gap_ids = []
    gap_status = {}
    for row in gap_rows:
        if len(row) != 7:
            err(f"Section 9: row has {len(row)} cells, expected 7: {row[:1]}")
            continue
        gid, sev, typ, _, _, refs, status = row
        if not re.match(r"^G-\d{2,}$", gid):
            err(f"Section 9: gap id '{gid}' must look like G-01")
        gap_ids.append(gid)
        gap_status[gid] = status
        if sev not in SEVERITIES:
            err(f"{gid}: severity '{sev}' must be one of {SEVERITIES}")
        if typ not in GAP_TYPES:
            err(f"{gid}: type '{typ}' must be one of {GAP_TYPES}")
        if status not in GAP_STATUSES:
            err(f"{gid}: status '{status}' must be one of {GAP_STATUSES}")
        for ref in re.split(r",\s*", refs):
            if not re.match(r"^S\d+$", ref) or int(ref[1:]) not in ids:
                err(f"{gid}: scenario reference '{ref}' does not match a scenario")
    if len(gap_ids) != len(set(gap_ids)):
        err("Section 9: duplicate gap ids")

    # Cross references
    known = set(gap_ids)
    referenced = set()
    for num, gaps in scenario_gaps.items():
        for g in gaps:
            referenced.add(g)
            if g not in known:
                err(f"S{num}: lists {g}, which is not in the gap register")
    for g in sorted(known - referenced):
        if gap_status.get(g) not in ("Done", "Accepted"):
            err(f"{g}: in the gap register but no scenario lists it (only Done or Accepted gaps may be unreferenced)")
    for g in sorted(set(re.findall(r"\bG-\d+\b", text)) - known):
        err(f"{g} appears in the text but not in the gap register")

    # Section 10
    s10 = sec_text(10)
    items = re.findall(r"^\d+\. .*$", s10, re.M)
    if not items:
        err("Section 10 must be a numbered list")
    for item in items:
        if not re.search(r"G-\d+", item):
            err(f"Section 10: item has no gap id: {item[:60]}")

    # Sections 11, 12
    for n in (11, 12):
        s, e = ranges[n]
        check_table(n, find_tables(lines, s, e))

    # Section 13
    if len(sec_text(13).strip()) < 40:
        err("Section 13 must state when to review the document")

    # Anchors
    slugs = {slug(t) for _, _, t in headings}
    for line, fenced in body:
        if fenced or line.startswith("```"):
            continue
        for m in re.finditer(r"\]\(#([^)]+)\)", line):
            if m.group(1) not in slugs:
                err(f"Broken anchor link: #{m.group(1)}")

    return finish()


def finish():
    if errors:
        print(f"FAIL: {len(errors)} problem(s)")
        for message in errors:
            print(f"  - {message}")
        return 1
    print("OK: structure matches the compromise-scenarios template")
    return 0


if __name__ == "__main__":
    sys.exit(main())
