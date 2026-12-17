"""Minimal LSM-Tree KV engine: memtable, WAL, SSTables, compaction."""

from __future__ import annotations

import json
import os
import struct
from pathlib import Path


def _encode_record(key, value):
    payload = json.dumps([key, value], separators=(",", ":")).encode("utf-8")
    return struct.pack(">I", len(payload)) + payload


def _read_wal(path):
    records = []
    data = Path(path).read_bytes() if Path(path).exists() else b""
    offset = 0
    while offset + 4 <= len(data):
        (length,) = struct.unpack_from(">I", data, offset)
        start = offset + 4
        if start + length > len(data):
            break
        key, value = json.loads(data[start : start + length].decode("utf-8"))
        records.append((key, value))
        offset = start + length
    return records


class LSMStore:
    def __init__(self, directory, memtable_limit=100):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.memtable_limit = int(memtable_limit)
        self.memtable = {}
        self.tombstones = set()
        self.sstables = []  # list of paths, newest last? we search newest first
        self._level = 0
        self._load()

    def _load(self):
        self.sstables = sorted(self.dir.glob("sst-*.jsonl"), key=lambda p: p.name)
        wal = self.dir / "wal.log"
        for key, value in _read_wal(wal):
            if value is None:
                self.memtable.pop(key, None)
                self.tombstones.add(key)
            else:
                self.memtable[key] = value
                self.tombstones.discard(key)

    def _append_wal(self, key, value):
        with open(self.dir / "wal.log", "ab") as handle:
            handle.write(_encode_record(key, value))
            handle.flush()
            os.fsync(handle.fileno())

    def put(self, key, value):
        key = str(key)
        self._append_wal(key, value)
        self.memtable[key] = value
        self.tombstones.discard(key)
        if len(self.memtable) >= self.memtable_limit:
            self.flush()

    def delete(self, key):
        key = str(key)
        self._append_wal(key, None)
        self.memtable.pop(key, None)
        self.tombstones.add(key)

    def get(self, key, default=None):
        key = str(key)
        if key in self.memtable:
            return self.memtable[key]
        if key in self.tombstones:
            return default
        for path in reversed(self.sstables):
            table = self._read_sstable(path)
            if key in table:
                return table[key]
        return default

    def _read_sstable(self, path):
        out = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                key, value = json.loads(line)
                if value is None:
                    out.pop(key, None)
                else:
                    out[key] = value
        return out

    def flush(self):
        if not self.memtable:
            return None
        self._level += 1
        path = self.dir / f"sst-{self._level:06d}.jsonl"
        # merge tombstones: include deletions from wal replay is complex;
        # our memtable holds live keys only, but flush must shadow older.
        lines = [json.dumps([k, self.memtable[k]]) for k in sorted(self.memtable)]
        lines += [json.dumps([k, None]) for k in sorted(self.tombstones)]
        path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        self.sstables.append(path)
        self.memtable = {}
        self.tombstones = set()
        self.tombstones = set()
        wal = self.dir / "wal.log"
        if wal.exists():
            wal.write_bytes(b"")
        return str(path)

    def compact(self):
        merged = {}
        for path in self.sstables:
            table = self._read_sstable(path)
            merged.update(table)
        for path in self.sstables:
            Path(path).unlink(missing_ok=True)
        self.sstables = []
        self._level += 1
        path = self.dir / f"sst-{self._level:06d}.jsonl"
        lines = [json.dumps([k, merged[k]]) for k in sorted(merged)]
        path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        self.sstables = [path]
        if self.memtable:
            self.flush()
        return {"entries": len(merged), "sstables": len(self.sstables)}

    def keys(self):
        merged = {}
        for path in self.sstables:
            merged.update(self._read_sstable(path))
        merged.update(self.memtable)
        return sorted(merged)

    def items(self):
        return [(k, self.get(k)) for k in self.keys()]

    def __len__(self):
        return len(self.keys())
