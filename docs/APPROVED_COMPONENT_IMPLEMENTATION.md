# Approved component implementation — 8 December 2026

This document records the component selections explicitly approved for implementation and the exact scope of the current code changes. It does not change the four-step pump workflow.

## Approved selections

| Position / function | Selection | Implementation status |
|---|---|---|
| Small threaded delivery NRV | Honeywell Brass Check Valve PN16 | Implemented as a section-derived 8-part DRAFT model; DN15–DN50 |
| Large / flanged NRV | Preserve existing Auto / SOCLA / Wafer / Swing choices | Choices retained; previous incomplete generic shells remain blocked from generation/export |
| Small threaded nipple | HECO R.207 hexagon nipple | Implemented from manufacturer dimensional table, ISO 7-1 R thread geometry, DN6–DN100 |
| Small male-weld adapter | HECO EN 10241 AN welding nipple | Implemented from manufacturer dimensional table, ISO 7-1 R thread geometry, DN6–DN100 |
| Small isolation ball valve | DACOM DJV-2B | Implemented as a section-derived 14-part DRAFT model; 1/4 in–3 in |
| Suction strainer | Optional; product undecided | Existing optional selection retained; no threaded strainer inserted into the approved threaded chain |

## Four-step workflow preserved

1. Import Pump.
2. Detect Interfaces.
3. Select the detected candidate as Suction and the detected candidate as Delivery.
4. Generate Booster.

No pump-model lookup, manual `Define Port` stage, type-definition stage or extra approval stage has been added.

## Threaded branch arrangement implemented

The assembly planner uses the following sequence when the relevant options are enabled:

- **Suction, with isolation enabled:** HECO R.207 male × male hex nipple → DACOM DJV-2B ball valve → HECO EN 10241 male-R × plain-weld-end adapter → branch tube.
- **Delivery, with NRV and isolation enabled:** HECO R.207 nipple → Honeywell Brass PN16 check valve → HECO R.207 nipple → DACOM DJV-2B ball valve → HECO EN 10241 adapter → branch tube.
- If an isolation valve is disabled, the DACOM product is omitted. If the delivery NRV is disabled, the Honeywell product and its two adjacent nipples are omitted. The branch is not forced to contain components the user has unchecked.

The HECO welding nipple's published tube OD and wall are carried into the short branch tube so the model's nominal weld-end tube dimensions match. No weld bevel or weld preparation is invented.

The layout is not a thread-engagement or tolerance proof. The manufacturer's exact thread SKU/variant and the pump connection's thread form, pitch, gender, tapped depth and sealing method must be checked against the pump drawing. Honeywell's accessible drawing calls out BSPP/BSPT/G but does not identify the particular variant for each listed SKU. The DACOM datasheet offers NPT, BSPT and ISO 228 options but the project has not selected a specific ordered valve thread variant. The Honeywell and DACOM connection surfaces are therefore coordination interfaces, not fully gauged threaded mating solids.

## Published dimensions recorded in the builders

### HECO R.207 hexagon nipple

