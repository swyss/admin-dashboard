"""Data store manifests: validation and extensibility (a new folder needs no CLI code)."""

from __future__ import annotations

import shutil

import pytest
from admin_cli.datastores import ManifestError, load_datastores, render
from admin_cli.envfile import generate_values
from admin_cli.paths import ProjectPaths
from admin_cli.services import Catalogue, Kind

MONGO_MANIFEST = """
key = "mongodb"
title = "MongoDB"
icon = "🍃"
description = "Dokumente"
order = 40
port_env = "MONGO_PORT"
default_port = 27017
volumes = ["mongodb-data"]

[secrets]
MONGO_PASSWORD = 24

[derived]
MONGO_URL = "mongodb://admin:{MONGO_PASSWORD}@127.0.0.1:{MONGO_PORT}/"
"""


def add_mongo(project: ProjectPaths) -> None:
    folder = project.datastores_dir / "mongodb"
    folder.mkdir()
    (folder / "datastore.toml").write_text(MONGO_MANIFEST, encoding="utf-8")
    (folder / "compose.yaml").write_text("services:\n  mongodb:\n    image: mongo:8\n")


def test_manifests_are_sorted_and_complete(project: ProjectPaths) -> None:
    stores = load_datastores(project.datastores_dir)
    assert [s.key for s in stores] == ["postgres", "redis", "influxdb"]
    postgres = stores[0]
    assert postgres.secrets == {"POSTGRES_PASSWORD": 24} and postgres.backup == "pg_dump"
    assert postgres.test_reset[0] == "sh" and "TEST_DATABASE_URL" in postgres.test_env
    assert stores[2].web_ui and stores[2].volumes == ("influxdb-data", "influxdb-config")


def test_new_datastore_is_picked_up_without_code_changes(project: ProjectPaths) -> None:
    add_mongo(project)
    stores = load_datastores(project.datastores_dir)
    catalogue = Catalogue(stores)
    assert catalogue.container_keys == ("postgres", "redis", "influxdb", "mongodb")
    assert catalogue["mongodb"].kind is Kind.CONTAINER and catalogue["mongodb"].port_env == "MONGO_PORT"
    values = generate_values(stores, {"POSTGRES_USER": "u", "POSTGRES_DB": "d", "INFLUX_ORG": "o"})
    assert values["MONGO_URL"] == f"mongodb://admin:{values['MONGO_PASSWORD']}@127.0.0.1:27017/"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (('key = "mongodb"', 'key = "other"'), "Ordnernamen"),
        (("MONGO_PASSWORD = 24", "MONGO_PASSWORD = 8"), "Länge"),
        (('port_env = "MONGO_PORT"', 'port_env = "mongo port"'), "Variablenname"),
        (("default_port = 27017", 'default_port = "27017"'), "default_port"),
        (("order = 40", 'order = 40\nbackup = "tar"'), "backup"),
        (("[derived]", "[derived\n"), "datastore.toml"),
    ],
)
def test_invalid_manifests_are_rejected(project: ProjectPaths, change: tuple[str, str], message: str) -> None:
    add_mongo(project)
    manifest = project.datastores_dir / "mongodb" / "datastore.toml"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace(*change), encoding="utf-8")
    with pytest.raises(ManifestError, match=message):
        load_datastores(project.datastores_dir)


def test_missing_compose_file_is_rejected(project: ProjectPaths) -> None:
    add_mongo(project)
    (project.datastores_dir / "mongodb" / "compose.yaml").unlink()
    with pytest.raises(ManifestError, match=r"compose\.yaml fehlt"):
        load_datastores(project.datastores_dir)


def test_no_datastores_is_an_error(project: ProjectPaths) -> None:
    shutil.rmtree(project.datastores_dir)
    with pytest.raises(ManifestError, match="Ordner fehlt"):
        load_datastores(project.datastores_dir)


def test_render_encodes_and_requires_values() -> None:
    assert render("x://{A}@h:{B}", {"A": "p/w:@", "B": "1"}) == "x://p%2Fw%3A%40@h:1"
    with pytest.raises(KeyError):
        render("{MISSING}", {})
