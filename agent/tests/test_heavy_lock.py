"""scripts/heavy.sh: one heavy job at a time on a shared machine (board item ops:heavy-work-lock). On 2026-12-03 a review's
suites ran over another ship's timed run on the Pi, and nothing there said a timed run was on."""
import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
HEAVY = ROOT / 'scripts' / 'heavy.sh'
pytestmark = pytest.mark.skipif(not (ROOT / 'Makefile').is_file(), reason='needs the full repository')
needs_flock = pytest.mark.skipif(shutil.which('flock') is None, reason='no flock here (macOS): the tool runs unlocked')


@pytest.fixture
def env(tmp_path):
    clean = {k: v for k, v in os.environ.items() if not k.startswith('SUPERYAK_HEAVY')}
    return clean | {'SUPERYAK_HEAVY_LOCK': str(tmp_path / 'run' / 'heavy.lock'), 'SUPERYAK_SHIP': 'serenity'}


def heavy(env, *args, **kw):
    return subprocess.run([str(HEAVY), *args], env=env, capture_output=True, text=True, timeout=30, **kw)


@pytest.fixture
def holder(env, tmp_path):
    """A job holding the lock until the test lets go."""
    go = tmp_path / 'go'
    job = subprocess.Popen([str(HEAVY), '--', 'sh', '-c', f'echo up; while [ ! -e {go} ]; do sleep 0.05; done'], env=env,
                           stdout=subprocess.PIPE, text=True, start_new_session=True)
    assert job.stdout.readline() == 'up\n'
    yield job, go
    go.touch()
    job.wait(timeout=10)


def test_it_runs_the_command_with_its_arguments_and_keeps_its_exit_code(env):
    done = heavy(env, '--', 'sh', '-c', 'printf "%s|" "$@"; exit 7', 'sh', 'two words', '*', '--no-wait')
    assert (done.returncode, done.stdout) == (7, 'two words|*|--no-wait|')


def test_no_command_is_a_usage_error(env):
    for args in ((), ('--',), ('--no-wait', '--')):
        done = heavy(env, *args)
        assert done.returncode == 2 and 'Usage' in done.stderr


@needs_flock
def test_a_held_lock_names_its_holder_and_no_wait_runs_nothing(env, holder, tmp_path):
    ran = tmp_path / 'ran'
    done = heavy(env | {'SUPERYAK_SHIP': 'rio-grande'}, '--no-wait', '--', 'touch', str(ran))
    assert done.returncode == 75 and not ran.exists()
    assert re.search(r'held by serenity since \d\d:\d\d:\d\dZ, pid \d+: sh -c echo up', done.stderr)


@needs_flock
def test_a_second_job_waits_and_then_runs(env, holder, tmp_path):
    job, go = holder
    ran = tmp_path / 'ran'
    second = subprocess.Popen([str(HEAVY), '--', 'touch', str(ran)], env=env, stderr=subprocess.PIPE, text=True)
    assert 'held by serenity' in second.stderr.readline()  # it says so before it waits
    time.sleep(0.3)
    assert second.poll() is None and not ran.exists()
    go.touch()
    assert second.wait(timeout=10) == 0 and ran.exists()


@needs_flock
def test_a_process_the_command_leaves_behind_does_not_keep_the_lock(env, tmp_path):
    pid = tmp_path / 'pid'
    done = heavy(env, '--', 'sh', '-c', f'sleep 30 >/dev/null 2>&1 & echo $! > {pid}')
    left = int(pid.read_text())
    try:
        os.kill(left, 0)  # the control: it is still alive
        assert done.returncode == 0
        assert heavy(env, '--no-wait', '--', 'true').returncode == 0
    finally:
        os.kill(left, signal.SIGKILL)


@needs_flock
def test_a_killed_holder_frees_the_lock_and_its_name_is_not_shown_again(env, holder):
    job, _ = holder
    os.killpg(job.pid, signal.SIGKILL)
    job.wait(timeout=10)
    done = heavy(env, '--no-wait', '--', 'true')
    assert (done.returncode, done.stderr) == (0, '')


