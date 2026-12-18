# BoosterCAD Studio — 8-step update report (2026-12-08)

All models remain **DRAFT / NOT FOR FABRICATION** unless marked DATASHEET. "Datasheet" means the overall dimensions come from the manufacturer document. Internal details that no document publishes are reconstructions and are labelled as such.

Verification environment: Windows 11, Python 3.14, CadQuery 2.8.0, PySide6. Full test suite in one run: **336 passed, 2 failed**. The 2 failures are UI source-text tests (`addRow("Suction port"…)`) that fail identically on the original `BoosterCADProject.zip`; they are pre-existing and unrelated.

---

## 1. Ball valves — module kept, selection rule fixed

| Pump connection (Small booster = both ports ≤ DN65) | Valve chosen | Fittings |
|---|---|---|
| Flanged, ≤ DN65 | Flanged ball valve, EN 558 series F4 face-to-face (unchanged module) | EN 1092-1 slip-on flanges, gaskets, bolts |
| Not flanged (threaded, plain or "detected" opening), ≤ DN65 | DACOM DJV-2B threaded ball valve (G female, unchanged module) | HECO R.207 hex nipple (pump side) → valve → HECO EN 10241 male-weld nipple → branch tube |
| Plain (unthreaded) pump nozzle | Same threaded train | HECO EN 10241 nipple welded to the nozzle first, so the train starts with a male R thread |

* **Gap fixed:** plain and detected (non-flanged) small ports previously did not reach the threaded train. They do now, with a warning to confirm the thread standard on the pump drawing.
* **Bug fixed:** the threaded train fitted parts by the gender of their ends. With NRV only, the old order R.207 → NRV → R.207 → weld nipple joined a male end to a male end. The planner now adds a hex nipple only in front of a product whose open end is female.

## 2. Butterfly valves — GF 038 removed, GF 039 complete

* All 18 GF 038 (lug/wafer, INCOMPLETE) records were removed from `GF_038_039.json` and the catalogue.
* GF 039 wafer, bare shaft, covers **every pipe/flange size in the app (DN50–DN600, 14 sizes)**. The datasheet also lists DN700–1200. Those records are kept in the data but are not offered, because the app's pipe and flange tables stop at DN600.
* Source: GF Piping Systems datasheet *038/039 butterfly valve* (p.23).

| DN | L (face-to-face) | H | H1 | H2 | d |
|---|---|---|---|---|---|
| 50 | 43 | 219 | 53 | 140 | 63 |
| 65 | 46 | 241 | 63 | 152 | 75 |
| 80 | 46 | 256 | 71 | 159 | 90 |
| 100 | 52 | 295 | 87 | 178 | 110 |
| 125 | 56 | 323 | 102 | 191 | 140 |
| 150 | 56 | 358 | 122 | 203 | 160 |
| 200 | 60 | 423 | 149 | 241 | 225 |
| 250 | 68 | 521 | 201 | 273 | 280 |
| 300 | 78 | 559 | 231 | 311 | 315 |
| 350 | 78 | 653 | 291 | 307 | 355 |
| 400 | 102 | 732 | 325 | 342 | 400 |
| 450 | 113 | 809 | 357 | 387 | 450 |
| 500 | 126 | 871 | 381 | 425 | 500 |
| 600 | 146 | 1130 | 488 | 532 | 630 |

All 14 sizes build. The liner and disc overlap by 50–1600 mm³; this is the modelled disc pre-compression in the seat and was already present in the unchanged GF039 builder.

## 3. Check / non-return valves

### 3a. Honeywell Brass PN16 — now your choice

* New Booster Options tick box: **"Honeywell Brass PN16 non-return valve on each pump DELIVERY (small threaded booster, DN15–DN50)"**, stored as `delivery_nrv_small`.
* It is independent of the flanged NRV box. Projects saved before this change carry their old NRV setting over.
* Delivery train: R.207 → Honeywell → R.207 → DJV-2B → EN 10241.

### 3b. SOCLA 402B/402 double check valve — finished

* **Source:** SOCLA 402B/402 datasheet (dimensions p.4, section and parts p.2).
* **Range:** DN40–DN400.
* **Ratings:** PFA 16 bar for DN40–150, 10 bar for DN200–400; −10…80 °C; drilling EN 1092-2.

