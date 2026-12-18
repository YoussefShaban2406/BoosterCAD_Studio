# Superseded: 19 mm pump flange correction

This earlier one-off correction has been superseded by [`UNIVERSAL_IMPORTED_PUMP_BOLTING.md`](UNIVERSAL_IMPORTED_PUMP_BOLTING.md). The current release no longer contains a dedicated 19 mm exception: it uses a general measured-pattern resolver for both pump flanges and chassis mounting holes, has separate suction/delivery overrides, and continues in DRAFT when no fastener candidate is defensible. Retained below as historical release notes only.

---

# 19 mm pump flange clearance correction
Baseline: BoosterCAD_Studio_Folded_Chassis.zip.

The strict generic hole lookup is unchanged. A measured 19.0 +/- 0.1 mm pump flange hole now permits a DRAFT M16 coordination selection only if confirmed DN, flange OD (within 1 mm), PCD (within 0.5 mm), count and nominal table row agree with an 18 mm / M16 flange. This is not a claim that 19 mm uniquely determines M16 or that the flange pressure class is verified. Measured holes and bolt locations are preserved. Unmatched patterns still require a manufacturer-specified bolt override; incompatible override diameter and washer coverage are rejected. Explicit overrides take precedence in this fallback. The warning explains how to access the override.

Reference for nominal flange bolting: https://www.roymech.co.uk/Useful_Tables/Flanges/BSEN1092_16_Dimensions.html and https://www.yaziciendustri.com.tr/en/plate-flanges.html. These reference 18 mm / M16 flange rows, not a universal 19 mm rule.

67 selected tests passed, including 1, 3, 6 and 10 synthetic inline pumps, unchanged 18 mm selection, retained 19 mm flange drilling, and rejection of unmatched PCD, OD, count, hole diameter and oversized explicit bolt. Targeted flange and bolt CAD solids generated and passed validity checks. No actual user pump STEP was provided with the error screenshot; Windows GUI and full booster clashes have not been validated in this correction. Existing unrelated components and chassis logic were unchanged.
