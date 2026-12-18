# Engineering Evidence, Port Detection and Component Release Audit

**Audit date:** 2026-12-08  
**Project:** BoosterCAD Studio  
**Scope:** all component entries returned by `boostercad.components.catalog.catalog()` and the curated pump-connection family research register.

## 1. Non-negotiable engineering rule

A CAD solid being watertight, valid, or exportable does **not** prove that it represents a real manufactured product. A matching nominal size or bolt pattern does **not** prove that an opening is a pump nozzle. A visually plausible model is not fabrication geometry unless its dimensions and construction are tied to the correct manufacturer product and option code.

The project now distinguishes:

- **Measured geometry candidate:** dimensions extracted from the imported STEP; connection type, function, DN, pressure class, material, seal and suction/delivery role remain unconfirmed unless separately established.
- **Source-backed dimension record:** a manufacturer table or standard row supplies some dimensions, but this is not automatically a complete model.
- **DRAFT:** a coordination representation with identified missing product details. Not fabrication geometry.
- **INCOMPLETE / UNAVAILABLE:** no product builder is released; no placeholder solid is substituted.
- **VERIFIED:** only the stated dimensional subset has been checked. It does not imply material certification, manufacturing tolerances, pressure qualification or approval for fabrication.

**No component in this audit is fully fabrication-released.** The status `VERIFIED` on the pipe item refers to its declared nominal dimensional geometry only.

## 2. Component-by-component catalogue audit

The current catalogue has **44 entries**: 22 DRAFT, 1 VERIFIED, 11 INCOMPLETE, 6 UNAVAILABLE, 3 DATASHEET, 1 USER-SUPPLIED.
All records have `fabrication_release: false`.

### VERIFIED (1)

| Catalogue key | Product / model | Published basis | Known limitations / hold |
|---|---|---|---|
| `pipe` | Pipe | EN 10255 medium DN15-150 / ASME B36.10 STD DN200-600 | No complete manufacturer / manufacturing evidence is registered. |

### DATASHEET (3)

| Catalogue key | Product / model | Published basis | Known limitations / hold |
|---|---|---|---|
| `dh_nhp_hex_nipple` | DH Stainless NHP hex nipple - R male x R male (316L) | DH Stainless NHP; ISO 7-1 / EN 10226 R tapered threads | Manufacturer dimensions by DN: overall L, both thread lengths, through-bore and hex across-flats. The 55-degree R thread is modelled from ISO 7-1 basic geometry. Design-pressure figures are reference values, not a pressure-system rating. Thread gauge/tolerance, certificates and service conditions still require verification. Source: https://dhstainless.co.uk/products/bsp-threaded-fittings/bsp-nords-high-pressure/nhp-hex-nipple/ |
| `heco_barrel_nipple` | HECO EN 10241 barrel nipple - R male x R male | HECO EN 10241; ISO 7-1 R tapered threads | HECO table publishes R size, total length, thread length at both ends, tube OD and wall. Bore is derived as OD - 2s, not an independent catalogue dimension. Thread gauge/tolerance and pressure-temperature certification of the installed fitting remain verification holds. Source: https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf |
| `heco_weld_nipple` | HECO EN 10241 welding nipple - R male x plain weld end | HECO EN 10241; ISO 7-1 R tapered thread | HECO table publishes R size, tube OD, wall, total length and R-thread length. Plain-end weld preparation is not inferred or added; use the published straight end only. Thread gauge, weld preparation/procedure and pressure-temperature qualification remain verification holds. Source: https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf |

### USER-SUPPLIED (1)

| Catalogue key | Product / model | Published basis | Known limitations / hold |
|---|---|---|---|
| `bfv_record` | Wafer butterfly valve - from manufacturer record | numbers typed from the manufacturer drawing | See engineering_data/valve_records/TEMPLATE_butterfly_wafer_lever.json |

### DRAFT (22)

