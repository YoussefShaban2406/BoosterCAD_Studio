# Data sources and verification status
Rule: nothing is used unless it comes from a published standard/manufacturer table (VERIFIED), from the user (USER-SUPPLIED), or the user
explicitly allows DRAFT placeholders (stamped NOT FOR FABRICATION).

| Data | Status | Source |
|---|---|---|
| Pipe DN15-150 (EN 10255 medium: OD max, wall) | VERIFIED | Engineering ToolBox EN 10255 table; DN150 165.1 x 5.0 also in a BS EN 10255 supplier sheet |
| Pipe DN200-600 (ASME B36.10 standard wall: 8.18 / 9.27 / 9.53) | VERIFIED | projectmaterials.com (B36.10 articles), htpipe.com, pipeflowcalculations.com, butting.com. EN 10255 itself stops at DN150. DN600 OD 609.6 (some lists show 610.0) |
| Flanges EN 1092-1 type 01, PN10 / PN16 / PN25 / PN40, DN10-DN600: OD, PCD, holes, hole dia, thickness C, raised face R and f | VERIFIED | pipingpipeline.com complete tables (cross-checked against projectmaterials.com and heco.de). PN40 DN450-600 thickness not published (refused, not guessed) |
| Slip-on bore d1 | VERIFIED PN16 DN50-150 only | elsewhere the pipe OD is used as the bore, with a warning |
| DIN 2576 PN10 4-hole DN65 flange (b = 18) | VERIFIED | heco.de DIN column (d1/raised face borrowed from the EN row) |
| Bolt-hole diameter -> thread (ISO 273 medium series): 11 M10, 14 M12, 18 M16, 22 M20, 26 M24, 30 M27, 33 M30, 36 M33, 39 M36, 42 M39 | VERIFIED | Optimas, Machinery's Handbook 31st ed., diecasting-mould.com |
| Nut s and m (ISO 4032), bolt head k and s (ISO 4014), washer d1/d2/h (ISO 7089), M10-M39 | VERIFIED | amesweb, mechahandbook, Nordic Fastening, Intafast, Fuller (nuts); projectmaterials, Westfield, Boellhoff, fastenright (bolts); McMaster, boltsparts, jiorings, jcfasteners, fasteners.eu (washers) |
| Hole 19 mm (NKV drawings), hole 48 mm | NOT MAPPED | no standard thread match: you choose the bolt thread in Booster Options (hole 19 was wrongly mapped to M16 before - removed) |
| Valve face-to-face lengths DIN 3202 / EN 558-1: F1 (series 1) DN15-600, F4 (series 14) DN15-600, F5 (series 15) DN25-600, K1 (wafer butterfly, series 20) DN40-600, K3 (wafer check) DN40-600 except DN300 | VERIFIED | flexiblehoses.ch 'Baulaengen nach DIN 3202'; Comeval/MAW strainer datasheet; robineti-proces.ro; Habonim; jrval.com and mirab (K1). No verified value below DN40 (butterfly) |
| Butt-weld fittings ASME B16.9: 90 deg LR elbow A, 45 deg elbow B, equal tee C=M, concentric/eccentric reducer H, DN15-600 | VERIFIED | pipedata.org (tee, reducer, elbow tables), engineeringtoolbox.com, pipefittingweb.com, projectmaterials.com, energy-steel B16.9-2018. Fitting OD is the B16.9 bevel OD |
| Gaskets EN 1514-1 form IBC d1/d2, DN10-500, PN2.5-40 | VERIFIED (diameters); thickness 2 mm TYPICAL | zickwolff.de (Klinger info 70.1.1); jaharrison.co.uk, piping-world.com. EN 1514-1 gives the thickness separately; the source's ordering example is 2 mm |
| Flanged Y-strainer: L (F1), H, screen diameter/length, DN15-300 | DATASHEET (one manufacturer) | Comeval/MAW series 630N/821N via armngroup.com. H1/L1 columns have no legend and are NOT used; H is used as the cap height |
| Flexible (rubber, single-sphere) joint length DN32-300 | DATASHEET (majority of 4 manufacturers, +-5 mm) | ato.com, tpmcsteel.com, yifavalves.com, blucast.eu (fmpipefitting.com for DN350-600, not used) |
| Threaded ball valve (BSP): L, H, DN15-80 | DATASHEET (one manufacturer) | Australian Pipeline Valve BSP table. Modelled as a bounding cylinder (radius H) because the table has no body diameter |
| Threaded spring check valve: L, D, DN15-50 | DATASHEET | RS PRO datasheets |
| Hex nipple overall length DN15-50; screwed Y-strainer L/H/D DN15-80 | DATASHEET | tpmcsteel.com; Comeval series 955 |
| Pressure vessel, vertical membrane: D x H, connection (5-500 L) | DATASHEET (Zilmet series, 10 bar) | dotgo.uk table; 24 L also on thecommercialtrader.com and skroutz.mt |
| Standard bolt lengths 45-80 step 5, 80-200 step 10, 200-300 step 20 | VERIFIED pattern | Comeval flanged-joint kit table |
| ISO 5211 actuator flange sizes (F03-F60: PCD, bolts, max stem) | VERIFIED but not yet used | jrval.com Chart 3 |
| Hydraulic sizing (Q, bore, velocity limits 1.5 / 2.5 m/s) | CALCULATED | formulas in the specification |
| Valve body OD (wafer) | DERIVED | pitch-circle diameter - bolt diameter - 2 mm clearance |
| Pressure vessel, anti-vibration pad | USER-SUPPLIED envelope | modelled as plain cylinders of the dimensions you enter (no domes/legs/plates) |
| Non-return valve length, flexible joint length, gauge, transmitter, drain valve, vessel, pads, panel stand, threaded fittings | USER-SUPPLIED | no verified table found; enter from the product datasheet |
| Butterfly disc / stem / neck / lever | USER-SUPPLIED via valve record | manufacturer catalogues found (Honeywell BS-HWC4, others) but their drawing legends are not machine-readable, so the column meanings cannot be confirmed |
| Blind-flange thickness | NOT VERIFIED | slip-on thickness used as a stand-in (warning shown) |
| BSP thread sizes (port recognition only) | NOT RE-VERIFIED | ISO 228-1 values entered from reference; used only to recognise threaded ports |
| Items with no data (gaskets, elbows, tees, reducers, Y-strainers, unions, threaded ball valves) | UNAVAILABLE | send a datasheet to add them |

