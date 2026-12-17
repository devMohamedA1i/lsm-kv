"""CLI for db-lsm-kv."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import LSMStore


def build_parser():
    p = argparse.ArgumentParser(prog="db-lsm-kv", description="LSM-tree KV demo.")
    p.add_argument("--db", required=True, help="database directory")
    sub = p.add_subparsers(dest="command", required=True)
    put = sub.add_parser("put")
    put.add_argument("key")
    put.add_argument("value")
    get = sub.add_parser("get")
    get.add_argument("key")
    delete = sub.add_parser("delete")
    delete.add_argument("key")
    sub.add_parser("keys")
    sub.add_parser("compact")
    for cmd in (put, get, delete):
        cmd.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    store = LSMStore(args.db)
    if args.command == "put":
        store.put(args.key, args.value)
        result = {"key": args.key, "value": args.value}
    elif args.command == "get":
        result = {"key": args.key, "value": store.get(args.key)}
    elif args.command == "delete":
        store.delete(args.key)
        result = {"key": args.key, "deleted": True}
    elif args.command == "keys":
        result = {"keys": store.keys()}
    else:
        result = store.compact()
    print(json.dumps(result, indent=2) if getattr(args, "json", False) else result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
