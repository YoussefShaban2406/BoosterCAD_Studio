# BoosterCAD Studio cleanup audit — 2026-12-08

## Removed

This cleanup is limited to generated/runtime debris that is safe to recreate:

- Python bytecode files (`*.pyc`, `*.pyo`) and their `__pycache__` folders.
- Pytest's `.pytest_cache` folder.
- Empty runtime log placeholders: root `startup_log.txt` and empty `render.log` files in example folders.

## Retained intentionally

- All Python source modules, tests, startup scripts, dependency manifests, and project configuration.
- Manufacturer reference PDFs and study files, including files under `manufacturer_references/`.
- Engineering data and product catalogues.
- Example STEP, DXF, PDF, CSV, and non-empty report/log files. These are retained as fixtures, design references, and regression evidence.
- Historical design/audit documents and sample assemblies.

## Static-cleanup limitation

No source module was deleted solely because it appeared unused in a text search. BoosterCAD uses plugin-style component registration and CAD/import side effects; deleting a module without tracing its entry points could silently remove a supported component. Such files remain until a dependency-aware removal can be verified.
