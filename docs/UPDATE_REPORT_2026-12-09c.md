# Update report — fit-up resolution, clash fixes, flange/gasket data (2026-12-09, third pass)

## 1. The five improvements from the pump research

| # | Item | What was done | Source |
|---|---|---|---|
| 1 | EN 1092-2 cast-iron table | Added PN10 DN350-600 and PN16 DN450-600 (D, K, n x hole, bolt, ductile thickness). The existing ZETKAMA/Ardani rows already covered PN10 DN50-300 and PN16 DN15-400 with cast-iron holes 19/23/28/31 mm. | TPMC "Flanged end connection as EN 1092-2" table; D/K/n/bolt cross-checked with winnellievalves.com.au; hole-per-bolt agrees with Ardani and ZETKAMA |
| 2 | User DN override | Already present: the suction/delivery DN combos in the port dialog are authoritative. A PN input was not added: PN10/PN16 drilling is identical up to DN150 and above that the drilling itself fixes the PN. | — |
| 3 | Gaskets past DN500 | EN 1514-1 IBC gaskets added for DN600-1000. Every PN10/16/25/40 d2 equals the EN 1092-1 PCD minus hole diameter (86 cells, test-asserted). | Garlock "Gasket Dimensions according to DIN EN and ASME" p5; DN600 also Nieruf FD01 datasheet |
| 4 | Reason in the port dialog | The DN suggestion now names the exact standard and PN, or the near-match reason (e.g. "PCD and hole count match EN 1092-1 PN10 (holes 23 mm vs 22 mm); EN 1092-2 PN10 (OD differs by 10 mm)"), or says the DN came from the measured opening. | — |
| 5 | DN from the file name | Grundfos NB/NBG/NK/NKG(E) two-number names: the first number is the outlet DN. Cross-check only: a match is a note, a mismatch a warning (also shown when the ports are selected). Three-number ISO 2858 style names are not read. | Grundfos NK/E Range 2 Service Kit Catalogue (Grundfosliterature-6859727) p4 type key, position 4 "Nominal diameter of outlet port (DN)"; consistent with the NB 200-450/415 datasheet (DN200 outlet) |

DN inference also accepts a bolt pattern whose PCD and hole count match and whose only differences are holes 0-2 mm oversize and/or a flange OD inside the 15 mm candidate window. Published EN 1092-2 ODs disagree at DN250/300 (395/400/405 and 445/455/460), and the OD does not affect bolt-up. The OD tolerance for an *exact* match was not widened.

## 2. Clashes found and fixed at the source

A full exact Boolean interference check (every part pair, no pair limit) was run on the bundled pump booster and on the NB 250-500 booster (all options). Before this update:

| Clash | Cause | Fix |
|---|---|---|
| Ball valve (drain / gauge isolation): handle x stem washer, thrust washer x packing x gland nut, body x seal | Stem stack items placed with overlapping X ranges | Stem stack rebuilt in order: seal in a neck counterbore, gland nut on the neck face housing two packings, PTFE thrust washer, handle hub with a flat land, stem washer, stem nut, locking device. Stem hole started inside the ball cavity (DN65/80 sliver). All DJV-2B sizes DN8-80: 0 overlapping sub-part pairs. |
| Gauge isolation valve x gauge nipple / adapter (1345 mm3 each) | Valve end ports cut at the 15 mm bore while the nipple/adapter male spigots are G1/2 (20.955 mm) | The valve's female sockets are cut at the mating male diameter for the 8 mm engagement (cosmetic-thread convention: parts touch, never overlap) |
| GF 039 disc x liner (51-114 mm3 when open) | Disc hub trimmed by a cylinder about the flow axis; once the disc turns, the trimmed hub corners leave the bore | Hub length set so its rim corners lie inside a sphere of the disc radius; DN65-300 at 0/30/45/90 deg: 0 overlaps |
| Gauge internal solids 6 x 9 (3 mm3) | Inside the supplier's own STEP (one purchased part) | Reported as INFO, not as a fit error |
| NB: GF 039 disc x SOCLA stage-2 guide/stem (~30 000 mm3) | The open wafer disc swings past its own face into the check valve that it was bolted to | The planner inserts a flanged spool between the check valve / strainer and the butterfly valve: BFV face to equipment face >= disc protrusion + 10 mm. Protrusion from the published GF face chord Q and length L: R = hypot(Q/2, L/2), e.g. DN250: 92 mm |
| NB: pump casing x suction bolts and nuts (all 12 on every pump) | The pump STEP leaves about 12.7 mm (NB 250-500) / 11.2 mm (NB 250-450) behind the suction flange at the M20 nuts; nut + washer + 2 threads need 26 mm, a turned-round head + washer 15.5 mm | **Not cleared.** The resolver tries turning the bolts round, finds neither orientation fits, and reports the measured room as a WARNING. Grundfos calls its dimension drawings simplified; check the suction flange on the pump GA drawing (real castings may have spot faces or tapped holes). The delivery flange bolts fit. |

