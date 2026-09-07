from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
import posixpath
from collections import Counter
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
N = "{" + NS_MAIN + "}"
R = "{" + NS_REL + "}"
PR = "{" + NS_PKG_REL + "}"
KEYWORDS = (
    "definition", "defination", "meaning", "assumption", "example", "formula",
    "calculation", "rule", "procedure", "process", "faq", "question", "answer",
    "note", "description", "input", "output", "requirement", "staffing", "gap",
    "capacity", "training", "shrinkage", "service level", "occupancy", "aht",
    "fte", "headcount", "hours", "volume", "forecast", "productivity",
)

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def clean(value, limit=260):
    if value is None:
        return ""
    value = str(value).replace("\r", "\\r").replace("\n", "\\n")
    return value if len(value) <= limit else value[: limit - 3] + "..."

def parse_xml(zf, name):
    return ET.fromstring(zf.read(name))

def read_shared_strings(zf):
    try:
        root = parse_xml(zf, "xl/sharedStrings.xml")
    except KeyError:
        return []
    return ["".join(t.text or "" for t in si.iter(N + "t")) for si in root.findall(N + "si")]

def sheet_paths(zf):
    wb = parse_xml(zf, "xl/workbook.xml")
    rels = parse_xml(zf, "xl/_rels/workbook.xml.rels")
    targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall(PR + "Relationship")}
    out = []
    for s in wb.find(N + "sheets"):
        target = targets[s.attrib[R + "id"]]
        path = target[1:] if target.startswith("/") else "xl/" + target.lstrip("/")
        out.append({"title": s.attrib["name"], "state": s.attrib.get("state", "visible"), "sheetId": s.attrib.get("sheetId"), "path": path})
    defined = []
    dns = wb.find(N + "definedNames")
    if dns is not None:
        for dn in dns.findall(N + "definedName"):
            defined.append(dict(dn.attrib, attr_text=dn.text or ""))
    props = {}
    try:
        core = parse_xml(zf, "docProps/core.xml")
        for child in core:
            props[child.tag.split("}")[-1]] = child.text
    except KeyError:
        pass
    return out, defined, props

def parse_ref(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref or "")
    if not m:
        return (0, 0)
    col = 0
    for ch in m.group(1):
        col = col * 26 + ord(ch) - 64
    return int(m.group(2)), col

def cell_value(cell, shared):
    typ = cell.attrib.get("t")
    if typ == "inlineStr":
        return "".join(t.text or "" for t in cell.iter(N + "t"))
    v = cell.find(N + "v")
    raw = v.text if v is not None else None
    if raw is None:
        return None
    if typ == "s":
        try:
            return shared[int(raw)]
        except (ValueError, IndexError):
            return raw
    if typ == "b":
        return raw == "1"
    return raw

def normalize_formula(formula):
    if not formula:
        return ""
    s = re.sub(r"\$?[A-Z]{1,3}\$?\d+", "CELL", formula.upper())
    return re.sub(r"\b\d+(?:\.\d+)?\b", "NUM", s)

def audit_sheet(zf, info, shared):
    root = ET.parse(zf.open(info["path"])).getroot()
    dim = root.find(N + "dimension")
    dimension = dim.attrib.get("ref") if dim is not None else None
    merged = [mc.attrib.get("ref") for mc in root.findall(N + "mergeCells/" + N + "mergeCell")]
    tables = [{"relation_id": x.attrib.get(R + "id")} for x in root.findall(N + "tableParts/" + N + "tablePart")]
    validations = []
    for dv in root.findall(N + "dataValidations/" + N + "dataValidation"):
        validations.append({"type": dv.attrib.get("type"), "sqref": dv.attrib.get("sqref"), "formula1": dv.findtext(N + "formula1") or ""})
    formulas, formula_patterns = [], Counter()
    candidate_rows, row_previews, tail_rows = [], [], []
    row_count = nonempty_count = 0
    min_row = min_col = 10**9
    max_row = max_col = 0
    sheet_data = root.find(N + "sheetData")
    if sheet_data is not None:
        for row in sheet_data.findall(N + "row"):
            row_count += 1
            rnum = int(row.attrib.get("r", row_count))
            row_vals, candidate = [], False
            for cell in row.findall(N + "c"):
                ref = cell.attrib.get("r", "")
                r, c = parse_ref(ref)
                formula_node = cell.find(N + "f")
                formula = formula_node.text if formula_node is not None else None
                val = cell_value(cell, shared)
                if val is not None or formula is not None:
                    nonempty_count += 1
                    min_row, min_col = min(min_row, r), min(min_col, c)
                    max_row, max_col = max(max_row, r), max(max_col, c)
                    row_vals.append(f"{ref}={clean(val)}" + (f" [FORMULA: {clean(formula)}]" if formula is not None else ""))
                if formula is not None:
                    formula_patterns[normalize_formula(formula)] += 1
                    if len(formulas) < 500:
                        formulas.append({"cell": ref, "formula": formula, "value": val})
                if isinstance(val, str) and any(k in val.lower() for k in KEYWORDS):
                    candidate = True
            if row_vals:
                item = {"row": rnum, "cells": row_vals}
                if len(row_previews) < 80:
                    row_previews.append(item)
                tail_rows.append(item)
                if len(tail_rows) > 20:
                    tail_rows.pop(0)
                if candidate and len(candidate_rows) < 500:
                    candidate_rows.append(item)
    bounds = None if nonempty_count == 0 else {"min_row": min_row, "max_row": max_row, "min_col": min_col, "max_col": max_col}
    return {**info, "dimension": dimension, "row_count": row_count, "nonempty_cells": nonempty_count,
            "nonempty_bounds": bounds, "formulas": formulas, "formula_count": sum(formula_patterns.values()),
            "formula_patterns": dict(formula_patterns.most_common()), "row_previews": row_previews,
            "candidate_rows": candidate_rows, "tail_rows": tail_rows, "merged_ranges": merged,
            "tables": tables, "data_validations": validations}

