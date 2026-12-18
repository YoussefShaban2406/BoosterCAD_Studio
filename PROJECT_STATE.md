# Update - GF 039G gearbox, Booster Options window, check valves, desktop application (2026-12-12)

1. GF 039 with reduction gear and handwheel (039G), DN50-600: gearbox, worm, wheel, indicator, handwheel, nut, ISO 5211 screws; published GF DK p385/p388 dimensions exact, internals DRAFT (`components/gf_gear.py`).
2. New Booster Options window (`ui/options_dialog.py`): separate Small (threaded) and Large (flanged) sections; the one that does not apply to the identified pump is disabled.
3. Check valves: auto / SOCLA / KSB BOA-RVK (DRAFT builder); SYVECO 1504 threaded flexible joint for Small boosters; generic swing/wafer/threaded check valves, threaded strainer stub and the 5 unavailable library items removed.
4. Desktop: PyInstaller exe + Inno Setup installer (`packaging/`), shared geometry and meshes, background jobs, dark theme and icons, project format v2 (relative pump path), autosave and crash recovery, settings, logs in %LOCALAPPDATA%\BoosterCAD.
5. Fixed: the 3D view no longer changes the generated booster (pump-foot mount bolts were dropped after the pump had been shown).
Full report: `docs/UPDATE_REPORT_2026-12-12.md`. Tests: 366 passed + the same 2 UI wording failures as the original zip.

# Update - flanged ball valve, GF 039 disc/lever, lever-first fit-up, datasheets (2026-12-11)

1. Flanged ball valve replaced: L&T single-piece regular bore DN15-150 (user datasheet p8) + Genebre Art. 2528 DN32/125/200, one item; EN mating flanges (DRAFT, confirm EN drilling with L&T); none above DN200 (`components/flanged_ball.py`, `engineering_data/flanged_ball_valves.json`).
2. GF 039: plate disc with through-hub and spherical edge, R = hypot(Q/2, L/2), liner bore R, double-D drive flats S; hand lever kit from GF DK p387 (L1/L2/H3, DN50-300), index plate, latch, grip; left/right mounting (`lever_flip`).
3. Fit-up: an operator clash is cleared by reversing the lever/handle on its stem first, then by turning the valve (bolt pitches / 15 deg, both lever sides), else a warning. Covers GF 039, flanged ball valves and DACOM DJV-2B.
4. `datasheets/`: 20 manufacturer PDFs + `INDEX.md` (component, pages, URL).
Full report: `docs/UPDATE_REPORT_2026-12-11.md`.

# Update — fit-up resolution, clash fixes, EN 1092-2 / EN 1514-1 data (2026-12-09, third pass)

1. Clash fixes at the source: ball-valve stem stack, gauge-valve thread sockets, GF 039 disc hub; open butterfly discs get a calculated flanged spool when bolted after a check valve or strainer.
2. Fit-up resolver (`assembly/fitup.py`, runs in Generate): pump-side bolts turned round when the nuts hit the casing; valve levers/handles turned away in bolt pitches / 15 deg steps; unresolved clashes stay as warnings.
3. Nut-to-flange audit of every bolt set (length, thread under the nut, gasket inside the bolts).
4. Data: EN 1514-1 IBC gaskets DN600-1000 (Garlock, Nieruf); EN 1092-2 PN10 DN350-600 and PN16 DN450-600 (TPMC); DN inference accepts OD-only differences; port dialog states the match reason; Grundfos file-name outlet DN cross-check.
Full report: `docs/UPDATE_REPORT_2026-12-09c.md`.

# Update — cleanup, TVN V651 flexible joints, EN 1092-1 / ISO 7005-1 flanges (2026-12-09)

1. Cleanup: unused module, data files, functions, unreachable code, unused imports, generated example folders and logs removed (see docs/UPDATE_REPORT_2026-12-09.md for the list). The example pump moved to pumps/Pump_1_extracted.step.
2. Flexible joints: STENFLEX AS-1/AS-2 removed; TVN V651 (DN25-1000, datasheet D/k/n x d/b/L/PN) is the only flexible joint. No restrained (tie-rod) option any more.
3. Flanges: EN 1092-1 table extended to DN700-1000 PN10/PN16; default hole clocking straddles the centre lines for every hole count.
Full report: `docs/UPDATE_REPORT_2026-12-09.md`.

# Update — 8-step revision (2026-12-08, second pass)

