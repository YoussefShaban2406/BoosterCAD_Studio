# Universal Pump-Port Recognition — Research and Engineering Basis

Research revision: 7 December 2026

## 1. Scope

This is a curated **pump-family connection reference**, not an exhaustive catalogue of every pump model, size, material or regional variant. Manufacturer drawings are commonly model-, size-, pressure-, material- and type-key-specific. The database is intended to guide candidate interpretation and user prompts; it must never override a model-specific general-arrangement (GA), sectional or connection drawing.

The family references are indexed in `engineering_data/pump_connection_families.json`. They are source pointers and family-level hints, not complete model geometry. No specific user-uploaded pump model, filename, coordinate or geometry is included in the project.

## 2. What STEP geometry can and cannot prove

A STEP file may provide:

- a planar annular port mouth, cylindrical bore, pipe spigot, flange face, bolt holes, groove, ferrule or union shape;
- measured centres, axes, diameters, lengths, angular positions and bounding geometry;
- separate solids or product labels, depending on how the manufacturer exported the file.

A STEP file does **not necessarily** provide:

- a thread designation merely because an inner cylindrical surface is smooth;
- nominal DN/NPS from a measured bore alone;
- suction versus discharge solely from diameter, position or axis direction;
- pressure class, flange facing, seal material, pressure rating, weld preparation or allowable nozzle loads;
- the intended role of a small gauge, vent, drain, flush, seal or casing tap.

Consequently, smooth bores are recorded as geometry-only candidates until the physical end form is confirmed from manufacturer documentation or by the user. An undimensioned opening is never silently converted to DN50, Rp/G/NPT, or a plain butt-weld end.

## 3. Connection families researched

The following is a cross-section of major industrial pump ranges and connection systems reviewed from public manufacturer literature. It is not a complete worldwide model-by-model size schedule.

### A. Vertical multistage / inline centrifugal pumps

