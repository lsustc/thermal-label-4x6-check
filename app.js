(function () {
  var D = window.THERMAL_DATA;
  var PDF = window.PDF_BOX_INSPECTOR;
  var $ = function (id) { return document.getElementById(id); };

  var dpiSel = $("dpiSelect");
  var targetSel = $("targetSelect");
  var sheetSel = $("sheetSelect");
  var modeSel = $("scaleModeSelect");
  var lastPdfData = null;
  var lastPdfName = "";

  function fillSelect(el, obj, defaultKey) {
    el.innerHTML = "";
    Object.keys(obj).forEach(function (k) {
      var opt = document.createElement("option");
      opt.value = k;
      opt.textContent = obj[k].label;
      if (k === defaultKey) opt.selected = true;
      el.appendChild(opt);
    });
  }

  function kvRow(k, v) {
    return '<div class="kv"><span class="k">' + k + '</span><span class="v">' + v + "</span></div>";
  }

  function renderScaleSvg(sheet, target, scalePct, isFit) {
    var boxW = 320, boxH = 148;
    var sScale = Math.min(92 / sheet.wPt, 112 / sheet.hPt);
    var sw = Math.round(sheet.wPt * sScale), sh = Math.round(sheet.hPt * sScale);
    var sx = 24 + Math.round((96 - sw) / 2), sy = 20 + Math.round((112 - sh) / 2);
    var tw = 68, th = 102, tx = 206, ty = 22;
    var innerW = isFit ? Math.max(12, Math.round(tw * (scalePct / 100))) : Math.min(tw, Math.round((sheet.wPt / target.widthPt) * tw));
    var innerH = isFit ? Math.max(16, Math.round(th * (scalePct / 100))) : Math.min(th, Math.round((sheet.hPt / target.heightPt) * th));
    var ix = tx + Math.round((tw - innerW) / 2), iy = ty + Math.round((th - innerH) / 2);
    var col = scalePct < 75 && isFit ? "#b91c1c" : (scalePct >= 97.5 && scalePct <= 102.5 ? "#0f766e" : "#b45309");
    return (
      '<svg viewBox="0 0 ' + boxW + " " + boxH + '" role="img" aria-label="Scale comparison">' +
      '<rect x="' + sx + '" y="' + sy + '" width="' + sw + '" height="' + sh + '" rx="3" fill="#fff" stroke="#a1a1aa" stroke-width="1.5"/>' +
      '<text x="' + (sx + sw / 2) + '" y="14" text-anchor="middle" font-size="10" fill="#52525b" font-family="monospace">Source PDF</text>' +
      '<text x="' + (sx + sw / 2) + '" y="' + (sy + sh / 2 + 3) + '" text-anchor="middle" font-size="9" fill="#18181b" font-family="monospace">' +
      Math.round(sheet.wPt) + "×" + Math.round(sheet.hPt) + "pt</text>" +
      '<path d="M138 74 L182 74 M176 69 L182 74 L176 79" stroke="#71717a" stroke-width="1.6" fill="none"/>' +
      '<text x="160" y="66" text-anchor="middle" font-size="9.5" fill="' + col + '" font-family="monospace">' +
      (isFit ? scalePct + "% fit" : "100% raw") + "</text>" +
      '<rect x="' + tx + '" y="' + ty + '" width="' + tw + '" height="' + th + '" rx="3" fill="#fff" stroke="#18181b" stroke-width="1.5"/>' +
      '<rect x="' + ix + '" y="' + iy + '" width="' + innerW + '" height="' + innerH + '" fill="' + col + '" fill-opacity="0.16" stroke="' + col + '" stroke-dasharray="3,2"/>' +
      '<text x="' + (tx + tw / 2) + '" y="14" text-anchor="middle" font-size="10" fill="#18181b" font-family="monospace">' + target.id + " Stock</text>" +
      '<text x="' + (tx + tw / 2) + '" y="138" text-anchor="middle" font-size="9" fill="' + col + '" font-family="monospace">' +
      (isFit ? "Fit-to-Page Result" : "Actual Size 100%") + "</text></svg>"
    );
  }

  function buildChecklistText(printer, target, sheet, pct, isFit) {
    return [
      "Thermal 4x6 Print Config Checklist (" + printer.dpi + " DPI)",
      "- Stock size: " + target.label + " (" + target.widthPt.toFixed(1) + " x " + target.heightPt.toFixed(1) + " pt | " + target.widthMm + " x " + target.heightMm + " mm)",
      "- Raster pixel canvas: " + Math.round(target.widthIn * printer.dpi) + " x " + Math.round(target.heightIn * printer.dpi) + " px (" + printer.dotsPerMm + " dots/mm)",
      "- Paper size in driver: 4 x 6 in (100 x 150 mm for UK/EU rolls)",
      "- Scaling: 100% / Actual Size (disable Fit to Page / Shrink to Fit)",
      "- Orientation: Portrait (rotate 6x4 landscape PDFs 90 deg first)",
      "- Current source sheet: " + sheet.label + " (Fit-to-Page scale would be " + pct + "%)" + (isFit ? " -> FIX REQUIRED" : "")
    ].join("\n");
  }

  function renderDiagnostics() {
    var printer = D.printers[dpiSel.value];
    var target = D.targets[targetSel.value];
    var sheet = D.sourceSheets[sheetSel.value];
    var isFit = modeSel.value === "fit";
    var direct = Math.min(target.widthPt / sheet.wPt, target.heightPt / sheet.hPt);
    var rotated = Math.min(target.widthPt / sheet.hPt, target.heightPt / sheet.wPt);
    var pct = Math.round(direct * 1000) / 10;
    var pxW = Math.round(target.widthIn * printer.dpi);
    var pxH = Math.round(target.heightIn * printer.dpi);

    var level = "ok", badgeTxt = "Low Risk", msg = "";
    if (pct >= 97.5 && pct <= 102.5 && !isFit) {
      level = "ok"; badgeTxt = "Ready (100%)";
      msg = "Exact sheet match at 100% Actual Size. Barcode bars stay aligned to native " + printer.dpi + " DPI dots (" + printer.dotPitchMm + " mm/dot).";
    } else if (pct >= 97.5 && pct <= 102.5 && isFit) {
      level = "warn"; badgeTxt = "Disable Fit-to-Page";
      msg = "Page dimensions match stock, but leaving Fit-to-Page enabled can still introduce driver margin micro-scaling (~95-98%). Switch to 100% / Actual Size.";
    } else if (rotated >= 0.975 && rotated <= 1.025) {
      level = "err"; badgeTxt = "Rotate 90° First";
      msg = "Source PDF is 6×4 landscape. Printing with Fit-to-Page shrinks it to " + pct + "%; printing at 100% clips off the right third. Rotate 90° to portrait first.";
    } else if (pct < 75) {
      level = "err"; badgeTxt = "High Blur Risk (" + pct + "%)";
      msg = isFit
        ? "Full-sheet PDF (" + sheet.label + ") shrunk to " + pct + "% on " + target.id + " stock. Narrow 1D barcode bars compress near the " + printer.dpi + " DPI single-dot limit (" + printer.dotPitchMil + " mil/dot). Crop to exact " + target.id + " first."
        : "Full-sheet PDF at 100% Actual Size will only print the top-left " + target.id + " corner and clip the rest. Flip native 4×6 in carrier settings or crop to 4×6 before printing.";
    } else {
      level = "warn"; badgeTxt = "Near Match (" + pct + "%)";
      msg = "Small metric/imperial difference (" + pct + "%). Print at 100% Actual Size so driver resampling does not dither barcode edges.";
    }

    $("diagAlert").innerHTML = '<div class="alert ' + level + '"><strong>' + badgeTxt + ":</strong> " + msg + "</div>";
    var rb = $("riskBadge");
    rb.className = "badge " + level;
    rb.textContent = badgeTxt;

    $("dpiKv").innerHTML = [
      kvRow("Target PDF Points", target.widthPt.toFixed(1) + " × " + target.heightPt.toFixed(1) + " pt"),
      kvRow("Target Physical", target.widthIn.toFixed(2) + " × " + target.heightIn.toFixed(2) + " in (" + target.widthMm + " × " + target.heightMm + " mm)"),
      kvRow("Printhead Canvas", pxW + " × " + pxH + " px @ " + printer.dpi + " DPI"),
      kvRow("Dot Pitch / Min 2-Dot Bar", printer.dotPitchMm + " mm (" + printer.dotPitchMil + " mil) · ≥" + printer.minBarMil + " mil"),
      kvRow("Fit-to-Page Scale Factor", pct + "% (" + (isFit ? "Active in dialog" : "Avoided via 100%") + ")")
    ].join("");

    $("scaleSvg").innerHTML = renderScaleSvg(sheet, target, pct, isFit);
    $("driverChecklist").innerHTML = [
      "<li><strong>Paper Size:</strong> Select <code>" + target.id + "</code> (" + target.widthIn.toFixed(2) + "×" + target.heightIn.toFixed(2) + " in) in OS printer preferences &amp; browser print dialog.</li>",
      "<li><strong>Scale:</strong> Set <strong>100% / Actual Size</strong>. Uncheck <em>Fit to Page</em>, <em>Shrink Oversized Pages</em>, and <em>Auto-Scale</em>.</li>",
      "<li><strong>Margins &amp; Headers:</strong> Set Margins = <code>None</code> and disable browser Headers/Footers (prevents URL text clipping).</li>",
      "<li><strong>Darkness / Speed:</strong> If bars look smudged or bleed together at 100%, lower darkness 1–2 steps and print at moderate speed (4–6 ips).</li>"
    ].join("");
    $("cliHint").textContent = "python label4x6_check.py labels.pdf --target " + target.id + " --dpi " + printer.dpi;
    $("copyChecklistBtn").dataset.payload = buildChecklistText(printer, target, sheet, pct, isFit);
    if (lastPdfData) renderPdfEvaluation(lastPdfData, lastPdfName);
  }

  function evaluatePage(pg, target) {
    var tol = 3.0;
    var dw = Math.abs(pg.widthPt - target.widthPt), dh = Math.abs(pg.heightPt - target.heightPt);
    var fitPct = Math.round(Math.min(target.widthPt / pg.widthPt, target.heightPt / pg.heightPt) * 1000) / 10;
    if (dw <= tol && dh <= tol) return { status: "pass", text: "Matches " + target.label + " within ±3 pt. Print at 100% Actual Size." };
    if (Math.abs(pg.widthPt - target.heightPt) <= tol && Math.abs(pg.heightPt - target.widthPt) <= tol) {
      return { status: "fail", text: "Rotated 6×4 landscape page (" + pg.widthIn + "×" + pg.heightIn + " in). Rotate 90° portrait before printing." };
    }
    if (target.id === "4x6" && Math.abs(pg.widthPt - 283.46) <= 4 && Math.abs(pg.heightPt - 425.2) <= 4) {
      return { status: "warn", text: "UK/EU 100×150 mm label: prints cleanly on 4×6 stock at 100% Actual Size with slight margin (disable Fit-to-Page)." };
    }
    if (pg.widthPt >= 580 && pg.heightPt >= 770) {
      return { status: "fail", text: "Full-sheet Letter/A4 page (" + pg.widthIn + "×" + pg.heightIn + " in). Fit-to-Page shrinks barcode to " + fitPct + "%. Crop to 4×6 first." };
    }
    return { status: "fail", text: "Non-target page (" + pg.widthIn + "×" + pg.heightIn + " in). Fit-to-Page rescales to " + fitPct + "%." };
  }

  function renderPdfEvaluation(parsed, name) {
    lastPdfData = parsed; lastPdfName = name;
    var target = D.targets[targetSel.value];
    var fails = [], warns = [], rows = [];
    parsed.pages.forEach(function (pg) {
      var ev = evaluatePage(pg, target);
      if (ev.status === "fail") fails.push(pg.page);
      if (ev.status === "warn") warns.push(pg.page);
      rows.push(
        '<div class="page-row ' + ev.status + '">' +
        '<div class="page-head"><span>Page ' + pg.page + " · " + pg.widthIn.toFixed(2) + "×" + pg.heightIn.toFixed(2) + " in (" + pg.widthPt + "×" + pg.heightPt + " pt, " + pg.effectiveBox + ")</span>" +
        '<span class="badge ' + (ev.status === "pass" ? "ok" : (ev.status === "warn" ? "warn" : "err")) + '">' + ev.status.toUpperCase() + "</span></div>" +
        '<div class="page-reason">' + ev.text + "</div></div>"
      );
    });
    var lvl = fails.length ? "err" : (warns.length ? "warn" : "ok");
    var summary = fails.length
      ? "<strong>Out-of-spec pages detected (" + fails.length + "/" + parsed.pageCount + "):</strong> Page(s) " + fails.join(", ") + " in <code>" + name + "</code> need cropping or 90° rotation before 4×6 thermal printing."
      : "<strong>All " + parsed.pageCount + " page(s) ready</strong> in <code>" + name + "</code> for 100% Actual Size printing.";
    var extra = parsed.hasObjStm ? " Note: compressed /ObjStm streams are fully parsed by the Python CLI." : "";
    var handoff = fails.length
      ? ' <a href="' + D.handoffUrl + '" target="_blank" rel="noopener">Crop locally in LabelTrim Pro (5 free/day) ↗</a>'
      : "";
    $("pdfSummary").innerHTML = '<div class="alert ' + lvl + '">' + summary + extra + handoff + "</div>";
    $("pdfPageRows").innerHTML = rows.join("");
  }

  function renderCarriers() {
    $("carrierGrid").innerHTML = D.carriers.map(function (c) {
      return (
        '<div class="carrier-item"><div class="carrier-top"><strong>' + c.name + '</strong><span class="badge">Native 4×6: ' + c.native + "</span></div>" +
        '<div class="carrier-meta"><strong>Where:</strong> ' + c.where + "</div>" +
        '<div class="carrier-meta"><strong>Still full-sheet:</strong> ' + c.caveat + "</div></div>"
      );
    }).join("");
  }

  fillSelect(dpiSel, D.printers, "203");
  fillSelect(targetSel, D.targets, "4x6");
  fillSelect(sheetSel, D.sourceSheets, "us_letter");
  [dpiSel, targetSel, sheetSel, modeSel].forEach(function (el) { el.addEventListener("change", renderDiagnostics); });

  document.querySelectorAll(".chip[data-preset]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var p = btn.dataset.preset;
      if (p === "rollo-letter") { dpiSel.value = "203"; targetSel.value = "4x6"; sheetSel.value = "us_letter"; modeSel.value = "fit"; }
      if (p === "munbyn-a4") { dpiSel.value = "203"; targetSel.value = "4x6"; sheetSel.value = "a4"; modeSel.value = "fit"; }
      if (p === "rot-6x4") { dpiSel.value = "203"; targetSel.value = "4x6"; sheetSel.value = "landscape_6x4"; modeSel.value = "fit"; }
      if (p === "clean-4x6") { dpiSel.value = "203"; targetSel.value = "4x6"; sheetSel.value = "exact_4x6"; modeSel.value = "actual"; }
      renderDiagnostics();
    });
  });

  $("copyChecklistBtn").addEventListener("click", function () {
    var txt = $("copyChecklistBtn").dataset.payload || "";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(function () { $("copyMsg").textContent = "Copied!"; setTimeout(function () { $("copyMsg").textContent = ""; }, 2000); });
    }
  });

  function handleBuffer(buf, name) {
    try { renderPdfEvaluation(PDF.inspectPdfBuffer(buf), name); }
    catch (err) { $("pdfSummary").innerHTML = '<div class="alert err"><strong>Read error:</strong> ' + err.message + "</div>"; $("pdfPageRows").innerHTML = ""; }
  }

  $("pickPdfBtn").addEventListener("click", function () { $("pdfInput").click(); });
  $("pdfInput").addEventListener("change", function (e) {
    var f = e.target.files && e.target.files[0];
    if (f) f.arrayBuffer().then(function (buf) { handleBuffer(buf, f.name); });
  });
  $("samplePdfBtn").addEventListener("click", function () {
    handleBuffer(PDF.buildBuiltInSamplePdf(), "sample-mixed-carrier-5pages.pdf");
  });

  var dz = $("dropzone");
  ["dragenter", "dragover"].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.add("over"); }); });
  ["dragleave", "drop"].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.remove("over"); }); });
  dz.addEventListener("drop", function (e) {
    var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) f.arrayBuffer().then(function (buf) { handleBuffer(buf, f.name); });
  });

  renderCarriers();
  renderDiagnostics();
})();
