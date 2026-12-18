"""Read-only manufacturer redesign data. No unverified geometry is released.
Does not alter legacy selection, assembly or hydraulic rules.
"""
import json
from boostercad.core.config import ENGINEERING_DATA_DIR
from boostercad.core.models import EngineeringError

MODELS = ('GF_038_039', 'SOCLA_402B_402', 'HONGXIN_NPT_NIPPLES')


def manufacturer_record(family):
    if family not in MODELS:
        raise EngineeringError(f'No manufacturer redesign record for {family}')
    path = ENGINEERING_DATA_DIR / 'manufacturer_redesign' / (family + '.json')
    return json.loads(path.read_text(encoding='utf-8'))


def exact_record(family, **selectors):
    if not selectors:
        raise EngineeringError('Explicit model/size selection is required')
    rows = [r for r in manufacturer_record(family)['records']
            if all(r.get(k) == v for k, v in selectors.items())]
    if len(rows) != 1:
        raise EngineeringError(f'{family}: selection is ambiguous or unsupported: {selectors}')
    return rows[0]


def require_released_geometry(family, **selectors):
    row = exact_record(family, **selectors)
    if row.get('geometry_status') != 'VERIFIED':
        raise EngineeringError(f'{family}: CAD release blocked; published dimensions do not establish complete geometry')
    return row
