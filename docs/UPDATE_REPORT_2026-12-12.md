# Update report 2026-12-12: GF 039G gearbox, Booster Options window, check valves, desktop application

Work copy: `D:\BoosterCADProject_work`. Delivered as `D:\BoosterCADProject_updated_2026-12-12b.zip`; the installer is
`BoosterCAD_Studio_Setup_2026.12.12.exe` (next to the zip). Earlier zips are unchanged.

## 1. GF 039 butterfly valve with gearbox (039G), nut to nut

New option **Butterfly valve option = "gear box with handwheel (039G)"** (`butterfly_config = "gear"`), built by
`components/gf_gear.py` from `engineering_data/manufacturer_redesign/GF_039G_gear.json`.

| Size | Published dimensions used (exact in the model) | Source |
|---|---|---|
| DN50-200 | gearbox width L1 84, length L4 107, height H3 58, handwheel shaft offset L3 38, stem to handwheel face L2 152, handwheel D5 125 | GF DK product range PF 3 39 226 002, printed p388 |
| DN250-300 | L1 106, L4 142, H3 67, L3 52, L2 184, D5 250 | same page |
| DN350-600 | handwheel D3, height H3, width L1, length L2, reach L3 per size | GF DK printed p385 (= GF 09/2026-A p31) |
| all | ISO 5211 flange of the valve (d1/d2/d3, H2, stem S) | GF 09/2026-A p23/p25 |
| all | assembly kit codes 198 806 690/691/692/693 | GF 09/2026-A p48 |

Parts per valve (16 solids): housing with base spigot, tapped cover holes, worm bores and stem passage; cover; worm
wheel (sector) with square or round stem bore; position indicator dial and pointer; worm shaft with threaded end;
handwheel (rim, hub, 3 or 5 spokes); handwheel washer ISO 7089 + nut ISO 4032; 4 ISO 5211 mounting screws ISO 4017
(length from the ISO 4017 series, at least 0.8 d thread engagement) with washers. The disc and wheel turn with the
disc angle. Labels start `GF039G_`.

Checks (`gear_test.py`, all 14 sizes DN50-600 plus remounted kits): every part one valid solid; gearbox top =
H2 + H3, handwheel diameter and reach equal to the table values; no overlap with any valve part. Fit-up: when the
handwheel hits something, the kit is first remounted on the 4-bolt ISO flange (90/180/270 deg), then the valve is
turned by bolt pitches. On the bundled pump with gearboxes, the suction valves are turned one bolt pitch because the
handwheel hit the pump casing; all 606 solids valid.

DRAFT and open points:
- Not published: worm, wheel, bearings, housing walls, handwheel rim/spoke sections, indicator; the stem position
  in the gearbox (scaled from the drawings) and the DN350-600 worm offset (smallest that lets the wheel turn 90 deg
  inside the published width). Cover screws and travel-stop screws are not modelled (sizes not published).
- **Conflict to confirm with GF:** the GF 2026-A p29 sheet implies gear heights of 79-90 mm, the DK table gives
  H3 = 58 / 67 mm. The model uses the DK table. DN400 D2 is printed as 193 (a misprint) and is not used.

## 2. Booster Options window (as your picture)

`ui/options_dialog.py` replaces the old dialog. Tabs: Valves & joints / Manifolds & vessel / Frame / Data.
- Banner "Configuration based on imported pump type: Small Booster (Threaded)" / "Large Booster (Flanged)" /
  "Mixed ..." / "No pump identified yet - both sections editable".
- **Small Booster Options (THREADED, DN8-DN65)**: Suction: Isolation Valve - Ball, Y-Strainer - 192 Brass,
  Flexible Joint. Delivery: Isolation Valve - Ball, Non-Return Valve - Honeywell Brass PN16, Flexible Joint.
- **Large Booster Options (FLANGED, DN15-DN600)**: Isolation Valve - Butterfly / Ball, Y-Strainer - ZETKAMA
  Fig.821, Flexible Joint - TVN V651, Non-Return Valve - SOCLA / KSB, plus the type, strainer and screen choices.
