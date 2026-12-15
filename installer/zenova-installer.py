#!/usr/bin/env python3
"""Zenova installer storage discovery and non-destructive planning entry point."""
from __future__ import annotations
import argparse
import json
import sys
from storage import StorageError, inspect_disks, make_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Zenova storage plan preview (read-only; not the installer)")
    parser.add_argument("--list-disks", action="store_true", help="list detected disks as JSON")
    parser.add_argument("--plan", metavar="DISK", help="preview a plan for a whole-disk path, e.g. /dev/sda")
    parser.add_argument("--mode", choices=("alongside", "erase", "manual"), default="alongside")
    parser.add_argument("--confirm-erase", action="store_true", help="acknowledge that an erase plan is destructive (still never executes it)")
    args = parser.parse_args()
    try:
        disks = inspect_disks()
        if args.list_disks:
            print(json.dumps([d.to_dict() for d in disks], indent=2))
            return 0
        if args.plan:
            disk = next((d for d in disks if d.path == args.plan), None)
            if disk is None:
                raise StorageError("The selected path is not a detected whole disk. Refresh disk discovery.")
            plan = make_plan(disk, args.mode, confirm_erase=args.confirm_erase)
            print(json.dumps(plan, indent=2))
            print("\nPREVIEW ONLY: no partition table or filesystem was changed.")
            return 0
        parser.print_help()
        return 0
    except (StorageError, OSError, ValueError) as exc:
        print(f"zenova-installer: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
