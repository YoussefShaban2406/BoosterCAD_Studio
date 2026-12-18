# Manufacturer-sourced accessory CAD — 2026-12-08

## Release rule

A component may be exported as a manufacturer-sourced model only when the specific product and size are linked to a manufacturer table or an official manufacturer STEP file. The catalogue does not interpolate missing sizes. `DATASHEET` means that the listed published geometry is implemented; it does **not** certify the part for pressure service, interchangeability, machining, welding, or fabrication. `DRAFT` and `INCOMPLETE` entries remain explicitly qualified or export-blocked. All dimensions below are millimetres unless stated otherwise.

## 1. DH Stainless NHP hex nipple — R male × R male

Manufacturer page: <https://dhstainless.co.uk/products/bsp-threaded-fittings/bsp-nords-high-pressure/nhp-hex-nipple/>

Standard/thread: ISO 7-1 / EN 10226 R tapered male threads. Material published for this NHP family: EN 1.4404 (316L). The table below transcribes the supplier's NHP dimensions. `L1` is the thread length at each end. `AF` is the hexagon across-flats dimension. The pressure figure is the supplier's size-specific design-pressure reference, not an independent system rating.

| DN | R size | L | L1 each end | Through bore | AF | Pressure reference (MPa) |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 1/8 | 21 | 7.5 | 5.0 | 14 | 10.0 |
| 8 | 1/4 | 28 | 11.0 | 7.5 | 14 | 10.0 |
| 10 | 3/8 | 29 | 11.5 | 10.0 | 19 | 10.0 |
| 15 | 1/2 | 36 | 15.0 | 14.0 | 22 | 10.0 |
| 20 | 3/4 | 41 | 16.5 | 19.0 | 30 | 10.0 |
| 25 | 1 | 46.5 | 19.0 | 24.5 | 36 | 10.0 |
| 32 | 1 1/4 | 54 | 21.5 | 32.0 | 46 | 6.4 |
| 40 | 1 1/2 | 54 | 21.5 | 38.0 | 50 | 6.4 |
| 50 | 2 | 65.5 | 25.8 | 50.0 | 65 | 6.4 |
| 65 | 2 1/2 | 76.5 | 30.3 | 65.0 | 80 | 4.0 |
| 80 | 3 | 85 | 33.5 | 76.0 | 90 | 4.0 |

The production builder creates the actual hexagonal wrench section, a through-bore and two external tapered R threads. The thread's basic Whitworth 55-degree form, pitch and 1:16 diametral taper are generated from ISO 7-1 basic geometry. Manufacturer tolerance limits, thread runout and gauging are not supplied as geometry and must be checked with the required gauges.

## 2. HECO EN 10241 barrel nipple — R male × R male

Manufacturer catalogue: <https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf>

Product `DN`, barrel nipple EN 10241, manufactured from pipe, tapered male threads to ISO 7-1 R. HECO lists materials EN 1.4307 (304L), EN 1.4404 (316L), and EN 1.4571 (316Ti). The bore is calculated from the manufacturer's OD and wall (`D - 2s`); it is not presented as an independent table value.

| DN | R size | L | l1 each end | Tube OD D | Wall s | Derived bore D−2s |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 1/8 | 40 | 8 | 10.2 | 2.00 | 6.20 |
| 8 | 1/4 | 40 | 11 | 13.5 | 2.35 | 8.80 |
| 10 | 3/8 | 40 | 12 | 17.2 | 2.35 | 12.50 |
| 15 | 1/2 | 60 | 15 | 21.3 | 2.65 | 16.00 |
| 20 | 3/4 | 60 | 17 | 26.9 | 2.65 | 21.60 |
| 25 | 1 | 60 | 20 | 33.7 | 3.25 | 27.20 |
| 32 | 1 1/4 | 80 | 22 | 42.4 | 3.25 | 35.90 |
| 40 | 1 1/2 | 80 | 22 | 48.3 | 3.25 | 41.80 |
| 50 | 2 | 100 | 26 | 60.3 | 3.65 | 53.00 |
| 65 | 2 1/2 | 100 | 28 | 76.1 | 3.65 | 68.80 |
| 80 | 3 | 120 | 35 | 88.9 | 4.05 | 80.80 |
| 100 | 4 | 120 | 42 | 114.3 | 4.00 | 106.30 |

