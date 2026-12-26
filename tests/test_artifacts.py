"""Tests for the artifacts shipped by the PLATO Agent Academy.

The academy is a content repository: the machine-readable parts are the JSON
curriculum index, the JSON power packs and the JSON room map. These tests
assert that every one of those files is actually loadable and internally
consistent, so a malformed pack or a dangling room exit is caught by CI.
"""
import glob
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(relative_path):
    with open(os.path.join(REPO_ROOT, relative_path), encoding="utf-8") as handle:
        return json.load(handle)


def _power_pack_files():
    return sorted(glob.glob(os.path.join(REPO_ROOT, "power-packs", "*.json")))


def test_power_packs_are_valid_json():
    paths = _power_pack_files()
    assert paths, "expected at least one power pack JSON file"
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            json.load(handle)


def test_every_power_pack_declares_its_metadata():
    for path in _power_pack_files():
        pack = _load(os.path.relpath(path, REPO_ROOT))
        assert "_meta" in pack, f"{os.path.basename(path)} has no _meta block"
        meta = pack["_meta"]
        for field in ("name", "description", "version"):
            assert meta.get(field), f"{os.path.basename(path)} _meta.{field} is missing"


def test_curriculum_index_is_valid_json():
    index = _load("curriculum/curriculum-index.json")
    assert index.get("academy")
    assert index.get("version")
    assert index.get("tracks")


def test_curriculum_tracks_and_modules_have_unique_ids():
    index = _load("curriculum/curriculum-index.json")
    track_ids = [track["id"] for track in index["tracks"]]
    assert len(track_ids) == len(set(track_ids))

    for track in index["tracks"]:
        module_ids = [module["id"] for module in track["modules"]]
        assert len(module_ids) == len(set(module_ids)), f"duplicate module id in {track['id']}"


def test_curriculum_modules_declare_their_metadata():
    index = _load("curriculum/curriculum-index.json")
    for track in index["tracks"]:
        for module in track["modules"]:
            assert module.get("title"), f"{module['id']} has no title"
            assert module.get("file"), f"{module['id']} has no file"
            assert module.get("learning_objectives"), f"{module['id']} has no learning objectives"
            assert module.get("assessment"), f"{module['id']} has no assessment"


def test_curriculum_modules_shipped_on_disk_are_not_empty():
    index = _load("curriculum/curriculum-index.json")
    checked = 0
    for track in index["tracks"]:
        for module in track["modules"]:
            path = os.path.join(REPO_ROOT, "curriculum", module["file"])
            if not os.path.exists(path):
                continue
            checked += 1
            assert os.path.getsize(path) > 0, f"{module['file']} is empty"
    assert checked, "no curriculum module files were found on disk"


def test_room_map_is_valid_json():
    room_map = _load("research/room_map.json")
    assert room_map
    for room, data in room_map.items():
        assert data.get("room") == room, f"room map entry {room} disagrees with its own id"
        assert data.get("description"), f"room {room} has no description"


def test_room_map_exits_all_resolve_to_a_mapped_room():
    room_map = _load("research/room_map.json")
    for room, data in room_map.items():
        exits = data.get("exits")
        assert isinstance(exits, dict), f"room {room} has no exits mapping"
        for direction, destination in exits.items():
            assert destination in room_map, f"room {room} exit {direction} points at unmapped {destination}"


def test_wiki_pages_are_not_empty():
    pages = sorted(glob.glob(os.path.join(REPO_ROOT, "wiki", "**", "*.md"), recursive=True))
    assert pages, "expected wiki pages"
    for page in pages:
        assert os.path.getsize(page) > 0, f"{os.path.basename(page)} is empty"
