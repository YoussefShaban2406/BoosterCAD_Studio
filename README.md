# BoosterCAD Studio — Four-Step Workflow + Approved Threaded Components (Engineering DRAFT)

## Latest implementation — approved small threaded booster components (2026-12-08)

The four-step import / detect interfaces / select suction and delivery / generate workflow is preserved. The approved threaded component chain is now integrated: HECO R.207 hex nipple, Honeywell Brass PN16 check valve on delivery when selected, DACOM DJV-2B ball isolation valve when selected, and HECO EN 10241 male-R-to-plain-weld-end adapter. The suction strainer remains optional and undecided. Existing large/flanged NRV choices (Auto / SOCLA / Wafer / Swing) remain in the UI; generation remains blocked for their previous incomplete generic geometries rather than exporting hollow shells. (2026-12-12: Wafer and Swing were removed; the flanged choices are now Auto / SOCLA / KSB BOA-RVK.) See `docs/APPROVED_COMPONENT_IMPLEMENTATION.md` and `engineering_data/selected_component_sources.json` for manufacturer evidence, dimensions, source links and limitations. All new threaded assembly output is DRAFT / NOT FOR FABRICATION until pump thread variants, gauges, valve internal details, welds and clearances are qualified.


This is a complete application source package based on the latest Universal Bolt Recognition / Review Drawings / Panel Clearance Fix chain. It preserves the folded Lowara-inspired chassis, mock control-panel stand and clearance logic, GWS PressureWave vessel family, discharge-only pressure gauge, GF039 butterfly valves, SOCLA check valve, TVN V651 flexible rubber joints, DAB / pump import workflow, interference review and automatic drawing export.

## New in this release

- 2026-12-09c: fit-up resolver (bolts turned round, levers turned away), calculated butterfly-disc clearance spools, nut-to-flange audit, EN 1514-1 gaskets to DN1000, EN 1092-2 to DN600. See docs/UPDATE_REPORT_2026-12-09c.md.

- 341-row source-aware flange profile registry, with exact / near / partial results kept separate.
- Expanded ZETKAMA Fig.821 variant data plus Ardani, YuNing and AMCO manufacturer Y-strainer families.
- Explicit data-only EEB Y4800 and Euro Flow records until complete manufacturer drilling data are available.
- Generic imported-pump bolt geometry fallback remains DRAFT when the pattern is not verified; unknown patterns do not stop the rest of the booster from generating.
- Strict separation between a geometric fastener-layout candidate and an approved pressure/sealing joint.

## Installed version (2026-12-12)

- Install with `BoosterCAD_Studio_Setup_2026.12.12.exe` (built by `packaging\build_installer.bat`: PyInstaller, then Inno Setup 6).
  It installs `BoosterCAD.exe` with a Start Menu entry, an optional desktop shortcut and an uninstaller (Settings > Apps).
  No Python is needed. The installer is not code-signed, so Windows SmartScreen may warn on first run ("More info" > "Run anyway").
- Settings, the log (`boostercad.log`, `crash_log.txt`) and autosave live in `%LOCALAPPDATA%\BoosterCAD`; Help > Open log folder opens it.
- Installation check without the window: `BoosterCAD.exe --check <pump.step> <output folder>` (writes `check_result.json`).

## Start on Windows (from source)

1. Extract the ZIP into a new folder.
2. Run `Start_BoosterCAD.bat`.
3. Use the included dependency/setup scripts if the local Python environment needs configuration.

## Engineering records

- `docs/FLANGE_AND_ZETKAMA_LIBRARY.md` — profile coverage, manufacturer families, rules and limitations.
- `Flange_Examples/INNOMOTICS_Integration_Report.md` — actual imported pump test and strainer alternatives.
- `FLANGE_ZETKAMA_TEST_REPORT.txt` — test evidence and release boundary.
- `scripts/verify_y_strainer_catalogue.py` — repeatable buildability audit for all data-complete manufacturer strainer rows.

## Important release limits

This is an engineering-coordination release, not a fabrication approval. The 341 entries are not exhaustive licensed copies of EN, ASME, AWWA or JIS standards; several are partial/secondary references. Ardani, YuNing and AMCO models are external DRAFT envelopes, not full OEM casting/screen CAD. EEB and Euro Flow remain data-only. The actual INNOMOTICS assembly builds valid solids, but a full exact BRep clash scan exceeded the available execution window, so no whole-assembly zero-clash claim is made. PySide6 was unavailable in the Linux validation runtime, so the Windows GUI was not launched. Confirm exact product drawings, mating faces, seals, bolts, pressure/temperature ratings, structural loads, welds and hydraulic/NPSH requirements before fabrication.

## Latest update — port detection and manufacturer-sourced threaded accessories (2026-12-08)

- Port detection supports corroborated custom two-hole flange candidates, ignores malformed geometric descriptors, and keeps opposed inline ports distinct. Custom patterns are not assigned standard DN/PN values; the user must confirm the mating drawing and suction/delivery role.
- Component Library includes DH Stainless NHP hex nipples (DN6–DN80), HECO EN10241 barrel nipples (DN6–DN100), and HECO EN10241 welding nipples (DN6–DN100), with published dimensions and ISO 7-1 R thread geometry. The old hollow-sleeve `hex_nipple` placeholder and threaded check/strainer envelope-only models are now export-blocked as `INCOMPLETE`.
- A HECO VF.II female/female union is wired to official size-specific STEP source files. Download and validate them in the local CadQuery environment using `python scripts/download_heco_union_ff.py --sizes all`; only cached and validated manufacturer STEP sizes become exportable.
- Details, per-size source tables and engineering release holds: `docs/MANUFACTURER_ACCESSORY_DIMENSIONS.md`. This remains an engineering coordination tool, not a pressure/fabrication approval.


## Engineering evidence and universal port-detection review — 2026-12-08

- Port detection now preserves circular, custom two-/three-hole and non-circular openings as measured candidates. It does not guess suction/delivery, DN, PN, thread form, pressure class or proprietary connection type from size/axis alone. Exact pump GA/section confirmation is required.
- Generic threaded and unsupported proprietary mating trains are blocked until model-specific fittings and connection details are proven.
- Hollow/placeholder check-valve models (generic swing, wafer/dual-plate, threaded BSP and SOCLA) are disabled. The KSB BOA-RVK lift-check dimensional record is kept as a separate product family, but remains disabled until its internal section and exact OEM geometry are sufficiently documented.
- The component catalogue contains 44 entries. Only 3 have manufacturer dimensional-table status; 22 are DRAFT, 11 INCOMPLETE, 6 UNAVAILABLE, 1 USER-SUPPLIED and 1 VERIFIED for limited pipe dimensions. **None is declared fully fabrication-released.**
- `engineering_data/pump_connection_families.json` records 22 curated pump families and their different connection options. It is a research register, not an exhaustive global catalogue.
- `docs/ENGINEERING_EVIDENCE_AND_COMPONENT_AUDIT.md` provides the full component-by-component audit, source links, port-detection boundaries and manufacturing release checklist.
