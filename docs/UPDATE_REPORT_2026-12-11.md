# BoosterCAD Studio - update report 2026-12-11

Delivery: `D:\BoosterCADProject_updated_2026-12-11.zip` (new file; the original `D:\BoosterCADProject.zip` and all
earlier zips are untouched). All new geometry is DRAFT coordination geometry, NOT FOR FABRICATION.

## 1. Flanged ball valve replaced (L&T datasheet + Genebre for the missing sizes)

**Your complaint:** in some assemblies the bolt rings were not rendered on 4-hole flanges at the old ball valve.
I could not reproduce that defect on the bundled pump: with ball valves forced (DN80 suction 4 x D18 PCD 160,
DN65 delivery 4 x D18 PCD 145), every ball-valve joint had all 4 bolts, 8 washers and 4 nuts, every hole axis
lined up, and close-up renders showed every fastener. The same checks with the new valve, and on a DN25 and
DN50 4-hole small booster, again show complete bolt sets (section 5). If you still see it, please send the pump
file and options that show it.

**New valve** (`components/flanged_ball.py`, data `engineering_data/flanged_ball_valves.json`):

| DN | Product | Source |
|---|---|---|
| 15, 20, 25, 40, 50, 65, 80, 100, 150 | L&T single-piece regular bore, ISO 17292, Class 150 body | your 'Flanged Ball Valve.pdf' (= L&T catalogue p8) |
| 32, 125, 200 | Genebre Art. 2528 two-piece full bore (L&T makes no flanged DN32/125/200) | Genebre datasheet p5 |
| above 200, or any unlisted DN | stops with a clear message | - |

Both are listed as one item, "Flanged ball valve", in the Component Library and the planner.

- Published values honoured exactly: face-to-face (L&T A, Genebre L), end bore C and ball bore D (L&T),
  lever reach F and lever top G (L&T DN15-65), T-wrench span F and top E (L&T DN80-150), stem top E (L&T lever
  sizes), handle reach M, handle top A, pad top H and stem end H+h (Genebre), ISO 5211 base.
- End flanges: as you chose, they copy the mating EN 1092 flange (OD, thickness, raised face, drilling).
  L&T publishes ASME B16.5 Class 150 ends only, so every plan with an L&T valve carries a DRAFT warning:
  "EN drilling is not in the L&T sheet: confirm with L&T". Genebre is EN 1092-1 drilled as standard; the
  warning gives its catalogue drilling next to the mating flange used.
- Parts: body with integral flanges, cast neck and square ISO 5211 pad (dual drilling where listed); L&T threaded
  seat insert (ball loaded from the inlet end) or Genebre body + cap with spigot; ball with the published bore;
  two PTFE seats; blow-out-proof stem with a square drive; thrust seal; two packing rings; gland; Belleville
  washer; lever + sleeve, stem washer, nut and lock washer (lever sizes); T-wrench (L&T DN80-150); cast head +
  tube + sleeve (Genebre DN125/200). Each part is one valid solid; no two parts overlap.
- DRAFT reconstructions (not published): casting, ball OD, seat section, stem diameter, packing stack, lever and
  wrench sections. The L&T stem square is not published; the Genebre C x C of the full-bore size that carries
  the same ball bore is used (a regular-bore valve uses the trim of a smaller full-bore valve).
- Removed: the old EN 558 F4/F1 "detailed two-piece" valve, its F4 "layout only" envelope for DN125+, and the
  length-series option.

## 2. GF 039 butterfly valve: disc and lever redesigned

- **Disc** now a manufacturable plate disc: flat faces, a diametral through-shaft hub bar, and a turned
  spherical sealing edge. Its radius comes from the published face chord Q and length L: R = hypot(Q/2, L/2),
  the same rule the planner already used for the disc-clearance spool. The liner bore is R; the disc is
  modelled 0.05 mm smaller in place of the seat interference. Because the whole disc lies in the sphere R, it
  stays inside the liner at any opening angle. The shaft runs through, with milled double-D drive flats of width
  S where it passes the disc hub, and a square end S x S cut from the d4 bar. Sizes with a keyway (DN350+) keep
  a round bore; the key is not dimensioned. Only planes, cylinders and the sphere are used, so every edge is
  exact. An earlier lens-face version had edge tolerances up to 2.9 mm, which gave false interference results.
- **Hand lever kit** now dimensioned from GF data:
  - GF DK product range p387 (type 039M with hand lever): L1 (shaft to back of head), L2 (shaft to tip) and
    H3 (lever top above the actuation flange H2) for DN50-300. Body H1/H2 stay from the 2026 datasheet.
  - Parts: index plate bolted with the ISO 5211 flange, with 10 detents (0-90 deg in 10 deg steps); cast hub
    with a square socket on the shaft; flat lever with a rounded back end at L1; a 45 deg crank up to the grip
    level (DN50-200; DN250-300 flat because H3 is only 50 mm); latch pin; black grip ending at the published
    top and tip.
  - Not published, so DRAFT: lever section, index plate outline, detent count and the retaining screw (not
    modelled).
  - The "DN250-300 visual proxy" note is gone: those levers are now dimensioned. DN350+ still has no lever kit
    (p48), so a bare shaft is shown.
