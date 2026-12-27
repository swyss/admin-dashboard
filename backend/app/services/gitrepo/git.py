"""Thin, safe wrapper around the git command line for one working copy.

Security:
- git runs without a shell, with a fixed argument list; user input never becomes an option.
- Hooks, fsmonitor, system/global configuration and interactive prompts are disabled.
- Credentials are passed through GIT_CONFIG_* environment variables (not visible in the
  process list, never written to .git/config) and only for the configured host.
- File paths are validated and must resolve inside the working copy (no `..`, no
  hidden files, no symlinks leaving the repository, never `.git`).
"""

from __future__ import annotations

import base64
import hashlib
import logging
import os
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from app.core.validators import SCP_REMOTE

logger = logging.getLogger(__name__)

INITIAL_MESSAGE = "Initialize repository (modular-admin)"
MAX_FILE_BYTES = 1024 * 1024
_SHA = re.compile(r"^[0-9a-f]{7,40}$")
_SEGMENT = re.compile(r"^[\w][\w .,()+&'-]{0,99}$", re.UNICODE)


class GitError(Exception):
    """Operation failed; the message is safe to show (credentials redacted)."""


class GitConflictError(GitError):
    """Remote changes conflict with local commits (local commits are kept)."""


class InvalidPathError(GitError):
    pass


# -----------------------------------------------------------------------------
# Validation
# -----------------------------------------------------------------------------
def display_remote(url: str) -> str:
    """Remote without user info, for status output."""
    if not url:
        return ""
    if SCP_REMOTE.match(url):
        return url.split("@", 1)[1]
    parts = urlsplit(url)
    if parts.scheme in ("https", "ssh"):
        return f"{parts.scheme}://{parts.hostname}{parts.path}"
    return url


def validate_path(relative: str, *, suffixes: tuple[str, ...] = (".md",)) -> PurePosixPath:
    """Relative POSIX path of a file managed by an app."""
    if not isinstance(relative, str) or not relative or len(relative) > 255 or "\\" in relative:
        raise InvalidPathError("Invalid path")
    path = PurePosixPath(relative)
    if path.is_absolute() or not path.parts or len(path.parts) > 6:
        raise InvalidPathError("Invalid path")
    for segment in path.parts:
        if segment in (".", "..") or segment.startswith(".") or not _SEGMENT.match(segment) or segment.endswith(" "):
            raise InvalidPathError(f"Invalid path segment {segment!r}")
    if suffixes and path.suffix.lower() not in suffixes:
        raise InvalidPathError(f"Only {', '.join(suffixes)} files are allowed")
    return path


def clean_author(name: str) -> str:
    return re.sub(r"[<>\r\n\x00]", "", name).strip()[:80] or "modular-admin"


# -----------------------------------------------------------------------------
# Repository
# -----------------------------------------------------------------------------
@dataclass(frozen=True)
class RepoConfig:
    key: str
    title: str
    path: Path
    url: str = ""
    branch: str = "main"
    token: str = ""
    https_username: str = "x-access-token"
    ssh_key: Path | None = None
    timeout: int = 60
    allow_local: bool = False
    author_domain: str = "modular-admin.local"


@dataclass(frozen=True)
class Author:
    name: str
    username: str


@dataclass(frozen=True)
class CommitInfo:
    sha: str
    author: str
    date: datetime
    message: str


@dataclass
class SyncState:
    last_sync_at: datetime | None = None
    last_attempt_at: datetime | None = None
    last_error: str | None = None
    conflict: bool = False
    pending: bool = False


@dataclass(frozen=True)
class RepoStatusInfo:
    key: str
    title: str
    remote: str
    branch: str
    head: str | None
    ahead: int
    behind: int
    state: str  # local | synced | ahead | behind | conflict | error | unavailable
    last_sync_at: datetime | None
    last_error: str | None
    files: int


SYSTEM = Author("modular-admin", "system")


