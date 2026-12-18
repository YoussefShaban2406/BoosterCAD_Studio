BOOSTERCAD — CLEAN USER PREVIEW
================================

This package preserves the original BoosterCAD main-window appearance. It is a functional prototype patch, not a redesigned application.

STARTING ON WINDOWS
-------------------
1. Extract the whole folder to a local drive.
2. Run Start_BoosterCAD.bat.
3. On first start, the setup script creates a local Python 3.12 environment and installs the application dependencies. Internet access is required for first-time setup.
4. If startup fails, run Diagnose.bat and send diagnostic_report.txt with the error report.

WHAT CHANGED
------------
- The existing Identify Suction and Delivery dialog now pre-fills a suggested nominal DN for each selected opening when one can be inferred from the detected geometry / matching data. The DN is editable.
- The selected DN is used by the assembly planner and the Small/Large display. Small: both ports <= DN65. Large: either port > DN65.
- In the existing Booster Options dialog, Y-strainer is optional. Leave it unchecked to omit it.
- Flexible joints can be selected independently for pump suction and pump delivery. Leave both unchecked to omit all flexible joints.
- These accessory choices apply to every pump branch.
- Current Y-strainer and flexible-joint models are flanged. Requesting them on a threaded branch without a verified threaded transition/product blocks generation with an explanatory error; the component is not silently omitted.

SAMPLE PUMP
-----------
The Examples folder contains one sample STEP pump from the original engineering project. Use Import Pump to try the port-selection workflow.

IMPORTANT ENGINEERING LIMITS
----------------------------
This is an engineering-coordination tool. Candidate port roles still require user confirmation. A detected / estimated DN is a nominal branch-size suggestion, not confirmation of thread standard, pitch, gender, pressure class, flange-facing compatibility or manufacturer's nominal connection. Review all pump and component drawings before fabrication.

The complete single-brand component-library consolidation and full OEM size-by-size geometry verification are not complete in this prototype. Existing component release statuses and DRAFT / INCOMPLETE warnings remain applicable.
