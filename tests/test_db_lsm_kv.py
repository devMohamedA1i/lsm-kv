import json

from db_lsm_kv import LSMStore
from db_lsm_kv.cli import main


def test_put_get_delete_persistence(tmp_path):
    store = LSMStore(tmp_path / "db", memtable_limit=3)
    store.put("a", "1")
    store.put("b", "2")
    store.put("c", "3")  # triggers flush at limit
    assert store.get("a") == "1"
    assert len(store) == 3
    reopened = LSMStore(tmp_path / "db", memtable_limit=3)
    assert reopened.get("b") == "2"
    reopened.delete("b")
    assert LSMStore(tmp_path / "db").get("b") is None


def test_compaction_and_overwrite(tmp_path):
    store = LSMStore(tmp_path / "db2", memtable_limit=2)
    store.put("k", "v1")
    store.put("x", "1")
    store.put("k", "v2")
    store.put("y", "2")
    result = store.compact()
    assert result["sstables"] == 1
    assert store.get("k") == "v2"
    assert store.keys() == ["k", "x", "y"]


def test_cli(tmp_path, capsys):
    db = str(tmp_path / "cli-db")
    assert main(["--db", db, "put", "hello", "world", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["value"] == "world"
