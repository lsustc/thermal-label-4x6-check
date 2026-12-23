"""4x6 thermal shipping label specifications, DPI pixel grids, and scaling math.

Read-only diagnostic reference data for Rollo, MUNBYN, Zebra, Brother, and DYMO
4x6 (101.6 x 152.4 mm) and metric 100 x 150 mm shipping labels.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Tuple

PT_PER_INCH = 72.0
MM_PER_INCH = 25.4
PT_PER_MM = PT_PER_INCH / MM_PER_INCH

HANDOFF_URL = "https://labeltrim.deepfundai.com/?sample=1&utm_source=github"

TARGET_SPECS: Dict[str, Dict[str, Any]] = {
    "4x6": {
        "id": "4x6",
        "label": "4 x 6 in (US Thermal Standard)",
        "width_in": 4.0,
        "height_in": 6.0,
        "width_pt": 288.0,
        "height_pt": 432.0,
        "width_mm": 101.6,
        "height_mm": 152.4,
    },
    "100x150mm": {
        "id": "100x150mm",
        "label": "100 x 150 mm (UK / EU Metric Thermal)",
        "width_in": round(100.0 / MM_PER_INCH, 4),
        "height_in": round(150.0 / MM_PER_INCH, 4),
        "width_pt": round(100.0 * PT_PER_MM, 4),
        "height_pt": round(150.0 * PT_PER_MM, 4),
        "width_mm": 100.0,
        "height_mm": 150.0,
    },
}

KNOWN_SHEETS: List[Tuple[str, float, float, float]] = [
    ("4x6_portrait", 288.0, 432.0, 3.0),
    ("4x6_landscape", 432.0, 288.0, 3.0),
    ("100x150mm_portrait", 283.4646, 425.1969, 3.5),
    ("100x150mm_landscape", 425.1969, 283.4646, 3.5),
    ("a6_portrait", 297.6378, 419.5276, 4.0),
    ("a6_landscape", 419.5276, 297.6378, 4.0),
    ("us_letter_portrait", 612.0, 792.0, 6.0),
    ("us_letter_landscape", 792.0, 612.0, 6.0),
    ("a4_portrait", 595.2756, 841.8898, 6.0),
    ("a4_landscape", 841.8898, 595.2756, 6.0),
    ("half_letter_portrait", 396.0, 612.0, 6.0),
    ("half_letter_landscape", 612.0, 396.0, 6.0),
]

PRINTER_PROFILES: Dict[str, Dict[str, Any]] = {
    "203": {
        "dpi": 203,
        "dots_per_mm": 8.0,
        "dot_pitch_mm": round(25.4 / 203.0, 4),
        "dot_pitch_mil": round(1000.0 / 203.0, 2),
        "canvas_4x6_px": (812, 1218),
        "canvas_100x150_px": (800, 1200),
        "common_models": "Rollo USB/Wireless (203 DPI), MUNBYN ITPP941 / RW402B, Zebra ZD421 (203 DPI), DYMO 4XL (300x300 varies)",
        "min_1d_module_dots": 2,
        "min_1d_module_mil": round(2 * (1000.0 / 203.0), 2),
    },
    "300": {
        "dpi": 300,
        "dots_per_mm": 11.81,
        "dot_pitch_mm": round(25.4 / 300.0, 4),
        "dot_pitch_mil": round(1000.0 / 300.0, 2),
        "canvas_4x6_px": (1200, 1800),
        "canvas_100x150_px": (1181, 1772),
        "common_models": "MUNBYN RealWriter 300 DPI, Zebra ZD421 (300 DPI), Brother QL-1110NWB, DYMO LabelWriter 4XL",
        "min_1d_module_dots": 2,
        "min_1d_module_mil": round(2 * (1000.0 / 300.0), 2),
    },
}

CARRIER_SETTINGS: List[Dict[str, str]] = [
    {"platform": "USPS Click-N-Ship", "native_4x6": "Yes", "where": "Label Format -> 4x6 Thermal (PDF)", "still_full_sheet": "Return labels or legacy 8.5x11 receipts"},
    {"platform": "UPS.com", "native_4x6": "Yes", "where": "Printing Preferences -> Thermal 4x6", "still_full_sheet": "Customer return PDFs emailed as 8.5x11"},
    {"platform": "FedEx Ship Manager", "native_4x6": "Yes", "where": "Label Stock -> 4x6 Thermal PDF", "still_full_sheet": "Combined label + commercial invoice sheets"},
    {"platform": "Evri / Hermes (UK)", "native_4x6": "Often 100x150 mm or A4", "where": "Thermal print option (when enabled)", "still_full_sheet": "Vinted/eBay Evri PDFs exported as A4 with instructions"},
    {"platform": "Royal Mail Click & Drop", "native_4x6": "Yes", "where": "Settings -> Label Format -> 4x6 Thermal", "still_full_sheet": "A4 4-up sheets or CN22 customs bundles"},
    {"platform": "Amazon FBA / Buy Shipping", "native_4x6": "Yes", "where": "Buy Shipping -> Print Orientation -> 4x6", "still_full_sheet": "Mixed-SKU packing slips or A4 box labels"},
    {"platform": "eBay", "native_4x6": "Yes", "where": "Print Label page -> Format -> 4x6 in", "still_full_sheet": "Older downloads or label + receipt PDFs"},
    {"platform": "Etsy", "native_4x6": "Yes", "where": "Shop Manager -> Settings -> Shipping -> Format for 4x6", "still_full_sheet": "Bundled packing slip + label downloads"},
    {"platform": "Poshmark", "native_4x6": "Yes", "where": "Account Settings -> Shipping Label Settings -> 4x6", "still_full_sheet": "Pre-switch 8.5x11 USPS Priority PDFs"},
    {"platform": "Vinted / InPost", "native_4x6": "Varies by carrier", "where": "Digital label or A4 PDF download", "still_full_sheet": "A4 page containing label + cut-out instructions"},
    {"platform": "Shopify Shipping", "native_4x6": "Yes", "where": "Settings -> Shipping -> Label format -> 4x6", "still_full_sheet": "Third-party app return labels or A4 packing slips"},
]


@dataclass(frozen=True)
class FitScaleAnalysis:
    source_width_pt: float
    source_height_pt: float
    target_width_pt: float
    target_height_pt: float
    fit_scale_ratio: float
    fit_scale_percent: float
    rotated_fit_scale_ratio: float
    rotated_fit_scale_percent: float
    barcode_blur_risk: str
    explanation: str


def classify_sheet(width_pt: float, height_pt: float) -> str:
    for name, w, h, tol in KNOWN_SHEETS:
        if abs(width_pt - w) <= tol and abs(height_pt - h) <= tol:
            return name
    return "custom"


def analyze_fit_to_page(
    width_pt: float,
    height_pt: float,
    target_id: str = "4x6",
) -> FitScaleAnalysis:
    target = TARGET_SPECS[target_id]
    tw, th = target["width_pt"], target["height_pt"]
    if width_pt <= 0 or height_pt <= 0:
        return FitScaleAnalysis(
            width_pt, height_pt, tw, th, 0.0, 0.0, 0.0, 0.0, "high",
            "Page box has zero or missing dimensions.",
        )

    direct = min(tw / width_pt, th / height_pt)
    rotated = min(tw / height_pt, th / width_pt)
    pct = round(direct * 100.0, 1)
    rot_pct = round(rotated * 100.0, 1)

    if 97.5 <= pct <= 102.5:
        risk = "low"
        msg = "Matches target sheet at ~100% scale. Print at Actual Size (100%) with Fit-to-Page disabled."
    elif 97.5 <= rot_pct <= 102.5:
        risk = "medium"
        msg = f"Page is 90 deg rotated (landscape). Without rotation, Fit-to-Page shrinks it to {pct}%."
    elif pct < 75.0:
        risk = "high"
        msg = (
            f"Full-sheet or oversized page: Fit-to-Page shrinks everything to {pct}%, "
            "which compresses narrow 1D barcode bars toward single-dot rounding on 203 DPI thermal heads."
        )
    else:
        risk = "medium"
        msg = f"Non-exact aspect/size: Fit-to-Page rescales to {pct}%, introducing fractional dot jitter on barcodes."

    return FitScaleAnalysis(
        source_width_pt=round(width_pt, 2),
        source_height_pt=round(height_pt, 2),
        target_width_pt=round(tw, 2),
        target_height_pt=round(th, 2),
        fit_scale_ratio=round(direct, 4),
        fit_scale_percent=pct,
        rotated_fit_scale_ratio=round(rotated, 4),
        rotated_fit_scale_percent=rot_pct,
        barcode_blur_risk=risk,
        explanation=msg,
    )


def get_dpi_summary(dpi: int = 203, target_id: str = "4x6") -> Dict[str, Any]:
    key = "300" if int(dpi) >= 280 else "203"
    prof = dict(PRINTER_PROFILES[key])
    target = TARGET_SPECS[target_id]
    px_w = round(target["width_in"] * prof["dpi"])
    px_h = round(target["height_in"] * prof["dpi"])
    prof["target_id"] = target_id
    prof["target_label"] = target["label"]
    prof["target_px"] = [px_w, px_h]
    return prof
