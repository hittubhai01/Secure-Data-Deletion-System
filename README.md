# secure_delete

Simple secure-delete utility (Python).

Usage examples:

```bash
# Dry-run
python3 secure_delete/secure_delete.py --dry-run sensitive.txt

# Secure delete a file (3 passes) with confirmation
python3 secure_delete/secure_delete.py sensitive.txt

# Force delete without prompt
python3 secure_delete/secure_delete.py -f sensitive.txt

# Recursively delete directory
python3 secure_delete/secure_delete.py -r -f secret_dir
```

Limitations:
- Secure deletion is not guaranteed on SSDs, journaling filesystems, or network filesystems.
- Use this tool carefully; deletions are permanent.
