"""
Writes the example plot sheet offered in the app (Settings -> Plot list):
  app/examples/BLS_plot_list_example.xlsx   (Plot list, How to use, Example results)
  app/examples/BLS_plot_list_example.csv    (the Plot list sheet only)

  python tools/make_plot_list_example.py
"""
import csv
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "examples")
os.makedirs(OUT, exist_ok=True)

HEAD = ["Plot_ID", "Genotype", "Rep", "Trial", "Rater", "Notes"]
TRIAL = "BLS-2026"
GENOS = ["Glenn", "Brick", "Faller", "Prevail", "SY Ingmar", "Line SD-101", "Line SD-102", "Line SD-103"]
NOTES = {"103": "Border plot", "206": "Lodged", "108": "Check"}
rows = []
for rep in (1, 2):
    for i, g in enumerate(GENOS, start=1):
        plot = f"{rep}{i:02d}"
        rater = "R01" if rep == 1 else "R02"
        rows.append([plot, g, rep, TRIAL, rater, NOTES.get(plot, "")])

# what the app's export gives for the same plots (visual rating + app score); made-up values
RESULT_HEAD = ["Plot_ID", "Genotype", "Rep", "Trial", "Rater", "Leaf_No", "Visual_BLS_Score", "Visual_Diseased_Percent",
               "BLS_Score", "Total_Diseased_Percent", "Disease_Response", "Notes"]
RESULTS = [
    ["101", "Glenn", 1, TRIAL, "R01", 1, 3, 5, 3, 4.6, "Moderately Resistant", ""],
    ["101", "Glenn", 1, TRIAL, "R01", 2, 4, 10, 4, 8.9, "Moderately Resistant", ""],
    ["102", "Brick", 1, TRIAL, "R01", 1, 6, 30, 6, 33.2, "Moderately Susceptible", ""],
    ["103", "Faller", 1, TRIAL, "R01", 1, 7, 50, 7, 46.8, "Highly Susceptible", "Border plot"],
    ["104", "Prevail", 1, TRIAL, "R01", 1, 2, 2, 2, 1.4, "Resistant", ""],
]

# ---- CSV: the plot list only (UTF-8 with BOM so Excel shows it correctly) ----
with open(os.path.join(OUT, "BLS_plot_list_example.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(HEAD)
    w.writerows(rows)

# ---- Excel ----
GREEN, STRAW = "0E2318", "E3B53C"
head_font = Font(bold=True, color="FFFFFF")
head_fill = PatternFill("solid", fgColor=GREEN)
note_font = Font(italic=True, color="4A5F51")


def header(ws, cols, widths):
    ws.append(cols)
    for c, wdt in zip(ws[1], widths):
        c.font, c.fill = head_font, head_fill
        c.alignment = Alignment(vertical="center")
        ws.column_dimensions[c.column_letter].width = wdt
    ws.row_dimensions[1].height = 22
    ws.freeze_panes = "A2"


wb = Workbook()
ws = wb.active
ws.title = "Plot list"
header(ws, HEAD, [11, 18, 6, 12, 10, 28])
for r in rows:
    ws.append(r)
for row in ws.iter_rows(min_row=2, min_col=1, max_col=1):
    for c in row:
        c.number_format = "@"   # keep plot IDs as text (e.g. 0101 stays 0101)

how = wb.create_sheet("How to use")
how.column_dimensions["A"].width = 22
how.column_dimensions["B"].width = 90
lines = [
    ("BLS Leaf Scorer: plot list", ""),
    ("", ""),
    ("What it is for", "Your field book in the app: plot IDs autocomplete, genotype, rep, trial and notes fill in by themselves, and Records shows which plots are still to do."),
    ("How to load it", "Fill in the 'Plot list' sheet, then in the app: Settings -> Plot list -> Load plot list, and pick this Excel file (or a CSV saved from it)."),
    ("", ""),
    ("Columns", ""),
    ("Plot_ID", "Required. One row per plot; must be unique. Kept as text, so 0101 stays 0101."),
    ("Genotype", "Optional. Genotype, entry, variety or line name."),
    ("Rep", "Optional. Replication number."),
    ("Trial", "Optional. Trial, experiment or location."),
    ("Rater", "Optional. Who should rate this plot. The app shows it when the plot is chosen."),
    ("Notes", "Optional. Plot notes (e.g. check, border, lodged). Filled into the record's notes."),
    ("", ""),
    ("Scores", "Leave scores out of this sheet: the app records the rater's 1-9 score and % diseased (Study mode) and the app's score for every leaf. Export them from Records (CSV or Excel); see the 'Example results' sheet for what you get."),
    ("Column names", "Other names work too: plot/sample/ID, genotype/entry/variety/line, rep/block, trial/location, rater/assigned, notes/comment."),
]
for a, b in lines:
    how.append([a, b])
how["A1"].font = Font(bold=True, size=14, color=GREEN)
for r in (3, 4, 6, 14, 15):
    how.cell(r, 1).font = Font(bold=True)
for r in range(7, 13):
    how.cell(r, 1).font = Font(bold=True, color=GREEN)
for row in how.iter_rows(min_row=1, max_col=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")

res = wb.create_sheet("Example results")
header(res, RESULT_HEAD, [9, 12, 5, 11, 7, 8, 16, 22, 10, 20, 22, 14])
res.insert_rows(1)
res["A1"] = "What the app's export looks like for these plots (example values; the real export has more columns, such as photo links and GPS)."
res["A1"].font = note_font
res.freeze_panes = "A3"
for r in RESULTS:
    res.append(r)
dv = DataValidation(type="whole", operator="between", formula1="1", formula2="9", showErrorMessage=True,
                    error="BLS scores are whole numbers from 1 to 9")
res.add_data_validation(dv)
dv.add("G3:G500")
dv.add("I3:I500")
for c in res[2]:
    c.fill = head_fill

wb.save(os.path.join(OUT, "BLS_plot_list_example.xlsx"))
print("written:", os.listdir(OUT))
