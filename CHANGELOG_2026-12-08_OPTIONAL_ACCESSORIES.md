# BoosterCAD Project — UI-preserving prototype changes

This patch is applied to the original `BoosterCADProject.zip` project tree. The main application window appearance and layout are intentionally preserved.

## Changes

### Pump interface identification
- The existing **Identify Suction and Delivery** dialog now includes a nominal-DN selector for each selected candidate.
- Each selector is pre-populated from the existing geometry / flange matching logic when a supported layout DN can be suggested.
- The selected DN remains editable by the user.
- The confirmed DN is passed to assembly planning and is used for the displayed Small / Large configuration.
- The UI explicitly distinguishes a nominal branch DN from flange outside diameter and notes that thread / pump-side mating compatibility may still require verification.

### Optional accessories in the existing Booster Options dialog
- Y-strainer is an explicit optional checkbox; unchecked means no Y-strainer is planned.
- The current single configured Y-strainer study design is ZETKAMA Fig.821. Its variant and screen controls are enabled only when the option is checked.
- Flexible joints can be selected independently on suction and delivery. Both unchecked means no flexible joints; either side or both sides can be selected.
- The AS-1 / AS-2 selection is enabled only for the side where the flexible joint is selected.
- Selections apply to each pump branch.
- The existing planner blocks generation if a flanged-only optional accessory is requested on a threaded branch without a verified threaded transition/product. It does not silently omit that selected accessory.

### Component list
- Alternative Y-strainer manufacturer entries are hidden from the normal component chooser; the other manufacturer/source records remain in the engineering data for traceability.

## Original appearance preserved
- `MainWindow.__init__` and `MainWindow._build_ui` are byte-for-byte equivalent at the method source level to the original project.
- The main toolbar, project dock, tree/diagnostics docks, VTK viewport and Qt application style are not redesigned.
- Changes are limited to the existing port-identification dialog, existing Booster Options / component chooser content, the port sizing helper, and regression tests.

## Verification
- 127 targeted tests passed across optional accessory planning, booster planning, port detection/workflow, component catalog, STEP profile, identification and pump connection test groups.
- Python source compilation passed.
- A broader assembly-engine regression command exceeded the test time limit and is not counted as passed.
- The GUI could not be launched in the development runtime because PySide6 is not installed. Run and inspect the application on Windows before treating the GUI changes as fully runtime-verified.

## Known engineering scope not completed in this patch
- A full single-brand consolidation for every valve / fitting family is not complete. This patch reduces Y-strainer choices only; it does not claim that the whole component library has become single-brand.
- Complete OEM dimensional matrices and manufacturer STEP models for every supported size are not delivered here. Existing DRAFT / INCOMPLETE / UNAVAILABLE statuses remain in force; no missing dimensions are fabricated.
- No claim of fabrication or pressure-test approval is made.
