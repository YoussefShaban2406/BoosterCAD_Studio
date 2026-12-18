# Universal imported-pump bolt resolution

Release: Review Drawings edition + universal imported-pump bolting correction  
Status: engineering DRAFT where the pump's manufacturer bolting specification is not confirmed.

## Problem fixed

The previous planner keyed its bolt catalogue directly from a measured hole diameter using an exact ISO 273 lookup. Any diameter outside a small list (for example 19.0 mm) raised an `EngineeringError` and stopped the entire booster generation. A previous 19 mm special case only helped when one particular EN 1092-1 drilling pattern matched. The folded chassis also used the strict lookup and consequently omitted foot fasteners for non-tabulated hole diameters.

The replacement `resolve_port_bolt()` is used for suction and delivery pump flange fasteners and pump-to-chassis mounting fasteners. It removes the hard-coded 19 mm special case.

## Resolution logic

1. **Exact ISO 273 clearance-hole lookup.** Retained as the verified catalogue route when the measured hole is within 0.6 mm of a tabulated medium-series clearance hole and the shank/washer geometry passes the fit checks.
2. **Complete EN 1092-1 pattern match.** The planner compares confirmed DN, hole count, hole diameter, PCD and flange outside diameter. The current pattern match tolerances are 1.5 mm for measured hole diameter, 1.5 mm for PCD and 2.0 mm for flange OD. A nominal EN 1092-1 bolt can be carried forward only as a DRAFT candidate when the full pattern matches but the measured hole does not exactly match the clearance-hole row.
3. **Generic metric geometric DRAFT candidate.** For an unmatched/non-standard pump pattern, the resolver scans the existing metric bolt records and selects the largest shank that leaves at least 0.5 mm and at most 5.0 mm diametral clearance, with a listed washer OD at least 4.0 mm larger than the measured hole. This is only a CAD coordination candidate; it does not identify the actual thread, flange standard, strength class, nut, washer series or mating flange.
4. **No defensible candidate.** The affected pump-flange or chassis-foot fasteners are omitted, the joint is marked DRAFT with an explicit warning, and the rest of the booster layout continues. It no longer aborts the whole generation because a hole diameter is absent from the metric bolt table.
5. **Manual thread overrides.** Suction and delivery pump-flange overrides are independent. An override is rejected if its shank cannot pass through the measured hole with the required clearance or if the listed washer does not cover the hole. The former global override is retained for backward compatibility with saved projects.

## What this means for different manufacturers

The logic works on measured geometry rather than a pump model name or one specific STEP. Unknown bolt-hole diameters and non-matching PCD/OD/count patterns no longer cause the earlier exact-lookup failure. The actual measured hole diameter, hole count, PCD, flange OD and hole clocking remain the source geometry; the application does not modify the imported pump.

The verified metric bolt table is still the project's current hardware library. The generic fallback must not be interpreted as automatic recognition of ASME/ANSI inch threads, JIS, proprietary pump patterns, tapped holes, studs, or a manufacturer's proprietary fastener system. For those cases, select a manufacturer-confirmed thread where available or keep the affected fasteners omitted until a controlled source record is added. A 19 mm hole does not, by itself, prove M16; nor does any other single hole diameter prove a thread or flange standard.

The pipe/flange catalogue still governs the available nominal DN sizes and mating-flange dimensional baselines. A pump whose required DN, pipe size, pressure class, face type or connection arrangement is absent from those engineering tables may still require a separate documented connection mapping. This correction specifically removes the fatal bolt-hole lookup, not every possible unsupported hydraulic interface.

## UI

`Booster Options > Data` now has independent Suction flange bolt thread and Delivery flange bolt thread choices. `Automatic` uses the resolver above. All provisional selections and omitted hardware are written to the planner warnings/selections so they can be seen in diagnostics and validation reports.

## Verification

New/updated tests cover:
- exact 18 mm ISO 273 selection unchanged;
- the 19 mm complete EN pattern route without a one-off special case;
- unmatched PCD, flange OD, hole count and hole diameter;
- geometric candidates across multiple diameters (including 20, 23 and 25 mm);
- a hole too large for the available table, where only that side's flange fasteners are omitted;
- independent suction/delivery overrides and rejection of an incompatible override;
- 1, 3, 6 and 10 pump planner configurations;
- unusual pump-foot mounting holes using the same generic resolver.

Validation: 243 selected tests passed across per-module test runs, including 91 focused universal-bolting/planner/port/chassis tests. A single combined `pytest -q` run exceeded the 300-second execution window, so this is not reported as a full-suite pass. Windows GUI interaction and vendor-specific hardware qualification have not been certified in this Linux runtime. All geometric DRAFT candidates must be checked against the actual pump/flange manufacturer drawing before fabrication.

## Actual packaged pump STEP check

`Assembly_Engine_Examples/Pump_1_extracted.step` was reopened through `PumpImport`. The importer reported 3 solids and detected 3 connection candidates. The selected suction (DN80) and delivery (DN65) ports were sent through the full pipeline for a 1-duty + 1-standby booster with the mock panel/chassis enabled. The headless assembly build completed with 381 built shapes and 57 planned parts. Suction and delivery flange bolts were resolved to M16 from the measured 18 mm holes; the suction drilling did not match a complete EN 1092-1 DN80 pattern and was correctly retained as a DRAFT interface. Four chassis mount bolt components and eight flange bolt-set components were created. This validates the existing sample pump's end-to-end import/plan/build path; the unusual hole-pattern coverage remains provided by parameterized/synthetic geometry tests, not by claiming this sample is a non-standard manufacturer pump.