1. Ball valves: flanged small (<= DN65) ports keep the flanged F4 ball valve; non-flanged small ports (plain/detected/thread) now go to the threaded train (DACOM DJV-2B + HECO nipples).
2. Butterfly: GF 038 (lug/wafer, incomplete) removed; GF 039 wafer covers every app size DN50-DN600.
3. Check valves: separate "Honeywell Brass PN16" switch for small threaded boosters (`delivery_nrv_small`); SOCLA 402B/402 now has a full DRAFT multi-part builder (DN40-DN400, datasheet A/B/C/D) and is used on every flanged delivery DN40-400 when the NRV option is ticked.
4. Y-strainers: one flanged design kept (ZETKAMA Fig.821, DN15-DN400); all other catalogue strainers removed. Threaded small boosters use the 192 brass Y-strainer (DN8-DN100, `components/strainer_192.py`). Both optional.
5. Flexible joints unchanged.
6. HECO VF.II F/F union from official HECO STEP files (cached, DN6-DN100); EN 10242 N8 hex nipple and Hongxin NPT nipple completed.
7. Validate / Repair Panel Clearance / Save Validation Report removed from the UI and pipeline.
8. STEP export: `Assembly.export` (save is deprecated), imported pump surfaces/invalid solids no longer block export (warning instead).
Full report: `docs/UPDATE_REPORT_2026-12-08.md`. Tests: 336 passed; 2 UI source-text tests fail exactly as on the original zip.

---

# Current implementation — approved manufacturer threaded components (2026-12-08)

User-approved selections implemented: Honeywell Brass PN16 small threaded delivery NRV; preserve existing Auto/SOCLA/Wafer/Swing large/flanged NRV choices; HECO R.207 hex nipple; HECO EN 10241 AN male-weld nipple; DACOM DJV-2B small isolation ball valve; keep suction strainer optional and undecided. The implementation preserves the four-step workflow: Import Pump -> Detect Interfaces -> user selects Suction and Delivery -> Generate Booster.

Small threaded branch assembly: HECO R.207 -> [Honeywell PN16 on delivery when NRV enabled] -> [DACOM DJV-2B when isolation enabled] -> HECO EN 10241 male R thread/plain weld end -> branch tube. The branch tube OD/wall follows the HECO EN10241 published pipe dimensions. No flanges are inserted into the threaded branch.

Important release boundary: HECO fittings are parametric reconstructions from manufacturer dimensional data and ISO 7-1 basic external-thread form; official size-specific HECO STEP links are documented but native binaries were not retrievable in this runtime. Honeywell and DACOM builders include their published external dimensions and material BOM/section-derived multi-part solids, but missing internal/casting dimensions and ordered thread variants remain DRAFT. Large/flanged NRV choices are preserved; their previous generic hollow/envelope-only models remain blocked and are not generated. The suction strainer remains optional; a threaded Y-strainer has not been selected, so a threaded suction branch with strainer enabled returns a clear unsupported-product error rather than inserting a substitute. All threaded branch models are DRAFT / NOT FOR FABRICATION.

Evidence and complete dimension tables: `docs/APPROVED_COMPONENT_IMPLEMENTATION.md`; machine-readable source register: `engineering_data/selected_component_sources.json`.

Verification: Python compileall passed. Targeted grouped regression suites passed (338 tests before the final added end-to-end build test); the final selected-thread-candidate CAD build test passed separately. The suite was executed in groups, not as one monolithic run. Windows GUI launch remains unverified in this Linux runtime because PySide6 is unavailable.

---

# Current pump workflow — four steps (2026-12-08)

1. **Import Pump** — import the pump STEP file.
2. **Detect Interfaces** — list possible interfaces found in the STEP geometry.
3. **Identify Ports** — select one detected interface as suction and another as delivery. No pump-model lookup or separate port-type/DN/UP confirmation step is used.
4. **Generate Booster** — generate the assembly directly from the selected interface geometry and the existing project defaults.

The prior manual hover/click and typed **Define Port** UI has been retired. The active UI exposes the four-step workflow only; legacy parsing helpers remain in the codebase for reading older project data.

Verification for this revision: 67 focused port/planner/UI workflow tests pass; Python compilation passes. A headless end-to-end generation using `Assembly_Engine_Examples/Pump_1_extracted.step` detected nine possible interfaces, accepted the two selected flange candidates as suction/delivery and generated 322 solids. PySide6 is unavailable in the authoring runtime, so a Windows GUI launch/smoke test has not been performed.

