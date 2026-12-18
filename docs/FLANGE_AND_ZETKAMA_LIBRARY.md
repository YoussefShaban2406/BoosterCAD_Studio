# Universal flange and manufacturer Y-strainer catalogue

Release basis: BoosterCAD Studio — Expanded Flange & ZETKAMA Catalogue, now hardened with Ardani, YuNing and AMCO Y-strainer families. This is an engineering-coordination release, not a fabrication-approved global flange standard database.

## 1. Recognition policy

A STEP detector reports measured geometry. A catalogue lookup reports a candidate pattern. Neither by itself approves a mechanical joint.

The matcher compares PCD, number of holes, hole diameter and flange outside diameter independently. Default tolerances are:

- PCD: 1.5 mm
- Outside diameter for an exact candidate: 2.0 mm
- Hole diameter: 0.5 mm
- Nearby manufacturer candidate window for OD: 15 mm (candidate only; never promoted to exact)

A hole count mismatch, a dimensional mismatch, a partial/secondary source, or an unavailable measurement prevents an exact pattern result. Near and partial candidates remain explicitly labelled. STEP geometry is not resized, re-drilled, rounded or otherwise altered to force a match.

The distinction between a bolt layout and an approved joint is also explicit. A provisional bolt may be placed if the measured hole and available washer geometry pass a geometric screen; that is **not** proof of flange standard, pressure class, facing, sealing-land overlap, gasket suitability, material compatibility or pressure-temperature rating. If no defensible bolt fits, only the affected fasteners are omitted and the rest of the booster can still be generated in DRAFT.

## 2. Pattern registry coverage

`engineering_data/flange_standards.json` contains 341 source profile rows. Counts are source/profile rows, not 341 unique physical drilling patterns; the same dimensional pattern can appear in more than one manufacturer's product table.

| Registry label | Rows | What the rows represent | Status / limitations |
|---|---:|---|---|
| EN 1092-1 | 81 | Existing project table rows for Type 01, sizes/classes available in that source | Existing engineering table; not every flange type/facing in the full standard |
| EN 1092-2 | 70 | 52 ZETKAMA Fig.821 + 18 Ardani Y-strainer manufacturer patterns | Manufacturer-specific published D/K/n×d patterns; not a complete transcription of all EN 1092-2 types |
| DIN 2533 | 24 | YuNing Y-strainer PN10/PN16 patterns | Manufacturer table; do not automatically relabel as EN 1092-2 |
| AMCO ANSI 150 | 13 | AMCO manufacturer's ANSI 150 class Y-strainer table | Manufacturer product pattern; not a declaration that all dimensions are ASME B16.5 |
| AMCO ANSI 300 | 13 | AMCO manufacturer's ANSI 300 class Y-strainer table | Same limitation; its page references ASME B16.34 for manufacturing, not ASME B16.5 flange dimensional equivalence |
| JIS B 2220 | 23 | 10K reference chart | Secondary reference only; not auto-approved as a standard match |
| ASME B16.5 | 57 | Selected public weld-neck Class 150/300 rows | Partial/secondary reference; some rows omit hole diameter; no bolt thread is emitted from this set |
| ASME B16.47 Series A | 18 | Selected Class 150 reference rows | Partial/secondary reference; no full type/class/size coverage; hole diameter absent in these rows |
| ASME B16.47 Series B | 18 | Selected Class 150 reference rows | Partial/secondary reference; no bolt thread or facing approval |
| AWWA C207 | 24 | Selected Class D/E reference rows | Partial/secondary reference; some rows omit clearance-hole diameter; verify against controlled current edition |
| CUSTOM / MANUFACTURER-SPECIFIC | dynamic | User-confirmed or measured imported pattern | Geometry only; no standard or pressure rating inferred |

Do not interpret a zero or missing size/class in the registry as proof the standard does not include it. It means the project does not currently contain a source row for it. Current standards editions and complete licensed tables must be acquired and transcribed before claiming exhaustive standard coverage. Reference rows are useful for candidate search only; they must not silently drive a verified bolt or joint selection.

## 3. Y-strainer catalogue families

Automatic external-envelope builders are currently available for these data-complete families:

| Family | Published coverage in this release | Interface source | CAD status |
|---|---|---|---|
| ZETKAMA Fig.821 | A-PN6, A-PN16, C-PN16, C-PN25, F-PN40, I-PN40; variant-specific DN limits and screen codes | EN 1092-1/-2 per material variant | DRAFT reconstruction |
| Ardani ductile iron | DN50–300, PN10/PN16 | EN 1092-2, manufacturer table | DRAFT external envelope |
| YuNing ductile iron | DN40–400, PN10/PN16 | Manufacturer labels the end pattern DIN 2533 | DRAFT external envelope; do not assume EN1092-2 equivalence |
| AMCO flanged Y-strainer | ANSI150/ANSI300, published size rows | AMCO manufacturer ANSI-class table | DRAFT external envelope; do not assume a particular ASME B16.5 type/facing |

Two additional product families are visible as data-only records and are intentionally disabled for automatic assembly:

