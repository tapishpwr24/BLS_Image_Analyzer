# Changelog

BLS Leaf Scorer (the app in `app/`). Versions follow `major.minor.patch`; the version is shown in the app under Settings → About.

## 1.4.12 — 29 November 2026
- **Zoom into photos.** Tapping the leaf photo on the rating screen (Study mode), the result photo (Classified or Original) or the photo in a record's details opens it full screen: pinch with two fingers to zoom (up to 8×), drag with one finger to move, double-tap to zoom in 3× or back to fit; − / Fit / + buttons, mouse wheel and keyboard (+, −, 0) on a computer. Close, Esc or the phone's back button returns to the same screen. A "Tap to zoom" badge marks these photos.
- The viewer only draws the photo that is already on screen (no scoring, nothing revealed), so a Study-mode rating stays blind. Not on the marking screen, where finger moves draw the loop.

## 1.4.11 — 29 November 2026
- **iPhone fix (cause found with the 1.4.10 recorder):** on an iPhone 15 Pro Max the app restarted “while the AI leaf finder was starting”. Since 1.4.2 the app shut the leaf finder down before every photo on iPhone and started it again afterwards; each start makes Safari reserve a new block of memory for the AI engine, and after a few photos the start-up crashed the page (“Check the leaf finder”, a single start, always worked). The leaf finder now starts once per session and stays ready, as on other devices. Tested with the iPhone path: three field photos in a row, one start-up, scores unchanged (67.1%, 53.64%, 58.55%).
- The lighter mode / switch-off that those restarts had triggered is reset once on the first start of 1.4.11.

## 1.4.10 — 29 November 2026
- iPhone 15 Pro Max still restarted in Scorer mode with 1.4.9. To find the exact cause, the restart recorder now tells apart: separating the leaf by colour, the AI leaf finder starting, reading the photo (encoder) and checking candidate spots (decoder), plus scoring; each entry also notes the mode (Study / Scorer, draw first), whether it was inside a loop, and the photo's type, size and pixel size. The message after a restart shows all of it for 12 seconds, and Settings → This phone keeps it.

## 1.4.9 — 29 November 2026
- **Scorer mode: “Draw around the leaf before scoring”** (switch on the Analyze card, remembered). After a photo is picked, the marking screen opens; the AI leaf finder looks only inside the loop; after **Looks right** the leaf is scored with exactly that outline (no further AI run). **Cancel** returns to Analyze with nothing scored.
- iPhone: in the marked path the AI leaf finder runs once, inside the loop, instead of also on the whole photo (one run instead of two, less memory). The person confirms the outline in any case. Tested on field photo 408 (hand-held leaf): 62.91% / 8 with the loop-only search vs 62.97% / 8 with both searches.
- Test switch `bls-test-ios` (localStorage) runs the iPhone code path on a computer.

## 1.4.8 — 29 November 2026
- A loop drawn with **Mark around the leaf** applies only to the photo it was drawn on. Before, it stayed active and was applied to the next photo scored in Scorer mode, which then reported "No leaf was found inside your loop".
- After saving, the two buttons (e.g. "Next from gallery (2)" and "Take photo") shrink and wrap on narrow phones; the second was cut off at the right edge on a 375-px screen.

## 1.4.7 — 29 November 2026
- Leaf no. goes back to 1 when the next leaf belongs to a different plot (in Study mode the plant ID moves on to the next plot by itself, but the leaf no. kept counting up from the previous plot, e.g. P-105 saved as leaf 3). Same plot: 1, 2, 3… as before. A leaf no. typed by the person is never changed.

## 1.4.6 — 29 November 2026
- **The AI leaf finder checks its candidate spots one at a time on every device** (was: one batch of up to 30). The batch needed memory for all candidates at once and made iPhones restart. The quantized decoder's output depends on the batch, so one fixed way is now used everywhere: same result on every phone and computer.
- Compared on the 45 test photos in `_synth/check` (15 board photos are unaffected; 30 field photos use the AI finder):
  - one at a time: same 1–9 score as the former batch on **30/30** field photos; diseased % within about 3 points; search 2.6 s vs 2.2 s on a PC
  - groups of 4 (rejected): 28/30, one photo got a different leaf (434_(3): 0.85% → 38.4%)
  - leaf area within 0.2 points of the Python analyzer: 19/30 for both the batch and one at a time (the app and Python already differed slightly for other reasons; Python also decodes one candidate at a time)