---

---

# Current release — expanded flange registry and manufacturer Y-strainer catalogue (DRAFT)

Based on the latest Universal Bolt Recognition / Review Drawings / Panel Clearance Fix source chain. Adds a standards-separated 341-row flange-profile registry and expanded Y-strainer manufacturer families: ZETKAMA Fig.821 (six existing material/pressure variants), Ardani ductile iron (PN10/PN16), YuNing ductile iron (DIN 2533 labelled PN10/PN16), AMCO manufacturer ANSI150/ANSI300. EEB Type Y4800 and Euro Flow Control remain data-only because the accessible sources lack complete size-specific flange drilling. See `docs/FLANGE_AND_ZETKAMA_LIBRARY.md`.

The registry has 81 EN 1092-1, 70 EN 1092-2 manufacturer rows (52 ZETKAMA + 18 Ardani), 24 DIN2533, 26 AMCO ANSI, 23 JIS 10K reference, 57 ASME B16.5 partial, 18 ASME B16.47 Series A, 18 Series B, and 24 AWWA C207 partial profiles. These are source profile rows, not a complete transcription of each licensed standard. Secondary/partial data cannot be auto-approved. Unknown imported patterns remain measured/custom or near candidates; no forced geometry edits.

Actual INNOMOTICS 250–450 CI F1 STEP test: 8 imported solids; DN250 OD395 / PCD350 / 12×Ø23 and DN300 OD445 / PCD400 / 12×Ø23. Ardani PN10 DN250 has matching PCD/count/hole diameter but OD400 vs pump OD395; 12 M20 layout candidates can be generated only as DRAFT, with no direct joint approval. ZETKAMA PN16 and AMCO ANSI150 mismatch cases omit fasteners at the affected joint and continue layout. The actual Ardani assembly built 37 planned parts, 468 shapes and 475 valid solids. Full exact BRep clash scan timed out, therefore clash acceptance is incomplete.

Verification: 269 automated tests across 25 modules passed in four grouped runs (82+115+38+34); compileall passed. All 66 data-complete Ardani/YuNing/AMCO rows with available face-to-face data built valid 3-solid DRAFT envelope sets; two AMCO ANSI300 DN350/DN400 cases were rejected because FTF is unpublished; EEB/EuroFlow data-only rejections passed. A single monolithic test-suite pass is not claimed. PySide6 is unavailable in the runtime, so Windows GUI was not launched. Complete manufacturer casting/screen CAD, full interference acceptance, pressure/NPSH/hydraulic, structural/weld/fatigue qualification and fabrication approvals remain outstanding. Not for fabrication.

---

## Historical release snapshots (superseded by the current release summary above)

---

# Current release — expanded flange registry and ZETKAMA Fig.821 catalogue (DRAFT)

Based on the Universal Bolt Recognition edition (itself based on the latest Review Drawings / Panel Clearance Fix chain). Adds a source-aware cross-standard flange-pattern registry (`engineering_data/flange_standards.json`) and six ZETKAMA Fig.821 material/pressure variants with variant-specific sizes and screen options (`engineering_data/y_strainers.json`). Flange recognizer reports exact, near and partial/reference candidates separately; an incomplete/secondary row cannot become an exact match. Measured STEP geometry is preserved. The UI exposes Fig.821 variant/screen selection in Booster Options and filters component catalogue choices by available size.

Coverage is 173 profile rows: 81 EN 1092-1 rows from the existing project table, 52 manufacturer-published EN 1092-2 patterns in ZETKAMA Fig.821 brochure 01/2026, 23 JIS B2220 10K secondary-reference rows, and 17 selected ASME B16.5 partial rows with no clearance-hole or bolt-thread data. ASME clearance-hole data are absent; JIS is secondary-source-only; ASME B16.47 and AWWA C207 are placeholders with no rows. Therefore the registry architecture is expandable, but this release does **not** contain every size/class/facing for every global flange standard. See `docs/FLANGE_AND_ZETKAMA_LIBRARY.md`.