| Catalogue key | Product / model | Published basis | Known limitations / hold |
|---|---|---|---|
| `gf039_coordination` | GF 039 wafer butterfly valve - 3D coordination DRAFT | 09/2026-A 1271437 | GF 039 coordination DRAFT: mounting length and shaft/actuator dimensions from GF 09/2026-A pages 23/25; casting, liner, disc and lever are approximate visual reconstructions, not manufacturer CAD or fabrication geometry. |
| `flange_slip_on` | EN 1092-1 Type 01 plate flange - incomplete dimensional reconstruction | EN 1092-1 selected drilling rows | Renamed: Type 01 is modelled as a plate flange, not a generic slip-on flange. DN10-DN600 source rows are incomplete: bore d1 is verified only for PN16 DN50-150, other sizes use pipe-OD proxy; PN40 DN450-600 thickness is missing. Not fabrication geometry. |
| `gasket` | Flat ring gasket, form IBC - DRAFT thickness basis | EN 1514-1 | Diameter series is source-backed; 2.0 mm thickness is a typical ordering example, not established for every material/size/PN. Material, compressed thickness and manufacturer-specific sealing surface are not qualified. |
| `bolt_hex` | Hex bolt - simplified head/shank; thread not modelled | ISO 4014 head dimensions only | Hex head and shank envelope only. Helical thread/runout, point, property class, material, coating and tolerances are absent. |
| `nut_hex` | Hex nut - simplified; thread not modelled | ISO 4032 AF / height | Hex exterior and nominal bore only. Internal thread profile, chamfer, material grade and tolerances are not modelled. |
| `washer` | Plain washer - simplified annulus | ISO 7089 nominal dimensions | Annular envelope only; chamfer, burr, hardness, material, coating and tolerances are not represented. |
| `elbow90` | Butt-weld elbow 90 deg long radius - dimensional envelope | ASME B16.9 centre-to-end basis | Centre-to-end / nominal OD envelope only; no manufacturer-specific formed wall profile, end bevel, ovality or dimensional tolerance. Not weld/fabrication CAD. |
| `elbow45` | Butt-weld elbow 45 deg long radius - dimensional envelope | ASME B16.9 centre-to-end basis | Dimensional envelope only; no manufacturer-specific formed wall profile, end bevel, ovality or dimensional tolerance. Not weld/fabrication CAD. |
| `tee` | Butt-weld equal tee - dimensional envelope | ASME B16.9 centre-to-end basis | Dimensional envelope only; branch reinforcement, crotch profile, wall thickness transition and end bevel/tolerances are not established. Not fabrication CAD. |
| `reducer_conc` | Butt-weld concentric reducer - dimensional envelope | ASME B16.9 centre-to-end basis | Standard centre-to-end envelope only. Formed cone profile, end wall thickness, bevel, material and tolerances need size-specific manufacturer data. |
| `reducer_ecc` | Butt-weld eccentric reducer - dimensional envelope | ASME B16.9 centre-to-end basis | Standard centre-to-end envelope only. Eccentric orientation, formed profile, end wall thickness, bevel, material and tolerances need size-specific manufacturer data. |
| `ball_flanged` | Flanged ball valve - detailed two-piece DRAFT | DIN 3202 F4 / F1 = EN 558-1 series 14 / 1; EN 1092-1 PN16 flanges | EN558 length and flange interface retained; internal geometry is a coordination reconstruction. F4 DN125+ is layout only; F1 supports detailed study geometry. |
| `y_strainer` | ZETKAMA Fig.821 - multi-variant DRAFT | ZETKAMA official catalogue 01/2026: material/pressure variants, EN 1092-1/-2 drilling and screen options | Manufacturer-published size envelope, material/pressure variants, D/K/n×d flange drilling and screen mesh data. Flange thickness/facing and casting/internal geometry are not fully dimensioned in the brochure; this is not fabrication CAD. |
| `y_strainer_ardani` | Ardani ductile-iron Y-strainer - envelope DRAFT | Ardani manufacturer table: ISO 5752-S1 / EN 1092-2 PN10/16 | Manufacturer table publishes L, D, D1, D2, n×d, b, a, H and H1; body/screen/cover CAD and facing/sealing details are not controlled. DRAFT coordination model only. |
| `y_strainer_yuning` | YuNing ductile-iron Y-strainer - envelope DRAFT | YuNing manufacturer web table: DIN 2533 PN10/16 | Manufacturer web table transcribed DN40-DN400. Legacy DIN 2533 interface; confirm current edition/equivalence and end facing. Body/screen geometry is DRAFT. |
| `y_strainer_amco` | AMCO ANSI flanged Y-strainer - envelope DRAFT | AMCO Valves manufacturer ANSI150/ANSI300 table | Manufacturer publishes FTF and D/PCD/n×d. Facing, flange thickness and full body geometry are not published. Class300 DN350/DN400 FTF absent and therefore export is unavailable for those combinations. |
| `flex_joint` | STENFLEX AS-1 EPDM - unrestrained DRAFT | STENFLEX A26 pp36-37 | Catalogue dimensions; internal construction unverified. DN200+ standard PN10. |
| `flex_joint_restrained` | STENFLEX AS-2 EPDM - restrained DRAFT | STENFLEX A26 pp42-43 | Catalogue envelope with two external rods; hardware dimensions unverified. DN175+ requires pressure-specific manufacturer drawing. |
| `ball_bsp` | Threaded ball valve - DACOM DJV-2B detailed DRAFT | DACOM 2BN.pdf p1; L, D, C, H | Published external dimensions; undimensioned details and smooth BSP port proxies are unverified. |
| `vessel` | GWS PressureWave PWB inline - detailed DRAFT | GWS Water Movement pp6-7, 1 inch BSPT male | Catalogue D/H and materials; unpublished geometry, smooth thread and shell thickness are DRAFT only. |
| `vessel_legacy` | Legacy Zilmet vessel - envelope only | Zilmet legacy catalogue | Retained legacy capacities, not GWS inline designs. Support not qualified. |
| `blind_flange` | Blind flange (DRAFT thickness) | EN 1092-1 PN16 drilling; thickness NOT verified | Plate thickness taken from the slip-on flange; verify before ordering. |