| Unions, threaded elbows/tees (EN 10242), pressure gauges (EN 837), pressure transmitters, anti-vibration pads, control-panel stand | UNAVAILABLE | no complete dimension table found; not generated |

## Added in v0.8 (everything below is chosen AUTOMATICALLY - nothing is typed in)
| Item | Status | Source |
|---|---|---|
| Gaskets EN 1514-1 form IBC, DN10-DN500, PN2.5-PN40 (d1, d2) | VERIFIED | zickwolff.de table (KLINGER Information 70.1.1); DN15-150 cross-checked jaharrison.co.uk, piping-world.com |
| Gasket thickness 2.0 mm | TYPICAL | the source's ordering example; the standard names thickness separately - confirm for your material |
| Butt-weld elbows 90/45, equal tee, concentric/eccentric reducer (ASME B16.9), NPS 1/2-24 | VERIFIED | pipedata.org fitting tables; engineeringtoolbox, pipefittingweb.com (Wellgrow), projectmaterials.com, shreeimpexsteel.com |
| Flanged valve lengths F1 (EN 558 series 1), F4 (series 14), F5 (series 15); wafer K1 (series 20) and K3 (wafer check) | VERIFIED | flexiblehoses.ch DIN 3202 table; Comeval/MAW data sheet; robineti-proces.ro; Habonim; Fergo. K3 has no DN300 value (refused) |
| Y-strainer flanged: length (F1), height H, screen diameter/length, DN15-300 | VERIFIED (one datasheet) | Comeval/MAW 630N via armngroup.com. H1 and L1 columns have no legend in the text and are NOT used |
| Flexible (rubber) joint length DN32-300 | VERIFIED (majority of 4 manufacturers, +-5 mm) | ato.com, tpmcsteel.com, yifavalves.com, blucast.eu (fmpipefitting.com for DN350+, not used) |
| Threaded ball valve L, H (BSP, DN15-80) | DATASHEET (one manufacturer) | Australian Pipeline Valve table E. Modelled as a bounding envelope (cylinder radius H) |
| Threaded spring check valve L, D (DN15-50) | DATASHEET | RS PRO datasheets |
| Hex nipple overall length (DN15-50) | DATASHEET | tpmcsteel.com malleable hexagon nipple |
| Threaded Y-strainer L, H, D (DN15-80) | DATASHEET | Comeval/MAW series 955 |
| Pressure vessel D x H, connection, 8-500 L | DATASHEET (one manufacturer series) | Zilmet vertical series table (dotgo.uk PDF); 24 L also on thecommercialtrader.com and skroutz.mt |
| Standard bolt lengths 45-300 mm | VERIFIED pattern | Comeval/MAW flanged-joint bolt-kit table |
| Unions, threaded elbows/tees, gauges, transmitters, anti-vibration pads, control-panel stand | NOT AVAILABLE | no complete verified table found; not generated (listed in the Component Library as unavailable) |

## Ports (v0.9)
Suction/delivery ports are defined BY YOU (click the port or type its position; choose flanged / threaded BSP / plain pipe end, size and pressure class).
Auto-detection is only a suggestion. A flanged or plain-end port takes its drilling from the verified EN 1092-1 table; a plain pipe end gets a welded
EN 1092-1 PN16 slip-on flange added by the program; a plugged port is defined by what it will be once opened.