Actual INNOMOTICS pump STEP (`NB 250-450_CI_F1_SUPPORT_INNOMOTICS_50HZ_4P_160KW.step`): 8 valid solids, 3 flange-like candidates. Hydraulic connectors measured: DN250 candidate OD395 / PCD350 / 12×Ø23 / bore300; DN300 candidate OD445 / PCD400 / 12×Ø23 / bore340. Both near EN1092-1 PN10 references, whose source clearance-hole diameter is Ø22; not exact. The Ø23 geometry is retained. A 1D/no-standby, DN250 suction + DN300 delivery, Fig.821 A-PN16 suction-strainer planner/build produced 31 plan parts and 287 built shapes, marked DRAFT. Direct Fig.821 DN250 PN16 mating is rejected: manufacturer flange OD405 / PCD355 / 12×Ø28; pump OD395 / PCD350 / 12×Ø23. PCD differs by 5 mm, OD by 10 mm, hole diameter by 5 mm, and nominal pressure classes differ (pump PN10 candidate vs strainer PN16). Fasteners omitted only at the unmatched joint. No adapter is silently fabricated. Full detail: `Flange_Examples/INNOMOTICS_Integration_Report.md`.

Verification: `python -m compileall -q src tests` passed. All 24 test modules passed in four separate groups, 261 tests total (74 focused flange/strainer/planner/catalog tests; 115 universal bolts/import/chassis/drawing/hydraulics tests; 38 gauge/vessel/SOCLA/STENFLEX/GF039/redesign tests; 34 detailed-valve tests). A single all-in-one `pytest -q` attempt exceeded the 300-second execution limit; this is not a combined full-suite pass. PySide6 is unavailable in the runtime, so the Windows desktop GUI was not launched. Actual headless CAD integration was generated; manufacturer's Fig.821 flange thickness/facing and unreleased internal casting details remain DRAFT; custom/adaptor joint not generated. Not for fabrication until exact product/pressure/facing/joint and structural checks are confirmed.

---

# Current release — universal imported-pump bolt resolution (DRAFT)

Based on `BoosterCAD_Studio_Review_Drawings.zip`, preserving the latest interference-review/drawing workflow. Replaces the earlier hard-coded 19 mm exception with a shared resolver for suction and delivery pump flanges and folded-chassis pump-foot fasteners. Exact ISO 273 clearance-hole matches remain the verified route; complete EN 1092-1 geometry matches may produce a DRAFT pattern candidate; unmatched patterns may use a metric geometric fit candidate only as DRAFT; when no candidate is defensible, only the affected joint fasteners are omitted and booster layout generation continues. Suction and delivery thread overrides are independent; legacy global project values still load. See `docs/UNIVERSAL_IMPORTED_PUMP_BOLTING.md`.

Validation: `python -m compileall -q src tests` passed. Focused universal-bolting/planner/port/chassis suite: 91 passed. Additional existing modules passed individually: catalog/hydraulics/identification/persistence/library/tree (47), panel clearance (16), review drawings (5), manufacturer redesign (5), assembly engine (9), STENFLEX (4), detailed valves (34), GF039 integration (7), GWS vessel (2), pressure gauge (1), SOCLA (15), ZETKAMA (3), gauge mounting (4). Total: 243 selected tests passed across separate module runs. A single combined `pytest -q` attempt exceeded the 300-second execution window; this is not reported as a full-suite pass. The packaged reference STEP `Assembly_Engine_Examples/Pump_1_extracted.step` was reopened: 3 solids / 3 detected ports; 1D+1S headless planner and CAD build completed with 381 built shapes. PySide6 is unavailable in the validation runtime, so Windows desktop GUI interaction was not tested. Unknown metric patterns are DRAFT only; imperial/proprietary threads and unsupported DN/flange dimensions still require manufacturer data. Not for fabrication without manufacturer confirmation.

---

# Interference review and drawing export edition

Baseline: BoosterCAD_Studio_Panel_Clearance_Fix.zip. Extract the new ZIP to a new directory and use Start_BoosterCAD.bat; the dependency setup includes ReportLab and ezdxf. Existing Python environment installation may require internet access. Existing manufacturer component generators and engineering-data tables are unchanged. No BOM feature added.

