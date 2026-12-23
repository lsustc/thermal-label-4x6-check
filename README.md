# thermal-label-4x6-check

Zero-dependency Python 3.9+ CLI and browser diagnostics tool for **4×6 in (`288×432 pt` / `101.6×152.4 mm`)** thermal shipping label PDFs.

Built for eBay, Etsy, Shopify, Amazon FBA, Poshmark, Vinted, USPS, UPS, FedEx, Evri, and Royal Mail sellers printing on **Rollo, MUNBYN, Zebra, Brother, and DYMO** thermal printers.

- **Web Diagnostics & Local PDF Inspector (no login, zero uploads):** https://lsustc.github.io/thermal-label-4x6-check/
- **Field Guide (why 4x6 thermal labels print blurry barcodes & PDF scaling math):** https://gist.github.com/lsustc/2870c0229131570d073d8da8ee17b104
- **License:** MIT

## Why this exists

Most blurry or unscanable thermal shipping labels come from two causes:
1. A carrier or marketplace exported an **8.5×11" (US Letter)** or **A4** page (often with a packing slip or whitespace) instead of a native `4×6` PDF.
2. The print dialog defaulted to **"Fit to Page"**, shrinking a Letter page to **47.1%** (or A4 to **48.4%**) and crushing narrow 1D barcode bars against a 203 DPI thermal head's `0.125 mm` dot grid.

**Always check your carrier's native 4×6 setting first** for single-store orders (`--carriers` lists where the toggle lives across 11 platforms). When you still get mixed-carrier PDFs, return labels, or A4 label+packing-slip bundles, run this read-only preflight before feeding thermal stock.

## Features

- **Pure Python standard library (`0` third-party packages):** parses `MediaBox`, `CropBox`, `TrimBox`, inherited `/Pages` trees, `/Rotate`, `/UserUnit`, and `FlateDecode` `/ObjStm` compressed object streams.
- **Exact page-by-page diagnostics:** flags US Letter (`612×792 pt`), A4 (`595.28×841.89 pt`), half-letter, rotated landscape `6×4` (`432×288 pt`), and notes near-4×6 UK/EU metric `100×150 mm` / A6 sheets.
- **CI / automation friendly:** supports `--json` output and returns exit code `0` when all pages match, `1` when out-of-spec pages need cropping or rotation, and `2` on invalid input.
- **203 vs 300 DPI pixel grid & Fit-to-Page math:** prints exact raster dimensions (`812×1218 px` at 203 DPI, `1200×1800 px` at 300 DPI) and driver shrinkage percentages.

## Quick start

```bash
# Inspect a shipping label PDF against 4x6 in (288x432 pt)
python label4x6_check.py path/to/labels.pdf

# Machine-readable JSON output for scripts / fulfillment pipelines
python label4x6_check.py path/to/labels.pdf --json

# Check UK/EU 100x150 mm stock or 300 DPI printer grid
python label4x6_check.py path/to/labels.pdf --target 100x150mm --dpi 300

# Print DPI pixel grid reference or carrier native 4x6 setting locations
python label4x6_check.py --spec --dpi 203
python label4x6_check.py --carriers
```

Or install as a local console script:

```bash
pip install -e .
thermal-label-4x6-check labels.pdf
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Scope & read-only boundary

`thermal-label-4x6-check` is strictly **read-only**. It inspects PDF page boxes and calculates DPI/scaling numbers; it never crops, rotates, merges, or modifies PDF files, and it does not test physical barcode scanners.

If preflight flags full-sheet `8.5×11"` / `A4` pages or mixed packing slips that your carrier won't export as native `4×6`, [LabelTrim Pro](https://labeltrim.deepfundai.com/?sample=1&utm_source=github) runs locally in your browser (zero file upload, zero cookies) to crop vector `4×6` labels — free for up to **5 watermark-free single-label exports/day**, or **$14.99 one-time** to unlock merged batch export and a `4×6` SKU Pick List.

Independent open-source project under the MIT License; not affiliated with Rollo, MUNBYN, Zebra, Brother, DYMO, USPS, UPS, FedEx, Evri, Royal Mail, Amazon, eBay, Etsy, Poshmark, Vinted, or Shopify.
