window.THERMAL_DATA = {
  handoffUrl: "https://labeltrim.deepfundai.com/?sample=1&utm_source=github",
  targets: {
    "4x6": {
      id: "4x6",
      label: "4 × 6 in (US Standard)",
      widthIn: 4.0,
      heightIn: 6.0,
      widthPt: 288.0,
      heightPt: 432.0,
      widthMm: 101.6,
      heightMm: 152.4
    },
    "100x150mm": {
      id: "100x150mm",
      label: "100 × 150 mm (UK / EU Metric)",
      widthIn: 3.937,
      heightIn: 5.9055,
      widthPt: 283.4646,
      heightPt: 425.1969,
      widthMm: 100.0,
      heightMm: 150.0
    }
  },
  printers: {
    "203": {
      dpi: 203,
      label: "203 DPI (Rollo, MUNBYN, Zebra ZD421 203)",
      dotsPerMm: 8.0,
      dotPitchMm: 0.125,
      dotPitchMil: 4.93,
      minBarMil: 9.85,
      models: "Rollo USB/Wireless, MUNBYN ITPP941 / RW402B, Zebra ZD421 (203 DPI)"
    },
    "300": {
      dpi: 300,
      label: "300 DPI (Zebra 300, MUNBYN 300, Brother QL-1110NWB)",
      dotsPerMm: 11.81,
      dotPitchMm: 0.085,
      dotPitchMil: 3.33,
      minBarMil: 6.67,
      models: "Zebra ZD421 (300 DPI), MUNBYN RealWriter 300, Brother QL-1110NWB, DYMO 4XL"
    }
  },
  sourceSheets: {
    "us_letter": { id: "us_letter", label: "US Letter 8.5 × 11 in (Full Sheet)", wPt: 612.0, hPt: 792.0 },
    "a4": { id: "a4", label: "A4 210 × 297 mm (Vinted / UK / EU)", wPt: 595.28, hPt: 841.89 },
    "exact_4x6": { id: "exact_4x6", label: "Exact 4 × 6 in (288 × 432 pt)", wPt: 288.0, hPt: 432.0 },
    "landscape_6x4": { id: "landscape_6x4", label: "Rotated 6 × 4 in Landscape", wPt: 432.0, hPt: 288.0 },
    "metric_100x150": { id: "metric_100x150", label: "Metric 100 × 150 mm (Evri / DPD)", wPt: 283.46, hPt: 425.20 },
    "half_letter": { id: "half_letter", label: "Half-Letter 5.5 × 8.5 in", wPt: 396.0, hPt: 612.0 }
  },
  carriers: [
    { name: "USPS Click-N-Ship", native: "Yes", where: "Label Format → 4×6 Thermal (PDF)", caveat: "Return labels or legacy 8.5×11 receipts still arrive full-sheet." },
    { name: "UPS.com", native: "Yes", where: "Printing Preferences → Thermal 4×6", caveat: "Emailed return PDFs often arrive as 8.5×11 Letter." },
    { name: "FedEx Ship Manager", native: "Yes", where: "Label Stock → 4×6 Thermal PDF", caveat: "Combined label + commercial invoice sheets stay full-sheet." },
    { name: "Evri (UK)", native: "100×150 / A4", where: "Thermal print option when offered", caveat: "Vinted/eBay Evri PDFs often ship on A4 with cut-out notes." },
    { name: "Royal Mail Click & Drop", native: "Yes", where: "Settings → Label Format → 4×6 Thermal", caveat: "A4 4-up batches or CN22 customs bundles still need cropping." },
    { name: "Amazon FBA / Buy Shipping", native: "Yes", where: "Buy Shipping → Print Orientation → 4×6", caveat: "Mixed packing slips or A4 box labels remain full-sheet." },
    { name: "eBay", native: "Yes", where: "Print Label page → Format → 4×6 in", caveat: "Older downloads or label + receipt PDFs remain 8.5×11." },
    { name: "Etsy", native: "Yes", where: "Shop Manager → Shipping Settings → 4×6", caveat: "Bundled packing slip + label PDFs still mix page types." },
    { name: "Poshmark", native: "Yes", where: "Account → Shipping Label Settings → 4×6", caveat: "Orders generated before flipping the toggle stay 8.5×11." },
    { name: "Vinted / InPost", native: "Carrier-dependent", where: "Digital label or A4 PDF download", caveat: "Printable PDFs frequently place label + instructions on A4." },
    { name: "Shopify Shipping", native: "Yes", where: "Settings → Shipping → Label format → 4×6", caveat: "Third-party return apps and packing slips still output A4/Letter." }
  ]
};
