#!/usr/bin/env python3
"""Lint generated architecture SVGs: row/column symmetry, margins, wire orthogonality.

Usage: lint-diagrams.py <dir-or-file> [more...]

Checks:
  error  diagonal <line> segments (x1!=x2 and y1!=y2)
  error  non-orthogonal <path> segments (L/l/A/Q/C/T/S, non-axial moves)
  error  row symmetry: >=2 card/module rects sharing identical (y, h) must have
         equal inter-column gaps and equal outer margins
  error  column symmetry: x-clusters each covering >=60% of canvas height must
         have equal inter-column gaps and equal outer margins
  warn   content bbox (card/module rects only) margins skewed >15px any axis
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SVG = "{http://www.w3.org/2000/svg}"
TOL = 2.0
MARGIN_TOL = 15.0
CLUSTER_GAP = 40.0

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def frame_rects(root):
    out = []
    for r in root.iter(f"{SVG}rect"):
        if r.get("class") not in ("card", "module"):
            continue
        try:
            out.append(
                (
                    float(r.get("x", 0)),
                    float(r.get("y", 0)),
                    float(r.get("width", 0)),
                    float(r.get("height", 0)),
                )
            )
        except (TypeError, ValueError):
            pass
    return out


def wire_elements(root):
    def walk(el, in_defs=False):
        for child in el:
            if child.tag == f"{SVG}defs":
                yield from walk(child, True)
            elif not in_defs and child.tag in (f"{SVG}line", f"{SVG}path"):
                yield child
            else:
                yield from walk(child, in_defs)
    yield from walk(root)


PATH_TOKEN = re.compile(r"[MmLlHhVvZzAaQqCcTtSs]|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
PATH_COMMANDS = set("MmLlHhVvZzAaQqCcTtSs")


def check_segment(x1, y1, x2, y2, d):
    if abs(x1 - x2) > TOL and abs(y1 - y2) > TOL:
        err(f"diagonal path segment: ({x1},{y1})->({x2},{y2}) in {d[:60]}")


def check_path(d):
    tokens = PATH_TOKEN.findall(d)
    i = 0
    x = y = start_x = start_y = 0.0
    current = flagged = False
    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd in "Zz":
            if current:
                check_segment(x, y, start_x, start_y, d)
            x, y = start_x, start_y
            continue
        if cmd not in "MmLlHhVv":
            if not flagged:
                err(f"non-orthogonal path segment: {d[:60]}")
                flagged = True
            while i < len(tokens) and tokens[i] not in PATH_COMMANDS:
                i += 1
            continue
        if cmd in "Mm":
            if i + 1 >= len(tokens) or tokens[i + 1] in PATH_COMMANDS:
                continue
            nx, ny = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if cmd == "m" and current:
                nx, ny = nx + x, ny + y
            x, y = start_x, start_y = nx, ny
            current = True
            line_cmd = "l" if cmd == "m" else "L"
        else:
            line_cmd = cmd
        while i < len(tokens) and tokens[i] not in PATH_COMMANDS:
            if line_cmd in "Hh":
                nx = float(tokens[i]) + (x if line_cmd == "h" else 0)
                i += 1
                x = nx
                current = True
                continue
            if line_cmd in "Vv":
                ny = float(tokens[i]) + (y if line_cmd == "v" else 0)
                i += 1
                y = ny
                current = True
                continue
            if i + 1 >= len(tokens) or tokens[i + 1] in PATH_COMMANDS:
                break
            nx, ny = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if line_cmd == "l":
                nx, ny = nx + x, ny + y
            check_segment(x, y, nx, ny, d)
            x, y = nx, ny
            current = True


def check_wires(root):
    for el in wire_elements(root):
        if el.tag == f"{SVG}line":
            x1, y1 = float(el.get("x1")), float(el.get("y1"))
            x2, y2 = float(el.get("x2")), float(el.get("y2"))
            if abs(x1 - x2) > TOL and abs(y1 - y2) > TOL:
                err(f"diagonal wire: ({x1},{y1})->({x2},{y2})")
            continue
        d = el.get("d") or ""
        check_path(d)


def content_span(rects):
    return min(r[0] for r in rects), max(r[0] + r[2] for r in rects)


def check_rows(rects, w):
    span_l, span_r = content_span(rects)
    groups = {}
    for x, y, rw, rh in rects:
        groups.setdefault((y, rh), []).append((x, rw))
    for (y, rh), items in groups.items():
        if len(items) < 2:
            continue
        items.sort()
        xs = [i[0] for i in items]
        rights = [x + rw for x, rw in items]
        gaps = [xs[i + 1] - rights[i] for i in range(len(items) - 1)]
        if max(gaps) - min(gaps) > TOL:
            err(f"row y={y} h={rh}: gaps {gaps} not equal")
        if xs[0] == span_l and rights[-1] == span_r:
            margins = xs[0], w - rights[-1]
            if abs(margins[0] - margins[1]) > TOL:
                err(f"row y={y} h={rh}: margins {margins} not equal")


def check_columns(rects, w, h):
    xsorted = sorted(rects)
    clusters = []
    for r in xsorted:
        if clusters and r[0] - clusters[-1][-1][0] <= CLUSTER_GAP:
            clusters[-1].append(r)
        else:
            clusters.append([r])
    columns = [c for c in clusters if sum(r[3] for r in c) >= 0.6 * h]
    if len(columns) < 3:
        return
    lefts = [min(r[0] for r in c) for c in columns]
    rights = [max(r[0] + r[2] for r in c) for c in columns]
    gaps = [lefts[i + 1] - rights[i] for i in range(len(columns) - 1)]
    if max(gaps) - min(gaps) > TOL:
        err(f"columns: gaps {gaps} not equal")
    span_l, span_r = content_span(rects)
    if lefts[0] == span_l and rights[-1] == span_r:
        margins = lefts[0], w - rights[-1]
        if abs(margins[0] - margins[1]) > TOL:
            err(f"columns: margins {margins} not equal")


def check_bbox(rects, w, h):
    if not rects:
        return
    l = min(r[0] for r in rects)
    t = min(r[1] for r in rects)
    r_ = max(r[0] + r[2] for r in rects)
    b = max(r[1] + r[3] for r in rects)
    if abs(l - (w - r_)) > MARGIN_TOL:
        warn(f"content margins horizontal {l:.0f}/{w - r_:.0f} differ")
    if abs(t - (h - b)) > MARGIN_TOL:
        warn(f"content margins vertical {t:.0f}/{h - b:.0f} differ")


def lint(path):
    global errors, warnings
    errors, warnings = [], []
    root = ET.parse(path).getroot()
    vb = [float(n) for n in root.get("viewBox").split()]
    w, h = vb[2], vb[3]
    rects = frame_rects(root)
    check_wires(root)
    check_rows(rects, w)
    check_columns(rects, w, h)
    check_bbox(rects, w, h)
    return errors, warnings


def main():
    files = []
    for arg in sys.argv[1:]:
        p = Path(arg)
        files += sorted(p.glob("*.svg")) if p.is_dir() else [p]
    if not files:
        sys.exit("usage: lint-diagrams.py <dir-or-file> [more...]")
    bad = 0
    for f in files:
        errs, warns = lint(f)
        status = "FAIL" if errs else ("WARN" if warns else "ok")
        print(f"{status}  {f.name}")
        for m in errs + warns:
            print(f"      {m}")
        bad += bool(errs)
    print(f"{len(files)} files, {bad} failed")
    sys.exit(1 if bad else 0)


main()