### INCOMPLETE (11)

| Catalogue key | Product / model | Published basis | Known limitations / hold |
|---|---|---|---|
| `check_swing` | Flanged swing check valve - INCOMPLETE envelope only | DIN 3202 F1 face-to-face reference only | BLOCKED: prior builder produced a generic hollow ring/envelope, not a swing check valve. No body section, disc, hinge pin, hinge arm, seat, cover, travel stop, gasket, wall profile or size-specific internals. Manufacturer GA/section + BOM + dimensional table or OEM STEP required. |
| `check_wafer` | Dual-plate wafer check valve - INCOMPLETE geometry | Generic DIN 3202 K3 envelope reference only | BLOCKED: the prior model was a hollow annular shell, not a functioning dual-plate check valve. Body section, two discs, hinge pins, springs, seat rings, travel stops, guides, sealing surfaces, wall profile, tolerances and full BOM are not defined by a matched manufacturer source. No CAD builder is released. |
| `check_lift_ksb_boa_rvk` | KSB BOA-RVK wafer-type lift check valve - source dimensions, CAD BLOCKED | KSB 7119.1/16-EN; EN 558 series 49; DN15-DN200 | Source-backed external dimensions and sectional parts list are recorded in engineering_data/check_valves/ksb_boa_rvk_dimensions.json. This is a lift check valve, not a dual-plate wafer design. The public booklet does not fully dimension spring, seat, guide clearances, body wall or all internal manufacturing features; no CAD builder is released until complete manufacturer STEP or controlled GA/section/BOM is available. Source: https://marcomplet.cz/docs/KSB/ksb_BOA-RVK_en.pdf |
| `y_strainer_eeb_data` | EEB Type Y4800 - manufacturer data only | EEB 2026 catalogue: BS EN 1092, PN10; L/H and materials | Published L/H and material list. Full D/PCD/hole count/hole diameter not exposed in the source row; cannot safely generate a flanged CAD interface. |
| `y_strainer_euroflow_data` | Euro Flow Control cast-iron Y-strainer - data only | Euro Flow Control product listing: DN15-DN600, PN10/16/25/40 | Manufacturer product family and partial dimensional table found. Full flange hole count/diameter and complete size-specific variant table are not available from the accessible listing; obtain an item-specific manufacturer GA before CAD generation. |
| `hex_nipple` | Legacy nipple sleeve placeholder - NOT a hex nipple | Legacy generic pipe-ID proxy; no complete manufacturer dimension table | Retained only for backwards compatibility with earlier project files. The old geometry is a hollow sleeve without the hexagon, controlled R/Rp/G/NPT thread form, wall thickness or manufacturer tolerances. Export is blocked; do not use for fabrication. |
| `check_bsp` | Threaded spring check valve (BSP) - INCOMPLETE shell | RS PRO datasheets (L, D only) | Published envelope only. Internal valve, spring, seat, disc, thread tolerance and complete wall geometry are not dimensioned; STEP export is blocked. |
| `strainer_bsp` | Threaded Y-strainer (BSP) - INCOMPLETE shell | Comeval / MAW series 955 (L, H, D only) | Published envelope only. Screen, cap, body wall, thread details and internal construction are not fully dimensioned; STEP export is blocked. |
| `gf_bfv_038` | GF Type 038 butterfly valve (data only) | 09/2026-A 1271437 | Published dimensions imported; full geometry not released. exact cast body and lug geometry; disc thickness and profile; seat cross-section; stem internal geometry; operator profile and clearances; selected product code and mating flange details |
| `socla_double_check` | SOCLA 402B/402 double check - INCOMPLETE internal reconstruction | SOCLA published A/B/C/D envelope only | BLOCKED: prior 3D internals were reconstructed from assumptions, not dimensioned source geometry. Two plates/spring-guides/seat/cover/cage and assembly tolerances are not fully defined by available A/B/C/D envelope data. Do not use as a complete product. |
| `hongxin_npt_nipple` | Hongxin steel pipe nipple (data only) | ANSI/ASME B1.20.1 (NPT) | NPT is not BSP. selected wall thickness or schedule; actual male thread length and runout; end preparation; gauge-controlled thread geometry and mating engagement |

