"""Zero-dependency pure-Python read-only PDF page-box inspector.

Reads MediaBox, CropBox, TrimBox, Rotate, and UserUnit in document page order,
supporting inherited /Pages attributes and FlateDecode /ObjStm object streams.
Never modifies input PDF files.
"""

from __future__ import annotations

import re
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_OBJ_RE = re.compile(rb"(?:^|[\r\n])\s*(\d+)\s+(\d+)\s+obj\b(.*?)\bendobj\b", re.DOTALL)
_ROOT_RE = re.compile(rb"/Root\s+(\d+)\s+\d+\s+R\b")
_REF_RE = re.compile(rb"(\d+)\s+\d+\s+R\b")
_NUM_RE = rb"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
_BOX_NAMES = ("MediaBox", "CropBox", "TrimBox")


def _dict_head(raw: bytes) -> bytes:
    idx = raw.find(b"stream")
    return raw[:idx] if idx != -1 else raw


def _parse_int(body: bytes, name: bytes) -> Optional[int]:
    m = re.search(rb"/" + name + rb"\s+([+-]?\d+)\b", body)
    return int(m.group(1)) if m else None


def _parse_float(body: bytes, name: bytes) -> Optional[float]:
    m = re.search(rb"/" + name + rb"\s+(" + _NUM_RE + rb")\b", body)
    return float(m.group(1)) if m else None


def _parse_box(body: bytes, box_name: str, objects: Dict[int, bytes]) -> Optional[Tuple[float, float, float, float]]:
    key = box_name.encode("ascii")
    m = re.search(
        rb"/" + key + rb"\s*\[\s*(" + _NUM_RE + rb")\s+(" + _NUM_RE + rb")\s+(" + _NUM_RE + rb")\s+(" + _NUM_RE + rb")\s*\]",
        body,
    )
    if m:
        return tuple(float(m.group(i)) for i in range(1, 5))  # type: ignore[return-value]
    m_ref = re.search(rb"/" + key + rb"\s+(\d+)\s+\d+\s+R\b", body)
    if m_ref:
        raw = objects.get(int(m_ref.group(1)), b"")
        m2 = re.search(rb"\[\s*(" + _NUM_RE + rb")\s+(" + _NUM_RE + rb")\s+(" + _NUM_RE + rb")\s+(" + _NUM_RE + rb")\s*\]", raw)
        if m2:
            return tuple(float(m2.group(i)) for i in range(1, 5))  # type: ignore[return-value]
    return None


def _unpack_objstm(raw: bytes, objects: Dict[int, bytes]) -> None:
    head = _dict_head(raw)
    if not re.search(rb"/Type\s*/ObjStm\b", head):
        return
    n, first = _parse_int(head, b"N"), _parse_int(head, b"First")
    if not n or first is None or n <= 0:
        return
    ms = re.search(rb"stream\r?\n(.*?)\r?\n?endstream", raw, re.DOTALL)
    if not ms:
        return
    payload = ms.group(1)
    if re.search(rb"/FlateDecode\b", head):
        try:
            data = zlib.decompress(payload)
        except zlib.error:
            return
    elif re.search(rb"/Filter\b", head):
        return
    else:
        data = payload
    toks = data[:first].split()
    if len(toks) < n * 2:
        return
    entries: List[Tuple[int, int]] = []
    for i in range(n):
        try:
            entries.append((int(toks[2 * i]), int(toks[2 * i + 1])))
        except ValueError:
            return
    for i, (oid, rel) in enumerate(entries):
        s = first + rel
        e = first + entries[i + 1][1] if i + 1 < len(entries) else len(data)
        if 0 <= s <= e <= len(data):
            objects[oid] = data[s:e].strip()


def _parse_kids(body: bytes, objects: Dict[int, bytes]) -> List[int]:
    mi = re.search(rb"/Kids\s*\[(.*?)\]", body, re.DOTALL)
    if mi:
        return [int(x) for x in _REF_RE.findall(mi.group(1))]
    mr = re.search(rb"/Kids\s+(\d+)\s+\d+\s+R\b", body)
    if mr:
        return [int(x) for x in _REF_RE.findall(objects.get(int(mr.group(1)), b""))]
    return []