- **Additional Accessories**: EN 1514-1 gaskets, butterfly valve model, butterfly valve option (lever / gear box /
  disc / normal), disc angle, manufacturer valve record + Browse.
- **Small and Large are now separate settings** (new `small_*` fields; old projects are migrated). The section that
  does not apply to the identified pump is disabled and collapsed; an item a product does not make in the pump's DN is
  disabled and shows "(not made in DNxx)". The product and range of each item are in its tooltip.
- The DN ranges come from the products actually in the library (the picture's "DN15-DN50" / "DN40-DN400" were
  replaced by the real ranges).

Screenshots: `docs/images_2026-12-12/options_small_booster.png`, `options_large_booster.png`, `main_window_booster.png`, `main_window_installed.png`.

## 3. Check valves and incomplete options

Your choice "Finish KSB + threaded joint":
- **KSB BOA-RVK** wafer lift check valve DN15-200 is now a DRAFT builder (`components/ksb_boa_rvk.py`, KSB
  7119.1/16-EN). Non-return valve type is `auto | socla | ksb`: auto uses SOCLA 402B/402 where it is made
  (DN40-400) and KSB below DN40; outside both ranges Generate stops with the reason.
- **SYVECO (Sferaco) ref. 1504** EPDM threaded rubber joint, DN15-80, female BSP unions
  (`components/syveco_1504.py`), is the Small booster's flexible joint (first item in the threaded train).
- **Removed entirely**: generic swing and wafer check valves (`nonreturn_wafer`, `nonreturn_envelope`, `nrv_type`
  wafer/swing - old projects become "auto"), the RS PRO threaded check valve `check_bsp`, the threaded strainer stub
  `bsp_strainer`, and the five UNAVAILABLE catalogue entries (union, threaded elbow, gauge, transmitter, pad).
  Catalogue: 32 items, none UNAVAILABLE or INCOMPLETE.
- Emerson Keystone GRW/GRL: this application never contained a Keystone implementation (no code, data or
  datasheet), so there was nothing to preserve or remove.

## 4. Desktop application

### Standalone program and installer
- `packaging/boostercad.spec` (PyInstaller 6.22.3, one-folder build, icon, version information),
  `packaging/boostercad.iss` (Inno Setup 6.7.4), `packaging/build_installer.bat` (both steps).
- The installer installs per user by default (no administrator rights; "all users" offered), with Start Menu entries
  (program, sample pump, uninstall), an optional desktop shortcut and an uninstaller in Settings > Apps.
- Data files are found inside the bundle (`core/config.ROOT_DIR`); nothing is written to the program folder.
- **The exe and installer are not code-signed**: Windows SmartScreen may show "Windows protected your PC" on first
  run ("More info" > "Run anyway"). Signing needs a code-signing certificate.
- Verified: silent install to a test folder (exe, shortcuts, uninstall entry present), the installed exe's
  `--check` (import, identify, generate 714 solids, Export STEP, re-import 720 valid solids: PASSED), normal start
  and close of the window (log written, clean exit), silent uninstall (folder, shortcuts and entry removed).

### 3D viewport (what runs where)
- **GPU (OpenGL 4.5 on the NVIDIA RTX 5060, reported by VTK and written to the log):** drawing, shading, lighting
  (light kit, specular), FXAA anti-aliasing, picking (`vtkPropPicker` hardware selection, 77 ms on the full booster),
  orbit / zoom.
- **CPU (unchanged engine):** CadQuery / OpenCascade geometry, BRepMesh meshing, STEP import and export, the
  interference review. These are not GPU-accelerated.
- Each unique part shape is meshed once and every placement reuses it with a transform (`ui/viewer.py`): on the
  bundled booster 714 placed parts share 187 meshes. Meshing runs in the background job, not in the window.
- Gradient background, orientation axes, specular shading; labels can no longer block a pick.

