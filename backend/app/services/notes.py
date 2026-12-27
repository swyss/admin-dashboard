"""Notes: Markdown files with YAML front matter in their own git repository."""

from __future__ import annotations

import datetime as dt
from pathlib import PurePosixPath
from typing import Any

from app.core.errors import AppError, not_found
from app.models.repos import Commit, NoteCreate, NoteFile, NoteMeta, NoteMove, NoteSave, NoteVersion
from app.services.gitrepo.git import Author, GitRepository, InvalidPathError, validate_path
from app.services.gitrepo.markdown import excerpt, first_heading, join_front_matter, slugify, split_front_matter

HIDDEN = {"README.md"}


def _datetime(value: Any) -> dt.datetime | None:
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else value.replace(tzinfo=dt.UTC)
    if isinstance(value, dt.date):
        return dt.datetime(value.year, value.month, value.day, tzinfo=dt.UTC)
    if isinstance(value, str):
        try:
            parsed = dt.datetime.fromisoformat(value)
        except ValueError:
            return None
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)
    return None


def _str_tags(value: Any) -> list[str]:
    if isinstance(value, str):
        value = [t for t in value.replace(",", " ").split() if t]
    return [str(t).lstrip("#")[:40] for t in value][:20] if isinstance(value, list) else []


def bad_path(exc: Exception) -> AppError:
    return AppError(400, "INVALID_PATH", str(exc))


