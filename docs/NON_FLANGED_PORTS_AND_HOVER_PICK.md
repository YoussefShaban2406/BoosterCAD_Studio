# Pump interface candidates — current workflow

The former manual hover/click **Define Port** workflow has been retired. The application now uses exactly these pump steps:

1. Import the pump STEP file.
2. The detector lists possible interfaces found in the STEP geometry.
3. Use **Identify Ports** to select one candidate as suction and another as delivery.
4. Generate the booster.

The detector does not identify the pump model. The user assigns only the suction and delivery roles. No separate connection-type, thread, DN, or pump-UP dialog is shown.
