/*
 * Checks that the app opens every photo format it accepts (JPEG, PNG, WebP,
 * BMP, GIF and TIFF in its common variants) with the right size and colours.
 * Runs in headless Chromium, as the phone browser does.
 *
 *   python tools/make_format_fixtures.py _synth/formats
 *   node tools/test_formats.js _synth/formats
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const dir = path.resolve(process.argv[2] || path.join(ROOT, "_synth", "formats"));
const ref = JSON.parse(fs.readFileSync(path.join(dir, "ref.json"), "utf8"));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent("<html><body></body></html>");
  await page.addScriptTag({ content: fs.readFileSync(path.join(ROOT, "app/tiff.js"), "utf8") });

  let failures = 0;
  for (const [name, want] of Object.entries(ref)) {
    const b64 = fs.readFileSync(path.join(dir, name)).toString("base64");
    const got = await page.evaluate(async (b64) => {
      const buf = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)).buffer;
      let d;
      if (BLSTiff.isTiff(new Uint8Array(buf))) d = await BLSTiff.decode(buf);
      else {
        const bmp = await createImageBitmap(new Blob([buf]));
        const c = new OffscreenCanvas(bmp.width, bmp.height);
        const x = c.getContext("2d");
        x.drawImage(bmp, 0, 0);
        d = x.getImageData(0, 0, bmp.width, bmp.height);
      }
      const m = [0, 0, 0];
      for (let i = 0; i < d.data.length; i += 4) { m[0] += d.data[i]; m[1] += d.data[i + 1]; m[2] += d.data[i + 2]; }
      const n = d.width * d.height;
      return { w: d.width, h: d.height, mean: m.map((v) => v / n) };
    }, b64).catch((e) => ({ error: e.message }));

    const diff = got.error ? Infinity : Math.max(...got.mean.map((v, c) => Math.abs(v - want.mean[c])));
    const ok = !got.error && got.w === want.w && got.h === want.h && diff < 1.5;
    if (!ok) failures++;
    console.log(`${ok ? "ok  " : "FAIL"} ${name.padEnd(18)} ${got.error ? got.error : `${got.w}x${got.h}  colour difference ${diff.toFixed(2)}`}`);
  }
  await browser.close();
  console.log(failures ? `\n${failures} format(s) failed` : "\nAll formats open correctly");
  process.exit(failures ? 1 : 0);
})();