def table_details(zf, sheet_reports):
    for s in sheet_reports:
        if not s["tables"]:
            continue
        rel_path = str(Path(s["path"]).parent / "_rels" / (Path(s["path"]).name + ".rels"))
        try:
            relroot = parse_xml(zf, rel_path)
        except KeyError:
            continue
        rel_targets = {x.attrib.get("Id"): x.attrib.get("Target") for x in relroot.findall(PR + "Relationship")}
        resolved = []
        for t in s["tables"]:
            target = rel_targets.get(t["relation_id"])
            if not target:
                resolved.append(t)
                continue
            table_path = posixpath.normpath(posixpath.join(posixpath.dirname(s["path"]), target))
            try:
                tr = parse_xml(zf, table_path)
                cols = [c.attrib.get("name") for c in tr.findall(N + "tableColumns/" + N + "tableColumn")]
                resolved.append({"name": tr.attrib.get("name"), "ref": tr.attrib.get("ref"), "columns": cols, "relation_id": t["relation_id"]})
            except KeyError:
                resolved.append(t)
        s["tables"] = resolved

def workbook_report(path):
    with zipfile.ZipFile(path) as zf:
        sheets, defined_names, props = sheet_paths(zf)
        shared = read_shared_strings(zf)
        reports = [audit_sheet(zf, s, shared) for s in sheets]
        table_details(zf, reports)
        return {"path": str(path), "filename": path.name, "size_bytes": path.stat().st_size,
                "sha256": sha256(path), "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                "workbook_properties": props, "defined_names": defined_names,
                "sheet_count": len(reports), "sheets": reports}

files = [Path(p) for p in sys.argv[1:]]
reports = [workbook_report(p) for p in files]
out = Path("work")
out.mkdir(exist_ok=True)
(out / "xlsx_audit.json").write_text(json.dumps(reports, indent=2, ensure_ascii=False), encoding="utf-8")
lines = []
for rep in reports:
    lines += [f"# {rep['filename']}", f"Path: {rep['path']}", f"Size: {rep['size_bytes']} bytes; SHA-256: {rep['sha256']}",
              f"Sheets ({rep['sheet_count']}): " + ", ".join(f"{s['title']} [{s['state']}]" for s in rep['sheets'])]
    if rep["defined_names"]:
        lines.append("Defined names:")
        lines.extend(f"- {x}" for x in rep["defined_names"])
    for s in rep["sheets"]:
        lines += [f"\n## Sheet: {s['title']} [{s['state']}]\n", f"XML path: {s['path']}; dimension: {s['dimension']}; rows: {s['row_count']}; nonempty cells: {s['nonempty_cells']}; bounds: {s['nonempty_bounds']}",
                  f"Merged ranges: {', '.join(s['merged_ranges']) or '(none)' }", f"Tables: {json.dumps(s['tables'], ensure_ascii=False)}",
                  f"Data validations: {json.dumps(s['data_validations'], ensure_ascii=False)}", f"Formula count: {s['formula_count']}; formula patterns: {json.dumps(s['formula_patterns'], ensure_ascii=False)}", "Formula sample:"]
        lines.extend(f"- {f['cell']}: {f['formula']} [value={clean(f['value'])}]" for f in s['formulas'])
        lines.append("Row preview:")
        lines.extend(f"{x['row']:>5}: " + " | ".join(x['cells']) for x in s['row_previews'])
        if s['candidate_rows']:
            lines.append("Candidate semantic rows:")
            lines.extend(f"{x['row']:>5}: " + " | ".join(x['cells']) for x in s['candidate_rows'])
        lines.append("Tail rows:")
        lines.extend(f"{x['row']:>5}: " + " | ".join(x['cells']) for x in s['tail_rows'])
        lines.append("\n---\n")
(out / "xlsx_dump.md").write_text("\n".join(lines), encoding="utf-8")
print(json.dumps({"workbooks": len(reports), "sheets": sum(r["sheet_count"] for r in reports), "xlsx_json": str(out / "xlsx_audit.json"), "xlsx_dump": str(out / "xlsx_dump.md")}, indent=2))
