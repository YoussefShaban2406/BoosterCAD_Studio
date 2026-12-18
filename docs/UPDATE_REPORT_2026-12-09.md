# Update report 2026-12-09: cleanup, TVN V651 flexible joints, EN 1092-1 / ISO 7005-1 flanges

## 1. Cleanup (deleted)
Code that nothing calls (checked by vulture/pyflakes and by searching every .py, .json, .bat, .md, .txt file):
* Module `interfaces/pump_family_reference.py`.
* Data files `components_generic.json`, `flanges_en1092_1_candidates.json`, `flex_joints_single_sphere.json`, `pump_reference/drawings_provided.json`.
* Functions: pipeline `add_port_from_face`, `pick_info`, `add_manual_port`, `remove_port`, `clear_auto_ports`; planner `_ceil5`, `_flange_row_for`; catalog `build_swing_check`, `build_wafer_check`, `_thr`; cadutil `rotate_about_x`; datasheet `promote_model_drawing_matches`; port_openings `_opening_note`; checks `check_valve_clearance`.
* Unreachable code after blocking errors (legacy Zilmet riser branch in the planner, wafer check body in `valves.nonreturn_wafer`). The blocking errors themselves are kept.
* Unused constants (`draft_defaults` placeholders except `NRV_FTF`, `config.CHASSIS_*`, `manual_port.KIND_LABELS`) and 16 unused imports.
* All generated `*_Examples` folders (~60 MB), `docs/*.log`, old test reports and `startup_log.txt`. The example pump STEP used by the verification scripts moved to `pumps/Pump_1_extracted.step`.
* STENFLEX (replaced, section 2): `components/stenflex.py`, `stenflex_as.json`, `tests/test_stenflex.py`, 4 STENFLEX scripts.

## 2. Flexible joints: TVN V651 replaces STENFLEX
| | STENFLEX AS-1/AS-2 (old) | TVN V651 (new) |
|---|---|---|
| Sizes | DN32-400 usable (DN25, DN175 blocked) | DN25-1000 (21 sizes) |
| Lengths | 1-2 per DN | 1-5 per DN (56 combinations) |
| Pressure | PN16 to DN175, PN10 from DN200 | PN16 to DN350, PN10 from DN400 |
| Drilling | EN 1092 proxy | Datasheet D, k, n x d (= EN 1092-1 / ISO 7005-1) |
| Restrained (tie rods) | AS-2 DN32-150 | not offered by TVN; option removed as you chose |

**Exact from the datasheet (pp.181-182):** D, k, n x d, b, L, PN and weight for every row; bore = DN; integral rubber faces (no gaskets); rotary galvanised flanges; -10..+90 C; vacuum -0.7 bar.

**Derived:** TVN does not publish the rubber section dimensions. The datasheet's section drawing is a true-scale DN100 L100 section (D, k, b and L all scale to 4.61 px/mm within 1 %). I measured the rubber land, bead groove, neck and sphere on it and scaled them to every size as fractions of the space between bore and bolt holes. This keeps the rubber at least 8.7 mm clear of the bolt holes at every size. Rules: `engineering_data/tvn_v651.json` → `section_derivation`.

**Checks:**
* All 56 size/length combinations build as 5 valid solids (2 flanges, rubber body, 2 steel bead rings) with zero overlap.
* Model mass vs datasheet weight: DN100 +2 % (the drawn size); most sizes within ±15 %. Outliers are DN250 (+32 %), DN25 (+22 %), DN900 (-16 %) and DN1000 (-28 %). At DN250 the datasheet weight is below the weight of the two datasheet flanges alone (26 kg vs 20 kg listed), so those figures cannot all be matched.
* DN65 is drilled 4 x 18 per the datasheet (EN 1092-1 permits the 4-hole DN65 PN16 option). On an 8-hole flange the rotary flange is clocked to every second hole and only those 4 holes are bolted, at both joints.
* Bolt grip includes the rubber land (sealing face to flange back).

## 3. Flanges: EN 1092-1 / ISO 7005-1
* Every existing EN 1092-1 row (PN10/16/25/40, DN10-600) re-checked for D, K, n, d and raised face d1: no differences found.
* Added DN700-1000 PN10 and PN16 (D, K, n x d, bolt, thickness, slip-on bore from projectmaterials.com; raised face d1 per EN 1092-1 type B1, f1 = 5).
* ISO 7005-1 PN-designated steel flanges share these D, K, n x d. This is recorded in the table and the registry.
* Bolt holes: unclassified pump openings used to clock holes at 45° + k·360/n, which puts 8-, 12- and 16-hole patterns on the centre lines. They now straddle the centre lines (180/n offset), as EN 1092-1 / ISO 7005-1 require for every hole count.

## 4. Verification
* pytest: 339 passed, 2 failed. The same 2 UI wording tests fail on the original zip.
* Self-test: same results as yesterday's zip, except "export flex_joint". The joint is now datasheet status, and export blocks every non-released item unless "Allow DRAFT items" is ticked, exactly as for the HECO nipples and 192 strainer.
* App Export STEP, bundled pump with V651 on suction and delivery: 588 valid solids, re-import OK, 181 MB, 99 s.
* Small flanged/threaded boosters re-import OK. SOCLA / ZETKAMA hardware clash checks: no clashes.
