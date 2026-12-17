# db-lsm-kv

Minimal Log-Structured Merge-Tree key-value engine with WAL-backed memtable, immutable SSTables, and compaction. Written in Python for storage engines, SQLite internals, and caching, it runs locally and its test suite is fully testable offline.

## Problem

LSM stores trade write speed for compaction work. This engine WAL-appends every write, flushes full memtables to SSTables, and merges them during compaction.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Put and get a key:

```bash
db-lsm-kv --db ./data put name ada --json && db-lsm-kv --db ./data get name --json
```

3. Compact:

```bash
db-lsm-kv --db ./data compact --json
```

## Architecture

Writes append length-prefixed JSON to the WAL before hitting the memtable; deletes write tombstones. Flush replaces the WAL; reads check memtable then SSTables newest-first; compaction merges all tables.

## Usage

```python
from db_lsm_kv import LSMStore

store = LSMStore("./data")
store.put("k", "v")
print(store.get("k"))
```

CLI flags: required `--db DIR`, subcommands `put KEY VALUE`, `get KEY`, `delete KEY`, `keys`, `compact`.

## License

Apache-2.0. See [LICENSE](LICENSE).