### UNAVAILABLE (6)

| Catalogue key | Product / model | Published basis | Known limitations / hold |
|---|---|---|---|
| `heco_union_ff` | HECO VF.II flat-seat union - female x female (manufacturer STEP) | HECO ISO 4144; G female threads ISO 228-1; PN20 at -20 to 40 C | Official HECO VF.II flat-seat F/F union. Source CAD files available for each size; only locally cached, validated manufacturer STEP files are exportable. Run python scripts/download_heco_union_ff.py --sizes all from the BoosterCAD environment. Material AISI 316 / 1.4408, PTFE seal, ISO 4144, parallel female G threads ISO 228-1. Published L and SW dimensions are in engineering_data/manufacturer_threaded_fittings.json. Use as a complete matched unit; thread tolerances limit interchangeability. Cached validated sizes: none. Source: https://www.heco.de/en/stainless-steel/threaded-fittings/unions/flat-seat/pn-20-iso-4144/f-f.html |
| `union` | Generic union - manufacturer not selected | - | Not available: generic union family is not dimensionally interchangeable; select a specific manufacturer/product. Send a datasheet and it can be added. |
| `thr_elbow` | Threaded elbow / tee (EN 10242) | - | Not available: no complete centre-to-face table found. Send a datasheet and it can be added. |
| `gauge` | Pressure gauge (EN 837-1) | - | Not available: case depth is manufacturer-specific; no table found. Send a datasheet and it can be added. |
| `transmitter` | Pressure transmitter | - | Not available: manufacturer-specific; no table found. Send a datasheet and it can be added. |
| `pad` | Anti-vibration pad | - | Not available: manufacturer-specific; no table found. Send a datasheet and it can be added. |

### Catalogue interpretation

- `DRAFT` geometry can be used for layout/coordination only. When an export workflow allows a draft export for review, the export is visibly prefixed `DRAFT` and is not a fabrication release.
- The three `DATASHEET` nipple records are based on published manufacturer dimensional tables. The current evidence still does not prove all thread-gauge, material/grade, tolerance, surface, coating, inspection or production requirements for every part and size.
- The supplied GF039 butterfly-valve record is a user-supplied dimension reference with reconstructed appearance; it is not OEM STEP and not full manufacturing data.
- Unavailable accessories have no active geometry builder until a usable and validated source asset is present.

## 3. Check-valve review — no hollow-shell product substitutes

The previous hollow check-valve representations are now withdrawn from the product catalogue. This covers the generic swing, wafer/dual-plate, threaded BSP and SOCLA double-check entries. Their builders are disabled and assembly/export cannot use them as complete check valves.

### KSB BOA-RVK evidence record

The KSB BOA-RVK record is kept separate as a **spring-loaded lift check valve**, not labelled as a dual-plate wafer check valve. The referenced KSB booklet provides an external dimensional schedule and a parts list. For the DN50 example, the schedule records L=40 mm, D1=96 mm, D2=108 mm, do=48.5 mm, d1=71.5 mm and mass 0.9 kg (D3 is not provided for DN50). The same source identifies internal items such as body, plate, guide pins, holder, spring, valve disc and seal/seat elements.

The published material reviewed does not give sufficient fully dimensioned internal profiles, spring free length/wire/coil/rate/preload, plate travel, seat geometry, guide clearances, body wall sections, tolerances and material specifications to reproduce a manufacturing-complete valve. Therefore the KSB BOA-RVK geometry builder remains disabled. External envelope numbers alone are not enough to invent the internal mechanism.

**Required to release:** OEM STEP for the exact article/size, or a dimensioned GA plus sectional drawing and full internal BOM/material schedule sufficient to define the moving assembly and sealing interface.

## 4. Universal pump-port detection architecture

The BSP lookup table in `engineering_data/threads_bsp.json` is explicitly tagged `UNVERIFIED_AGAINST_PUBLISHED_DOCUMENT`; it is used only as a low-confidence diameter-screening hint and must not be used as proof of a thread or as a manufacturing thread specification. The same caution applies to any catalogue row whose source status is secondary, partial or unverified.