### Speed and memory
- Identical parts (bolt sets, flanges, valves, fittings, joints) are built once per generation and placed with
  `Shape.moved()`, so all copies share one OpenCascade B-rep (`assembly/builder.py` `_memo`, bolts in
  `components/fasteners.py`). Checked: transforms identical to the old rotate/translate (difference < 1e-13 mm);
  the STEP has the same 704 products and 150 instances with the same names as before; re-import clean.
- Benchmarks: section 6.

### Background jobs
- Import, Generate (with meshing), Export STEP + interference check, Export Drawings and Open Project run in a worker
  thread (`ui/jobs.py`); toolbar actions are disabled meanwhile; the status bar shows the job, elapsed seconds and a
  busy bar; closing the window during a job is refused with a message.
- Honest limit: the window stays responsive, but OpenCascade calls keep Python's interpreter lock, so the window can
  stutter for about 0.5-1 s (once 3 s) while a job runs. It no longer freezes for the whole job.

### Professional UI
- Dark theme (`ui/theme.py`), icons for every action, File / Booster / Help menus, shortcuts (Ctrl+N/O/S/I/E, F5),
  status bar, window layout and dock positions remembered.

### Projects, settings, errors
- **Project format v2**: the pump STEP is stored relative to the project file (plus the absolute path and SHA-256),
  so a project folder can be moved or copied to another PC. v1 projects still open. Projects saved by this version
  do not open in the 2026-12-11 or older builds. Saving writes a temporary file
  and replaces the project in one step. Save remembers the file (Save / Save As).
- **Autosave** every 5 minutes and after each Generate to `%LOCALAPPDATA%\BoosterCAD\autosave`.
- **Crash recovery**: a session marker is left only if the program does not close normally; the next start offers
  to restore the autosaved project.
- **Settings** (QSettings): recent files (File > Open Recent), last folder, label visibility, window layout.
- **Errors and logs**: engineering errors are shown as warnings; other errors are logged with the traceback to
  `%LOCALAPPDATA%\BoosterCAD\logs\boostercad.log`; unhandled exceptions go to `crash_log.txt` in the same folder
  (it used to be written into the current folder). Help > Open log folder.

## 5. Bugs found and fixed on the way

- **The 3D view changed the generated booster.** Meshing a shape for display stores a triangulation on it, and
  CadQuery's `BoundingBox()` then uses the mesh (up to 1.1 mm larger on the bundled pump). After the pump had been
  shown, Generate dropped all 24 pump-foot mount bolts (690 instead of 714 solids). The original app does the same
  (confirmed: the same test on the original code gives 714 -> 690). The viewer now meshes a geometry copy; showing the pump or the booster no longer changes any
  bounding box or the next generation (checked: 714 -> 714).
- Fit-up: a variable name clash in the new gearbox remount code wrote the lever flag into the bolt angles; fixed
  before delivery (`tests/test_fitup.py` passes).
- `scripts/selftest.py` still used the removed generic check valves; it now builds KSB BOA-RVK.
- Crash recovery could not open the autosave (the error wrapper dropped a keyword argument); fixed and tested.
- The Diagnostics note said unions, transmitters and pads were in the Component Library; corrected.

## 6. Benchmarks (bundled pump, DN80/65, 2+1 pumps, all accessories)

`scripts/benchmark.py bundled` with `BENCH_SKIP_REVIEW=1`: the same script in both copies (it uses each version's own
viewer code), run one after the other on an otherwise idle PC (RTX 5060, 16 GB RAM), one process each.

| Phase | Before (original 2026-12-11 code) | After (this update) |
|---|---|---|
| Import pump STEP | 3.7 s | 3.6 s (not changed) |
| Generate (714 solids) | 39.6 s | 33.2 s |
| Build 3D view (meshing + actors) | 104.3 s | 14.1 s (714 parts share 187 meshes) |
| First render | 0.30 s | 0.13 s |
| Orbit (36 frames) | 67 fps | 115 fps |
| Export STEP (+ round-trip check) | 72.3 s, 206.5 MB | 74.6 s, 206.5 MB (not changed) |
| RAM after the 3D view is built | 1224 MB | 676 MB |
| Peak RAM (whole run, incl. export) | 2574 MB | 1968 MB |

