import base64
import json

import pytest
from click.testing import CliRunner
from odoorpc_cli.cli import odoo

VIDEO = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 4
VIDEO_B64 = base64.b64encode(VIDEO).decode()


@pytest.fixture
def runner():
    return CliRunner()


def read_record(runner, record_id):
    res = runner.invoke(
        odoo,
        [
            "search",
            "read",
            "project.task",
            "--domain",
            json.dumps([["id", "=", record_id]]),
            "--fields",
            "name,datas",
        ],
    )
    assert res.exit_code == 0, res.output
    return json.loads(res.output)[0]


def test_create_encodes_file_path_in_binary_field(runner, tmp_path):
    clip = tmp_path / "defect.mp4"
    clip.write_bytes(VIDEO)

    res = runner.invoke(
        odoo,
        [
            "create",
            "project.task",
            "--values",
            json.dumps([{"name": "clip", "datas": f"file://{clip}"}]),
        ],
    )
    assert res.exit_code == 0, res.output
    record = read_record(runner, json.loads(res.output)["ids"][0])

    assert record["datas"] == VIDEO_B64


def test_write_encodes_file_path_in_binary_field(runner, tmp_path):
    clip = tmp_path / "defect.mp4"
    clip.write_bytes(VIDEO)
    created = runner.invoke(
        odoo,
        ["create", "project.task", "--values", json.dumps([{"name": "clip"}])],
    )
    record_id = json.loads(created.output)["ids"][0]

    res = runner.invoke(
        odoo,
        [
            "write",
            "project.task",
            "--ids",
            str(record_id),
            "--value",
            json.dumps({"datas": f"file://{clip}"}),
        ],
    )
    assert res.exit_code == 0, res.output

    assert read_record(runner, record_id)["datas"] == VIDEO_B64


@pytest.mark.parametrize("command", ["create", "write"])
def test_missing_binary_file_fails_loudly(runner, command):
    args = (
        ["create", "project.task", "--values"]
        if command == "create"
        else ["write", "project.task", "--ids", "1", "--value"]
    )
    payload = {"name": "x", "datas": "file:///nope/missing.mp4"}

    res = runner.invoke(
        odoo, [*args, json.dumps([payload] if command == "create" else payload)]
    )

    assert res.exit_code != 0
    assert "missing.mp4" in res.output


def test_binary_value_without_file_scheme_is_left_alone(runner):
    res = runner.invoke(
        odoo,
        [
            "create",
            "project.task",
            "--values",
            json.dumps([{"name": "raw", "datas": VIDEO_B64}]),
        ],
    )
    assert res.exit_code == 0, res.output

    assert read_record(runner, json.loads(res.output)["ids"][0])["datas"] == VIDEO_B64