The detector is designed as a cross-family **geometry discovery and review** system. It is not designed to guess the suction and delivery role from a single universal rule. No practical geometric rule such as “the larger port is suction”, “the longest bounding-box axis is the shaft axis”, or “two holes means a flange” is valid across all pump constructions.

### 4.1 Geometry it records

- Four-or-more-hole circular drilling patterns with fitted PCD, hole count/diameter, coaxial bore and outward planar mating face.
- Custom two-hole and three-hole patterns when supported by a central coaxial opening and a sufficiently large planar mating land. These remain custom candidates, never standard DN/PN results.
- Hole-less annular/flat-face openings as unclassified interface candidates.
- Circular openings on planar faces, including openings whose dimensions do not match the loaded BSP screening table. BSP similarity is an advisory clue only.
- External cylindrical spigots with measured OD, length, bore/wall clues and a measured end face. They remain candidates until pipe/thread/groove/bevel/clamp form is confirmed.
- Non-circular planar-face openings with measured envelope, area, perimeter and outline classification, for example oval/obround/rectangular/polygonal profiles.
- Opposed coaxial ports are preserved as separate physical ports when their outward normals oppose each other.

### 4.2 What it deliberately does not infer

- Suction vs delivery, pump inlet vs outlet, or flow direction.
- DN from a bore alone, PN from a flange-like face, a standard from a coincidental PCD, or a BSP/NPT/metric thread from diameter alone.
- Thread pitch, form, gender, taper, engagement length, seal method or pressure rating from a cylindrical surface.
- Flanged, grooved, Victaulic, clamp, sanitary union, DIN union, oval threaded flange, hose-tail or proprietary connection solely from appearance when the defining geometry is missing.
- A pump shaft axis from the model bounding box.

### 4.3 Manual confirmation and assembly release

The user must compare candidate coordinates and dimensions against the exact pump manufacturer GA/section drawing. Suction and delivery are explicitly selected from that drawing, and the pump UP vector is also explicitly defined from the drawing. For proprietary/non-standard interfaces, the record requires the exact source document/revision and an interface description. The present generic booster template blocks unsupported threaded/non-standard mating trains rather than adding arbitrary fittings or valves.

This is the safe meaning of “universal”: the application should retain and describe the geometry variations across different pump types, while deferring product identification and flow role to actual product evidence. It does not mean the software can prove every port identity automatically from geometry.

## 5. Pump-family research register

The research register contains **22 curated manufacturer/product families**. It is intentionally non-exhaustive; it is not a claim to cover every pump manufacturer or every catalogue option worldwide. Each family record contains pump types, published connection options, model examples (where present), source URLs, scope and a rule forbidding suction/delivery inference without model-specific evidence.

