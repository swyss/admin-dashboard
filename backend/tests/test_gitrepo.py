"""Git layer: validation, commits, history, sync with a remote, conflicts (real git, local bare remotes)."""

from __future__ import annotations

import base64
import subprocess
from pathlib import Path

import pytest
from app.core.validators import validate_branch, validate_remote
from app.services.gitrepo.git import (
    INITIAL_MESSAGE,
    Author,
    GitConflictError,
    GitRepository,
    InvalidPathError,
    RepoConfig,
    display_remote,
    validate_path,
)
from app.services.gitrepo.markdown import cell, join_front_matter, slugify, split_front_matter, split_row

ALICE = Author("Alice Muster", "alice")


def bare_remote(tmp: Path) -> Path:
    remote = tmp / "remote.git"
    subprocess.run(["git", "init", "--quiet", "--bare", "--initial-branch=main", str(remote)], check=True)
    return remote


def repo(tmp: Path, name: str, url: str = "") -> GitRepository:
    r = GitRepository(RepoConfig(key=name, title=name.title(), path=tmp / name, url=url, allow_local=True, timeout=30))
    r.ensure()
    return r


# -----------------------------------------------------------------------------
# Validation
# -----------------------------------------------------------------------------
def test_remote_validation() -> None:
    assert validate_remote("https://github.com/me/notes.git")
    assert validate_remote("git@github.com:me/notes.git")
    assert validate_remote("ssh://git@gitea.local:2222/me/notes.git")
    for bad in (
        "https://user:pw@github.com/x.git",
        "-uhttps://x",
        "http://github.com/x.git",
        "file:///etc",
        "/srv/x",
        "ext::sh",
    ):
        with pytest.raises(ValueError):
            validate_remote(bad)
    # Absolute on every platform ("/srv/..." has no drive letter on Windows)
    assert validate_remote(str(Path("/srv/remote.git").resolve()), allow_local=True)
    assert display_remote("git@github.com:me/notes.git") == "github.com:me/notes.git"


def test_branch_and_path_validation() -> None:
    assert validate_branch("main") == "main"
    for bad in ("-x", "a..b", "x.lock", "a b", "/main"):
        with pytest.raises(ValueError):
            validate_branch(bad)
    assert str(validate_path("projekte/Heizung Wartung.md")) == "projekte/Heizung Wartung.md"
    for bad in ("../x.md", "a/../../x.md", ".git/config.md", "/etc/x.md", "x.txt", ".hidden.md", "a\\b.md", ""):
        with pytest.raises(InvalidPathError):
            validate_path(bad)


def test_markdown_helpers() -> None:
    meta, body = split_front_matter("---\ntitle: Test\ntags: [a, b]\n---\n\n# Body\n")
    assert meta == {"title": "Test", "tags": ["a", "b"]} and body == "# Body\n"
    assert split_front_matter("---\n!!python/object:os.system x\n---\nbody")[0] == {}  # safe_load only
    assert join_front_matter({}, "x") == "x"
    assert slugify("Grüezi Zürich!") == "grueezi-zuerich" and slugify("???") == "notiz"
    assert split_row("| a | b \\| c | " + cell("x|y\\z") + " |") == ["a", "b | c", "x|y\\z"]


# -----------------------------------------------------------------------------
# Local repository
# -----------------------------------------------------------------------------
def test_local_repository_commits_and_history(tmp_path: Path) -> None:
    r = repo(tmp_path, "notes")
    assert r.status().state == "local" and r.list_files() == ["README.md"]
    sha = r.write("a/note.md", "eins\n", ALICE, "erste Version")
    assert sha and len(sha) == 40
    assert r.write("a/note.md", "eins\n", ALICE, "unverändert") is None  # nothing to commit
    r.write("a/note.md", "zwei\n", ALICE, "zweite Version")
    log = r.log("a/note.md")
    assert [c.message for c in log] == ["zweite Version", "erste Version"]
    assert log[0].author == "Alice Muster"
    assert r.show(log[1].sha, "a/note.md") == "eins\n"
    r.move("a/note.md", "b/note.md", ALICE, "verschoben")
    assert not (tmp_path / "notes" / "a").exists() and r.read("b/note.md") == "zwei\n"
    r.delete("b/note.md", ALICE, "weg")
    assert r.list_files() == ["README.md"]
    # Bytes input: text mode would turn "\n" into CRLF on Windows
    expected = subprocess.run(["git", "hash-object", "--stdin"], input=b"eins\n", capture_output=True, check=True)
    assert r.blob_id("eins\n") == expected.stdout.decode().strip()


