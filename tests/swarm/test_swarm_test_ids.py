"""Every test's id fits in a child's environment on every machine.

pytest puts the running test's id in PYTEST_CURRENT_TEST, and a test that starts a process passes it on. Linux
refuses any one argument or environment string longer than 32 pages (MAX_ARG_STRLEN): 128 KB on x86, 512 KB on the
Pi's 16 KB pages, no such limit on macOS. A case whose data was its own id (300,000 bytes) passed on the Mac and the
Pi and failed on x86 CI with E2BIG before the launcher started (run 46932627663); each 300 KB id line also took about
100 s to reach the CI log. Hence a test id stays short: give big cases `ids=`.
"""
MAX_ID = 1_000  # far under x86's 131,072, with room for the path and " (call)"


def test_every_collected_test_id_is_short(request):
    ids = [item.nodeid for item in request.session.items]
    assert request.node.nodeid in ids  # control: the session's items are the ones collected in this run
    long = [f"{len(nodeid)}: {nodeid[:120]}" for nodeid in ids if len(nodeid) > MAX_ID]
    assert long == []