| Manufacturer | Family / type | Connection options evidenced in register | Evidence scope |
|---|---|---|---|
| EBARA | EVMS / EVMSL / EVMSG | oval_flange, DIN_round_flange, loose_round_flange, Victaulic_grooved, sanitary_clamp | family-level reference; exact article number and manufacturer GA drawing still required |
| Lowara / Xylem | e-SV | round_PN25_flange, oval_PN16_flange, Victaulic, DIN_32676_clamp, DIN_11851_threaded | family-level reference; exact article number and manufacturer GA drawing still required |
| Wilo | Helix V / Helix VE | threaded_G, PN16_flange, PN25_flange | family-level reference; exact article number and manufacturer GA drawing still required |
| Lowara / Xylem | e-NSC | EN1092_2_PN16, ASME_B16_5_Class150_RF | family-level reference; exact article number and manufacturer GA drawing still required |
| Wilo | CronoBloc BL / BL-E | EN733_flanged_suction_and_delivery | family-level reference; exact article number and manufacturer GA drawing still required |
| Goulds Water Technology / ITT | 3196 ANSI process pump | ANSI_process_flange | family-level reference; exact article number and manufacturer GA drawing still required |
| General pump families (not a specific product range) | Submersible sewage / drainage pumps | threaded_discharge, flanged_discharge, quick_coupling_rail, hose_or_pipe_adapter | family-level reference; exact article number and manufacturer GA drawing still required |
| Grundfos | CM / CME | ISO_7-1_Rp_thread, NPT_thread, flanged_variant, Victaulic_grooved, clamp_variant | family-level reference; exact article number and manufacturer GA drawing still required |
| Grundfos | CR / CRI / CRN | threaded_oval_flange_Rp, NPT, DIN_flange, EN1092_flange, ANSI_flange, JIS_flange, Victaulic_PJE, FlexiClamp, TriClamp | family-level reference; exact article number and manufacturer GA drawing still required |
| Alfa Laval | LKH / LKHP / LKH Multistage | SMS_union, DIN_union, ISO_union, ASME_flange, BS_flange, DS_connection, bevel_seat, DC, H_Line, TriClamp, I_Line, NPT_thread | family-level reference; exact article number and manufacturer GA drawing still required |
| Grundfos | SE / SL submersible sewage pumps | flanged_discharge, automatic_coupling_rail | family-level reference; exact article number and manufacturer GA drawing still required |
| KSB | Amarex KRT | flanged_discharge_EN1092_PN10_PN16, flanged_discharge_ASME_CL125_CL150 | family-level reference; exact article number and manufacturer GA drawing still required |
| KSB | Omega axially split-case | DIN_flange, ISO_flange, BS_flange, ANSI_flange | family-level reference; exact article number and manufacturer GA drawing still required |
| Sulzer | JTS / vertical turbine pumps | discharge_head_flange_ASME_150, discharge_head_flange_ASME_300, column_flange_proprietary | family-level reference; exact article number and manufacturer GA drawing still required |
| NETZSCH | NEMO progressing-cavity pumps | flanged_DIN, flanged_international, threaded_DIN, threaded_international, hopper_inlet, immersible_inlet | family-level reference; exact article number and manufacturer GA drawing still required |
| Pentair Berkeley | B Series self-priming centrifugal pumps | NPT_threaded_suction, ANSI_125_flat_face_discharge, threaded_or_flanged_model_variants | model-specific examples only; model number, rotation, mounting and selected connection configuration required |
| Pentair Aurora | Models 481 / 483 / 485 / 491 / 492 split-case fire pumps | ANSI_125_flat_face_flange, ANSI_250_flat_face_flange | model/rotation/case-size-specific dimensional tables; not a single generic port layout |
| KSB | Etaline in-line pump | inline_flanges_EN_1092_model_size_specific | family connection layout plus per-type auxiliary-thread schedule; exact type key and dimensional page required |
| Grundfos | SP / SPE borehole submersible pumps | Rp_threaded_discharge, R_threaded_sleeve_option, thread_to_EN1092_flange_adaptor | pump outlet sizes and selected adaptor dimensions; full article code and adaptor material variant required |
| ProMinent | Sigma X motor-driven diaphragm metering pump Sigma/3 | MNPT_suction_discharge_valve_connections, model_dependent_adapters | specific Sigma/3 head variants; confirm PVT/SST/SSH fluid head and article code |
| Alfa Laval | OptiLobe rotary lobe pump | sanitary_standard_connections_model_specific, full_bore_porting | family-level port range and orientation; exact model/options code and connection drawing required |
| NETZSCH | NEMO BO/BS progressing-cavity pump with hopper | rectangular_hopper_inlet_flange, model_specific_pressure_discharge | interface topology only; exact size-specific manufacturer GA and dimensional option table required |

### Family source links

**EBARA — EVMS / EVMSL / EVMSG**
- https://ebara.com/global-en/products/EVMS/
- https://ebara.com/global/emi/pdf/standard-pumps-building/Catalogue_EVMS-Product.pdf

**Lowara / Xylem — e-SV**
- https://www.xylem.com/siteassets/brand/lowara/resources/manual/001076091_c_12_2021_esv-ht.pdf
- https://www.xylem.com/siteassets/brand/lowara/resources/technical-brochure/191002071_m_01-2024_esv-50hz_en.pdf

**Wilo — Helix V / Helix VE**
- https://wilo.com/eg/en/Products-and-expertise/en/products/helix-v_id586/4201337
- https://wilo.com/id/en/Products-and-expertise/en/products/helix-v_id586/4201360

**Lowara / Xylem — e-NSC**
- https://www.xylem.com/siteassets/brand/lowara/resources/technical-brochure/lowara-e-nsc-katalog-de.pdf

**Wilo — CronoBloc BL / BL-E**
- https://wilo.com/my/en/Products-and-expertise/en/products/cronobloc-bl-e_id219
- https://wilo.com/eg/en/Products-and-expertise/en/products/cronobloc-bl-e_id219/2222437
- https://wilo.com/eg/en/Products-and-expertise/en/products/cronobloc-bl-e_id219/2234167

**Goulds Water Technology / ITT — 3196 ANSI process pump**
- https://www.gouldspumps.com/