class GitRepository:
    def __init__(self, config: RepoConfig) -> None:
        self.config = config
        self.root = config.path
        self.lock = threading.RLock()
        self.state = SyncState()
        self.available = False

    # -------------------------------------------------------------------------
    # Process
    # -------------------------------------------------------------------------
    def _env(self) -> dict[str, str]:
        env = {
            k: v
            for k, v in os.environ.items()
            if k
            in (
                "PATH",
                "SYSTEMROOT",
                "TEMP",
                "TMP",
                "HOME",
                "USERPROFILE",
                "HTTPS_PROXY",
                "HTTP_PROXY",
                "NO_PROXY",
                "SSL_CERT_FILE",
            )
            or k.lower() in ("https_proxy", "http_proxy", "no_proxy")
        }
        env.update(
            {
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GCM_INTERACTIVE": "never",
                "LC_ALL": "C",
                "LANG": "C",
            }
        )
        cfg = self.config
        entries: list[tuple[str, str]] = []
        if cfg.token and cfg.url.startswith("https://"):
            parts = urlsplit(cfg.url)
            origin = f"https://{parts.netloc}/"
            basic = base64.b64encode(f"{cfg.https_username}:{cfg.token}".encode()).decode()
            # Scoped to the repository host: never sent to other hosts
            entries.append((f"http.{origin}.extraHeader", f"Authorization: Basic {basic}"))
        for i, (key, value) in enumerate(entries):
            env[f"GIT_CONFIG_KEY_{i}"] = key
            env[f"GIT_CONFIG_VALUE_{i}"] = value
        env["GIT_CONFIG_COUNT"] = str(len(entries))
        if cfg.ssh_key is not None:
            env["GIT_SSH_COMMAND"] = (
                f'ssh -i "{cfg.ssh_key}" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new'
            )
        else:
            env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new"
        return env

    def _base(self) -> list[str]:
        no_hooks = str(self.root / ".git" / "modular-admin-no-hooks")
        return [
            "git",
            "-c", f"core.hooksPath={no_hooks}",
            "-c", "core.fsmonitor=false",
            "-c", "core.quotepath=off",
            "-c", "core.autocrlf=false",
            "-c", "commit.gpgsign=false",
            "-c", f"protocol.file.allow={'always' if self.config.allow_local else 'never'}",
            "-c", "protocol.ext.allow=never",
            "-c", "pull.rebase=true",
        ]  # fmt: skip

    def _git(self, *args: str, cwd: Path | None = None, check: bool = True, author: Author | None = None) -> str:
        cmd = self._base()
        if author is not None:
            name = clean_author(author.name)
            email = f"{re.sub(r'[^A-Za-z0-9._-]', '', author.username) or 'user'}@{self.config.author_domain}"
            cmd += ["-c", f"user.name={name}", "-c", f"user.email={email}"]
        cmd += list(args)
        try:
            result = subprocess.run(
                cmd,
                cwd=cwd or self.root,
                env=self._env(),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.config.timeout,
                check=False,
                stdin=subprocess.DEVNULL,
            )
        except FileNotFoundError as exc:
            raise GitError("git is not installed") from exc
        except subprocess.TimeoutExpired as exc:
            raise GitError(f"git {args[0]} timed out") from exc
        if check and result.returncode != 0:
            raise GitError(self._redact(f"git {args[0]} failed: {(result.stderr or result.stdout).strip()[:500]}"))
        return result.stdout

    def _redact(self, text: str) -> str:
        if self.config.token:
            text = text.replace(self.config.token, "***")
        return re.sub(r"(https?://)[^/@\s]+@", r"\1***@", text)

    # -------------------------------------------------------------------------
    # Setup
    # -------------------------------------------------------------------------
    def ensure(self) -> None:
        """Clones the remote or initializes a local repository. Idempotent."""
        with self.lock:
            cfg = self.config
            if not (self.root / ".git").is_dir():
                self.root.parent.mkdir(parents=True, exist_ok=True)
                cloned = False
                if cfg.url:
                    try:
                        if self.root.exists() and not any(self.root.iterdir()):
                            self.root.rmdir()
                        self._git(
                            "clone",
                            "--quiet",
                            "--branch",
                            cfg.branch,
                            "--",
                            cfg.url,
                            str(self.root),
                            cwd=self.root.parent,
                        )
                        cloned = True
                    except GitError as exc:
                        # Remote unreachable or empty: start locally, sync connects later
                        logger.warning("Repository %s: clone failed, using a local copy (%s)", cfg.key, exc)
                        self.state.last_error = str(exc)
                        if self.root.exists() and not (self.root / ".git").is_dir():
                            shutil.rmtree(self.root)
                if not cloned:
                    self.root.mkdir(parents=True, exist_ok=True)
                    self._git("init", "--quiet", f"--initial-branch={cfg.branch}")
                    readme = self.root / "README.md"
                    readme.write_text(f"# {cfg.title}\n\nVerwaltet von modular-admin.\n", encoding="utf-8")
                    self._git("add", "--", "README.md")
                    self._git("commit", "--quiet", "-m", INITIAL_MESSAGE, author=SYSTEM)
            # Remote may have been added or changed in .env
            remotes = self._git("remote").split()
            if cfg.url and "origin" not in remotes:
                self._git("remote", "add", "origin", cfg.url)
            elif cfg.url and self._git("remote", "get-url", "origin").strip() != cfg.url:
                self._git("remote", "set-url", "origin", cfg.url)
            elif not cfg.url and "origin" in remotes:
                self._git("remote", "remove", "origin")
            if cfg.url and self.state.last_error:
                # Clone fails for an empty remote too: reachable means no error
                try:
                    self._git("ls-remote", "--heads", "origin")
                    self.state.last_error = None
                except GitError:
                    pass
            self.available = True

    # -------------------------------------------------------------------------
    # Files
    # -------------------------------------------------------------------------
    def resolve(self, relative: str, *, suffixes: tuple[str, ...] = (".md",)) -> Path:
        path = validate_path(relative, suffixes=suffixes)
        target = (self.root / Path(*path.parts)).resolve()
        root = self.root.resolve()
        if root not in target.parents or (root / ".git") in (target, *target.parents):
            raise InvalidPathError("Path outside of the repository")
        return target

    def read(self, relative: str, *, suffixes: tuple[str, ...] = (".md",)) -> str:
        target = self.resolve(relative, suffixes=suffixes)
        if not target.is_file():
            raise FileNotFoundError(relative)
        if target.stat().st_size > MAX_FILE_BYTES:
            raise GitError("File too large")
        return target.read_text(encoding="utf-8", errors="replace")

    def exists(self, relative: str, *, suffixes: tuple[str, ...] = (".md",)) -> bool:
        return self.resolve(relative, suffixes=suffixes).is_file()

    @staticmethod
    def blob_id(content: str) -> str:
        """Content hash used for optimistic locking (same as git's blob id)."""
        data = content.encode("utf-8")
        return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()

    def list_files(self, suffix: str = ".md") -> list[str]:
        root = self.root.resolve()
        result = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for name in filenames:
                if name.startswith(".") or not name.lower().endswith(suffix):
                    continue
                full = Path(dirpath) / name
                if full.is_symlink():
                    continue
                result.append(full.relative_to(root).as_posix())
        return sorted(result)

    def write(self, relative: str, content: str, author: Author, message: str) -> str | None:
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise GitError("File too large")
        with self.lock:
            target = self.resolve(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
            return self._commit([relative], author, message)

    def delete(self, relative: str, author: Author, message: str) -> str | None:
        with self.lock:
            target = self.resolve(relative)
            if not target.is_file():
                raise FileNotFoundError(relative)
            self._git("rm", "--quiet", "--", relative)
            self._prune_dirs(target.parent)
            return self._commit([relative], author, message)

    def move(self, source: str, destination: str, author: Author, message: str) -> str | None:
        with self.lock:
            src = self.resolve(source)
            dst = self.resolve(destination)
            if not src.is_file():
                raise FileNotFoundError(source)
            if dst.exists():
                raise FileExistsError(destination)
            dst.parent.mkdir(parents=True, exist_ok=True)
            self._git("mv", "--", source, destination)
            self._prune_dirs(src.parent)
            return self._commit([source, destination], author, message)

    def _prune_dirs(self, directory: Path) -> None:
        root = self.root.resolve()
        current = directory.resolve()
        while current != root and root in current.parents and current.is_dir() and not any(current.iterdir()):
            current.rmdir()
            current = current.parent

    def _commit(self, paths: list[str], author: Author, message: str) -> str | None:
        present = [p for p in paths if (self.root / p).exists()]  # removed files are staged by rm/mv
        if present:
            self._git("add", "--all", "--", *present)
        if not self._git("status", "--porcelain", "--", *paths).strip():
            return None  # nothing changed
        self._git("commit", "--quiet", "-m", message[:200], "--", *paths, author=author)
        self.state.pending = True
        return self._git("rev-parse", "HEAD").strip()

    # -------------------------------------------------------------------------
    # History
    # -------------------------------------------------------------------------
    def log(self, relative: str | None = None, limit: int = 50) -> list[CommitInfo]:
        args = ["log", f"--max-count={max(1, min(limit, 500))}", "--format=%H%x1f%an%x1f%aI%x1f%s%x1e"]
        if relative is not None:
            self.resolve(relative)
            args += ["--follow", "--", relative]
        with self.lock:
            out = self._git(*args, check=False)
        commits = []
        for record in out.split("\x1e"):
            fields = record.strip().split("\x1f")
            if len(fields) == 4:
                commits.append(CommitInfo(fields[0], fields[1], datetime.fromisoformat(fields[2]), fields[3]))
        return commits

    def show(self, sha: str, relative: str) -> str:
        if not _SHA.match(sha):
            raise GitError("Invalid commit id")
        self.resolve(relative)
        with self.lock:
            return self._git("show", f"{sha}:{relative}")

    # -------------------------------------------------------------------------
    # Sync
    # -------------------------------------------------------------------------
    def sync(self) -> None:
        """Fetch, rebase local commits onto the remote branch, push. Raises GitConflictError."""
        cfg = self.config
        if not cfg.url:
            self.state.pending = False
            return
        with self.lock:
            self.state.last_attempt_at = datetime.now(UTC)
            try:
                self._git("fetch", "--quiet", "--prune", "origin")
                remote_ref = f"refs/remotes/origin/{cfg.branch}"
                has_remote = bool(self._git("rev-parse", "--verify", "--quiet", remote_ref, check=False).strip())
                if has_remote:
                    if self._only_initial_commit():
                        # Local copy was created while offline: adopt the remote history
                        self._git("reset", "--quiet", "--hard", f"origin/{cfg.branch}")
                    else:
                        try:
                            self._git("rebase", "--quiet", f"origin/{cfg.branch}", author=SYSTEM)
                        except GitError:
                            if not self._rebasing():
                                raise
                            # Keep the local commits untouched; the user resolves the conflict
                            self._git("rebase", "--abort", check=False)
                            self.state.conflict = True
                            raise GitConflictError("Remote changes conflict with local changes") from None
                ahead = self._count(f"origin/{cfg.branch}..HEAD") if has_remote else 1
                if ahead:
                    self._git("push", "--quiet", "origin", f"HEAD:refs/heads/{cfg.branch}")
                    if not has_remote:
                        self._git("branch", "--quiet", f"--set-upstream-to=origin/{cfg.branch}", check=False)
                self.state.last_sync_at = datetime.now(UTC)
                self.state.last_error = None
                self.state.conflict = False
                self.state.pending = False
            except GitConflictError as exc:
                self.state.last_error = str(exc)
                raise
            except GitError as exc:
                self.state.last_error = str(exc)
                raise

    def adopt_remote(self) -> str:
        """Conflict resolution: keeps the local commits on a backup branch, then uses the remote state."""
        if not self.config.url:
            raise GitError("No remote configured")
        with self.lock:
            backup = f"backup/{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
            self._git("branch", backup)
            self._git("fetch", "--quiet", "origin")
            self._git("reset", "--quiet", "--hard", f"origin/{self.config.branch}")
            self.state.conflict = False
            self.state.last_error = None
            self.state.pending = False
            self.state.last_sync_at = datetime.now(UTC)
            return backup

    def _rebasing(self) -> bool:
        git_dir = self.root / ".git"
        return (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists()

    def _only_initial_commit(self) -> bool:
        count = self._count("HEAD")
        if count != 1:
            return False
        return self._git("log", "-1", "--format=%s").strip() == INITIAL_MESSAGE

    def _count(self, rev_range: str) -> int:
        out = self._git("rev-list", "--count", rev_range, check=False).strip()
        return int(out) if out.isdigit() else 0

    def status(self) -> RepoStatusInfo:
        cfg = self.config
        if not self.available:
            return RepoStatusInfo(
                cfg.key, cfg.title, display_remote(cfg.url), cfg.branch, None, 0, 0, "unavailable",
                None, self.state.last_error, 0,
            )  # fmt: skip
        with self.lock:
            head = self._git("rev-parse", "--short", "HEAD", check=False).strip() or None
            ahead = behind = 0
            has_remote = bool(cfg.url) and bool(
                self._git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{cfg.branch}", check=False).strip()
            )
            if has_remote:
                counts = self._git(
                    "rev-list", "--left-right", "--count", f"HEAD...origin/{cfg.branch}", check=False
                ).split()
                if len(counts) == 2:
                    ahead, behind = int(counts[0]), int(counts[1])
            elif cfg.url:
                ahead = self._count("HEAD")
        if not cfg.url:
            state = "local"
        elif self.state.conflict:
            state = "conflict"
        elif self.state.last_error:
            state = "error"
        elif ahead:
            state = "ahead"
        elif behind:
            state = "behind"
        else:
            state = "synced"
        return RepoStatusInfo(
            cfg.key, cfg.title, display_remote(cfg.url), cfg.branch, head, ahead, behind, state,
            self.state.last_sync_at, self.state.last_error, len(self.list_files()),
        )  # fmt: skip
