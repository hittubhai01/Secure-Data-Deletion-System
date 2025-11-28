#!/usr/bin/env python3
"""Secure file deletion tool

Features:
- Overwrite file contents with random data for N passes
- Optionally rename file to random names between passes
- Optionally recurse directories
- Dry-run and confirmation prompts

Notes:
- Secure deletion cannot be guaranteed on SSDs or network filesystems.
"""
import argparse
import os
import random
import secrets
import sys


def is_unsafe_path(path: str) -> bool:
    # Prevent accidental deletion of top-level paths
    p = os.path.abspath(path)
    unsafe = p in ('/', os.path.expanduser('~'), '')
    return unsafe


def random_name(length=12):
    alphabet = 'abcdefghijklmnopqrstuvwxyz0123456789'
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def overwrite_file(path: str, passes: int = 3, buffer_size: int = 64 * 1024, dry_run: bool = False):
    st = os.stat(path)
    size = st.st_size
    if dry_run:
        print(f"[dry-run] Would overwrite {path} ({size} bytes) for {passes} passes")
        return

    # Rename file to a random name between passes to obscure filename
    dirn = os.path.dirname(path)
    current = path
    for p in range(passes):
        try:
            with open(current, 'r+b') as f:
                f.seek(0)
                remaining = size
                while remaining > 0:
                    chunk = os.urandom(min(buffer_size, remaining))
                    f.write(chunk)
                    remaining -= len(chunk)
                f.flush()
                os.fsync(f.fileno())
        except PermissionError:
            # try to open in write-only mode
            with open(current, 'wb') as f:
                remaining = size
                while remaining > 0:
                    chunk = os.urandom(min(buffer_size, remaining))
                    f.write(chunk)
                    remaining -= len(chunk)
                f.flush()
                os.fsync(f.fileno())

        # rename
        newname = os.path.join(dirn, random_name())
        try:
            os.replace(current, newname)
            current = newname
        except Exception:
            # if rename fails, continue with same filename
            pass

    # Final unlink
    try:
        os.remove(current)
    except FileNotFoundError:
        pass


def secure_delete_path(path: str, passes: int = 3, recursive: bool = False, dry_run: bool = False):
    if is_unsafe_path(path):
        raise ValueError(f"Refusing to operate on unsafe path: {path}")

    if os.path.islink(path):
        # Do not follow symlinks; just remove the link
        if dry_run:
            print(f"[dry-run] Would remove symlink: {path}")
        else:
            os.remove(path)
        return

    if os.path.isfile(path):
        overwrite_file(path, passes=passes, dry_run=dry_run)
        return

    if os.path.isdir(path):
        if not recursive:
            raise IsADirectoryError(f"{path} is a directory (use --recursive to delete)")

        # Walk files bottom-up
        for root, dirs, files in os.walk(path, topdown=False):
            for name in files:
                fpath = os.path.join(root, name)
                try:
                    overwrite_file(fpath, passes=passes, dry_run=dry_run)
                except Exception as e:
                    print(f"Error overwriting {fpath}: {e}")
            for name in dirs:
                dpath = os.path.join(root, name)
                try:
                    if dry_run:
                        print(f"[dry-run] Would remove directory: {dpath}")
                    else:
                        os.rmdir(dpath)
                except Exception:
                    # leave non-empty dirs for now
                    pass

        # finally remove the root directory
        try:
            if dry_run:
                print(f"[dry-run] Would remove directory: {path}")
            else:
                os.rmdir(path)
        except Exception:
            pass


def confirm(prompt: str) -> bool:
    try:
        resp = input(prompt + ' [y/N]: ').strip().lower()
    except EOFError:
        return False
    return resp in ('y', 'yes')


def main(argv=None):
    parser = argparse.ArgumentParser(prog='secure_delete')
    parser.add_argument('paths', nargs='+', help='Files or directories to securely delete')
    parser.add_argument('-p', '--passes', type=int, default=3, help='Overwrite passes (default: 3)')
    parser.add_argument('-r', '--recursive', action='store_true', help='Recursively delete directories')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done, do not delete')
    parser.add_argument('-f', '--force', action='store_true', help='Do not ask for confirmation')

    args = parser.parse_args(argv)

    # Safety: do not allow extremely large passes
    if args.passes < 1 or args.passes > 10:
        parser.error('passes must be between 1 and 10')

    for p in args.paths:
        absp = os.path.abspath(p)
        if not args.force and not args.dry_run:
            if not confirm(f"Really permanently delete '{absp}'? This cannot be undone."):
                print('Skipped', absp)
                continue

        try:
            secure_delete_path(absp, passes=args.passes, recursive=args.recursive, dry_run=args.dry_run)
        except Exception as e:
            print(f"Error processing {absp}: {e}")


if __name__ == '__main__':
    main()