## Workflow
1. Import pump, confirm ports, choose booster options, Generate Booster (unchanged).
2. Validate: scans all bounding-box candidates using exact BRep intersection and contact tests; red highlights identify parts in positive-volume ERROR findings. JSON report records parts, volume (mm3), centroid (mm), recommended action and status. Review static pose only; not a full valve sweep or pressure/structural check.
3. Repair Panel Clearance: optional transaction, only for under-clearance; extends deck without moving pump holes and refuses newly intersecting deck extension. Existing automatic placement remains. Drain tube proxy saddle fit is applied at generation with the original outlet datum preserved; weld qualification outstanding.
4. Save Validation Report saves JSON of the current generated assembly. Export STEP retains coordination export and warns on unresolved or missing validation.
5. Export Drawings selects a folder, writes A3 PDF, separate mm DXF model-space views and CSV coordinate schedules. Drawings remain DRAFT even if review passes. Dimensions derive from CAD extents and active plan. Visible projected line segments are polygonal HLR approximations, not exact analytic DXF curves; no flat pattern, cutting approval, tolerances, or weld/structural qualification. Header entry angle is defined by local frame, and cutter diameter is the modeled opening diameter, not necessarily finished fabrication hole size. No drawing standard compliance claim.

## Actual example
Reference pump STEP, 1 duty + 1 standby, assumed 20 m3/h, DN80 suction/DN65 delivery, strainers, AS-1/AS-2 flex, GWS 24L. Full generated assembly 561 named shapes. 1097 exact Boolean and 152 distance checks, zero kernel failures. 55 positive overlaps before and 53 after drain saddle correction. 6/6 saddle contact checks pass (4 branches, 2 drains), zero saddle penetration. Panel gap 150.01 mm. 53 remaining overlaps: 48 STENFLEX collar/fastener, 4 GF039 liner/disc, 1 original gauge internal. 6 flange drilling incompatibility errors. Review FAILED (59 errors, 25 warnings). Do not fabricate. No arbitrary valve/gauge trimming or bolt removal. Existing 90 mm strainer service deficit may depend on installation and must be reviewed. Full sweep, structural loads, OEM drawing details and actual vertical inline pump validation outstanding.

74 selected tests passed (including four new tests), then all five new tests passed after the final repair safety check. 75 distinct selected tests covered across runs, not full suite. PDF seven A3 sheets rendered and checked, all 13 DXFs parsed/audited with mm units, three CSV schedules. Windows GUI untested (PySide6 unavailable in this runtime); headless pipeline executed. Prior STEP export remains unchanged; no new corrected STEP roundtrip executed in this stage. Existing examples are historical, not all regenerated.

--- Previous project state ---
# Current release — folded chassis panel clearance correction (DRAFT)

Based on the Folded Chassis Bolt Fix edition. End-mounted panel and stand with at least 150 mm measured row separation from all generated non-chassis geometry; base extended only as required. See Panel_Clearance_Examples/README.md.

---

# Current release — folded steel chassis (DRAFT)

Based on GWS PressureWave edition. See Chassis_Examples/README.md and test logs. Actual pump mounting hole detection, folded deck, fasteners, mock panel stand. Not structurally qualified or fabrication-approved.

---

# Current release — STENFLEX AS-1 / AS-2 (DRAFT)

Based on the ZETKAMA edition. See `STENFLEX_Examples/README.md` for implementation, manufacturer sources, coverage, tests and unresolved assembly conflicts. Standalone tests pass; complete booster interference acceptance fails. Not for fabrication.

---

# BoosterCAD Studio — SOCLA double check release

This release builds directly on the Detailed Valves edition. GF039 butterfly and DACOM-style ball CAD generators and their previous examples are unchanged.