@needs_flock
def test_a_heavy_command_inside_a_heavy_command_does_not_wait_for_itself(env):
    done = heavy(env, '--', str(HEAVY), '--no-wait', '--', 'echo', 'inner')
    assert (done.returncode, done.stdout) == (0, 'inner\n')


@needs_flock
def test_the_inner_mark_counts_only_while_its_holder_lives(env, holder):
    """A long-lived process started by a heavy command keeps the mark after it: it must not skip the lock then."""
    gone = subprocess.Popen(['true'])
    gone.wait()
    # kill -0 of 0, 00 or -1 signals a group or every process, and succeeds with no holder at all (Serenity's review)
    for mark in (str(gone.pid), '0', '00', '-1', '007', 'abc', '1x'):
        assert heavy(env | {'SUPERYAK_HEAVY_HELD': mark}, '--no-wait', '--', 'true').returncode == 75, mark


@needs_flock
def test_off_runs_at_once_while_the_lock_is_held(env, holder):
    done = heavy(env | {'SUPERYAK_HEAVY': 'off'}, '--no-wait', '--', 'echo', 'now')
    assert (done.returncode, done.stdout) == (0, 'now\n')


def test_a_machine_without_flock_runs_the_command(env, tmp_path):
    bin = tmp_path / 'bin'
    bin.mkdir()
    for tool in ('bash', 'env', 'echo', 'id', 'mkdir', 'date', 'dirname', 'tr', 'cut', 'head', 'touch'):
        (bin / tool).symlink_to(shutil.which(tool))
    done = heavy(env | {'PATH': str(bin)}, '--', 'echo', 'ran')
    assert (done.returncode, done.stdout, done.stderr) == (0, 'ran\n', '')


@needs_flock
def test_a_lock_it_cannot_open_is_said_and_the_command_still_runs(env, tmp_path):
    (tmp_path / 'file').write_text('')
    done = heavy(env | {'SUPERYAK_HEAVY_LOCK': str(tmp_path / 'file' / 'heavy.lock')}, '--', 'echo', 'ran')
    assert (done.returncode, done.stdout) == (0, 'ran\n') and 'unlocked' in done.stderr


@needs_flock
def test_a_lock_path_that_is_a_directory_is_said_and_the_command_still_runs(env, tmp_path):
    """touch takes a directory, and opening it fails (Serenity's review): no holder is made up, and nothing else is said."""
    (tmp_path / 'dir').mkdir()
    for args in (('--',), ('--no-wait', '--')):
        done = heavy(env | {'SUPERYAK_HEAVY_LOCK': str(tmp_path / 'dir')}, *args, 'sh', '-c', 'echo ran; echo err >&2')
        assert (done.returncode, done.stdout) == (0, 'ran\n')
        assert done.stderr == f"heavy: can't open {tmp_path / 'dir'}, so this runs unlocked\nerr\n"


@needs_flock
def test_the_command_keeps_its_stderr(env):
    done = heavy(env, '--', 'sh', '-c', 'echo err >&2')
    assert (done.returncode, done.stderr) == (0, 'err\n')


CHECKS = ('engram', 'atlas', 'research-tasks', 'swarm', 'lighthouse', 'integration', 'peer', 'tuning', 'team', 'agent')


def test_every_check_target_goes_through_the_lock():
    makefile = (ROOT / 'Makefile').read_text(encoding='utf-8')
    assert set(re.search(r'^check: (.*)$', makefile, re.M).group(1).split()) == {f'check-{c}' for c in CHECKS}
    plain = {k: v for k, v in os.environ.items() if k not in ('MAKEFLAGS', 'MFLAGS', 'MAKELEVEL')}  # make check-agent's
    for check in CHECKS:
        dry = subprocess.run(['make', '-n', f'check-{check}'], cwd=ROOT, env=plain, capture_output=True, text=True,
                             timeout=60)
        assert dry.returncode == 0, dry.stderr
        for line in dry.stdout.replace('\\\n', ' ').splitlines():
            assert str(HEAVY) in line, (check, line)