**General pump families (not a specific product range) — Submersible sewage / drainage pumps**
- https://www.grundfos.com/

**Grundfos — CM / CME**
- https://product-selection.grundfos.com/
- https://www.grundfos.com/

**Grundfos — CR / CRI / CRN**
- https://product-selection.grundfos.com/
- https://www.grundfos.com/products/find-product/cr

**Alfa Laval — LKH / LKHP / LKH Multistage**
- https://www.alfalaval.com/globalassets/documents/pump_handbook_2026.pdf
- https://www.alfalaval.com/

**Grundfos — SE / SL submersible sewage pumps**
- https://api.grundfos.com/literature/Grundfosliterature-5141004.pdf

**KSB — Amarex KRT**
- https://www.ksb.com/en-eg/lc/products/pump/submersible-motor-pump/amarex-krt/a30b

**KSB — Omega axially split-case**
- https://www.ksb.com/

**Sulzer — JTS / vertical turbine pumps**
- https://www.sulzer.com/

**NETZSCH — NEMO progressing-cavity pumps**
- https://www.netzsch.com/

**Pentair Berkeley — B Series self-priming centrifugal pumps**
- https://www.pentair.com/content/dam/extranet/web/nam/berkeley/dimension-tables/self-priming-centrifugals-dimensions-drawing.pdf
- https://flowandfiltrationsolutions.pentair.com/content/dam/extranet/web/nam/berkeley/data-sheets/b3055-type-b-centrifugal-pump-ds.pdf

**Pentair Aurora — Models 481 / 483 / 485 / 491 / 492 split-case fire pumps**
- https://www.pentair.com/content/dam/extranet/web/nam/aurora/parts-and-dimensions/af-01-10-912-201-274-dimension-data.pdf
- https://www.pentair.com/content/dam/extranet/web/nam/aurora/spec-sheets/af-01-10-910-centrifugal-fire-pumps-specifications.pdf

**KSB — Etaline in-line pump**
- https://www.ksb.com/en-global/products/pump/inline-pump/etaline
- https://www.lenntech.com/Data-sheets/KSB-Etaline-EN-L.PDF

**Grundfos — SP / SPE borehole submersible pumps**
- https://api.grundfos.com/literature/Grundfosliterature-1641.pdf
- https://api.grundfos.com/literature/Grundfosliterature-6511822.pdf

**ProMinent — Sigma X motor-driven diaphragm metering pump Sigma/3**
- https://www.prominent.com/en/Products/Products/Metering-Pumps/Motor-Driven-Metering-Pumps/p-sigma-x-s3cb-control-type-motor-driven.html
- https://www.prominent.com/resources/Catalogue/English/28940/Catalog-US-2022-Full-Version.pdf

**Alfa Laval — OptiLobe rotary lobe pump**
- https://www.alfalaval.com/en-US/products/fluid-handling/pumps/rotary-lobe-pumps/optilobe/
- https://www.alfalaval.com/globalassets/documents/pump_handbook_2026.pdf

**NETZSCH — NEMO BO/BS progressing-cavity pump with hopper**
- https://pumps-systems.netzsch.com/en-US/products-and-accessories/nemo-progressing-cavity-pumps/nemo-bo-bs-pump-with-hopper-in-block-construction
- https://pumps-systems.netzsch.com/en-US/products-and-accessories/nemo-progressing-cavity-pumps/nemo-bf-hopper-shaped-pump-with-a-bp-module

### Examples showing why one port rule cannot work

- Grundfos CR options include threaded oval flange, NPT, DIN/EN/ANSI/JIS flanges, Victaulic PJE, FlexiClamp and TriClamp options; the exact CR model and option determine the port arrangement.
- Lowara e-SV variants include round/oval flange and other end types such as Victaulic, clamp and threaded sanitary configurations; a family label alone is not enough to select one mating connection.
- Pentair Berkeley B-Series data contains model-specific examples where suction and discharge use different sizes/end types; self-priming construction also places the intake differently from conventional end-suction geometry.
- Pentair Aurora split-case product drawings distinguish suction/discharge, flange drilling and rotation-specific configurations; the exact model/rotation sheet is required.
- KSB Etaline inline pumps have principal in-line flanged ports as well as auxiliary tapped connections for gauge, seal vent, drain and priming/venting. Small auxiliary ports must not be lost or confused with main nozzles.
- NETZSCH NEMO BO/BS hopper pumps have square or rectangular inlet hoppers and a separate model-specific pressure discharge. A circular-port-only detector is incomplete.
- Alfa Laval sanitary pump ranges have multiple sanitary union/clamp and other product-specific end standards. Their port geometry cannot be forced into an ANSI/EN flange-only model.