class NotesService:
    def __init__(self, repo: GitRepository) -> None:
        self.repo = repo

    # -- Reading ------------------------------------------------------------------
    def _parse(self, path: str, text: str, size: int) -> tuple[NoteMeta, dict[str, Any], str]:
        meta, body = split_front_matter(text)
        stem = PurePosixPath(path).stem
        parent = PurePosixPath(path).parent.as_posix()
        info = NoteMeta(
            path=path,
            folder="" if parent == "." else parent,
            title=str(meta.get("title") or first_heading(body) or stem)[:120],
            tags=_str_tags(meta.get("tags", [])),
            pinned=bool(meta.get("pinned", False)),
            created=_datetime(meta.get("created")),
            updated=_datetime(meta.get("updated")),
            size=size,
            excerpt=excerpt(body),
        )
        return info, meta, body

    def search(self, query: str = "", tag: str | None = None, folder: str | None = None) -> list[NoteMeta]:
        needle = query.casefold().strip()
        result = []
        for path in self.repo.list_files():
            if path in HIDDEN:
                continue
            text = self.repo.read(path)
            info, _, body = self._parse(path, text, len(text.encode()))
            if tag and tag.casefold() not in (t.casefold() for t in info.tags):
                continue
            if folder is not None and info.folder != folder.strip("/"):
                continue
            if needle and needle not in info.title.casefold() and needle not in body.casefold():
                continue
            result.append(info)
        far = dt.datetime.min.replace(tzinfo=dt.UTC)
        return sorted(result, key=lambda n: (not n.pinned, -(n.updated or far).timestamp(), n.title.casefold()))

    def folders(self) -> list[str]:
        found = {PurePosixPath(p).parent.as_posix() for p in self.repo.list_files()}
        return sorted(f for f in found if f != ".")

    def tags(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for note in self.search():
            for t in note.tags:
                counts[t] = counts.get(t, 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].casefold())))

    def get(self, path: str) -> NoteFile:
        try:
            text = self.repo.read(path)
        except InvalidPathError as exc:
            raise bad_path(exc) from exc
        except FileNotFoundError as exc:
            raise not_found("NoteFile") from exc
        info, _, body = self._parse(path, text, len(text.encode()))
        return NoteFile(**info.model_dump(), content=body, sha=self.repo.blob_id(text))

    # -- Writing ------------------------------------------------------------------
    def create(self, data: NoteCreate, author: Author) -> NoteFile:
        folder = data.folder.strip().strip("/")
        base = f"{folder}/" if folder else ""
        slug = slugify(data.title)
        try:
            validate_path(f"{base}{slug}.md")
        except InvalidPathError as exc:
            raise bad_path(exc) from exc
        with self.repo.lock:
            path, n = f"{base}{slug}.md", 2
            while self.repo.exists(path):
                path, n = f"{base}{slug}-{n}.md", n + 1
            now = dt.datetime.now(dt.UTC).replace(microsecond=0)
            meta = {"title": data.title, "tags": data.tags, "created": now.isoformat(), "updated": now.isoformat()}
            body = data.content or f"# {data.title}\n"
            self.repo.write(path, join_front_matter(meta, body), author, f"Notiz erstellt: {data.title}")
        return self.get(path)

    def save(self, data: NoteSave, author: Author) -> NoteFile:
        with self.repo.lock:
            current = self.get(data.path)  # 404 for unknown notes
            if current.sha != data.base_sha:
                raise AppError(409, "NOTE_CONFLICT", "The note was changed in the meantime (reload and merge)")
            text = self.repo.read(data.path)
            meta, _ = split_front_matter(text)
            meta.update(
                title=data.title,
                tags=data.tags,
                pinned=data.pinned or None,
                updated=dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
            )
            meta.setdefault("created", meta["updated"])
            self.repo.write(data.path, join_front_matter(meta, data.content), author, f"Notiz geändert: {data.title}")
        return self.get(data.path)

    def move(self, data: NoteMove, author: Author) -> NoteFile:
        try:
            self.repo.move(
                data.source, data.destination, author, f"Notiz verschoben: {data.source} -> {data.destination}"
            )
        except InvalidPathError as exc:
            raise bad_path(exc) from exc
        except FileNotFoundError as exc:
            raise not_found("NoteFile") from exc
        except FileExistsError as exc:
            raise AppError(409, "NOTE_EXISTS", "A note with this path already exists") from exc
        return self.get(data.destination)

    def delete(self, path: str, author: Author) -> None:
        try:
            self.repo.delete(path, author, f"Notiz gelöscht: {path}")
        except InvalidPathError as exc:
            raise bad_path(exc) from exc
        except FileNotFoundError as exc:
            raise not_found("NoteFile") from exc

    # -- History ------------------------------------------------------------------
    def history(self, path: str, limit: int = 50) -> list[Commit]:
        try:
            commits = self.repo.log(path, limit)
        except InvalidPathError as exc:
            raise bad_path(exc) from exc
        return [Commit(sha=c.sha, author=c.author, date=c.date, message=c.message) for c in commits]

    def version(self, path: str, sha: str) -> NoteVersion:
        try:
            text = self.repo.show(sha, path)
        except InvalidPathError as exc:
            raise bad_path(exc) from exc
        except Exception as exc:  # unknown commit or file not in that commit
            raise not_found("Version") from exc
        _, body = split_front_matter(text)
        return NoteVersion(sha=sha, content=body)

    # -- Demo data ----------------------------------------------------------------
    def seed_demo(self) -> bool:
        if self.search():
            return False
        system = Author("modular-admin", "system")
        self.create(
            NoteCreate(
                title="Willkommen",
                tags=["anleitung"],
                content=(
                    "# Willkommen\n\nJede Notiz ist eine **Markdown-Datei** in einem eigenen Git-Repository. "
                    "Jede Änderung wird als Commit gespeichert, der Verlauf zeigt alle Versionen.\n\n"
                    "## Funktionen\n\n- Ordner, Tags und Anheften\n- Volltextsuche\n- Versionsvergleich\n"
                    "- Synchronisation mit einem privaten Repository (GitHub, GitLab, Gitea)\n\n"
                    "```bash\ngit clone <repo-url>\n```\n"
                ),
            ),
            system,
        )
        self.create(
            NoteCreate(
                folder="projekte",
                title="Heizung Wartung",
                tags=["haus", "termin"],
                content=(
                    "# Heizung Wartung\n\n- [x] Termin vereinbaren\n- [ ] Filter bestellen\n\n"
                    "> Nächste Wartung im Oktober.\n"
                ),
            ),
            system,
        )
        self.create(
            NoteCreate(
                folder="rezepte",
                title="Zopf",
                tags=["backen"],
                content=(
                    "# Zopf\n\n| Zutat | Menge |\n|---|---|\n| Mehl | 500 g |\n| Milch | 3 dl |\n| Butter | 60 g |\n"
                ),
            ),
            system,
        )
        return True
