# Assembly engine repair — coordination DRAFT

Baseline: BoosterCAD_Studio_SOCLA_Check_Valve.zip. The original baseline archive is unchanged. The approved GF039, detailed ball valve, SOCLA check valve, piping and threaded component source files are preserved byte-for-byte. The SMALL/LARGE selection rule is unchanged. This repair does not redesign pressure-bearing valve geometry or change their catalogue installation lengths.

## Changes
- `interfaces/port_detection.py`: detects an outward, concentric raised sealing annulus meeting a measured bore endpoint; retains the bolt shoulder's outside diameter and drilling. Measures the full grip from bolt-hole rear plane to the sealing face. The algorithm does not infer pressure class or manufacture tolerances.
- `assembly/pipeline.py`: remeasures automatic hole-detected flange ports from the current pump geometry, refreshing older shoulder datums only when there is a unique matching port. Manual ports are preserved. If an older project has a different pump orientation or ambiguous automatic port, re-confirm the ports. Reads actual oriented pump extents and bottom bearing surfaces.
- `assembly/planner.py`: projects port centre onto the measured sealing plane; recalculates all offsets, gaskets and bolt clamp lengths. Carries manifold-cylinder metadata for each branch; preserves bolt-hole clocking in rotated flanged-component frames. Reverses the installed drain valve model to point the lever away from the header. Locates chassis crossmembers from the measured coplanar bottom bearing faces; other foot elevations and mounting holes remain unqualified.
- `assembly/connections.py` and `builder.py`: construct radial saddle cuts against the true header outside cylinder, with the original pipe/header centre distances retained. No guessed weld gap or weld bead. Header opening is cut using branch bore. Unsupported geometry fails explicitly.
- `validation/checks.py`: verifies pump and individual component validity, uses exact Boolean testing even between internal solids, screens overlaps above 0.01 mm³, measures contact by BRep distance rather than bounding-box proximity, separately flags coaxial slip-on fit-up gaps and known tap penetrations for review. Checks curved saddle contact area and penetration. The 0.01 mm³ and 0.05 mm thresholds are numerical screening settings, not project-approved tolerances. The general validator still does not prove every intended mechanical connection or all dynamic clearances.

## Reproduction
The included example is rebuilt from a pump extracted from the user's original STEP, not a synthetic replacement. Original geometry shows DN80 suction, DN65 delivery, three pumps, three suction strainers, DN100 suction header, DN80 delivery header, drains and a 24 L vessel. Total flow is not encoded in the STEP; 40 m³/h and 2 duty + 1 standby were selected for the reproduction to match the observed configuration and header sizes. The hydraulic duty point must be confirmed separately.

Run `Start_BoosterCAD.bat` as usual. Extract this ZIP to a new folder. Import your original individual pump STEP, select/confirm its suction and delivery ports and original project operating data, then regenerate. Do not import the complete booster STEP as a pump. To run the reproducible headless example from the application root, with the project's Python environment active:

```
python scripts/verify_assembly_engine.py Assembly_Engine_Examples/Pump_1_extracted.step
python -m pytest
```

The example STEP, validation results, targeted-test CSV and plan JSON are under `Assembly_Engine_Examples`. The source pump was extracted from the supplied booster, preserving its geometry. It is not a new manufacturer drawing.

## Remaining engineering limitations
- Y-strainer envelope still obstructs its own bore. It requires separate source-backed design.
- GF039 disc and liner still have draft internal intersections. Correct liner/disc geometry and sample/continuous motion clearances in a separate component task.
- Welded drain/vessel tap penetrations and slip-on fit-up remain review items. Thread engagement, manufacturer bidirectional drain installation, valve operating sweeps, weld details and bolt preload not verified.
- Chassis bearing face contact is geometric; mounting holes, fastening, load capacity, fatigue and vibration have not been qualified.
- Exact flange facing, pressure class and manufacturer geometry remain subject to engineering confirmation; nonstandard DN80 drilling must not be treated as a standard flange.
- Windows UI not executed in this environment. No fabrication release, pressure qualification, hydraulic performance certification or structural analysis.

## Current verified results
- Pytest: 162 passed, 2 warnings (CadQuery deprecation warnings), including 9 new assembly regression tests.
- Rebuilt real-pump example: 517 named shapes, 523 solids; STEP assembly export and re-import passed.
- Targeted pump flange, drain static clearance, and chassis contact tests: 27/27 passed.
- Six saddle fit-up tests passed; 952 exact Boolean checks, 123 distance tests, zero kernel failures. Nine remaining internal overlaps are in the unchanged Y-strainers (3) and GF039 disc/liner pairs (6); three tap penetrations are reported for weld review. These prevent a fabrication release.
