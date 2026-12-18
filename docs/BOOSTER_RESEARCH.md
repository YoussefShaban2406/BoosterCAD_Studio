# Booster-set assembly research (paraphrased; sources listed)
Used to decide which components a "complete" booster contains and where they go. Dimensions of accessories are
generic envelopes (no manufacturer geometry was available) and are flagged GENERIC_ENVELOPE_UNVERIFIED in engineering_data/.

| Finding (paraphrased) | Sources |
|---|---|
| Sets are one frame carrying all pumps; each pump joins a suction and a delivery manifold through an isolation valve and a non-return valve | Lowara GS/GV/GHV brochures (xylem.com, vanderendegroup.com, inspectapedia.com) |
| Typical per-pump parts: 2 isolation valves + 1 non-return valve; common parts: suction manifold, delivery manifold, base frame, 1 pressure transmitter, 1 pressure gauge, control panel | Xylem/Maxworth hydropneumatic datasheet; Xylem TSBS04 |
| Ball valves up to 2", butterfly valves above 2"; lockable-lever butterfly on delivery; flanged inspectable flap non-return valve on delivery | Xylem TSBS04; Yale and UMich booster specs; Grundfos Hydro UNI-NB/NK |
| Pressure gauge and transducer/switch sit on the delivery manifold; leave a transducer socket and a vessel outlet on it | Durapump; Calpeda BS2V; Lowara GHV |
| Membrane vessels connect on the delivery manifold (more can go on the unused manifold end); some sets fit a vessel per pump with isolation + drain valve (8-24 L typical) | Goulds GXS/GMD; Calpeda; Lowara GHV |
| Manifold ends are closed by caps/plugs or flanged for site connection | Franklin booster manual; canariis spec; Grundfos Hydro UNI |
| Multi-pump manifolds should be larger than a single pump connection | Durapump; Federal Pump manual |
| Drains at low points of headers, air vents at high points | Tigerflow municipal booster spec |
| Anti-vibration feet/dampers under the base; unions or flanges so each pump can be removed | Lowara GHV20-40; Yale spec |
| Control-panel support is a bracket/stand fixed to the base | Lowara GS/SMB; Atlantic Control kit |
| Header velocity limit about 7.5 ft/s (~2.3 m/s) | Yale spec (consistent with the 2.5 m/s delivery limit used here) |

Not modelled yet: the control panel itself, vessel isolation/drain valves, pressure switch, unions, air vents, gaskets, raised faces,
Y-strainers, tees/reducers/elbows, flexible connectors.
