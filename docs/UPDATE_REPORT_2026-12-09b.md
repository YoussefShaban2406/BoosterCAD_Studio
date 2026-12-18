# Update report 2026-12-09 (b): Grundfos NB 250-450 / NB 250-500 pump tests

## Root cause of both errors
Both STEP files model the flanges with 23 mm bolt holes. The suction flange measures OD 445, k400, 12 x 23; the delivery flange OD 395, k350, 12 x 23. EN 1092-1 PN10 DN300 / DN250 specify 22 mm holes, so the pattern was only a *near* match. The DN inference accepted exact matches only and then fell back to the measured casing bore. The bore is 340 mm on the suction side, which gave DN350, and 300 mm on the delivery side, which gave DN300. Grundfos datasheets give these pumps as DN300 inlet / DN250 outlet, PN10, EN 1092-2.
* GF039 "draft ring does not fit the available stud clearance": a DN350 valve was placed inside a DN300 (k400) bolt circle.
* TVN V651 "incompatible with 16 x 26 on k470": the DN350 V651 drilling was compared with the DN300 pump flange.

## Fix
`interfaces/workflow.py` `infer_layout_dn`: when no exact pattern exists, the DN is taken from patterns where PCD, hole count and OD all match and the only difference is a drilled hole 0-2 mm larger than the table hole. All such patterns must agree on one DN; then the standard bolt still fits. The port gets a note saying the match is near, not exact, and the match status is not changed. Otherwise the old bore-based fallback applies. Covered by a new test in `tests/test_universal_bolts.py`.

## PN10 drilling variant for TVN V651 DN200-350 (your choice)
The TVN dimension table drills DN200-350 PN16 only, but the technical data states PN10-16 and EN 1092-1 flanges. When the mating flange is PN10, the joint now gets EN 1092-1 PN10 drilling (DN300: OD 445, k400, 12 x 22; DN250: OD 395, k350, 12 x 22). The rubber body, b and L stay per datasheet.
* It is rated PN10, marks the booster DRAFT and shows a warning: "EN 1092-1 PN10 drilling - not in the TVN dimension table; confirm availability with TVN before ordering".
* The viewer label reads "PN10 drilling (confirm with TVN)".
* PN16 flanges still get the datasheet drilling.
* Also fixed: a measured hole of 23.000000000000018 mm failed the "+1 mm" bolt-fit limit by float noise; measurements are now rounded to 0.001 mm.

## Results (both pumps; 2 duty + 1 standby)
| Options | 400 m3/h | 800 m3/h | 1200 m3/h |
|---|---|---|---|
| Defaults (GF039 isolation valves) | OK, 540 solids | OK, 572 solids | stops: header DN600 > EN 1514-1 gasket table (DN500 max) |
| + flexible joints both sides | OK, 858 | OK, 890 | same DN600 stop |
| + flex, Y-strainer, SOCLA NRV | OK, 765 | OK, 797 | same DN600 stop |

STEP export (all options, 800 m3/h): NB 250-500 815 solids, NB 250-450 818 solids, re-import OK.
Regression: bundled pump export unchanged (588 solids); pytest 342 passed, the same 2 UI wording failures as the original zip.