**Grundfos CR / CRI / CRN** — manufacturer type-key variants include threaded/oval flange, NPT, DIN/EN, ANSI, JIS, Victaulic/PJE, FlexiClamp and TriClamp forms. Type-key selection is essential; these forms are not interchangeable. Official source: [Grundfos product selection](https://product-selection.grundfos.com/).

**EBARA EVMS / EVMSL / EVMSG** — connection variants include oval threaded flange, round DIN flange, loose flange, Victaulic and clamp. Example catalogue sizes include G1 for EVMS 1/3/5, G1½ for EVMS 10, and G2 for EVMS 15/20; Victaulic/clamp variants are separately specified by size. Official source: [EBARA EVMS](https://ebara.com/global-en/products/EVMS/), technical data: [EVMS technical data book](https://www.ebara.com.au/uploads/EVMS/EVMS_Techdata_SS_V21.pdf).

**Lowara / Xylem e-SV** — connection type-key versions include round PN25 flanges, oval PN16 flanges, Victaulic, DIN 32676 clamp and DIN 11851 unions. Exact connection is controlled by model size and suffix. Source: [Xylem](https://www.xylem.com/).

**Wilo Helix V / VE** — published product variants include threaded G connections and PN16/PN25 flanged configurations. Example product entries include G1 ports on specific PN16 variants and a DN25 PN25 example with 4 × Ø14 holes, PCD85 and OD115. Those dimensions are for those model variants only. Sources: [Wilo Helix V variant 1](https://wilo.com/eg/en/Products-and-expertise/en/products/helix-v_id586/4201337), [Wilo Helix V variant 2](https://wilo.com/eg/en/Products-and-expertise/en/products/helix-v_id586/4234636).

### B. Horizontal end-suction / close-coupled centrifugal pumps

**Wilo CronoBloc BL / BL-E** — manufacturer product selection lists suction DN50, 65, 80, 100, 125, 150 and 200; delivery DN32, 40, 50, 65, 80, 100, 125 and 150. Individual product pages give model-specific pairs; examples include DN50 suction / DN32 delivery and DN65 suction / DN40 delivery. The series is identified as an EN 733 end-suction pump family. Sources: [CronoBloc BL-E range](https://wilo.com/in/en/Products-and-expertise/en/products/cronobloc-bl-e_id219), [example DN65/DN40 model](https://wilo.com/eg/en/Products-and-expertise/en/products/cronobloc-bl-e_id219/2222443), [example DN50/DN32 model](https://wilo.com/eg/en/Products-and-expertise/en/products/cronobloc-bl-e_id219/2222437).

**Lowara / Xylem e-NSC** — process end-suction family with separate EN 1092-2 PN16 and ASME B16.5 Class 150 connection tables, and separate gauge, drain and filling taps. The catalogue examples show DN250 and DN300 PN16 patterns and different NPS10/NPS12 Class 150 patterns; the standards must not be conflated. Source: [Lowara e-NSC technical catalogue](https://www.xylem.com/siteassets/brand/lowara/resources/technical-brochure/lowara-e-nsc-katalog-de.pdf).

**Goulds 3196 ANSI process pumps** — end-suction casing configurations include auxiliary tapped openings for gauge, drain, flush and seal services. These are not the main suction or discharge nozzles. Source: [Goulds Water Technology](https://www.gouldspumps.com/).

### C. Sanitary / hygienic centrifugal pumps

**Alfa Laval LKH / LKHP / LKH Multistage** — the 2026 Pump Handbook lists distinct inlet/outlet sizes by model and connection standards including SMS, DIN, ISO, ASME, BS, DS, bevel seat, DC and H-Line. It also covers unions, clamp fittings and flanges. Example model pairs include LKH5 50/40 mm, LKH10 65/50 mm, LKH15 100/80 mm, LKH25 80/65 mm, LKH60 100/100 mm and LKH85/90 150/150 mm. These are nominal connection sizes from the handbook, not measured bore IDs. Sources: [Alfa Laval Pump Handbook 2026](https://www.alfalaval.com/globalassets/documents/pump_handbook_2026.pdf), [LKH product range](https://www.alfalaval.com/).

### D. Submersible / sewage / drainage pumps

**Grundfos SE / SL** — product documentation includes flanged discharge and automatic-coupling systems in sizes from DN80 through DN300. Many configurations have one external discharge connection; the impeller eye is the hydraulic suction, not necessarily a pipe nozzle. Source: [Grundfos](https://www.grundfos.com/).

**KSB Amarex KRT** — submersible wastewater range with model-dependent discharge flanges and coupling arrangements; literature includes PN10/PN16 and Class 125/150 options. Exact model installation drawings control. Source: [KSB](https://www.ksb.com/).

### E. Split-case / double-suction pumps

**KSB Omega** — horizontal and vertical axially split, double-entry pump family. Manufacturer literature refers to DIN/ISO/BS/ANSI flanged connections and PN10/PN16/PN25 pressure classes. A double-entry impeller does not necessarily mean two external suction pipe nozzles; the section drawing determines the actual connections. Source: [KSB](https://www.ksb.com/).

### F. Vertical turbine pumps

**Sulzer JTS / vertical turbine families** — discharge head and column joints are separate interfaces. Published options include 150#/300# discharge-head flanges and model-dependent column flange geometry. The submerged bowl inlet is not equivalent to a conventional external suction nozzle. Exact column and discharge-head drawings are required. Source: [Sulzer](https://www.sulzer.com/).

### G. Positive-displacement pumps

**NETZSCH NEMO progressing-cavity pumps** — BY/BF/BT variants include DIN/international flange and threaded connection options; hopper and immersible inlet styles may not be circular pipe nozzles. Source: [NETZSCH](https://www.netzsch.com/).

Other positive-displacement families requiring dedicated data include gear, lobe, screw, vane, diaphragm and peristaltic pumps. They commonly have different port orientation, pulsation and connection arrangements, so centrifugal-pump assumptions must not be reused.

## 4. Physical end forms represented in the Port Definition mechanism

| End form | Required drawing-backed data | Assembly-generation status |
|---|---|---|
| Round flange | DN/NPS, standard, pressure class, OD, PCD, hole count/diameter/phase, facing, bore | Existing flange branch; cross-standard mating still requires exact profile match |
| Two-hole oval / proprietary flange | Hole spacing, hole diameter, envelope, bore, type/model | Detected/storable; adapter not generally implemented |
| Threaded | Exact designation, standard (ISO 7-1, ISO 228-1, NPT, JIS/PT), gender, seal method | Existing supported BSP table only; other thread adapter needs verified data |
| Plain / unthreaded nozzle | DN/NPS, bore ID, nozzle OD, wall, material, end prep, weld method | DRAFT butt-weld or selected slip-on flange branch; weld qualification not modelled |
| Grooved | Pipe OD, groove OD, width, depth, end distance, groove series/standard, coupling series | Definition can be stored; compatible coupling generator not yet generally implemented |
| Sanitary clamp | Tube OD, ferrule OD/length/face, clamp series, gasket profile/material | Definition can be stored; exact ferrule/clamp/gasket adapter needed |
| Union | Standard, size, male/female, tailpiece dimensions, engagement and seal | Definition can be stored; adapter required |
| Socket / bell | Socket ID/OD/depth, pipe series, joining method | Definition can be stored; adapter required |
| Hose tail | Hose ID, barb OD/count/pitch, insertion length, retaining method | Definition can be stored; hose assembly generator required |
| Proprietary / unknown | Manufacturer, model/drawing, measured geometry, role evidence | Saved as DRAFT; no adapter generated until geometry is specified and implemented |

The program never maps an unimplemented grooved, clamp, union, socket or hose-tail end to a standard flange. It reports the unsupported interface and stops the corresponding assembly generation until an approved adapter definition exists.

## 5. Port-role identification strategy

1. Use manufacturer drawings, casing section or flow arrow whenever available.
2. Apply validated geometry cues only to known pump families: e.g. axial suction/radial discharge for a documented end-suction casing, or opposed inline ports for a documented in-line pump.
3. Separate auxiliary ports (vent, drain, pressure gauge, flush, seal, casing taps) using model documentation and candidate size/location; do not infer their role from diameter alone.
4. For submersible, vertical turbine, self-priming and hopper-fed positive-displacement pumps, do not require two conventional external pipe ports.
5. Keep role unassigned when ambiguous; require explicit user confirmation.

## 6. Data and release discipline

Only exact model-specific manufacturer GA/section drawings and connection tables can establish an exact model connection. A public family page or family type-key lists possible variants, not the connection actually present on an imported pump. The application stores source URL, revision/status and confidence; partial and secondary-source data remain clearly labelled.

A CAD STEP can be exported as a coordination file when its solids pass CAD integrity checks. This does not certify pressure rating, materials, seals, welds, hydraulic performance, structural loads or fabrication readiness.


## 7. Additional online manufacturer-drawing checks (7 December 2026)

The searchable family reference was checked against additional official manufacturer sources. These examples show why a universal end-form classifier needs independent connection families and independent suction/discharge sizes:

- **Alfa Laval LKH 2026 Pump Handbook:** gives separate inlet/outlet nominal connection sizes (e.g. LKH5 50/40 mm, LKH10 65/50 mm, LKH15 100/80 mm, LKH25 80/65 mm, LKH60 100/100 mm, LKH85/90 150/150 mm) and supports SMS, DIN, ISO, ASME, BS, DS, bevel-seat, DC, H-Line, union, clamp and flange connection systems. These are model-specific handbook values, not generic DN conversions. Source: https://www.alfalaval.com/globalassets/documents/pump_handbook_2026.pdf (section 8.1.1).
- **EBARA EVMS:** published variants include oval flanges, DIN round flanges, loose round flanges, Victaulic and clamp configurations. The product catalogue provides separate examples such as G1/G1¼/G1½/G2 for PN16 oval versions and DN25/DN32/DN40/DN50 for PN25 round-flange versions. Source: https://www.ebara.com/global/emi/pdf/standard-pumps-building/Catalogue_EVMS-Product.pdf.
- **Lowara e-SV:** the 2024 technical brochure distinguishes round PN25 flanges, oval PN16 flanges, Victaulic, DIN 32676 clamp and DIN 11851 threaded couplings by type-key suffix. The connection type and even discharge elevation can change with suffix. Sources: https://www.xylem.com/siteassets/brand/lowara/resources/technical-brochure/191002071_m_01-2024_esv-50hz_en.pdf and https://www.xylem.com/siteassets/brand/lowara/resources/manual/001080194en-esv.pdf.
- **Wilo CronoBloc BL / BL-E:** official product pages give separate suction and discharge DNs for each article number (examples DN65/DN40 and DN50/DN32). Never assume equal connections. Sources: https://wilo.com/eg/en/Products-and-expertise/en/products/cronobloc-bl-e_id219/2234167 and https://wilo.com/eg/en/Products-and-expertise/en/products/cronobloc-bl-e_id219/2222437.
- **Grundfos SE/SL submersible pumps:** official data booklet documents automatic-coupling systems over DN80–DN300, with product-specific pump inlet/outlet and auto-coupling dimensions. A submerged pump inlet is not necessarily an external piping flange; coupling geometry is a distinct end form. Source: https://api.grundfos.com/literature/Grundfosliterature-5141004.pdf (section 9).
- **KSB Omega split-case:** official product data describe double-entry impellers and DIN/ISO/BS/ANSI flanged connections, with PN10/PN16/PN25 variants. Double-entry impeller does not mean two independent suction pipe nozzles. Source: https://www.ksb.com/en-eg/lc/products/pump/dry-installed-pump/omega/o00b.
- **Sulzer JTS vertical turbine:** manufacturer literature distinguishes the above-ground discharge head, vertical column and submerged suction bell. Column pipes are threaded up to 300 mm and flanged in larger listed column sizes; those joints are not the same as the discharge-head flange. Sources: https://www.sulzer.com/en/shared/products/jts-standard-vertical-turbine-pump and https://www.sulzer.com/en/-/media/files/products/pumps/vertical-pumps/brochures/jtsstandardverticalturbinepumps_e00727.pdf.
- **Goulds 3196 ANSI process pumps:** manufacturer literature and dimension tables identify separate suction/discharge nozzle sizes and auxiliary vent/flush/drain openings. The auxiliary connections must not be promoted to suction or delivery. Sources: https://www.gouldspumps.com/ittgp/medialibrary/goulds/website/Literature/Instruction%20and%20Operation%20Manuals/Alphabetical/InstallationOperationMaintenance_iframeLF3196.pdf and https://www.alphapompe.ro/files/store_products/3196_i_FRAME_bulletin.pdf.

This research is intentionally a **curated family-level reference**, not a promise to cover every pump manufacturer, model, size, region or current revision. Many manufacturers publish article-number-specific GA/section drawings behind product selectors or customer portals. Exact drawings are required to promote a family example to a confirmed port definition.

## 8. Universal import workflow and release boundary

The import interface separates three independent evidence classes:

1. **Measured bolt-circle evidence** — circularly arranged cylindrical holes, PCD fit, hole count, hole diameter and flange envelope. A detected bolt circle is not automatically a standard flange.
2. **Cylindrical open-bore evidence** — a concave cylindrical surface terminating at an outward planar mouth. This suggests an open nozzle only; it does not establish thread or plain end.
3. **Annular-face-only evidence** — a planar ring with measured inner/outer boundaries but no cylindrical bore evidence. It is a low-confidence suggestion and may be a casing cover or other circular feature.

The port selection list displays the evidence class and confidence ranking. The user separately confirms suction, delivery or auxiliary role, then defines the actual connection from a model-specific drawing. The application does not set suction/discharge just because an axis points in a particular direction.

The Port Definition record can save threaded, round-flanged, two-hole oval, plain/unthreaded, grooved, sanitary clamp, union, socket/bell, hose-tail, proprietary and geometry-only end forms. Geometry-backed plain butt-weld branches and a limited verified slip-on-flange branch can be planned. Other non-flanged forms are storable, but they are not automatically assembled until a compatible mating-part generator and verified dimensions are available. This is intentional: storing a connection definition is not the same as having a safe adapter model.
