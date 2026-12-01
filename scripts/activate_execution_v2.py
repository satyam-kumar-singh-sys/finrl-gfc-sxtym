"""Explicit operator-approved version boundary. Never erase old evidence."""
from pathlib import Path
from datetime import datetime, timezone
import json
from scripts import guards
from scripts.run_daily import cfg_dict
import hashlib


def activate(root: Path):
    source = root / 'config/evaluation_baseline.json'
    old = json.loads(source.read_text())
    code = guards.code_fingerprint()
    if old.get('code_sha') == code:
        print('Already activated; boundary unchanged')
        return
    # Do not infer a different account from new broker credentials.
    if not old.get('account_number'):
        raise ValueError('existing declared paper account required')
    history = root / 'config/baseline_history'
    history.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    (history / f'{stamp}-previous.json').write_text(json.dumps(old, indent=2)+'\n')
    # Use the exact same serialization convention as provenance writer.
    from scripts.guards import write_provenance
    # Derive below using guards' documented serialization (checked by tests).
    config_sha = hashlib.sha256(json.dumps(cfg_dict(), sort_keys=True, default=str).encode()).hexdigest()[:16]
    new = dict(start_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
               code_sha=code, account_number=old['account_number'], config_sha=config_sha,
               execution_version='weekly_closed_session_v2',
               declaration='Operator-approved new execution window; prior performance retained')
    source.write_text(json.dumps(new, indent=2)+'\n')
    print(json.dumps(new, indent=2))


if __name__ == '__main__':
    activate(Path(__file__).resolve().parents[1])