| DN | A (bore) | B (face-to-face) | C (bulb Ø) | D (flange OD) | PFA |
|---|---|---|---|---|---|
| 40 | 40 | 172 | 80 | 150 | 16 |
| 50 | 50 | 202 | 97 | 165 | 16 |
| 65 | 65 | 242 | 125 | 185 | 16 |
| 80 | 80 | 282 | 150 | 200 | 16 |
| 100 | 100 | 342 | 187 | 220 | 16 |
| 125 | 125 | 402 | 220 | 250 | 16 |
| 150 | 150 | 462 | 260 | 285 | 16 |
| 200 | 200 | 578 | 340 | 340 | 10 |
| 250 | 250 | 704 | 420 | 405 | 10 |
| 300 | 300 | 792 | 490 | 485 | 10 |
| 350 | 350 | 946 | 586 | 555 | 10 |
| 400 | 400 | 1122 | 680 | 620 | 10 |

**Geometry** (29–53 solids per valve):
* Two spherical modules with end flanges.
* A bolted central flange pair with an EPDM gasket, tie rods and nuts.
* In each module: bronze seat ring, flat EPDM seal, shutter, stem, stainless return spring, and a downstream guide with 3 vanes.
* Brass test plug with an EPDM ring.
* Cable notches in the end flanges up to DN100, as the datasheet states.

**Materials** follow the datasheet BOM:

| Part | Material |
|---|---|
| Body | Cast iron, blue epoxy |
| Seat | Bronze |
| Guide | Bronze at DN50, cast iron elsewhere |
| Closing system | Bronze at DN40/65 |
| Stem | Brass at DN40, bronze elsewhere |
| Spring | Stainless steel |
| Seals | EPDM |
| Cap | Brass |

**Reconstructed (not published):** casting wall, seat, shutter, spring and guide sizes, and the count and size of the central tie rods.

**"Works under any circumstances":**
* SOCLA is used on every flanged delivery DN40–400 when the NRV box is ticked.
* If the pump drilling does not match SOCLA's EN 1092-2 drilling, the valve keeps its own drilling: PN16 up to DN150, PN10 above. Fasteners at that joint are left out and a warning is raised, the same approach as the ZETKAMA strainer.
* Below DN40 no SOCLA product exists, so the planner stops with a clear message. Use the threaded Honeywell valve instead.

**Verification:**
* All 12 sizes build with B, C and D exactly as tabled.
* No clashes between the valve's own parts.
* Exported inside a full booster (DN65 delivery) and re-imported.

## 4. Y-strainers

### 4a. One flanged design: ZETKAMA Fig.821 (optional)

* Kept because it is the only family that covers **DN15–DN400** with PN6/16/25/40 variants and EN 1092 drilling. It was already the app's default generator.
* Removed: Ardani, YuNing, AMCO, EEB, Euroflow and the generic BSP strainer, including their data files, builders and tests.
* Still optional: "Y-strainer on each pump SUCTION".

| DN | 15 | 20 | 25 | 32 | 40 | 50 | 65 | 80 | 100 | 125 | 150 | 200 | 250 | 300 | 350 | 400 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L | 130 | 150 | 160 | 180 | 200 | 230 | 290 | 310 | 350 | 400 | 480 | 600 | 730 | 850 | 980 | 1100 |
| H | 90 | 100 | 115 | 135 | 150 | 160 | 180 | 215 | 240 | 280 | 330 | 405 | 540 | 680 | 755 | 835 |

### 4b. Small-booster strainer: 192 brass Y-strainer (your datasheet)

* **Source:** *Small Booster STRAINERS_en.pdf* (192 series).
* **Ends:** female × female ISO 228 G.
* **Temperature:** −20…110 °C.
* **Use:** placed automatically on threaded small-booster suctions when the strainer option is ticked. Train: R.207 → 192 → R.207 → DJV-2B → EN 10241.