## 6. Manufacturing evidence checklist — required before any component is called fabrication-ready

For every exact product option and size, register and verify:

1. Manufacturer, product family, exact model/article code, size, material/configuration option and drawing revision.
2. Official dimensioned GA drawing with all envelope, center-to-face, port center, rotation/orientation and mounting datums.
3. Sectional drawing or official native STEP covering wall thicknesses, bore transitions, cavities, seats, discs, springs, hinges, shafts, bearings, fasteners and seals as relevant.
4. Complete interface dimensions: bore/OD, flange OD/thickness/facing, PCD, hole count/diameter, thread form/pitch/gender, groove profile, clamp ferrule, union seat, gasket and engagement dimensions.
5. Materials for every wetted and structural part; elastomer/seal compound; pressure/temperature rating; corrosion allowance where applicable.
6. Manufacturing details that affect the actual part: tolerances, surface finishes, cast/machined split lines, weld preparations, thread standards/gauges, coating and inspection requirements.
7. CAD verification: units, coordinate system, solid count, watertightness, internal passages, mating dimensions, clearance/interference, and dimension comparison back to the source drawing.
8. Independent reviewer sign-off that the CAD matches the exact source document and variant. Preserve the source file and revision alongside the exported geometry.

If any of the required data is absent, the model stays DRAFT / INCOMPLETE / UNAVAILABLE. Do not fill gaps by visual estimation and do not advertise the model as fabrication-ready.

## 7. Validation performed in this revision

- Pump-port regression group: circular openings, non-circular profile extraction, flange candidate detection, two-/three-hole patterns, manual port validation and saved pump connection family records.
- STEP profile extraction tested against synthetic oval/rectangular openings and the bundled `Assembly_Engine_Examples/Pump_1_extracted.step`. That real STEP contained 3 solids, 131 cylindrical faces, 332 planar faces, 45 circular openings and 18 non-circular profiles. Extraction only establishes geometry; it does not identify which opening is a hydraulic port.
- Planner / STEP export / assembly-engineering group: 43 passed.
- Gauge mounting and detailed-valve group: 36 passed.
- Vessel and check-valve release group: 17 passed.
- Panel-clearance group: 13 passed.
- Earlier pump-port targeted suite: 54 passed; catalogue/check-valve/pump-family targeted suite: 19 passed.
- Python compilation is also checked during packaging.

**Test boundary:** tests validate code behavior and CAD geometry operations. Every generated booster assembly is now forcibly labelled `DRAFT — NOT FOR FABRICATION` because a complete released BOM and manufacturing qualification are not available. They do not certify a manufacturer product, validate every drawing in the register, or constitute an engineering approval for fabrication. Windows GUI execution and the entire suite in one uninterrupted process were not verified in this packaging environment.

## 8. External reference list (examples)

- KSB BOA-RVK lift-check valve product and booklet: official product page: https://www.ksb.com/en-eg/lc/products/valve/lift-check-valve/boa-rvk/B11A ; booklet: https://marcomplet.cz/docs/KSB/ksb_BOA-RVK_en.pdf (document KSB Type Series Booklet 7119.1/16-EN, 09/08/2019).
- Pentair Berkeley B-Series product page and dimensional data: https://www.pentair.com/en-us/flow/berkeley-brand-page/berkeley-products/berkeley-centrifugal-pumps/berkeley-b-series-self-priming-centrifugal-pumps.html
- Pentair Aurora model-specific dimension data: https://www.pentair.com/content/dam/extranet/web/nam/aurora/parts-and-dimensions/af-01-10-912-201-274-dimension-data.pdf
- KSB Etaline product page: https://www.ksb.com/en-global/products/pump/inline-pump/etaline
- ProMinent Sigma X dimensional / technical documentation: https://www.prominent.com/en/Products/Products/Metering-Pumps/Motor-Driven-Metering-Pumps/p-sigma-x-s3cb-control-type-motor-driven.html
- Alfa Laval OptiLobe: https://www.alfalaval.com/en-US/products/fluid-handling/pumps/rotary-lobe-pumps/optilobe/
- NETZSCH NEMO BO/BS hopper pump: https://pumps-systems.netzsch.com/en/products-and-accessories/nemo-progressing-cavity-pumps/nemo-bo-bs-pump-with-hopper-in-block-construction/

**Important:** source URLs in the JSON registry are the traceable source record. The exact model-specific GA/section must still be chosen before a product-specific CAD model can be released.