## Added 2026-12-11 (local PDF copies in `datasheets/`, see `datasheets/INDEX.md`)
| Item | Status | Source |
|---|---|---|
| Flanged ball valve DN15-150: face-to-face A, end bore C, ball bore D, stem/wrench height E, lever/wrench reach F, lever height G, ISO 5211 base | DATASHEET (L&T), DRAFT model | L&T Process Ball Valves catalogue p8 (user 'Flanged Ball Valve.pdf'); https://www.lntvalves.com/media/37288/lt-process-ball-valves.pdf. L&T ends are ASME B16.5 Class 150; the model uses the mating EN 1092 flange (user decision) - confirm EN drilling with L&T |
| Flanged ball valve DN32, DN125, DN200 (not made flanged by L&T): L, A, M, H, h, C x C, ISO 5211, EN 1092-1 drilling | DATASHEET (Genebre), DRAFT model | Genebre Art. 2528 datasheet p5: https://www.valvestubesfittings.com/data/pdf/Genebre/Genebre-2528-stainless-steel-direct-mount-ball-valve-PN40-flanged.pdf |
| ISO 5211 pad: flange d1, PCD, thread F03-F16 | SECONDARY REFERENCE | https://tameson.com/pages/iso-5211-for-valves; F07/F10/F12/F14 agree with GF 038/039 p23/25 |
| GF 039 disc radius R = hypot(Q/2, L/2) | DERIVED from published Q and L | GF 038/039 datasheet p23/25 (Q = disc chord at the faces); same rule as the disc-clearance spool |
| GF 039 hand lever L1 (back of head), L2 (tip), H3 (lever top above H2), DN50-300 | DATASHEET (GF DK) | GF DK product range 'Metal butterflyventiler', type 039M med haandtag, printed p387: https://www.gfps.com/content/dam/gfps/dk/product-ranges/gfps-dk-product-range-metal-butterfly-valves-da.pdf |
| GF 039 lever left/right mounting, index plate, kit codes | MANUAL | GF instruction manual 700278140 section 3.1 and kit table p1 |
| GWS PressureWave catalogue copy | DATASHEET | the cited globalwatersolutions.com URL refuses automated downloads; same 'Water Movement EN' catalogue taken from GWS's Sales Layer host (see datasheets/INDEX.md) |

## Changed 2026-12-12 (see `docs/UPDATE_REPORT_2026-12-12.md`)
Removed from the app: the generic swing and wafer check valves, the RS PRO threaded spring check valve (`check_bsp`), the
threaded Y-strainer stub (`bsp_strainer`) and the five NOT AVAILABLE entries above (unions, threaded elbows/tees,
gauges, transmitters, anti-vibration pads). The rows above that cite them are kept as history only.

| Item | Status | Source |
|---|---|---|
| GF 039G reduction gear with handwheel DN50-300: L1 width, L4 length, H3 height, L3 handwheel shaft offset, L2 stem to handwheel face, D5 handwheel | DATASHEET (GF DK), DRAFT model | GF DK product range PF 3 39 226 002, printed p388 (type 039G med udvekslingsgear) |
| GF 039G DN350-600: D3 handwheel, H3, L1 width, L2 length, L3 reach | DATASHEET (GF DK = GF 09/2026-A p31) | GF DK printed p385; DN400 D2 printed as 193 is a misprint and is not used |
| GF 039G stem position in the gearbox, DN350-600 handwheel shaft offset, worm, wheel, housing walls, handwheel sections, indicator | DRAFT reconstruction | Stem position scaled from the DK p388 drawing (DN50-300) and GF 2026-A p31 (DN350-600, to scale for L2 only); offset = smallest at which the wheel turns 90 deg inside L1 |
| GF 039G gear height conflict | OPEN | GF 2026-A p29 implies gear heights of 79-90 mm against DK H3 58/67 mm; the model uses DK H3. Confirm with GF |
| GF 039G assembly kit codes 198 806 690/691/692/693 | DATASHEET | GF 09/2026-A p48 |
| KSB BOA-RVK wafer lift check valve DN15-200 | DATASHEET (KSB 7119.1/16-EN), DRAFT model | dimensions as recorded 2026-12-09; builder added 2026-12-12; 'auto' uses it where SOCLA 402B/402 is not made |
| SYVECO (Sferaco) ref. 1504 EPDM threaded rubber joint DN15-80: length, union sizes, movements, pressure/temperature | DATASHEET (one manufacturer), DRAFT sections | https://www.syveco.com/media/documentation/tds/technical_datasheet_expansion_joint_epdm_threaded_bsp.pdf p1-4 |
