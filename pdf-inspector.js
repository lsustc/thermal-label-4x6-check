/* Pure-JS read-only PDF MediaBox/CropBox/Rotate preflight inspector (0 dependencies, 0 uploads). */
(function () {
  function extractDictHead(raw) {
    var idx = raw.indexOf("stream");
    return idx === -1 ? raw : raw.slice(0, idx);
  }

  function parseIntField(body, name) {
    var re = new RegExp("/" + name + "\\s+([+-]?\\d+)\\b");
    var m = body.match(re);
    return m ? parseInt(m[1], 10) : null;
  }

  function parseFloatField(body, name) {
    var re = new RegExp("/" + name + "\\s+([+-]?(?:\\d+(?:\\.\\d*)?|\\.\\d+))\\b");
    var m = body.match(re);
    return m ? parseFloat(m[1]) : null;
  }

  function parseBox(body, name, objects) {
    var num = "([+-]?(?:\\d+(?:\\.\\d*)?|\\.\\d+))";
    var re = new RegExp("/" + name + "\\s*\\[\\s*" + num + "\\s+" + num + "\\s+" + num + "\\s+" + num + "\\s*\\]");
    var m = body.match(re);
    if (m) return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), parseFloat(m[4])];
    var mr = body.match(new RegExp("/" + name + "\\s+(\\d+)\\s+\\d+\\s+R\\b"));
    if (mr && objects[mr[1]]) {
      var m2 = objects[mr[1]].match(new RegExp("\\[\\s*" + num + "\\s+" + num + "\\s+" + num + "\\s+" + num + "\\s*\\]"));
      if (m2) return [parseFloat(m2[1]), parseFloat(m2[2]), parseFloat(m2[3]), parseFloat(m2[4])];
    }
    return null;
  }

  function parseKids(body, objects) {
    var mi = body.match(/\/Kids\s*\[([\s\S]*?)\]/);
    var src = mi ? mi[1] : "";
    if (!src) {
      var mr = body.match(/\/Kids\s+(\d+)\s+\d+\s+R\b/);
      if (mr && objects[mr[1]]) src = objects[mr[1]];
    }
    var out = [];
    var re = /(\d+)\s+\d+\s+R\b/g;
    var m;
    while ((m = re.exec(src)) !== null) out.push(m[1]);
    return out;
  }

  function inspectPdfBuffer(arrayBuffer) {
    var bytes = new Uint8Array(arrayBuffer);
    var text = new TextDecoder("latin1").decode(bytes);
    if (!text.startsWith("%PDF-")) {
      throw new Error("File does not start with a valid %PDF- header.");
    }
    var objects = {};
    var objRe = /(?:^|[\r\n])\s*(\d+)\s+\d+\s+obj\b([\s\S]*?)\bendobj\b/g;
    var m;
    while ((m = objRe.exec(text)) !== null) {
      objects[m[1]] = m[2];
    }
    var hasObjStm = /\/Type\s*\/ObjStm\b/.test(text);
    var encrypted = /\/Encrypt\s+(\d+\s+\d+\s+R|<<)/.test(text.slice(-4096));
    var rootMatches = [...text.matchAll(/\/Root\s+(\d+)\s+\d+\s+R\b/g)];
    var rootId = rootMatches.length ? rootMatches[rootMatches.length - 1][1] : null;
    var pagesRoot = null;
    if (rootId && objects[rootId]) {
      var mp = extractDictHead(objects[rootId]).match(/\/Pages\s+(\d+)\s+\d+\s+R\b/);
      if (mp) pagesRoot = mp[1];
    }

    var pages = [];
    var seen = {};
    function addPage(oid, body, inh) {
      var rot = parseIntField(body, "Rotate");
      if (rot === null) rot = inh.rotate || 0;
      var uu = parseFloatField(body, "UserUnit") || inh.userUnit || 1.0;
      var media = parseBox(body, "MediaBox", objects) || inh.MediaBox || null;
      var crop = parseBox(body, "CropBox", objects) || inh.CropBox || null;
      var eff = crop || media;
      var wPt = 0, hPt = 0;
      if (eff) {
        var rw = Math.abs(eff[2] - eff[0]) * uu;
        var rh = Math.abs(eff[3] - eff[1]) * uu;
        if (Math.abs(rot) % 180 === 90) { wPt = rh; hPt = rw; } else { wPt = rw; hPt = rh; }
      }
      pages.push({
        page: pages.length + 1,
        rotate: ((rot % 360) + 360) % 360,
        effectiveBox: crop ? "CropBox" : (media ? "MediaBox" : "Missing"),
        widthPt: Math.round(wPt * 100) / 100,
        heightPt: Math.round(hPt * 100) / 100,
        widthIn: Math.round((wPt / 72) * 1000) / 1000,
        heightIn: Math.round((hPt / 72) * 1000) / 1000,
        widthMm: Math.round((wPt * 25.4 / 72) * 10) / 10,
        heightMm: Math.round((hPt * 25.4 / 72) * 10) / 10
      });
    }

    function walk(nid, inh) {
      if (!nid || seen[nid] || !objects[nid]) return;
      seen[nid] = true;
      var body = extractDictHead(objects[nid]);
      var nxt = Object.assign({}, inh);
      var mb = parseBox(body, "MediaBox", objects);
      var cb = parseBox(body, "CropBox", objects);
      if (mb) nxt.MediaBox = mb;
      if (cb) nxt.CropBox = cb;
      var rot = parseIntField(body, "Rotate");
      if (rot !== null) nxt.rotate = rot;
      var uu = parseFloatField(body, "UserUnit");
      if (uu !== null) nxt.userUnit = uu;
      if (/\/Type\s*\/Pages\b/.test(body) || (!/\/Type\s*\/Page\b/.test(body) && body.indexOf("/Kids") !== -1)) {
        parseKids(body, objects).forEach(function (k) { walk(k, nxt); });
      } else if (/\/Type\s*\/Page\b/.test(body)) {
        addPage(nid, body, nxt);
      }
    }

    if (pagesRoot) walk(pagesRoot, {});
    if (!pages.length) {
      Object.keys(objects).sort(function (a, b) { return Number(a) - Number(b); }).forEach(function (oid) {
        var b = extractDictHead(objects[oid]);
        if (/\/Type\s*\/Page\b/.test(b) && !/\/Type\s*\/Pages\b/.test(b)) addPage(oid, b, {});
      });
    }
    return { pageCount: pages.length, encrypted: encrypted, hasObjStm: hasObjStm, pages: pages };
  }

  function buildBuiltInSamplePdf() {
    var specs = [
      { w: 288, h: 432, rot: 0 },
      { w: 612, h: 792, rot: 0 },
      { w: 595.28, h: 841.89, rot: 0 },
      { w: 288, h: 432, rot: 90 },
      { w: 283.46, h: 425.2, rot: 0 }
    ];
    var kids = specs.map(function (_, i) { return (3 + i) + " 0 R"; }).join(" ");
    var chunks = [
      "%PDF-1.4\n",
      "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
      "2 0 obj\n<< /Type /Pages /Count " + specs.length + " /Kids [" + kids + "] >>\nendobj\n"
    ];
    specs.forEach(function (s, i) {
      var rotPart = s.rot ? " /Rotate " + s.rot : "";
      chunks.push((3 + i) + " 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + s.w + " " + s.h + "]" + rotPart + " >>\nendobj\n");
    });
    chunks.push("trailer\n<< /Root 1 0 R >>\n%%EOF\n");
    return new TextEncoder().encode(chunks.join("")).buffer;
  }

  window.PDF_BOX_INSPECTOR = { inspectPdfBuffer: inspectPdfBuffer, buildBuiltInSamplePdf: buildBuiltInSamplePdf };
})();