## 3. HECO EN 10241 welding nipple — R male × plain tubular weld end

Manufacturer catalogue: <https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf>

HECO publishes R thread size, tube OD, wall thickness, overall length and R-thread length. Materials listed are EN 1.4307 (304L), EN 1.4404 (316L) and EN 1.4571 (316Ti). Bore is derived as `D - 2s`. The CAD model preserves the plain tubular end; it does not invent a bevel, weld prep, or weld land.

| DN | R size | Tube OD D | Wall s | L | Thread length l1 | Derived bore D−2s |
|---:|---:|---:|---:|---:|---:|---:|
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

## 4. HECO VF.II union — flat-seat female × female

Official product page: <https://www.heco.de/en/stainless-steel/threaded-fittings/unions/flat-seat/pn-20-iso-4144/f-f.html>

Official catalogue: <https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf>

Product: HECO VF.II flat-seat union F/F, ISO 4144, AISI 316 / EN 1.4408, PTFE seal and parallel female G threads to ISO 228-1. HECO specifies use only as a complete unit and warns that thread-production tolerances limit interchangeability. The stated maximum vibration-free operating-pressure values are 20 bar at −20 to 40 °C, 16 bar at 100 °C, 15 bar at 150 °C, 14 bar at 200 °C, and 13 bar at 220 °C. Above 100 °C HECO asks customers to confirm seal suitability.

| DN | G size | L | Union-nut SW |
|---:|---:|---:|---:|
| 6 | 1/8 | 31 | 24 |
| 8 | 1/4 | 34 | 30 |
| 10 | 3/8 | 37 | 35 |
| 15 | 1/2 | 40 | 41 |
| 20 | 3/4 | 45 | 50 |
| 25 | 1 | 50 | 55 |
| 32 | 1 1/4 | 54 | 65 |
| 40 | 1 1/2 | 58 | 72 |
| 50 | 2 | 65 | 88 |
| 65 | 2 1/2 | 75 | 110 |
| 80 | 3 | 83 | 122 |
| 100 | 4 | 110 | 150 |

Size-specific official HECO STEP download URLs and filenames are recorded in `engineering_data/manufacturer_threaded_fittings.json`. Run `python scripts/download_heco_union_ff.py --sizes all` in the BoosterCAD CadQuery environment. The script imports each downloaded file with CadQuery, checks solid validity and checks that the catalogue's overall `L` dimension is represented in the model bounds. Once cached, the corresponding sizes become exportable in the Component Library. No union solids have been rebuilt from guessed proportions.

## 5. Catalogue items that remain blocked or qualified

- The earlier `hex_nipple` key is retained solely for project compatibility. It is labelled `INCOMPLETE`, and STEP export is blocked. It is a hollow sleeve placeholder, not a hex nipple or a manufacturer-specific product.
- Earlier threaded spring-check and Y-strainer models only reproduce published envelopes. Their internal components / screen and thread detail are not fully dimensioned. They are now `INCOMPLETE`, and export is blocked.
- Existing Y-strainers, ball valves, flexible joints, vessels and valve reconstructions with incomplete OEM geometry remain `DRAFT` or `INCOMPLETE`; their existing notes and export restrictions remain in force.
- HECO's other union configurations (F/M, M/M, butt-weld variants), threaded elbows/tees, pressure gauges and transmitters are not inferred from the F/F union and remain unavailable until a specific selected manufacturer's complete record or CAD is available.

## Engineering release limitation

A catalogue row being dimensioned and an imported STEP being geometrically valid do not establish component suitability. Before procurement or fabrication, confirm the exact product code, alloy and material certificate, thread gauges/tolerance, pressure-temperature envelope, seal/fluid compatibility, weld preparation/procedure, and all assembly/mating clearances against the current manufacturer revision. The port detector's custom two-hole candidates also remain manually confirmed; they are not assigned a standard DN/PN by inference.