- The lighter mode after a restart now only changes speed (one thread, no memory reserve), never the result, so records are no longer labelled "low-memory" (only those made with 1.4.5's grouped mode keep that label).

## 1.4.5 — 29 November 2026
- iPhone still restarted sometimes while the AI leaf finder worked on field photos. Cause: after encoding, up to 30 candidate points go through the mask decoder in one batch; its memory grows with the batch (busy field photos give many candidates, the check photo few).
- Decoding candidates in groups of 4 cuts that peak, but is **not** identical to one batch (the quantized decoder scales by the whole batch). On 7 field photos: 5 same score, 1 slightly different % (65.2 → 67.1, same score), 1 a different leaf (0.85% → 38.4%). So it is **not** the default: all devices, iPhones included, keep the one-batch decoder and give identical results.
- Grouping is used only in the lighter mode that switches on after the app restarted while the leaf finder worked. Records found that way are labelled: Segmentation = "auto (low-memory)" in the data, "(low-memory mode)" in the app, so they can be checked or left out.
- Fix found while testing: the low-memory label could fail with "m is not defined"; corrected before release.

## 1.4.4 — 29 November 2026
- iPhone still restarted while the AI leaf finder worked on the user's own photos (the built-in check photo, 900×1600, worked: 3.8 s with 4 threads). Less memory on iPhone:
  - photos are decoded straight at the analysis size (long side 2048) instead of full camera size first (48–190 MB saved for 12–48 MP photos); tested: same score, mean pixel difference 0.1/255
  - the leaf finder keeps no ONNX Runtime memory reserve between steps (low-memory mode); threads are kept for speed
- Self-healing: if the app restarts while the leaf finder is starting or searching, the next start switches it to one thread in low-memory mode; after a second such restart it is switched off on that phone (field leaves are outlined by hand, board photos still automatic). A successful Settings → Check the leaf finder switches it back on.
- The flight recorder also covers the leaf finder in the background and in the marking and outline screens.

## 1.4.3 — 29 November 2026
- **iPhone fix (the real cause):** since 1.4.0 the Gallery and photo-set buttons listed HEIC among the accepted types, so the iPhone handed over its original HEIC photos instead of converting them to JPEG; decoding those in Safari takes far more memory and the app restarted at the splash. On iPhone/iPad these buttons ask for JPEG/PNG again, exactly as before 1.4.0 (other devices keep the full format list).
- iPhone: the leaf finder is no longer started while a photo is being opened.
- Flight recorder: the app notes which step a photo is at (on the phone only). If it restarts in the middle, the next start says at which step and with what photo (type, size, pixel size), also in Settings → This phone.

## 1.4.2 — 29 November 2026
- **iPhone fix:** after the AI leaf finder had been used (e.g. Settings → Check the leaf finder), choosing a photo from the gallery or opening the camera restarted the app at the splash screen. iOS closes a web app that holds a lot of memory while the photo picker or camera is in front, and the leaf finder's memory could not be freed. It now runs in its own worker (`sam-worker.js`) that the app shuts down on iPhone before the picker or camera opens (all memory freed) and restarts from the offline copy in under a second when needed.
- **Faster leaf finding:** the leaf finder starts as soon as a photo is picked, and in Study mode it finds the leaf in the background while the rater is rating (nothing is shown, so the rating stays blind). After a typical rating the app's result appears about 1 s after Lock instead of 7–8 s. Results are identical.
- Full-size decoded photos are freed as soon as they are scaled down.

## 1.4.1 — 28 November 2026
- Example plot sheet to start from, in Settings → Plot list: Excel (Plot list, How to use, Example results sheets) or CSV. Made by `tools/make_plot_list_example.py`.
- Plot lists load straight from Excel (.xlsx) as well as CSV.
- Plot lists can include **Rater** (shown as "Assigned to …" when someone else picks that plot) and **Notes** (filled into the record's notes, never over notes typed by the rater).

## 1.4.0 — 28 November 2026
- Opens more photo formats: JPEG, PNG, WebP, TIFF (own reader: strips or tiles; none, LZW, Deflate or PackBits; 8 or 16 bit; grey, RGB or RGBA), BMP, GIF, and HEIC where the device can open it, with a clear message where it cannot. Photo sets skip files that are not photos.
- Photos already cropped to one leaf (a long strip that is nearly all leaf) are scored whole, as in the R pipeline. Before, the AI leaf finder could pick out a single lesion in them. Same rule added to the Python analyzer's auto mode.
- Look and feel: slim install bar offered after the first saved record; progress bar and placeholder while a leaf is scored; screens slide in; frosted action bars; header no longer shows "No trial set".
- About page: version, credit, how to cite (text or BibTeX, with copy), source code, problem reports, privacy notice, licence.
- Update notice when a new version is ready, and a What's new screen after updating.
- Accessibility: 44 px touch areas on small controls, readable numbers on yellow score badges, reduced motion respected.
- Tests run on every push (GitHub Actions): scoring engine against the R pipeline, photo formats, Python analyzer.
- Python analyzer reads the same formats (HEIC with the optional `pillow-heif` package).

## 1.3.0 — 28 November 2026
- Study mode (rate each leaf by eye first; the rating is locked before the app's score is shown) and Scorer mode (the app's score straight away; own rating optional). Chosen on the name screen and switchable on the home screen or in Settings.

## 1.2.3 — 28 November 2026
- The privacy notice opens inside the app, with a Back button.
- The phone's back button closes the open screen instead of leaving the app.

## 1.2.2 — 27 November 2026
- Marking around the leaf no longer counts surrounding foliage as leaf.