- **EEB Type Y4800:** Manufacturer catalogue describes L/H and materials, but the accessible material does not expose a complete size-specific flange pattern. Source: [EEB 2022 catalogue, Y4800 section](https://nl.eeb-valves.com/media/wysiwyg/eeb/Catalog_EEB_2022_EN_online.pdf#page=16). Obtain the exact current variant GA before creating a flanged model.
- **Euro Flow Control cast-iron Y-strainer:** Product listing gives family/size/pressure information and only partial dimensions. It does not provide a complete per-variant D/PCD/hole-count/hole-diameter dataset in the accessible source. Obtain the exact selected DN/PN manufacturer's GA before automatic assembly.

### Manufacturer sources

- [ZETKAMA Fig.821 official catalogue, 01/2026](https://www.zetkama.com/wp-content/uploads/kk_821_en.pdf)
- [Ardani ductile-iron Y-strainer — official product data](https://www.ardanivalves.nl/products/y-strainer-ductile-iron/)
- [Hebei YuNing Y-strainer — official manufacturer table](https://www.yuning-fluid.com/filter/y_strainer.html)
- [AMCO flanged Y-strainer — official manufacturer table](https://www.amcovalves.com/products/strainer/y-strainer-flanged)
- [EEB Y4800 — manufacturer catalogue](https://nl.eeb-valves.com/media/wysiwyg/eeb/Catalog_EEB_2022_EN_online.pdf#page=16)
- [Euro Flow Control — product listing](https://www.euroflowcontrol.com/en/products/strainers/y-type-strainer-cast-iron-120)

## 4. Model generation and explicit limits

For Ardani, YuNing and AMCO, the automated builder uses the selected manufacturer's face-to-face value and flange drilling where provided. It builds a valid 3-solid external envelope: main-body envelope, cover proxy and cover-gasket proxy. It does **not** claim to reproduce controlled casting contours, screen perforations, basket retention, seat geometry, internal flow losses, cover hardware, or full manufacturer's 3D CAD. No filter screen is fabricated in the model when controlled screen geometry is not present.

For ZETKAMA Fig.821, the existing multi-variant builder remains active with published size/material/pressure/screen tables. Unpublished flange thickness/facing, casting and detailed internal construction remain DRAFT. No gasket is generated at an unverified mating interface.

AMCO ANSI300 DN350 and DN400 are not buildable in the automatic builder because its accessible row does not publish the required face-to-face length. The program rejects these combinations with an explicit error rather than extrapolating. EEB and Euro Flow are data-only until complete interface data are available.

## 5. INNOMOTICS 250–450 CI F1 uploaded STEP test

The uploaded STEP file was re-imported and measured. The two hydraulic connectors used by the test are:

| Connector | Measured OD | Measured PCD | Holes | Bore | Result |
|---|---:|---:|---:|---:|---|
| `pipecon_dn250_pn10` | 395 mm | 350 mm | 12 × Ø23 mm | 300 mm | Near EN 1092-1 PN10 row: source table hole is Ø22 mm; actual Ø23 mm retained |
| `pipecon_dn300_pn10` | 445 mm | 400 mm | 12 × Ø23 mm | 340 mm | Near EN 1092-1 PN10 row: source table hole is Ø22 mm; actual Ø23 mm retained |

A third flange-like 8-hole feature has no plain cylindrical bore and remains unconfirmed; it is not promoted to a suction or delivery port.

For the DN250 suction test, **Ardani PN10** has the same published drilling pattern as the pump (PCD350, 12×Ø23), but its published flange OD is 400 mm rather than the pump's measured 395 mm. The planner creates a DRAFT geometric bolt layout, retains both flange ODs and warns that sealing-land overlap, facing, gasket, pressure class, material and sealing must be confirmed. This is not an approved direct joint. The pump's own PN10 rating has not been certified from STEP geometry.

YuNing PN10 provides a geometric pattern candidate for DN250 but remains a review candidate under its DIN 2533 source designation. AMCO ANSI150 and ZETKAMA PN16 do not match the imported pump pattern and their fasteners are omitted at the unmatched interface. Generation continues rather than aborting the whole booster. No automatic adapter is fabricated.

## 6. Verification

- Python compilation: `python -m compileall -q src tests` passed.
- 269 automated test cases passed across 25 test modules in four separate grouped runs (82 + 115 + 38 + 34). A single monolithic all-suite command is not claimed as passed.
- All 66 data-complete Ardani / YuNing / AMCO manufacturer rows with available face-to-face data built as valid 3-solid DRAFT envelope sets. The two AMCO ANSI300 DN350/DN400 combinations are explicitly rejected because required face-to-face data are absent. ZETKAMA variant builders retain their separate existing tests.
- Actual INNOMOTICS planner/build: 37 planned parts, 468 built CAD shapes and 475 valid solids; plan remains DRAFT. Representative other-family runs confirm YuNing PN10 geometric candidate, AMCO ANSI150 unmatched fasteners omitted, and ZETKAMA PN16 unmatched fasteners omitted.
- Full assembly exact BRep clash scan did not complete within the execution window. Therefore no statement that the complete booster is collision-free is made. Targeted model-shape validity and the tests above are not a substitute for that whole-assembly scan.
- PySide6 was unavailable in the Linux runtime: the Windows desktop GUI was not launched. UI code compiled and tree-level tests passed, but the controls must be exercised on Windows.

## 7. Release boundary

This release is intended for engineering coordination and continued application development. Before fabrication, obtain the exact selected manufacturer's controlled GA/STEP and confirm each mating end's standard, pressure class, facing, gasket/sealing land, flange thickness, bolt grade/thread/length, material, temperature and pressure limits. Then complete the full-assembly interference scan, hydraulic/NPSH review, structural analysis, weld design, manufacturing drawings and site/access checks. No “zero errors”, “all worldwide sizes”, or fabrication approval is asserted.
