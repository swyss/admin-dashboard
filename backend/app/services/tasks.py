"""Task lists: one Markdown file per list (GitHub task list syntax) in their own repository.

    - [ ] Milch kaufen !high @2026-12-24 #einkauf <!-- id:1a2b3c4d -->

Priority (`!high|!medium|!low`), due date (`@YYYY-MM-DD`) and tags (`#tag`) are
inline tokens, so the files stay readable and editable in any editor.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from typing import Any

from app.core.errors import AppError, not_found
from app.models.repos import TaskCreate, TaskItem, TaskList, TaskListCreate, TaskListUpdate, TaskReorder, TaskUpdate
from app.services.gitrepo.git import Author, GitRepository
from app.services.gitrepo.markdown import join_front_matter, new_id, slugify, split_front_matter

FOLDER = "lists"
_TASK = re.compile(r"^\s*[-*] \[([ xX])\] (.*)$")
_ID = re.compile(r"\s*<!--\s*id:([a-z0-9]{4,16})\s*-->\s*$")
_PRIORITY = re.compile(r"(?:^|\s)!(high|medium|low)\b")
_DUE = re.compile(r"(?:^|\s)@(\d{4}-\d{2}-\d{2})\b")
_TAG = re.compile(r"(?:^|\s)#([\w-]{1,40})")
_SLUG = re.compile(r"^[a-z0-9-]{1,60}$")


def parse_task(line: str) -> TaskItem | None:
    match = _TASK.match(line)
    if not match:
        return None
    rest = match.group(2)
    id_match = _ID.search(rest)
    # Hand-written lines get a deterministic id, so it stays stable until the list is saved
    item_id = id_match.group(1) if id_match else hashlib.sha256(line.strip().encode()).hexdigest()[:8]
    rest = _ID.sub("", rest)
    priority = _PRIORITY.search(rest)
    due = _DUE.search(rest)
    due_date = None
    if due:
        try:
            due_date = dt.date.fromisoformat(due.group(1))
        except ValueError:
            due_date = None
    tags = _TAG.findall(rest)
    text = _TAG.sub("", _DUE.sub("", _PRIORITY.sub("", rest)))
    return TaskItem(
        id=item_id,
        text=" ".join(text.split()) or "(leer)",
        done=match.group(1) in "xX",
        priority=priority.group(1) if priority else None,
        due=due_date,
        tags=tags,
    )


def format_task(item: TaskItem) -> str:
    parts = [f"- [{'x' if item.done else ' '}] {item.text}"]
    if item.priority:
        parts.append(f"!{item.priority}")
    if item.due:
        parts.append(f"@{item.due.isoformat()}")
    parts += [f"#{t}" for t in item.tags]
    parts.append(f"<!-- id:{item.id} -->")
    return " ".join(parts)


def parse_list(slug: str, text: str) -> TaskList:
    meta, body = split_front_matter(text)
    title = str(meta.get("title") or slug)[:80]
    items: list[TaskItem] = []
    description: list[str] = []
    seen: set[str] = set()
    for index, line in enumerate(body.splitlines()):
        item = parse_task(line)
        if item is not None:
            if item.id in seen:
                # Identical hand-written lines: derive a distinct, still deterministic id
                item = item.model_copy(update={"id": hashlib.sha256(f"{index}:{line}".encode()).hexdigest()[:8]})
            seen.add(item.id)
            items.append(item)
        elif line.startswith("# ") and not items and not any(d.strip() for d in description):
            title = str(meta.get("title") or line[2:].strip() or slug)[:80]
        elif not items or line.strip():
            description.append(line)
    return TaskList(
        slug=slug,
        title=title,
        description="\n".join(description).strip(),
        items=items,
        open=sum(1 for i in items if not i.done),
        done=sum(1 for i in items if i.done),
    )


def format_list(task_list: TaskList, meta: dict[str, Any]) -> str:
    lines = [f"# {task_list.title}", ""]
    if task_list.description:
        lines += [task_list.description, ""]
    lines += [format_task(i) for i in task_list.items]
    return join_front_matter({**meta, "title": task_list.title}, "\n".join(lines) + "\n")


class TasksService:
    def __init__(self, repo: GitRepository) -> None:
        self.repo = repo

    def _path(self, slug: str) -> str:
        if not _SLUG.match(slug):
            raise AppError(400, "INVALID_PATH", "Invalid list id")
        return f"{FOLDER}/{slug}.md"

    def all(self) -> list[TaskList]:
        lists = []
        for path in self.repo.list_files():
            if path.startswith(f"{FOLDER}/") and path.count("/") == 1:
                slug = path[len(FOLDER) + 1 : -3]
                if _SLUG.match(slug):
                    lists.append(parse_list(slug, self.repo.read(path)))
        return sorted(lists, key=lambda tl: tl.title.casefold())

    def get(self, slug: str) -> TaskList:
        try:
            return parse_list(slug, self.repo.read(self._path(slug)))
        except FileNotFoundError as exc:
            raise not_found("Task list") from exc

    def create_list(self, data: TaskListCreate, author: Author) -> TaskList:
        with self.repo.lock:
            base = slugify(data.title, "liste")
            slug, n = base, 2
            while self.repo.exists(self._path(slug)):
                slug, n = f"{base}-{n}", n + 1
            task_list = TaskList(slug=slug, title=data.title, description=data.description, items=[], open=0, done=0)
            self.repo.write(self._path(slug), format_list(task_list, {}), author, f"Liste erstellt: {data.title}")
        return self.get(slug)

    def delete_list(self, slug: str, author: Author) -> None:
        try:
            self.repo.delete(self._path(slug), author, f"Liste gelöscht: {slug}")
        except FileNotFoundError as exc:
            raise not_found("Task list") from exc

    def _mutate(self, slug: str, author: Author, message: str, change: Any) -> TaskList:
        """Read-modify-write under the repository lock (no lost updates between requests)."""
        with self.repo.lock:
            path = self._path(slug)
            try:
                text = self.repo.read(path)
            except FileNotFoundError as exc:
                raise not_found("Task list") from exc
            meta, _ = split_front_matter(text)
            task_list = parse_list(slug, text)
            change(task_list)
            self.repo.write(path, format_list(task_list, meta), author, message)
        return self.get(slug)

    def update_list(self, slug: str, data: TaskListUpdate, author: Author) -> TaskList:
        def change(tl: TaskList) -> None:
            if data.title is not None:
                tl.title = data.title
            if data.description is not None:
                tl.description = data.description

        return self._mutate(slug, author, f"Liste geändert: {slug}", change)

    def add(self, slug: str, data: TaskCreate, author: Author) -> TaskList:
        item = TaskItem(id=new_id(), text=data.text, done=False, priority=data.priority, due=data.due, tags=data.tags)
        return self._mutate(slug, author, f"Aufgabe hinzugefügt: {data.text[:60]}", lambda tl: tl.items.append(item))

    def update(self, slug: str, item_id: str, data: TaskUpdate, author: Author) -> TaskList:
        def change(tl: TaskList) -> None:
            item = next((i for i in tl.items if i.id == item_id), None)
            if item is None:
                raise not_found("Task")
            if data.text is not None:
                item.text = data.text
            if data.done is not None:
                item.done = data.done
            if data.priority is not None:
                item.priority = None if data.priority == "none" else data.priority
            if data.due is not None:
                item.due = None if data.due == "none" else data.due
            if data.tags is not None:
                item.tags = data.tags

        verb = "erledigt" if data.done else "geändert"
        return self._mutate(slug, author, f"Aufgabe {verb}: {item_id}", change)

    def remove(self, slug: str, item_id: str, author: Author) -> TaskList:
        def change(tl: TaskList) -> None:
            before = len(tl.items)
            tl.items = [i for i in tl.items if i.id != item_id]
            if len(tl.items) == before:
                raise not_found("Task")

        return self._mutate(slug, author, f"Aufgabe gelöscht: {item_id}", change)

    def clear_done(self, slug: str, author: Author) -> TaskList:
        def change(tl: TaskList) -> None:
            tl.items = [i for i in tl.items if not i.done]

        return self._mutate(slug, author, f"Erledigte entfernt: {slug}", change)

    def reorder(self, slug: str, data: TaskReorder, author: Author) -> TaskList:
        def change(tl: TaskList) -> None:
            order = {item_id: i for i, item_id in enumerate(data.ids)}
            if set(order) != {i.id for i in tl.items}:
                raise AppError(400, "VALIDATION_ERROR", "ids must contain every task exactly once")
            tl.items.sort(key=lambda i: order[i.id])

        return self._mutate(slug, author, f"Reihenfolge geändert: {slug}", change)

    # -- Demo data ----------------------------------------------------------------
    def seed_demo(self) -> bool:
        if self.all():
            return False
        system = Author("modular-admin", "system")
        today = dt.date.today()
        shopping = self.create_list(TaskListCreate(title="Einkauf"), system)
        for text, priority, tags in (
            ("Milch", None, ["migros"]),
            ("Basilikum", "low", []),
            ("Kaffeebohnen", "high", ["coop"]),
        ):
            self.add(shopping.slug, TaskCreate(text=text, priority=priority, tags=tags), system)
        home = self.create_list(TaskListCreate(title="Haushalt", description="Wiederkehrende Arbeiten"), system)
        self.add(
            home.slug,
            TaskCreate(text="Steuererklärung einreichen", priority="high", due=today + dt.timedelta(days=30)),
            system,
        )
        self.add(home.slug, TaskCreate(text="Velo-Service", due=today + dt.timedelta(days=5), tags=["velo"]), system)
        done = self.add(home.slug, TaskCreate(text="Fenster putzen"), system)
        self.update(home.slug, done.items[-1].id, TaskUpdate(done=True), system)
        return True
