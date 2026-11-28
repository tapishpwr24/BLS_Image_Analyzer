/*
 * Small TIFF reader, so photos from scanners and lab cameras open on any browser
 * (only Safari opens TIFF by itself).
 *
 * Handles what lab images use: strips or tiles; no compression, LZW (with or
 * without the horizontal predictor), PackBits or Deflate; 8- or 16-bit grey,
 * RGB or RGBA, interleaved. Only the first image of a multi-page TIFF is read.
 *
 *   BLSTiff.isTiff(bytes)            -> true/false (Uint8Array of the first bytes)
 *   BLSTiff.decode(arrayBuffer)      -> Promise<ImageData>
 */
(function () {
  "use strict";

  function isTiff(b) {
    return b.length >= 4 && ((b[0] === 0x49 && b[1] === 0x49 && b[2] === 42 && b[3] === 0) || (b[0] === 0x4d && b[1] === 0x4d && b[2] === 0 && b[3] === 42));
  }

  var TYPE_SIZE = { 1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 16: 8 };

  function readIfd(dv, off, le) {
    var n = dv.getUint16(off, le), tags = {};
    for (var i = 0; i < n; i++) {
      var e = off + 2 + i * 12;
      var tag = dv.getUint16(e, le), type = dv.getUint16(e + 2, le), count = dv.getUint32(e + 4, le);
      var size = (TYPE_SIZE[type] || 1) * count;
      var at = size <= 4 ? e + 8 : dv.getUint32(e + 8, le);
      var vals = [];
      for (var k = 0; k < Math.min(count, 1 << 20); k++) {
        if (type === 3 || type === 8) vals.push(dv.getUint16(at + k * 2, le));
        else if (type === 4 || type === 9 || type === 13) vals.push(dv.getUint32(at + k * 4, le));
        else if (type === 16) vals.push(dv.getUint32(at + k * 8 + (le ? 0 : 4), le));
        else vals.push(dv.getUint8(at + k));
      }
      tags[tag] = vals;
    }
    return tags;
  }

  // LZW with a flat dictionary: each code = (prefix code, last byte, length)
  function lzw(src, expected) {
    var out = new Uint8Array(expected), op = 0;
    var prefix = new Int32Array(4096), suffix = new Uint8Array(4096), len = new Int32Array(4096), first = new Uint8Array(4096);
    for (var i = 0; i < 256; i++) { prefix[i] = -1; suffix[i] = i; len[i] = 1; first[i] = i; }
    var next = 258, width = 9, bitPos = 0, prev = -1, nbits = src.length * 8;
    function read() {
      if (bitPos + width > nbits) return 257;
      var byte = bitPos >> 3;
      var v = ((src[byte] << 16) | ((src[byte + 1] || 0) << 8) | (src[byte + 2] || 0)) >>> (24 - (bitPos & 7) - width);
      bitPos += width;
      return v & ((1 << width) - 1);
    }
    function emit(code) {   // write the string for code, back to front
      var n = len[code], end = op + n;
      for (var c = code, k = n - 1; c >= 0; k--, c = prefix[c]) { if (op + k < expected) out[op + k] = suffix[c]; }
      op = Math.min(end, expected);
    }
    while (op < expected) {
      var code = read();
      if (code === 257) break;
      if (code === 256) { next = 258; width = 9; prev = -1; continue; }
      if (prev < 0) { if (code > 255) break; emit(code); prev = code; continue; }
      var fc;
      if (code < next) fc = first[code];
      else if (code === next) fc = first[prev];
      else break;
      if (next < 4096) { prefix[next] = prev; suffix[next] = fc; len[next] = len[prev] + 1; first[next] = first[prev]; next++; }
      emit(code);
      prev = code;
      // TIFF LZW switches code width one code early
      if (next + 1 >= (1 << width) && width < 12) width++;
    }
    return out;
  }

  function packbits(src, expected) {
    var out = new Uint8Array(expected), i = 0, o = 0;
    while (i < src.length && o < expected) {
      var n = src[i++]; if (n > 127) n -= 256;
      if (n >= 0) { for (var k = 0; k <= n && o < expected; k++) out[o++] = src[i++]; }
      else if (n !== -128) { var v = src[i++]; for (k = 0; k < 1 - n && o < expected; k++) out[o++] = v; }
    }
    return out;
  }

  function inflate(src) {
    if (!window.DecompressionStream) return Promise.reject(new Error("This browser cannot open compressed TIFF files. Save the photo as JPEG or PNG."));
    var ds = new DecompressionStream("deflate");
    var stream = new Blob([src]).stream().pipeThrough(ds);
    return new Response(stream).arrayBuffer().then(function (b) { return new Uint8Array(b); });
  }

  function decode(buf) {
    var bytes = new Uint8Array(buf);
    if (!isTiff(bytes)) return Promise.reject(new Error("Not a TIFF file."));
    var dv = new DataView(buf), le = bytes[0] === 0x49;
    var t = readIfd(dv, dv.getUint32(4, le), le);
    var W = t[256][0], H = t[257][0];
    var bps = (t[258] || [1])[0], spp = (t[277] || [1])[0], comp = (t[259] || [1])[0];
    var photo = (t[262] || [2])[0], planar = (t[284] || [1])[0], pred = (t[317] || [1])[0];
    if (bps !== 8 && bps !== 16) return Promise.reject(new Error("This TIFF uses " + bps + "-bit colour. Save the photo as 8-bit JPEG or PNG."));
    if (planar !== 1 && spp > 1) return Promise.reject(new Error("This TIFF stores colours in separate planes. Save the photo as JPEG or PNG."));
    if ([1, 5, 8, 32946, 32773].indexOf(comp) < 0) return Promise.reject(new Error("This TIFF's compression is not supported. Save the photo as JPEG or PNG."));
    if (photo !== 0 && photo !== 1 && photo !== 2) return Promise.reject(new Error("This TIFF's colour type is not supported. Save the photo as JPEG or PNG."));

    var tiled = !!t[322];
    var cw = tiled ? t[322][0] : W, ch = tiled ? t[323][0] : ((t[278] || [H])[0]);
    var offs = tiled ? t[324] : t[273], lens = tiled ? t[325] : t[279];
    var bpp = spp * bps / 8, rowBytes = cw * bpp;
    var across = Math.ceil(W / cw);
    var out = new ImageData(W, H), px = out.data;

    function chunk(i) {
      var raw = bytes.subarray(offs[i], offs[i] + lens[i]);
      var rows = tiled ? ch : Math.min(ch, H - i * ch), expected = rowBytes * rows;
      var p = comp === 1 ? Promise.resolve(raw) : comp === 5 ? Promise.resolve(lzw(raw, expected)) : comp === 32773 ? Promise.resolve(packbits(raw, expected)) : inflate(raw);
      return p.then(function (data) {
        if (pred === 2) {
          for (var r = 0; r < rows; r++) {
            if (bps === 8) { for (var x = spp; x < rowBytes; x++) { var a = r * rowBytes + x; data[a] = (data[a] + data[a - spp]) & 255; } }
            else {
              for (x = spp; x < cw * spp; x++) {
                var b = r * rowBytes + x * 2, c = b - spp * 2;
                var v = le ? (data[b] | data[b + 1] << 8) + (data[c] | data[c + 1] << 8) : (data[b] << 8 | data[b + 1]) + (data[c] << 8 | data[c + 1]);
                v &= 65535;
                if (le) { data[b] = v & 255; data[b + 1] = v >> 8; } else { data[b] = v >> 8; data[b + 1] = v & 255; }
              }
            }
          }
        }
        var x0 = tiled ? (i % across) * cw : 0, y0 = tiled ? Math.floor(i / across) * ch : i * ch;
        var hi = bps === 16 ? (le ? 1 : 0) : 0, step = bps / 8;
        for (r = 0; r < rows && y0 + r < H; r++) {
          for (x = 0; x < cw && x0 + x < W; x++) {
            var s = r * rowBytes + x * bpp + hi, d = ((y0 + r) * W + x0 + x) * 4;
            if (spp >= 3) { px[d] = data[s]; px[d + 1] = data[s + step]; px[d + 2] = data[s + 2 * step]; }
            else { var g = data[s]; if (photo === 0) g = 255 - g; px[d] = px[d + 1] = px[d + 2] = g; }
            px[d + 3] = 255;
          }
        }
      });
    }
    var all = Promise.resolve();
    for (var i = 0; i < offs.length; i++) (function (k) { all = all.then(function () { return chunk(k); }); })(i);
    return all.then(function () { return out; });
  }

  window.BLSTiff = { isTiff: isTiff, decode: decode };
})();