| DN | G | A (length) | B (axis→cap top) | C (overall height) | PN | Kv | Mesh | Code |
|---|---|---|---|---|---|---|---|---|
| 8 | 1/4 | 55 | 40 | 49.4 | 20 | 2.2 | 500 µm | 1920014500 |
| 10 | 3/8 | 55 | 40 | 51 | 20 | 3.4 | 500 µm | 1920038500 |
| 15 | 1/2 | 58 | 40 | 53 | 20 | 3.8 | 500 µm | 1920012500 |
| 20 | 3/4 | 70 | 48 | 65.4 | 20 | 7.2 | 500 µm | 1920034500 |
| 25 | 1 | 87 | 56 | 76 | 20 | 11 | 500 µm | 1920100500 |
| 32 | 1¼ | 96 | 64 | 88 | 20 | 13 | 500 µm | 1920114500 |
| 40 | 1½ | 106 | 73 | 100 | 20 | 15 | 500 µm | 1920112500 |
| 50 | 2 | 126 | 88.5 | 122 | 20 | 28 | 500 µm | 1920200500 |
| 65 | 2½ | 150 | 105 | 147 | 16 | 77 | 800 µm | 1920212800 |
| 80 | 3 | 169 | 119 | 169 | 16 | 93 | 800 µm | 1920300800 |
| 100 | 4 | 219 | 162 | 225 | 16 | 146 | 800 µm | 1920400800 |

**Materials (datasheet BOM):**

| Part | Material |
|---|---|
| 1. Body | Brass CW617N (DN8–50) / CB753S (DN65–100) |
| 2. Strainer screen | AISI 304 |
| 3. O-ring | NBR |
| 4. End adapter (cap) | Brass CW617N |

**Appearance and geometry:**
* Hexagon female ends.
* Straight barrel.
* 45° screen leg leaning downstream, closed by a hexagon cap.
* Every model matches A, B and C exactly at all 11 sizes. Screen-chamber width (about 0.4·A) is taken from the datasheet drawing.

**Reconstructed:**
* Wall thickness, hexagon length and internal passage.
* Threads are drawn as smooth bores at the ISO 228 minor diameter.
* In the booster the strainer is installed **cap facing down** (screen leg downward), as the datasheet recommends for horizontal pipe. On a vertical pipe this is impossible, and the app warns.

## 5. Flexible joints — unchanged.

## 6. Threaded connections

### 6a. Female-female union: HECO VF.II, flat seat, PN20, ISO 4144

* Source: heco.de product page and catalogue *Catalogue_threaded_fittings_EN_03.25*.
* The 12 official HECO STEP files (VF-018 … VF-400) were downloaded and cached in `manufacturer_references/cad_cache/heco_union_ff/`. The app uses the **manufacturer's own CAD**, nothing reconstructed.
* All 12 import as valid solids. Catalogue status changed from UNAVAILABLE to **DATASHEET**.

| DN | 6 | 8 | 10 | 15 | 20 | 25 | 32 | 40 | 50 | 65 | 80 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | 1/8 | 1/4 | 3/8 | 1/2 | 3/4 | 1 | 1¼ | 1½ | 2 | 2½ | 3 | 4 |
| L | 31 | 34 | 37 | 40 | 45 | 50 | 54 | 58 | 65 | 75 | 83 | 110 |
| SW (nut) | 24 | 30 | 35 | 41 | 50 | 55 | 65 | 72 | 88 | 110 | 122 | 150 |

### 6b. Legacy generic hex nipple → EN 10242 / ISO 49 N8 malleable hexagon nipple

* Data: Livarna Titan ART.280, cross-checked with Jinan Meide Fig.280. EN-GJMB-350-10, galvanised or black.
* Threads: ISO 7-1 R both ends.
* Catalogue item `hex_nipple` and the legacy `hexnipple` part kind now both build it.

| DN | 10 | 15 | 20 | 25 | 32 | 40 | 50 | 65 | 80 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|
| R | 3/8 | 1/2 | 3/4 | 1 | 1¼ | 1½ | 2 | 2½ | 3 | 4 |
| a (length) | 38 | 44 | 47 | 53 | 57 | 59 | 68 | 75 | 83 | 95 |
| s (hex AF) | 22 | 27 | 32 | 41 | 50 | 55 | 70 | 85 | 100 | 130 |

