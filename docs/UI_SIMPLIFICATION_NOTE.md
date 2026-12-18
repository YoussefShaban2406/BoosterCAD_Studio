# BoosterCAD Studio — Pump workflow

The pump workflow is exactly four steps:

1. **Import Pump** — import the pump STEP file.
2. **Detect Interfaces** — the application displays possible interface candidates found in the imported geometry.
3. **Identify Ports** — select one detected candidate as **Suction** and a different candidate as **Delivery**. No pump-model identification or manual connection-type/DN/UP confirmation is requested.
4. **Generate Booster** — generate the booster directly using the selected port locations, directions and measured opening geometry.

The interface list contains detected candidates. Selecting suction and delivery assigns only their roles; it does not identify a thread standard or an OEM mating fitting. If the imported geometry does not contain enough measurable opening information to size a branch, generation reports that specific limitation rather than inventing a dimension.