## New SOCLA 402B/402 component
- Active default `auto` selects SOCLA 402B/402 on supported flanged delivery branches when the pump's drilling matches a nominal PN10/16 coordination pattern. An explicit `socla` selection is available; incompatible connections are rejected in explicit mode. Auto fallback retains the existing wafer/swing/BSP selection, with an explicit warning; saved explicit wafer/swing choices remain supported. Threaded pumps and flanged DN below 40 or above 400 cannot be represented as a SOCLA connection without additional documented transition parts.
- The SOCLA source is `Retaining Valve(1).pdf`, pp. 2–4. The official current public sheet also shows the same A/B/C/D table: https://socla.com/site_Uk/pdf-ft/402B_402_TS_UK.pdf . The public product listing describes PN10 flanges: https://www.socla.fr/SOC/site_Uk/famille-2-13-130/402B-402-Non-return-valves.jsp . The supplied sheet lists PN10/16, not a specific drilling layout. PN10/16 selection is a nominal coordination proxy only, not an assertion of the supplied product variant. DN65 four-hole proxy is corroborated by https://tpmcsteel.com/flanged-end-connection-as-en-1092-2-pn-10-pn-16-pn-25/ . All other pattern proxies are from the existing EN1092-1 mating-flange table; no unverified drilling is copied from a mismatched pump. Exact EN1092-2 drilling/facing and joint details require the manufacturer's drawing. Larger D values come from SOCLA, not from the flange proxy.
- The generator builds two curved hollow castings, independent seat rings, EPDM flat seals, axial shutters, guide/stem assemblies, swept helical springs, central gasket, rods and nuts. Both mechanisms oriented in the same direction (delivery flow +Z). A is the end aperture, B the complete axial installation length, C the casing width as interpreted from the section, D the end flange diameter. All twelve sizes available in the component library. Static closed position; no spring-force, cracking pressure, lift, pressure drop or motion simulation. Cable notches, auxiliary cap, minor seals, true threads and tolerances are not modelled. All unpublished geometry (including casing profile, flange thickness, hardware and all internal dimensions) is a DRAFT reconstruction. Materials are visually indicated from the sheet where stated; this is not material certification.
- Planner uses B (not EN558/K3), adjusts flange stacks, bolt grip and manifold location, and reports source PFA (16 bar DN40–150; 10 bar DN200–400) separately from flange PN. Wider casing can increase pitch to preserve existing pump gap. SMALL/LARGE selection and other engineering rules unchanged. No new reducer/adapter workflows.

## Tests in this release
- 97 non-CAD-focused regression tests passed (excludes detailed GF/ball CAD suites and new SOCLA suite). 15 new SOCLA tests passed: 12 size geometry tests, automatic stack placement and incompatible/legacy cases, actual automatic CAD build and DN80 STEP re-import. 112 tests executed and passed across these two final batches.
- DN65/DN80 standalone nominal PN10 examples each re-imported as 39 solids; standalone internal-mechanisms STEP re-imported with 12 solids. Synthetic one-pump booster with auto-selected four-hole DN65 SOCLA re-imported as 224 solids. These results are not full clash tests. No real pump STEP or Windows GUI validation. The complete test suite attempt exceeded the execution limit; unchanged GF/ball geometry not re-certified in this release. Historical previous release logs retained.
- See docs/socla_*.log and SOCLA_Examples. All STEP examples explicitly DRAFT, not for fabrication. Existing Windows runtime/start scripts retained. Extract to a new folder; run Start_BoosterCAD.bat. Under Booster Options, select auto or socla. In Component Library, select SOCLA 402B/402 flanged double check and enable Allow DRAFT items.

## Previous release notes (historical)

# BoosterCAD Studio — detailed valve release

Based on the confirmed GF039 corrected package. This release replaces the active built-in butterfly and ball valve CAD generators, not merely catalog data. It is a complete source package using the existing Windows start scripts and architecture.

## Butterfly
- GF039 is the sole built-in selectable model. Honeywell, generic draft and envelope choices and generators are removed. Old saved built-in choices migrate to GF039. Optional user-supplied manufacturer record remains supported; GF038 data-only record retained for reference.
- Existing GF039 body, liner and operator layout retained. New lenticular disc, tapered sealing rim and reinforced spindle bore; distinct Disc solid, rotate 0–90 degrees. GF drawing p27 and base dimensions p23/25. Unpublished geometry remains approximate.
- DN50–600 built-in range; existing small-size isolation fallback now covers unsupported DN40 as GF039 begins DN50. A flanged ball is substituted with a note; verify selection. SMALL/LARGE threshold is unchanged. No legacy valve geometry reappears.

## Ball
- Threaded isolation and drain valves use DACOM DJV-2B 2BN.pdf page 1 D/L/C/H. Source https://dacomsrl.com/wp-content/uploads/2024/08/2BN.pdf. DN15–80. DN15 face-to-face becomes 75 mm from 73 mm; other sizes retain previous lengths. Pump pitch checks use published C. The design is a 10-solid coordination reconstruction (body/cap/ball/2 seats/stem/packing/handle/grip/nut). Female port geometry is smooth BSP proxy; no thread engagement/gauge qualification.
- Flanged variants use existing EN558 F4/F1 and flange interfaces; DN15–100 F4 detailed, DN125+ short F4 layout envelopes remain explicitly flagged because full-bore study geometry does not fit. F1 detailed study geometry remains selectable in the standalone component library. No automatic change to existing F4 lengths or bores. Flanged geometry is NOT claimed to be a DACOM product replica.
- Both types marked DRAFT in planning, display, and export. Viewer tessellation refined for valves. No changes to non-return valve, union, nipple, manifold or pump selection rules.