### 6c. NPT steel nipple (Hongxin, stainless steel ASTM A312 TP316/316L)

* Threads are true 60° NPT, 1:16 taper, modelled per ASME B1.20.1:
  * E0 = D − (0.05D + 1.1)p
  * L2 = (0.8D + 6.8)p
  * h = 0.8p
* Walls: Sch 40S / 80S per ASME B36.19M.
* Lengths: the Hongxin close length or a Hongxin commercial length (other lengths are refused).
* Fixed while testing: the thread modelling silently failed on 7 of 15 sizes. Cause: trim planes coincided with the cone end faces. All 15 sizes now build.

| NPS | TPI | OD | E0 | L2 | Close length | Wall 40S / 80S |
|---|---|---|---|---|---|---|
| 1/8 | 27 | 10.3 | 9.23 | 6.70 | 19.05 | 1.73 / 2.41 |
| 1/4 | 18 | 13.7 | 12.13 | 10.21 | 22.23 | 2.24 / 3.02 |
| 3/8 | 18 | 17.1 | 15.55 | 10.36 | 25.40 | 2.31 / 3.20 |
| 1/2 | 14 | 21.3 | 19.26 | 13.56 | 28.58 | 2.77 / 3.73 |
| 3/4 | 14 | 26.7 | 24.58 | 13.86 | 34.93 | 2.87 / 3.91 |
| 1 | 11.5 | 33.4 | 30.83 | 17.34 | 38.10 | 3.38 / 4.55 |
| 1¼ | 11.5 | 42.2 | 39.55 | 17.95 | 41.28 | 3.56 / 4.85 |
| 1½ | 11.5 | 48.3 | 45.62 | 18.38 | 44.45 | 3.68 / 5.08 |
| 2 | 11.5 | 60.3 | 57.63 | 19.22 | 50.80 | 3.91 / 5.54 |
| 2½ | 8 | 73.0 | 69.08 | 28.89 | 63.50 | 5.16 / 7.01 |
| 3 | 8 | 88.9 | 84.85 | 30.48 | 66.68 | 5.49 / 7.62 |
| 4 | 8 | 114.3 | 110.09 | 33.02 | 73.03 | 6.02 / 8.56 |
| 5 | 8 | 141.3 | 136.92 | 35.72 | 76.20 | 6.55 / 9.53 |
| 6 | 8 | 168.3 | 163.73 | 38.42 | 79.38 | 7.11 / 10.97 |
| 8 | 8 | 219.1 | 214.21 | 43.50 | 88.90 | 8.18 / 12.70 |

## 7. Validation methods removed

* Toolbar actions removed: **Validate**, **Repair Panel Clearance**, **Save Validation Report**, with their handlers.
* `pipeline.validate()` removed.
* Drawings are stamped "NOT VALIDATED".
* The internal `validation` package stays, because geometry helpers and tests still import it.

## 8. Export to STEP — fixed

**What I could and could not reproduce:**
* With a solid pump, the original code exports correctly on CadQuery 2.8. I could not reproduce a failure in that case.
* Your `startup_log.txt` contains only the warning *"save will be removed in the next release"*.

**Root cause of your reported failure** (*"re-import volume 31614657 vs expected 31972168"*):
* The GWS pressure vessel's butyl diaphragm was revolved from an arc starting on the axis at an angle. That makes a degenerate torus surface, which re-imports from STEP **inside-out, with negative volume**. This happens at every vessel size, 2–35 L.
* For the 24 L vessel the loss is 357 515 mm³, which matches your log's 357 511 mm³.
* On large boosters the loss stays under the 1 % verification tolerance, so they passed. On small boosters it exceeds 1 %, so export failed.
* Fix: the diaphragm profile is now a smooth curve that leaves the axis horizontally. Every vessel size and all 277 generated part types now read back from STEP with their volume unchanged. A regression test was added.

**Two further defects were found and fixed:**
1. **Imported pump without solids blocked the whole export.** If the pump STEP is surface-only (or contains invalid solids), the original pre-export check refused the entire booster. Confirmed on the original code: `failed: Pump_1: no solid geometry`. The pump is now treated as reference geometry: it is exported unchanged with a WARNING, and every generated part is still checked strictly.
2. **Deprecated writer.** The export used `cq.Assembly.save`, which is deprecated (the warning in your log) and is removed in the next CadQuery release. It now uses `cq.Assembly.export`.

