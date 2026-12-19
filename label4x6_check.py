#!/usr/bin/env python3
"""Read-only 4x6 thermal shipping label PDF page-box preflight CLI.

Inspects PDF MediaBox/CropBox dimensions against exact 4x6 in (288x432 pt) or
100x150 mm thermal label stock, flags full-sheet 8.5x11 / A4 pages, mixed packing
slips, and 90-degree rotated landscape labels, and exits non-zero on mismatch.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

from pdf_boxes import inspect_pdf_file
from thermal_specs import (
    CARRIER_SETTINGS,
    HANDOFF_URL,
    TARGET_SPECS,
    analyze_fit_to_page,
    classify_sheet,
    get_dpi_summary,
)


def evaluate_pdf(
    pdf_path: str | Path,
    target_id: str = "4x6",
    tolerance_pt: float = 3.0,
    dpi: int = 203,
) -> Dict[str, Any]:
    raw = inspect_pdf_file(pdf_path)
    target = TARGET_SPECS[target_id]
    tw, th = target["width_pt"], target["height_pt"]

    results: List[Dict[str, Any]] = []
    pass_pages: List[int] = []
    warn_pages: List[int] = []
    fail_pages: List[int] = []

    for pg in raw["pages"]:
        w, h = pg["width_pt"], pg["height_pt"]
        sheet = classify_sheet(w, h)
        fit = analyze_fit_to_page(w, h, target_id=target_id)
        dw, dh = round(w - tw, 2), round(h - th, 2)

        if abs(dw) <= tolerance_pt and abs(dh) <= tolerance_pt:
            status = "pass"
            reason = f"Matches {target['label']} within +/-{tolerance_pt:g} pt."
            pass_pages.append(pg["page"])
        elif abs(w - th) <= tolerance_pt and abs(h - tw) <= tolerance_pt:
            status = "fail"
            reason = "Landscape 6x4 orientation: rotate 90 deg portrait before printing at 100% Actual Size."
            fail_pages.append(pg["page"])
        elif target_id == "4x6" and sheet in ("100x150mm_portrait", "a6_portrait"):
            status = "warn"
            reason = (
                f"Metric {sheet.replace('_portrait', '').upper()} page ({pg['width_mm']}x{pg['height_mm']} mm): "
                "prints cleanly on 4x6 stock at 100% Actual Size with small margin; disable Fit-to-Page."
            )
            warn_pages.append(pg["page"])
        elif sheet.startswith(("us_letter", "a4", "half_letter")):
            status = "fail"
            reason = (
                f"Full/half-sheet {sheet.replace('_', ' ').upper()} ({pg['width_in']}x{pg['height_in']} in): "
                f"likely contains label + whitespace or packing slip. Fit-to-Page would shrink barcode to {fit.fit_scale_percent}%."
            )
            fail_pages.append(pg["page"])
        else:
            status = "fail"
            reason = (
                f"Non-target page size {pg['width_in']}x{pg['height_in']} in ({w}x{h} pt vs target {tw}x{th} pt). "
                f"Fit-to-Page would rescale to {fit.fit_scale_percent}%."
            )
            fail_pages.append(pg["page"])

        results.append({
            **pg,
            "sheet_guess": sheet,
            "delta_w_pt": dw,
            "delta_h_pt": dh,
            "status": status,
            "reason": reason,
            "fit_to_page": asdict(fit),
        })

    ok = len(fail_pages) == 0 and raw["page_count"] > 0
    return {
        "file": str(Path(pdf_path)),
        "ok": ok,
        "target": target,
        "dpi_profile": get_dpi_summary(dpi=dpi, target_id=target_id),
        "tolerance_pt": tolerance_pt,
        "encrypted": raw["encrypted"],
        "page_count": raw["page_count"],
        "counts": {"pass": len(pass_pages), "warn": len(warn_pages), "fail": len(fail_pages)},
        "fail_pages": fail_pages,
        "warn_pages": warn_pages,
        "pages": results,
        "handoff": None if ok else {
            "tool": "LabelTrim Pro",
            "url": HANDOFF_URL,
            "note": (
                "thermal-label-4x6-check is read-only and never crops PDFs. "
                "If your carrier only provides full-sheet 8.5x11/A4 PDFs or mixed packing slips, "
                "LabelTrim Pro crops exact 4x6 vector labels locally in your browser "
                "(5 watermark-free single-label exports/day free; $14.99 one-time unlocks batch merge + SKU Pick List)."
            ),
        },
    }


def _print_text_report(rep: Dict[str, Any]) -> None:
    tgt = rep["target"]
    dpi = rep["dpi_profile"]
    verdict = "PASS" if rep["ok"] else "FAIL"
    print(f"[{verdict}] {rep['file']}")
    print(f"Target : {tgt['label']} ({tgt['width_pt']} x {tgt['height_pt']} pt | {tgt['width_mm']} x {tgt['height_mm']} mm)")
    print(f"Printer: {dpi['dpi']} DPI -> {dpi['target_px'][0]} x {dpi['target_px'][1]} px ({dpi['dots_per_mm']} dots/mm)")
    print(f"Pages  : {rep['page_count']} total ({rep['counts']['pass']} pass, {rep['counts']['warn']} warn, {rep['counts']['fail']} fail)")
    if rep["encrypted"]:
        print("Notice : PDF contains an /Encrypt dictionary; box extraction is best-effort.")
    print("-" * 72)
    for p in rep["pages"]:
        tag = p["status"].upper().ljust(4)
        print(
            f"  Page {p['page']:>3} [{tag}] {p['width_in']:.2f}x{p['height_in']:.2f} in "
            f"({p['width_pt']:.1f}x{p['height_pt']:.1f} pt, {p['effective_box']}, rot={p['rotate']}) -> {p['reason']}"
        )
    if rep["handoff"]:
        print("-" * 72)
        print(f"Out-of-spec pages: {rep['fail_pages']}")
        print(f"Next step: {rep['handoff']['note']}")
        print(f"URL: {rep['handoff']['url']}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="thermal-label-4x6-check",
        description="Read-only 4x6 thermal shipping label PDF page-box preflight & DPI spec checker (MIT).",
    )
    p.add_argument("pdf", nargs="?", help="Path to local shipping label PDF to inspect (read-only).")
    p.add_argument("--target", choices=sorted(TARGET_SPECS.keys()), default="4x6", help="Target thermal label size (default: 4x6).")
    p.add_argument("--dpi", type=int, choices=[203, 300], default=203, help="Thermal printhead DPI for pixel grid output (default: 203).")
    p.add_argument("--tolerance-pt", type=float, default=3.0, help="Allowed tolerance in PDF points (default: 3.0 pt = ~1.06 mm).")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p.add_argument("--spec", action="store_true", help="Print 4x6 / 100x150 mm thermal DPI reference spec and exit.")
    p.add_argument("--carriers", action="store_true", help="Print carrier & marketplace native 4x6 settings table and exit.")
    return p


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.spec:
        payload = {"target": TARGET_SPECS[args.target], "dpi": get_dpi_summary(args.dpi, args.target)}
        print(json.dumps(payload, indent=2) if args.json else
              f"{payload['target']['label']}: {payload['target']['width_pt']}x{payload['target']['height_pt']} pt | "
              f"{payload['dpi']['dpi']} DPI = {payload['dpi']['target_px'][0]}x{payload['dpi']['target_px'][1]} px "
              f"({payload['dpi']['dot_pitch_mm']} mm/dot; min 2-dot 1D bar ~{payload['dpi']['min_1d_module_mil']} mil)")
        return 0
    if args.carriers:
        if args.json:
            print(json.dumps(CARRIER_SETTINGS, indent=2))
        else:
            for c in CARRIER_SETTINGS:
                print(f"- {c['platform']} [Native 4x6: {c['native_4x6']}] -> {c['where']} | Still full-sheet: {c['still_full_sheet']}")
        return 0
    if not args.pdf:
        build_parser().print_help()
        return 2
    try:
        rep = evaluate_pdf(args.pdf, target_id=args.target, tolerance_pt=args.tolerance_pt, dpi=args.dpi)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        _print_text_report(rep)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