## Verification
- 104 existing/updated regression tests passed. 34 additional valve tests passed in two batches (14 GF disc and 20 ball/assembly cases). Retired behavior tests were updated intentionally to test removal and migration, and the changed DN15 length was updated.
- Five valve assemblies and the isolated disc exported and re-imported; three synthetic one-pump booster assemblies round-tripped successfully (200, 126, 232 solids). See docs/valve_* logs. Actual pump and Windows GUI not tested. STEP round trip is not clash, pressure, machining or manufacturing validation.
- Older sample STEP models removed from this release to avoid accidentally using stale designs. Historical logs retained. All current examples are under Valve_Examples. Do not use previous release folders. Start_BoosterCAD.bat is unchanged. The existing Windows installation/runtime dependencies still apply.

Engineering status: DRAFT coordination geometry, not for fabrication. Obtain manufacturer CAD or dimensioned drawings for missing internal geometry, validate valve materials, pressure and temperature, fit, threads, and assembly clashes before real-world use.

## Assembly engine repair
See `docs/ASSEMBLY_ENGINE_REPAIR.md` and `Assembly_Engine_Examples` for the corrected real-pump example and current validation. The earlier reports and example files describe prior releases; their results are retained for history, not current release certification.

## ZETKAMA Fig. 821 update (2026-12-02)
Active flanged strainer generator replaced; see `ZETKAMA_Examples/README.md` for source records, validation, incompatibility and maintenance warnings. Prior example directories are historical. DRAFT, not for fabrication.

## GWS PressureWave inline redesign
See GWS_Examples/README.md. Active inline PWB 2–35 L geometry replaces prior same-capacity vessel envelope; DRAFT only. Legacy other sizes retained.

---

# Current release — Manufacturer threaded accessories and port detection (2026-12-08)

Based on the BoosterCAD Studio archive supplied for this task.

## Port detection
- Added conservative two-hole custom flange candidate detection. It requires two matching hole cylinders, a coaxial central bore, and an adequate planar mating face; it never maps the pattern to a standard DN/PN and never assigns suction/delivery role.
- Skips malformed/non-finite degenerate cylinder/plane descriptors rather than aborting import.
- Corrected duplicate filtering to preserve opposite-facing inline ports on the same axis.
- Explicit confirmation helper records user-selected port role and connection details. It will not infer R/Rp/G/NPT designation or male/female gender from a bore size, and plain pipe ends require consistent ID/OD/wall.

## Manufacturer accessories
- Added DH Stainless NHP hex nipple, HECO EN10241 barrel nipple and HECO EN10241 welding nipple as distinct products with source-backed dimensions, material options where published, and size-by-size ISO 7-1 R thread geometry. No interpolation.
- Added a specific HECO VF.II F/F union entry that imports the exact manufacturer's STEP file. The official links and size dimensions are included; binary STEP downloads were not available in this build environment. `scripts/download_heco_union_ff.py` downloads and validates them locally. Until cached, union export is unavailable.
- The previous generic hex nipple hollow sleeve and envelope-only threaded spring check / Y-strainer are now marked INCOMPLETE and blocked from STEP export.
- No automatic assembly-planner substitution or threaded-branch cursor/engagement change. The new manufacturer-specific items are standalone library products until mating/thread-engagement compatibility is integrated and verified.

## Data and use
- See `docs/MANUFACTURER_ACCESSORY_DIMENSIONS.md` and `engineering_data/manufacturer_threaded_fittings.json` for source tables and limitations.
- `DATASHEET` status means the listed dimensions and modeled interface are sourced; it is not pressure rating approval or manufacturing certification. The ISO thread geometry still requires applicable gauge/tolerance inspection. Weld-end preparation, material certification and process/service validation remain separate gates.
- Safe cleanup removes only Python caches/bytecode and pytest cache. Source code, original manufacturer references, sample assemblies and engineering/test reports are preserved.

## Validation status
- GUI launch remains unverified in this Linux runtime because PySide6/VTK are unavailable here.
- Full test suite and targeted CAD solid/STEP checks are recorded in the final handoff summary. The HECO union source download script could not be run against the live host from this build environment; it is included for the user's online Windows/CadQuery setup.
