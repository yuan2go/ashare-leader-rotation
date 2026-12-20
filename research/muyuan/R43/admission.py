"""Only the historical adapter is implemented. Formal or unsigned data requests fail closed."""
from data43 import *
import sys
def validate_private():
    src=json.loads((DIR/'source_manifest.json').read_text())
    base=DIR.parent/'R42'
    for file,field in [('inputs.sha256','R42_inputs_sha256'),('signals.csv.gz','legacy_signals_sha256'),
             ('SHA256SUMS','R42_checksums_sha256'),('addendum/SHA256SUMS','addendum_checksums_sha256')]:
        if sha(base/file)!=src[field]:raise ValueError(file)
    for line in (base/'inputs.sha256').read_text().splitlines():
        digest,name=line.split(maxsplit=1)
        if sha(name)!=digest:raise ValueError(name)
    if sha(PRIV/'data_actions.csv')!=src['pins']['data/actions.csv']['sha256']:raise ValueError('rights')
    print('Pinned R42 evidence, 36 development inputs and conditional actions match')
def guard(mode):
    p=json.loads((DIR/'R43_preregistration.json').read_text())
    if p['protocol_sha256']!=sha(DIR/p['protocol_file']):raise ValueError('protocol identity')
    if mode!='historical' or p['status']!='DRAFT_NOT_LOCKED' or p['preregistration_to_complete']['formal_start_allowed']:
        raise SystemExit('NOT_ELIGIBLE. No prospective entry point, live adapter, lock writer or post-lock training.')
    validate_private()
if __name__=='__main__':guard(sys.argv[1] if len(sys.argv)==2 else '')