- Interference review (CPU, exact B-rep booleans): 103 s after this update. The original code was not measured
  cleanly (one run under load took 1769 s; two clean attempts were stopped because the PC ran low on memory), so no
  comparison is claimed.
- Not changed: STEP import, the STEP writer (file size is the same because every placed part is written in full),
  the review algorithm, and the OpenCascade geometry engine.

## 7. Tests

- `pytest`: 366 passed, 2 failed. The 2 are the same UI wording tests that fail on the original zip
  (`test_simplified_port_workflow::test_port_dialog_only_assigns_suction_and_delivery`,
  `test_viewer_port_picking::...test_main_window_has_only_candidate_selection_for_port_roles`). Before this update:
  365 passed + the same 2. Updated tests: check valves (auto/socla/ksb, removed types, SOCLA DN25 now falls back to
  KSB), catalogue, optional accessories (Small/Large fields, SYVECO), project v2 (moved folder, v1 still opens).
- `scripts/selftest.py` (Run_SelfTest.bat): 17 failures; the same 17 items also fail on the original code, which has
  23 failures. The 6 `nrv DNxx` items (generic check valves, now KSB BOA-RVK) pass. "large ball+swing" became
  "large ball+KSB check" and still fails, like the other three synthetic boosters. Not investigated.
- App path through the real main window (`gui_jobs.py`, `gui_shot.py`): Import -> Generate as background jobs
  (window event loop kept running), 714 actors, GPU pick, Save as v2, autosave, project moved to another folder and
  re-opened (714 solids again), crash recovery restores the autosave (714 solids).
- Interference review, same case as the 2026-12-11 report (bundled DN80/65, 2+1, all accessories): 0 interference
  clashes and the same 15 flange-compatibility errors as before this update, so sharing geometry did not change the
  engineering result.
- STEP round trip: Export STEP through the app code, 720 of 720 solids re-imported valid; names identical to the
  original code's export (704 products, 150 instances).
- Installed program: `--check` PASSED (frozen build, 714 solids, round trip clean); window starts in 2.5 s and
  closes normally; install / uninstall cycle clean. Only the flanged (Large) path was run in the frozen build. A
  threaded Small pump and Export Drawings were not run in the exe; from source they are covered by unit tests only
  (threaded booster built as valid solids, drawing export of a single part).
- GF 039G: all 14 sizes, 0 failures; bundled pump with gearboxes: fit-up turns the suction valves, 0 invalid solids.

## 8. Files

New: `components/gf_gear.py`, `components/ksb_boa_rvk.py`, `components/syveco_1504.py`, `ui/options_dialog.py`,
`ui/theme.py`, `ui/jobs.py`, `ui/viewer.py`, `ui/assets/` (icons, app icon), `core/appdata.py`,
`installcheck.py`, `packaging/` (spec, iss, version info, build script, icon), `scripts/make_ui_assets.py`,
`scripts/benchmark.py`, `engineering_data/manufacturer_redesign/GF_039G_gear.json`,
`engineering_data/syveco_1504.json`, `datasheets/flexible_joint/SYVECO_1504_threaded_rubber_joint.pdf`.

Changed: `ui/app.py`, `ui/dialogs.py` (old options dialog removed), `assembly/builder.py`, `assembly/planner.py`,
`assembly/fitup.py`, `assembly/options.py`, `assembly/valve_records.py`, `assembly/draft_defaults.py`,
`components/gf_butterfly.py`, `components/catalog.py`, `components/valves.py`, `components/threaded.py`,
`components/fasteners.py`, `components/manufacturer_union.py`, `core/config.py`, `persistence/project.py`,
`main.py`, `engineering_data/check_valves/ksb_boa_rvk_dimensions.json`, `datasheets/INDEX.md`,
`docs/DATA_SOURCES.md`, `README.md`, `scripts/selftest.py`, tests.