Minor: the flat-compound fallback now names the STEP type explicitly, and the 192 strainer is coloured in single-component export.

**Verified** (export → re-import, with solid count, volume and bounding box all matching):

| Case | Solids |
|---|---|
| App's own Generate → **Export STEP** handlers (offscreen), bundled `Pump_1_extracted.step`, ZETKAMA strainer + SOCLA + vessel + gauge + chassis | 514 |
| Small threaded booster with 192 strainer, Honeywell and DJV-2B | 186 |
| Small threaded booster, NRV only | 147 |
| Small flanged booster with ZETKAMA strainer | 269 |
| Large booster with SOCLA and ZETKAMA | 256 |
| Surface-only pump (exports with a warning, where the original refused) | — |

Flow direction was checked: the 192 strainer leg leans downstream (toward the pump) with the cap facing down, clear of the base frame, and the Honeywell flow axis points away from the pump.

---

## 9. Bolts and nuts — redesigned for the whole app (follow-up request)

One fastener module, `components/fasteners.py`, now draws **every** bolt, stud, nut and washer in the app:

* Flange joints and header studs.
* Chassis mounting bolts.
* Catalogue items `bolt_hex`, `nut_hex` and `washer`.
* SOCLA central tie rods.
* ZETKAMA cover studs.
* STENFLEX AS-2 tie rods.

All dimensions come from one table: `engineering_data/components.json`, `bolts`.

**Thread model (your choice: fully merged real threads):**
* ISO 68-1 basic profile with 60° flanks, ISO 261 coarse pitch, external minor d3 = d − 1.22687P, internal minor D1 = d − 1.08253P.
* Real helical threads. Each bolt, stud and nut is **one solid**.
* The nut's internal thread is cut with the same helix as its bolt, phase-matched, with a 0.04P modelling clearance in place of the ISO 965 6g/6H tolerance zones. Bolt and nut therefore mesh without touching (M16: 0.075 mm gap, zero interference).
* Hex heads and nuts have the ISO 30° chamfer down to the bearing diameter dw. Bolt ends have a 45° chamfer.

**Lengths:**
* Thread length b follows ISO 4014: 2d + 6 for L ≤ 125, 2d + 12 for L ≤ 200, 2d + 25 above.
* When L ≤ b + 2P, the bolt is fully threaded per ISO 4017.
* The required length is grip + 2 washers + nut + **2 threads projecting beyond the nut** + end chamfer. ASME B31.3 §335.2.3 requires bolts to extend completely through their nuts. This replaces the previous fixed "+2 mm".
* The result is rounded up to the commercial length series, which now also includes 30, 35 and 40 mm.
* Each bolt set carries a designation such as `M16x2x80 ISO 4014`.

**Sizes and data changes:**
* Range is now M8–M45 (added M8, M42, M45). Every EN 1092-1 drilling in the app's flange table now has a bolt. Before, PN40 DN600 (48 mm holes, M45) was left unbolted.
* Corrected: M39 washer bore 40 → **42 mm** (ISO 7089).