Source: [HECO R.207 product page](https://www.heco.de/en/stainless-steel/threaded-fittings/fittings/pn-50-100/nipples/r-207.html) and [official product sheet](https://www.heco.de/webservice/downloads/product-sheet/7078/en/heco-product-sheet-7078-Stainless-steel-fittings-PN-50-100-nipples-R-207.pdf).

Material: EN 1.4404 / AISI 316L. Solid-machined body, male tapered R threads to ISO 7-1 on both ends. The table publishes R size, overall length L, hex across-flats SW, thread length l1 at each end, bore d and design-pressure reference.

| DN | R | L (mm) | SW (mm) | l1 each end (mm) | Bore d (mm) | PN reference |
|---:|---|---:|---:|---:|---:|---:|
| 6 | 1/8 | 21.0 | 12 | 7.5 | 5.0 | 100 |
| 8 | 1/4 | 28.0 | 14 | 11.0 | 7.5 | 100 |
| 10 | 3/8 | 29.0 | 19 | 11.5 | 10.0 | 100 |
| 15 | 1/2 | 36.0 | 22 | 15.0 | 14.0 | 100 |
| 20 | 3/4 | 41.0 | 30 | 16.5 | 19.0 | 100 |
| 25 | 1 | 46.5 | 36 | 19.0 | 24.5 | 100 |
| 32 | 1 1/4 | 54.0 | 46 | 21.5 | 32.0 | 64 |
| 40 | 1 1/2 | 54.0 | 50 | 21.5 | 38.0 | 64 |
| 50 | 2 | 65.5 | 65 | 25.8 | 50.0 | 64 |
| 65 | 2 1/2 | 76.5 | 80 | 30.3 | 65.0 | 40 |
| 80 | 3 | 85.0 | 90 | 33.5 | 76.0 | 40 |
| 100 | 4 | 94.0 | 126 | 34.5 | 100.0 | 40 |

The solid's external R thread is modelled with the ISO 7-1 basic 55° Whitworth profile and 1:16 diametral taper. It is not an imported OEM STEP in this package. Thread tolerances, runout and ISO 7-2 ring-gauge inspection remain outstanding; the HECO product page lists size-specific official STEP downloads, but those binary files were not available from the authoring runtime during this build.

### HECO EN 10241 AN welding nipple

Source: [HECO EN 10241 product page and size-specific CAD downloads](https://www.heco.de/en/stainless-steel/threaded-fittings/fittings/pn-16-20-iso-4144/nipples/welding-nipples/en-10241.html) and [HECO threaded-fittings catalogue 03/2025](https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf).

The product is manufactured from longitudinally welded tube to EN 10217-7. HECO lists materials 1.4307, 1.4404 and 1.4571; the booster assembly selects 1.4404 / 316L to match R.207. It has one external tapered male R thread and one plain tubular weld end.

| DN | R | Tube OD D (mm) | Wall s (mm) | L (mm) | Thread l1 (mm) | Derived bore D−2s (mm) |
|---:|---|---:|---:|---:|---:|---:|
| 6 | 1/8 | 10.2 | 2.00 | 30 | 8 | 6.20 |
| 8 | 1/4 | 13.5 | 2.35 | 30 | 11 | 8.80 |
| 10 | 3/8 | 17.2 | 2.35 | 30 | 12 | 12.50 |
| 15 | 1/2 | 21.3 | 2.65 | 35 | 15 | 16.00 |
| 20 | 3/4 | 26.9 | 2.65 | 40 | 17 | 21.60 |
| 25 | 1 | 33.7 | 3.25 | 40 | 20 | 27.20 |
| 32 | 1 1/4 | 42.4 | 3.25 | 50 | 22 | 35.90 |
| 40 | 1 1/2 | 48.3 | 3.25 | 50 | 22 | 41.80 |
| 50 | 2 | 60.3 | 3.65 | 50 | 26 | 53.00 |
| 65 | 2 1/2 | 76.1 | 3.65 | 60 | 28 | 68.80 |
| 80 | 3 | 88.9 | 4.05 | 65 | 35 | 80.80 |
| 100 | 4 | 114.3 | 4.00 | 80 | 42 | 106.30 |

The bore is derived from the manufacturer tube OD and wall; the manufacturer table does not provide it as an independent controlled dimension. No weld bevel is modelled because the selected table does not publish one. The official page lists individual STEP downloads, but native STEP binaries are not embedded in this package; the assembly uses a parametric reconstruction from the published table and ISO 7-1 thread form.

### Honeywell Brass Check Valve PN16

Source: [official Honeywell datasheet (Rev 09/2024)](https://prod-edam.honeywell.com/content/dam/honeywell-edam/hbt/en-us/documents/literature-and-specs/datasheets/manual-valves-datasheets/BA-BMS-Brass-CheckValve-ProductDatasheet.pdf).

The datasheet publishes six sizes, L/H/E/D dimensions, SKU, PN16 rating for water or non-corrosive liquid from 0–100 °C, and an 8-item BOM. The builder creates separate section-derived solids for body, cap, disc, pin, plug, O-ring, gasket and washer ring.

| DN | Thread size shown (in) | L (mm) | H (mm) | E (mm) | D (mm) | SKU |
|---:|---|---:|---:|---:|---:|---|
| 15 | 1/2 | 46.0 | 34.5 | 10.5 | 13.0 | V3-CHV-B150-B015N |
| 20 | 3/4 | 56.0 | 38.5 | 13.5 | 17.0 | V3-CHV-B150-B020N |
| 25 | 1 | 63.5 | 45.0 | 14.5 | 21.0 | V3-CHV-B150-B025N |
| 32 | 1 1/4 | 67.5 | 51.0 | 14.0 | 29.0 | V3-CHV-B150-B032N |
| 40 | 1 1/2 | 82.0 | 56.6 | 17.0 | 33.0 | V3-CHV-B150-B040N |
| 50 | 2 | 94.0 | 65.5 | 19.0 | 42.5 | V3-CHV-B150-B050N |

BOM materials: forged-brass body, cap and disc; SS304 pin; C38000 architectural-bronze plug; NBR O-ring and gasket; PTFE washer ring. The datasheet does not dimension each internal part/casting wall, nor identify the specific thread variant for each SKU. This component remains **DRAFT / NOT FOR FABRICATION**; its external envelope is source-dimensioned and the internal components are section-derived, not OEM CAD.

### DACOM DJV-2B threaded ball valve

Source: [official DACOM 2BN product drawing](https://dacomsrl.com/wp-content/uploads/2024/08/2BN.pdf).

The manufacturer publishes a full-bore 2-piece valve, NPT/BSPT/ISO 228 threaded-end options, CF8M/1.4408 stainless body and cap, SS316 ball/stem, 15%-RPTFE seats, PTFE seals/washer/packing, and SS304 gland/handle hardware. The drawing includes D/L/C/H/F/G, weight and torque by size. The builder creates separate body, cap, ball, two seats, stem and associated packing/handle solids.

The builder preserves F/G as the manufacturer's labels; it does not reinterpret them as a certified thread engagement or hex across-flats value. No ordered thread variant is selected, and internal casting/part dimensions are section-derived. The DACOM model remains **DRAFT / NOT FOR FABRICATION**.

## Existing large / flanged NRV types

The existing `Auto`, `SOCLA`, `Wafer` and `Swing` selections are still present in Booster Options. The previous generic flanged models are not silently re-enabled as products: the former wafer and swing models did not contain a complete manufacturer valve mechanism, and SOCLA's available source record does not dimension the internal plates, guides, springs, seats and body sections. The planner therefore continues to block large/flanged NRV generation rather than produce a hollow or invented check valve. No large NRV type has been deleted or replaced. A manufacturer-specific model decision is still needed before safe generation of that branch.

## Optional suction strainer

The existing suction-strainer option remains in the UI and existing flanged-branch workflow. No threaded Y-strainer was selected. If the suction port is threaded and the strainer is enabled, the planner explains that no threaded strainer product/adapter train has been approved and does not insert an unverified substitute.

## Engineering release status

- HECO R.207 and HECO EN 10241: geometry reconstructed from manufacturer dimensions with ISO 7-1 basic thread form; thread tolerance/gauge, exact thread engagement and welding qualification are not established by this CAD model.
- Honeywell PN16 and DACOM DJV-2B: manufacturer envelope and BOM incorporated; missing internal and thread details are section-derived DRAFT.
- The assembly is a **DRAFT coordination model, NOT FOR FABRICATION**.
- No pump-specific thread variant is inferred from candidate bore diameter. Confirm thread form, pitch, gender, tapped depth and sealing method from the pump GA/section or ordered pump data.
- Confirm product order codes, pressure/temperature/service suitability, material certificates, thread gauges, weld procedure, installation orientation, hydraulic performance and assembly clearances before procurement or manufacture.
