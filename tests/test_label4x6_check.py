"""Unit tests for thermal-label-4x6-check (CLI, PDF box inspector, DPI & scaling math)."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import label4x6_check  # noqa: E402
from pdf_boxes import inspect_pdf_bytes  # noqa: E402
from thermal_specs import HANDOFF_URL, analyze_fit_to_page, get_dpi_summary  # noqa: E402


def build_synthetic_pdf(pages: List[Tuple[float, float, int, Optional[Tuple[float, float, float, float]]]]) -> bytes:
    """Build minimal valid PDF bytes with specified (w, h, rotate, optional cropbox) per page."""
    objs: List[bytes] = []
    # 1: Catalog, 2: Pages
    kid_refs = " ".join(f"{3 + i} 0 R" for i in range(len(pages)))
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append(f"2 0 obj\n<< /Type /Pages /Count {len(pages)} /Kids [{kid_refs}] >>\nendobj\n".encode("ascii"))
    for i, (w, h, rot, crop) in enumerate(pages):
        oid = 3 + i
        parts = [f"/Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}]"]
        if rot:
            parts.append(f"/Rotate {rot}")
        if crop is not None:
            parts.append(f"/CropBox [{crop[0]} {crop[1]} {crop[2]} {crop[3]}]")
        objs.append(f"{oid} 0 obj\n<< {' '.join(parts)} >>\nendobj\n".encode("ascii"))
    body = b"%PDF-1.4\n" + b"".join(objs) + b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
    return body


def build_objstm_pdf(w: float, h: float) -> bytes:
    """Build a PDF whose single /Page object lives inside a FlateDecode /ObjStm."""
    page_dict = f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] >>".encode("ascii")
    header = b"3 0 "
    raw_stm = header + page_dict
    comp = zlib.compress(raw_stm)
    parts = [
        b"%PDF-1.5\n",
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Count 1 /Kids [3 0 R] >>\nendobj\n",
        f"4 0 obj\n<< /Type /ObjStm /N 1 /First {len(header)} /Filter /FlateDecode /Length {len(comp)} >>\nstream\n".encode("ascii")
        + comp
        + b"\nendstream\nendobj\n",
        b"trailer\n<< /Root 1 0 R >>\n%%EOF\n",
    ]
    return b"".join(parts)


class TestThermalLabelCheck(unittest.TestCase):
    def test_dpi_pixel_grids(self) -> None:
        p203 = get_dpi_summary(203, "4x6")
        p300 = get_dpi_summary(300, "4x6")
        self.assertEqual(p203["target_px"], [812, 1218])
        self.assertEqual(p300["target_px"], [1200, 1800])
        self.assertEqual(p203["dots_per_mm"], 8.0)

    def test_fit_to_page_shrinkage_math(self) -> None:
        letter = analyze_fit_to_page(612.0, 792.0, "4x6")
        self.assertAlmostEqual(letter.fit_scale_percent, 47.1, places=1)
        self.assertEqual(letter.barcode_blur_risk, "high")
        a4 = analyze_fit_to_page(595.28, 841.89, "4x6")
        self.assertAlmostEqual(a4.fit_scale_percent, 48.4, places=1)
        self.assertEqual(a4.barcode_blur_risk, "high")
        exact = analyze_fit_to_page(288.0, 432.0, "4x6")
        self.assertEqual(exact.barcode_blur_risk, "low")

    def test_clean_4x6_pdf_passes_exit_zero(self) -> None:
        pdf_bytes = build_synthetic_pdf([(288, 432, 0, None), (288, 432, 0, None)])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean_4x6.pdf"
            p.write_bytes(pdf_bytes)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = label4x6_check.main([str(p), "--json"])
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertTrue(data["ok"])
            self.assertEqual(data["counts"], {"pass": 2, "warn": 0, "fail": 0})
            self.assertIsNone(data["handoff"])

    def test_mixed_letter_a4_rotated_pdf_catches_exact_pages_and_exits_nonzero(self) -> None:
        # Page 1: exact 4x6 (PASS)
        # Page 2: US Letter 8.5x11 (FAIL)
        # Page 3: A4 595.28x841.89 (FAIL)
        # Page 4: Rotated 6x4 landscape (FAIL)
        # Page 5: Evri metric 100x150mm (WARN under 4x6 target)
        # Page 6: US Letter MediaBox cropped to exact 4x6 via CropBox (PASS)
        pdf_bytes = build_synthetic_pdf([
            (288, 432, 0, None),
            (612, 792, 0, None),
            (595.28, 841.89, 0, None),
            (288, 432, 90, None),
            (283.46, 425.20, 0, None),
            (612, 792, 0, (10, 10, 298, 442)),
        ])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "mixed_batch.pdf"
            p.write_bytes(pdf_bytes)
            proc = subprocess.run(
                [sys.executable, str(ROOT / "label4x6_check.py"), str(p), "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 1)
            data = json.loads(proc.stdout)
            self.assertFalse(data["ok"])
            self.assertEqual(data["fail_pages"], [2, 3, 4])
            self.assertEqual(data["warn_pages"], [5])
            self.assertEqual(data["counts"], {"pass": 2, "warn": 1, "fail": 3})
            self.assertEqual(data["handoff"]["url"], HANDOFF_URL)
            self.assertIn("utm_source=github", data["handoff"]["url"])
            self.assertEqual(data["pages"][5]["effective_box"], "CropBox")

    def test_objstm_compressed_page_box(self) -> None:
        raw = build_objstm_pdf(595.28, 841.89)
        parsed = inspect_pdf_bytes(raw)
        self.assertEqual(parsed["page_count"], 1)
        self.assertAlmostEqual(parsed["pages"][0]["width_pt"], 595.28, places=2)
        self.assertAlmostEqual(parsed["pages"][0]["height_pt"], 841.89, places=2)

    def test_spec_and_carriers_cli_flags(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc1 = label4x6_check.main(["--spec", "--dpi", "300", "--json"])
        self.assertEqual(rc1, 0)
        self.assertEqual(json.loads(buf.getvalue())["dpi"]["target_px"], [1200, 1800])

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = label4x6_check.main(["--carriers", "--json"])
        self.assertEqual(rc2, 0)
        carriers = json.loads(buf2.getvalue())
        self.assertGreaterEqual(len(carriers), 11)

    def test_invalid_pdf_header_raises(self) -> None:
        with self.assertRaises(ValueError):
            inspect_pdf_bytes(b"NOT A PDF FILE")

    def test_inherited_mediabox_and_user_unit(self) -> None:
        raw = (
            b"%PDF-1.6\n"
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            b"2 0 obj\n<< /Type /Pages /Count 1 /MediaBox [0 0 144 216] /Kids [3 0 R] >>\nendobj\n"
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /UserUnit 2.0 >>\nendobj\n"
            b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
        )
        parsed = inspect_pdf_bytes(raw)
        self.assertEqual(parsed["page_count"], 1)
        self.assertAlmostEqual(parsed["pages"][0]["width_pt"], 288.0, places=2)
        self.assertAlmostEqual(parsed["pages"][0]["height_pt"], 432.0, places=2)

    def test_metric_100x150mm_target_pass(self) -> None:
        pdf_bytes = build_synthetic_pdf([(283.4646, 425.1969, 0, None)])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "evri_100x150.pdf"
            p.write_bytes(pdf_bytes)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = label4x6_check.main([str(p), "--target", "100x150mm", "--json"])
            self.assertEqual(rc, 0)
            self.assertTrue(json.loads(buf.getvalue())["ok"])


if __name__ == "__main__":
    unittest.main()
