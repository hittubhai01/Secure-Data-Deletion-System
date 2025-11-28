"""Basic test for secure_delete tool.

Creates a temporary file, writes data, invokes the module to delete it,
and verifies the file is removed.
"""
import os
import tempfile
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import secure_delete as sd


def run_test():
    td = tempfile.mkdtemp(prefix='sdel-test-')
    try:
        fpath = os.path.join(td, 'secret.txt')
        with open(fpath, 'wb') as f:
            f.write(b'confidential-data' * 100)

        # Run dry-run first
        sd.secure_delete_path(fpath, passes=1, dry_run=True)

        # Now actually delete
        sd.secure_delete_path(fpath, passes=1, dry_run=False)

        if os.path.exists(fpath):
            print('TEST FAIL: file still exists')
            return 1
        else:
            print('TEST PASS: file removed')
            return 0
    finally:
        try:
            os.rmdir(td)
        except Exception:
            pass


if __name__ == '__main__':
    raise SystemExit(run_test())