def test_symlink_outside_is_rejected(tmp_path: Path) -> None:
    r = repo(tmp_path, "notes")
    secret = tmp_path / "secret.md"
    secret.write_text("geheim")
    (tmp_path / "notes" / "link.md").symlink_to(secret)
    with pytest.raises(InvalidPathError):
        r.read("link.md")
    assert "link.md" not in r.list_files()


def test_hooks_are_not_executed(tmp_path: Path) -> None:
    r = repo(tmp_path, "notes")
    marker = tmp_path / "hook-ran"
    hook = tmp_path / "notes" / ".git" / "hooks" / "pre-commit"
    hook.write_text(f"#!/bin/sh\ntouch {marker}\n")
    hook.chmod(0o755)
    r.write("x.md", "x", ALICE, "commit")
    assert not marker.exists()


def test_token_is_scoped_to_the_host_and_redacted(tmp_path: Path) -> None:
    cfg = RepoConfig(key="n", title="N", path=tmp_path / "n", url="https://git.example.org/me/n.git", token="s3cr3t")
    r = GitRepository(cfg)
    env = r._env()
    assert env["GIT_CONFIG_KEY_0"] == "http.https://git.example.org/.extraHeader"
    assert base64.b64decode(env["GIT_CONFIG_VALUE_0"].split()[-1]).decode() == "x-access-token:s3cr3t"
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    assert "s3cr3t" not in r._redact("fatal: https://x:s3cr3t@git.example.org failed s3cr3t")


# -----------------------------------------------------------------------------
# Remote sync
# -----------------------------------------------------------------------------
def test_sync_between_two_clients_and_conflict(tmp_path: Path) -> None:
    remote = str(bare_remote(tmp_path))
    a = repo(tmp_path, "a", remote)  # empty remote: local start
    assert a.status().state == "ahead"
    a.write("shared.md", "v1\n", ALICE, "v1")
    a.sync()
    assert a.status().state == "synced"

    b = repo(tmp_path, "b", remote)  # clones the existing history
    assert b.read("shared.md") == "v1\n"

    # Non-conflicting changes are rebased
    a.write("a-only.md", "a\n", ALICE, "a")
    b.write("b-only.md", "b\n", ALICE, "b")
    a.sync()
    b.sync()
    a.sync()
    assert set(a.list_files()) == set(b.list_files()) == {"README.md", "shared.md", "a-only.md", "b-only.md"}

    # Same line changed on both sides: conflict, local commit kept
    a.write("shared.md", "from a\n", ALICE, "a edit")
    a.sync()
    b.write("shared.md", "from b\n", ALICE, "b edit")
    with pytest.raises(GitConflictError):
        b.sync()
    assert b.status().state == "conflict" and b.read("shared.md") == "from b\n"
    assert not (tmp_path / "b" / ".git" / "rebase-merge").exists()

    backup = b.adopt_remote()
    assert b.read("shared.md") == "from a\n" and b.status().state == "synced"
    branches = subprocess.run(
        ["git", "branch", "--list", backup], cwd=tmp_path / "b", capture_output=True, text=True
    ).stdout
    assert backup in branches


def test_offline_start_adopts_remote_history(tmp_path: Path) -> None:
    remote = str(bare_remote(tmp_path))
    seed = repo(tmp_path, "seed", remote)
    seed.write("existing.md", "remote\n", ALICE, "existing")
    seed.sync()
    # Client created without network access: only the initial commit, origin configured later
    offline = GitRepository(RepoConfig(key="o", title="O", path=tmp_path / "o", allow_local=True))
    offline.ensure()
    assert offline._git("log", "-1", "--format=%s").strip() == INITIAL_MESSAGE
    online = GitRepository(RepoConfig(key="o", title="O", path=tmp_path / "o", url=remote, allow_local=True))
    online.ensure()
    online.sync()
    assert online.read("existing.md") == "remote\n"


def test_unreachable_remote_falls_back_to_local(tmp_path: Path) -> None:
    r = repo(tmp_path, "x", str(tmp_path / "missing.git"))
    assert r.available and r.state.last_error
    r.write("n.md", "n", ALICE, "offline")
    assert r.status().state == "error"