| Thread | Pitch P | Hole (ISO 273) | s (AF) | e min | k (head) | dw min | m (nut) | Washer d1/d2/h | b (L≤125 / ≤200 / >200) |
|---|---|---|---|---|---|---|---|---|---|
| M8 | 1.25 | 9 | 13 | 14.20 | 5.3 | 11.47 | 6.8 | 8.4 / 16 / 1.6 | 22 / 28 / 41 |
| M10 | 1.5 | 11 | 16 | 17.59 | 6.4 | 14.47 | 8.4 | 10.5 / 20 / 2 | 26 / 32 / 45 |
| M12 | 1.75 | 14 | 18 | 19.85 | 7.5 | 16.47 | 10.8 | 13 / 24 / 2.5 | 30 / 36 / 49 |
| M16 | 2 | 18 | 24 | 26.17 | 10 | 22.00 | 14.8 | 17 / 30 / 3 | 38 / 44 / 57 |
| M20 | 2.5 | 22 | 30 | 32.95 | 12.5 | 27.70 | 18.0 | 21 / 37 / 3 | 46 / 52 / 65 |
| M24 | 3 | 26 | 36 | 39.55 | 15 | 33.25 | 21.5 | 25 / 44 / 4 | 54 / 60 / 73 |
| M27 | 3 | 30 | 41 | 45.20 | 17 | 38.00 | 23.8 | 28 / 50 / 4 | 60 / 66 / 79 |
| M30 | 3.5 | 33 | 46 | 50.85 | 18.7 | 42.75 | 25.6 | 31 / 56 / 4 | 66 / 72 / 85 |
| M33 | 3.5 | 36 | 50 | 55.37 | 21 | 46.55 | 28.7 | 34 / 60 / 5 | 72 / 78 / 91 |
| M36 | 4 | 39 | 55 | 60.79 | 22.5 | 51.11 | 31.0 | 37 / 66 / 5 | 78 / 84 / 97 |
| M39 | 4 | 42 | 60 | 66.44 | 25 | 55.86 | 33.4 | 42 / 72 / 6 | 84 / 90 / 103 |
| M42 | 4.5 | 45 | 65 | 71.30 | 26 | 59.95 | 34.0 | 45 / 78 / 8 | 90 / 96 / 109 |
| M45 | 4.5 | 48 | 70 | 76.95 | 28 | 64.70 | 36.0 | 48 / 85 / 8 | 96 / 102 / 115 |

(For M36 and above, ISO 4014 lists no L ≤ 125 value for b; it is shown here by the same 2d + 6 rule and applies only to short bolts.)

**Product hardware converted to ISO:**

| Product | Before | Now |
|---|---|---|
| SOCLA central tie rods | Proportional nuts (1.6d / 0.8d) | M12 / M16 / M20 / M24 fully threaded rods, ISO 4032 nuts, 2 threads projecting |
| ZETKAMA cover studs | ~M4–M9 proportional | M8 (DN15–150) / M10 (DN200–400), ISO 4032 nuts, ISO 273 holes, cover land enlarged where an ISO nut needs it |
| STENFLEX AS-2 tie rods | rod Ø8–16 proportional, nuts 3r | Nearest ISO M8–M16, ISO 4032 nuts, ISO 273 socket holes |

**Sources:**
* ISO 4014 tables 1–2 and ISO 7089 table 1, from the Westfield Fasteners product guides.
* ISO 4032 nut heights for M8–M39 as already cited in the table source; M42 / M45 heights of 34.0 / 36.0 from published ISO 4032 tables.
* ISO 261 coarse pitches; ISO 273 medium clearance holes.

* Threads are built from ruled faces between exact helices. Pipe sweeps were tried first and failed or silently lost thread volume on long threads.
* Every thread built is checked against its analytical volume (3 % tolerance) and must be one valid solid.
* Bolt crest diameter includes the ISO 965 6g allowance.
* Holes of 43–44 mm now get M42 (the ISO 273 fine clearance for M42), and 50 mm holes get M45. Before, the largest option was M39.

**Verification:**
* Stress test: 162 cases (13 sizes × bolt lengths 30–220 mm, nuts at 6 thread phases, studs 40–250 mm), 0 failures. Separately, studs up to 400 mm built correctly.
* M16 bolt and nut: zero interference, 0.079 mm minimum gap, exact STEP round trip.
* No clashes between hardware and bodies on SOCLA DN40/150/400, ZETKAMA DN15/100/400 or STENFLEX DN32/80/150.
* Small boosters and the app's own Export STEP on the bundled pump all read back correctly.
* Full test suite: 338 passed. The 2 failures are UI wording tests that also fail on your original zip.

**Cost (your choice of fully merged threads):** each threaded bolt set is about 1.3 MB of STEP.

| Booster | STEP before | STEP now | Generate + export |
|---|---|---|---|
| Bundled pump, from the app | 38 MB | **144 MB** | 80 s |
| Small flanged | — | 66 MB | — |
| Small threaded | — | 41 MB | — |

Geometry is cached per size and length, so generation time grows only with the number of distinct sizes.
