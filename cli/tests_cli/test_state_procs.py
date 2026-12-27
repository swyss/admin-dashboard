from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

import psutil
import pytest
from admin_cli import procs
from admin_cli.paths import ProjectPaths
from admin_cli.state import ProcessRecord, StateLockError, StateStore

SLEEPER = [sys.executable, "-c", "import time; print('ready', flush=True); time.sleep(60)"]


def record(pid: int, create_time: float, name: str = "svc", log: str = "") -> ProcessRecord:
    return ProcessRecord(name=name, pid=pid, create_time=create_time, cmd=[], cwd=".", log=log, started_at=time.time())


def test_state_roundtrip(project: ProjectPaths) -> None:
    store = StateStore(project.state_file, project.lock_file)
    store.put(record(1, 2.0, "backend"))
    store.put(record(3, 4.0, "frontend"))
    assert set(store.all()) == {"backend", "frontend"}
    store.remove("backend")
    assert store.get("backend") is None and store.get("frontend").pid == 3  # type: ignore[union-attr]


def test_state_lock_serialises_writers(project: ProjectPaths) -> None:
    store = StateStore(project.state_file, project.lock_file)

    def writer(i: int) -> None:
        for j in range(20):
            store.put(record(i * 100 + j, 1.0, f"svc{i}-{j % 3}"))

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(store.all()) == 12  # 4 writers x 3 names, file never corrupted


def test_stale_lock_is_recovered(project: ProjectPaths) -> None:
    project.run_dir.mkdir()
    project.lock_file.write_text("999999")
    old = time.time() - 120
    os.utime(project.lock_file, (old, old))
    StateStore(project.state_file, project.lock_file).put(record(1, 1.0))


def test_fresh_foreign_lock_times_out(project: ProjectPaths) -> None:
    project.run_dir.mkdir()
    project.lock_file.write_text("123")
    store = StateStore(project.state_file, project.lock_file)
    with pytest.raises(StateLockError), store._locked(timeout=0.2):
        pass


def test_spawn_detached_survives_and_stops(tmp_path: Path) -> None:
    log = tmp_path / "logs" / "svc.log"
    spawned = procs.spawn_detached(SLEEPER, tmp_path, os.environ, log)
    rec = record(spawned.pid, spawned.create_time, log=str(log))
    try:
        assert procs.is_alive(rec)
        if sys.platform != "win32":
            assert os.getsid(spawned.pid) == spawned.pid  # own session: no SIGHUP from our terminal
        deadline = time.time() + 5
        while "ready" not in log.read_text() and time.time() < deadline:
            time.sleep(0.05)
        assert "START" in log.read_text() and "ready" in log.read_text()
    finally:
        assert procs.stop_tree(rec, timeout=5)
    assert not procs.is_alive(rec)
    assert not procs.stop_tree(rec)  # idempotent


def test_process_outlives_the_cli_that_started_it(tmp_path: Path) -> None:
    """A short-lived 'CLI' process spawns a service and exits; the service keeps running."""
    log = tmp_path / "svc.log"
    script = textwrap.dedent(
        f"""
        import os, sys
        from pathlib import Path
        from admin_cli import procs
        s = procs.spawn_detached({SLEEPER!r}, Path({str(tmp_path)!r}), os.environ, Path({str(log)!r}))
        print(s.pid, s.create_time)
        """
    )
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True).stdout.split()
    rec = record(int(out[0]), float(out[1]))
    try:
        assert procs.is_alive(rec), "service died together with the CLI"
    finally:
        psutil.Process(rec.pid).kill()


def test_stop_tree_kills_children(tmp_path: Path) -> None:
    parent_code = f"import subprocess, sys, time; subprocess.Popen({SLEEPER!r}); time.sleep(60)"
    spawned = procs.spawn_detached([sys.executable, "-c", parent_code], tmp_path, os.environ, tmp_path / "p.log")
    rec = record(spawned.pid, spawned.create_time)
    deadline = time.time() + 5
    while not psutil.Process(spawned.pid).children() and time.time() < deadline:
        time.sleep(0.05)
    children = psutil.Process(spawned.pid).children(recursive=True)
    assert children
    procs.stop_tree(rec, timeout=5)
    assert not any(c.is_running() and c.status() != psutil.STATUS_ZOMBIE for c in children)


def test_pid_reuse_is_detected() -> None:
    me = psutil.Process()
    assert procs.is_alive(record(me.pid, me.create_time()))
    assert not procs.is_alive(record(me.pid, me.create_time() - 100))  # same PID, different process
    assert not procs.is_alive(record(2**22 + 12345, 0.0))


def test_tail_reads_last_lines(tmp_path: Path) -> None:
    path = tmp_path / "x.log"
    path.write_text("\n".join(f"line {i}" for i in range(1000)))
    assert procs.tail(path, 3) == ["line 997", "line 998", "line 999"]
    assert procs.tail(tmp_path / "missing.log") == []


def test_log_rotation(tmp_path: Path) -> None:
    path = tmp_path / "big.log"
    path.write_bytes(b"x" * (procs.MAX_LOG_BYTES + 1))
    procs.rotate_log(path)
    assert not path.exists() and (tmp_path / "big.log.1").exists()