def _rect_dims(rect: Tuple[float, float, float, float], rotate: int, user_unit: float) -> Tuple[float, float]:
    w = abs(rect[2] - rect[0]) * user_unit
    h = abs(rect[3] - rect[1]) * user_unit
    return (round(h, 4), round(w, 4)) if rotate % 180 == 90 else (round(w, 4), round(h, 4))


def inspect_pdf_bytes(data: bytes) -> Dict[str, Any]:
    if not data.startswith(b"%PDF-"):
        raise ValueError("Input does not start with a valid %PDF- header.")
    objects: Dict[int, bytes] = {int(m.group(1)): m.group(3) for m in _OBJ_RE.finditer(data)}
    for raw in list(objects.values()):
        if b"/ObjStm" in raw:
            _unpack_objstm(raw, objects)
    encrypted = bool(re.search(rb"/Encrypt\s+\d+\s+\d+\s+R\b|/Encrypt\s*<<", data[-4096:]))
    roots = _ROOT_RE.findall(data)
    root_id = int(roots[-1]) if roots else None
    pages_root: Optional[int] = None
    if root_id and root_id in objects:
        mp = re.search(rb"/Pages\s+(\d+)\s+\d+\s+R\b", _dict_head(objects[root_id]))
        if mp:
            pages_root = int(mp.group(1))

    pages: List[Dict[str, Any]] = []
    seen: set[int] = set()

    def add_page(oid: int, body: bytes, inh: Dict[str, Any]) -> None:
        rot = _parse_int(body, b"Rotate")
        rot = inh.get("rotate", 0) if rot is None else rot
        uu = _parse_float(body, b"UserUnit") or inh.get("user_unit", 1.0)
        boxes: Dict[str, Optional[List[float]]] = {}
        for name in _BOX_NAMES:
            r = _parse_box(body, name, objects)
            if r is None and name in ("MediaBox", "CropBox"):
                r = inh.get(name)
            boxes[name] = list(r) if r is not None else None
        eff = tuple(boxes["CropBox"]) if boxes["CropBox"] is not None else (
            tuple(boxes["MediaBox"]) if boxes["MediaBox"] is not None else None
        )
        w_pt, h_pt = _rect_dims(eff, rot, uu) if eff else (0.0, 0.0)
        pages.append({
            "page": len(pages) + 1, "object_id": oid, "rotate": rot % 360, "user_unit": uu,
            "boxes_pt": boxes,
            "effective_box": "CropBox" if boxes["CropBox"] else ("MediaBox" if boxes["MediaBox"] else "Missing"),
            "width_pt": w_pt, "height_pt": h_pt,
            "width_in": round(w_pt / 72.0, 4), "height_in": round(h_pt / 72.0, 4),
            "width_mm": round(w_pt * 25.4 / 72.0, 2), "height_mm": round(h_pt * 25.4 / 72.0, 2),
        })

    def walk(nid: int, inh: Dict[str, Any]) -> None:
        if nid in seen or nid not in objects:
            return
        seen.add(nid)
        body = _dict_head(objects[nid])
        nxt = dict(inh)
        for name in ("MediaBox", "CropBox"):
            r = _parse_box(body, name, objects)
            if r is not None:
                nxt[name] = r
        rot = _parse_int(body, b"Rotate")
        if rot is not None:
            nxt["rotate"] = rot
        uu = _parse_float(body, b"UserUnit")
        if uu is not None:
            nxt["user_unit"] = uu
        if re.search(rb"/Type\s*/Pages\b", body) or (not re.search(rb"/Type\s*/Page\b", body) and b"/Kids" in body):
            for kid in _parse_kids(body, objects):
                walk(kid, nxt)
        elif re.search(rb"/Type\s*/Page\b", body):
            add_page(nid, body, nxt)

    if pages_root is not None:
        walk(pages_root, {})
    if not pages:
        for oid in sorted(objects):
            body = _dict_head(objects[oid])
            if re.search(rb"/Type\s*/Page\b", body) and not re.search(rb"/Type\s*/Pages\b", body):
                add_page(oid, body, {})
    return {"page_count": len(pages), "encrypted": encrypted, "pages": pages}


def inspect_pdf_file(path: str | Path) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"PDF file not found: {p}")
    return inspect_pdf_bytes(p.read_bytes())