- `lever_flip`: the kit can be fitted on the other side of the shaft (GF manual 3.1, "selectively left or right
  hand side mounting").

## 3. Collision handling: lever first, then the valve (whole app)

`assembly/fitup.py` now clears an operator clash with the smallest real move:

1. **Reverse the lever/handle on its stem** (180 deg about the stem axis). The valve body, its bolts and the
   piping stay where they are.
2. Only if that does not clear it, **turn the whole valve** about the pipe axis, trying both lever sides at
   every step:
   - GF 039 and flanged ball valves: in whole bolt pitches. Only turns that put every hole on a hole are
     allowed, and the stem never points below horizontal.
   - DACOM DJV-2B threaded ball valves (drain, gauge isolation, threaded isolation): in 15 deg steps on the
     thread.
3. Otherwise the clash is reported as a WARNING.

Each move is written to the plan notes, e.g. "the lever hit Pump_1 ...; lever mounted the other way round on the
stem; the valve body was not moved". A T-wrench is symmetric, so it goes straight to step 2 and the note says
so. Covered operators: GF 039 lever kit, flanged ball valve lever / tube handle / T-wrench, and the DACOM DJV-2B
handle. No other component in the library has a separately turnable operator. New tests cover a one-side
obstacle (lever reversed, valve not turned) and a both-sides obstacle (valve turned in bolt pitches), for the
ball valve and the GF 039.

## 4. Datasheets inside the app

New folder `datasheets\` (20 PDFs, 58 MB) with `datasheets\INDEX.md`. For each PDF the index gives the
component it feeds, the code/data file, the pages used and the source URL. It also lists the web-page sources
and, by link only, the pump-family literature (about 200 MB, read only by its own test; say if you want those
copied too). The GWS catalogue URL in the data refuses automated downloads, so the same catalogue was taken from
GWS's Sales Layer host (noted in the index). Your CV files in Downloads were not touched.

## 5. Verification

Run through the app's own path (main window Generate, then Export STEP, offscreen) on the bundled pump
`pumps\Pump_1_extracted.step` (DN80 suction, DN65 delivery, both 4 x D18), 2 duty + 1 standby, 40 m3/h, strainer,
check valve, 24 l vessel and both flexible joints:

| Case | STEP | Round trip | Interference clashes | Review errors |
|---|---|---|---|---|
| Isolation valve auto (GF 039 and flanged ball valves where the planner selects them) | 216.5 MB | 720 of 720 solids re-imported, all valid | 0 | 15, all pre-existing flange-compatibility findings (below) |
| Isolation valve = ball (L&T DN80 T-wrench, DN65 lever) | 214.3 MB | 744 of 744 solids re-imported, all valid | 0 | the same 15 |

The 15 errors are the known open point: the bundled pump's 4-hole DN80 suction flange against the 8-hole TVN
V651 and ZETKAMA PN16 drilling, so those fasteners are omitted and reported. They appear the same way with the
old valves. The STEP files contain the new parts (`BV_Body`, `BV_Wrench`, `BV_Handle`, `GF039_Disc`,
`GF039_Lever`).

Other checks:
- Flanged ball valve, all 12 sizes: each part one valid solid, no overlaps, and the height and reach match the
  datasheet (test `test_flanged_ball_matches_datasheet`).
- Ball valves forced on the bundled pump with no strainer or flexible joint: the DN80 T-wrench hit the pump
  casing (5076 mm3) before this change. Now the valve is turned one bolt pitch (90 deg, 4 holes) and the review
  shows no ERROR. Every joint has 4 bolts, 8 washers and 4 nuts, at the valve hole angles.
- Small 4-hole boosters (DN25 and DN50 test pumps, L&T lever valves): every bolt set has its 16 fastener solids.
- GF 039, all 14 sizes DN50-600 at 0, 45 and 90 deg, lever on either side, bare shaft and disc-only: valid
  single solids and no overlaps. Lever top and tip equal the GF DK values.
- Grundfos NB 250-450 (from your Pumps.zip), 800 m3/h with all options: generates 1121 solids (DN250/300 GF 039
  with the new lever kit). The review shows no clash on any valve, disc or lever. Its 36 errors are the known
  ones: 24 for the pump-side suction studs against the casing (the STEP leaves 11.2 mm behind the flange) and
  12 for ZETKAMA PN16 against the NB's PN10 drilling.
- Test suite: 365 passed, 2 failed (before this work: 354 passed, the same 2 failed). The 2 failures are the same UI wording tests that already fail on the
  original zip (`test_simplified_port_workflow::test_port_dialog_only_assigns_suction_and_delivery`,
  `test_viewer_port_picking::...test_main_window_has_only_candidate_selection_for_port_roles`).

## 6. Files changed

- New: `components/flanged_ball.py`, `engineering_data/flanged_ball_valves.json`, `datasheets/` (20 PDFs +
  `INDEX.md`), this report.
- Changed: `components/gf_butterfly.py`, `components/ball_detail.py` (flanged path removed, handle flip added),
  `components/piping.py`, `components/catalog.py`, `assembly/planner.py`, `assembly/fitup.py`, `ui/app.py`
  (notice text), `engineering_data/manufacturer_redesign/GF_038_039.json` (`hand_lever_dk`),
  `engineering_data/selected_component_sources.json`, `docs/DATA_SOURCES.md`, `scripts/verify_valve_release.py`.
- Tests: `test_catalog.py`, `test_detailed_valves.py`, `test_planner.py`, `test_fitup.py` (3 new tests),
  `test_gf039_integration.py` (new lever-dimension test).