## 3. Fit-up resolver (`assembly/fitup.py`)

Runs inside Generate after the first build. Moves a fitter would make; each is logged as a NOTE; anything it cannot clear stays a WARNING and generation continues.

* Pump-flange bolting: if the pump-side nut/washer/thread end hit the pump casing, the bolts of that joint are turned round (head and washer on the pump side, nut on the free side), provided the head side and the free-side nut are both clear. The straight path to push the bolts in from behind the pump flange is checked too and reported if the casing blocks it.
* Operators: a GF 039 lever, grip or shaft end that hits another part is turned away by rotating the valve about the pipe axis in whole bolt pitches (studs stay in their holes, the body's stud slots follow), smallest move first, shaft never below horizontal. A threaded ball valve handle turns in 15 deg steps.

## 4. Nut-to-flange audit (`validation/checks.audit_bolted_joints`)

For every bolt set: length >= grip + 2 washers + nut + 2 thread pitches + chamfer; the plain shank ends inside the grip so the nut tightens on thread; the gasket OD stays inside the bolts. Reported with the plan checks.

## 4b. Collision detection in the app

* **Generate**: fit-up moves (section 3) and the bolt audit (section 4) run every time; their notes/warnings appear in the log. An audit failure is stored as a "BOLT AUDIT:" warning and reported as an ERROR in the review.
* **Export STEP**: after the STEP is written and verified, the exact interference/contact check runs automatically on pump 1, its branches and the shared parts (the other pumps and branches are identical copies). The result goes to the log (status, counts, first 15 errors) and to `<file>.step.review.json` (plan checks + every finding). It never blocks or undoes the export.
* Speed-ups in `check_geometry`: a pump STEP is cut down to the solids whose boxes overlap the other part before the exact Boolean; the bolt/washer/nut solids of one set are not tested against each other (their thread clearances are built in).

## 5. Results

Both NB pumps (2 duty + 1 standby), every case generates:

| Options | 400 m3/h | 800 m3/h | 1200 m3/h |
|---|---|---|---|
| Defaults (GF 039 isolation valves) | OK, 540 solids | OK, 572 | OK, 588 (DN600 header now has EN 1514-1 gaskets) |
| + flexible joints | OK, 858 | OK, 890 | OK, 906 |
| + flex, Y-strainer, SOCLA NRV | OK, 1077 | OK, 1109 | OK, 1125 |

STEP export (all options, 800 m3/h) re-imports cleanly: NB 250-500 1127 solids, NB 250-450 1130 solids.

Full exact interference check (every pair, no pair limit), all options:

| Booster | Before | After |
|---|---|---|
| Bundled example pump, 40 m3/h | 30 errors (all inside valves/gauge) | 0 errors; 10 slip-on weld fit-up gap warnings (0.45-0.55 mm, intended) |
| NB 250-500, 800 m3/h | 108 errors | 72 errors, all the suction bolts/nuts x pump casing described in section 2 |

Export-time review through the real UI path (Generate -> fit-up -> Export STEP -> review): bundled booster 202 s in total including export, no interference errors; NB 250-500 (all options, 800 m3/h) review 199 s, 24 interference errors = the 12 suction bolts + 12 nuts of pump 1 against the casing (section 2). Both also list existing plan-level flange-compatibility errors (bundled: 4-hole pump suction vs 8-hole V651/ZETKAMA; NB: ZETKAMA PN16 strainer vs the PN10 pump drilling), which the planner already reported as warnings with the fasteners omitted.

Fit-up adds about 8 s to Generate on the NB booster (bounding boxes cached; pump solids filtered by box before the exact Boolean).

Tests: 354 passed; the same 2 UI source-text tests fail as in the original zip. New tests: `tests/test_fitup.py` (lever turned away from an obstacle in bolt pitches with the studs kept in their holes; pump-side bolts turned round; joint audit; gasket d2 rule over 86 cells; no sub-part overlaps in the ball valve and GF 039; disc protrusion; Grundfos name). Updated: strainer/ZETKAMA joint naming after the spool, GF disc outline, gasket range.

## 6. Not done / limits

* A PN input per port was not added (see 1, item 2).
* EN 1514-1 PN40 gaskets do not exist above DN600 in the source ("-").
* The suction bolting of the two NB STEP files is reported, not resolved (section 2).
* Lever geometry above DN200 is a visual proxy (GF publishes no lever dimensions), so a cleared lever clash proves less there.
* The disc protrusion is derived from the published face chord Q and length L, assuming a thin disc turning about the valve centre.

