"""A run that is given with orangebeard_testrun may already be finished, for example when the variable was left behind.

Results that are reported to such a run get lost, so Orangebeard is asked first.
"""
import copy
import time
from uuid import UUID

from orangebeard.OrangebeardClient import OrangebeardClient
from orangebeard.entity.Attribute import Attribute
from orangebeard.entity.TestRunState import TestRunState

SECOND_LOOK_DELAY = 2.0  # seconds; a run that was started just now may not be known yet


def _is_uuid(value) -> bool:
    try:
        UUID(str(value))
    except ValueError:
        return False
    return True


def _get_state(config, run_uuid):
    # a client that is given a run never finishes it, so this question needs a client of its own
    own_config = copy.copy(config)
    own_config.testrun_uuid = None
    client = OrangebeardClient(orangebeard_config=own_config)
    try:
        state = client.get_test_run_state(run_uuid)
        if state == TestRunState.UNKNOWN:
            time.sleep(SECOND_LOOK_DELAY)
            state = client.get_test_run_state(run_uuid)
        return state
    finally:
        client.close()


def replace_when_closed(config) -> None:
    """Makes the listener start a run of its own when the given one is not open."""
    run_uuid = str(config.testrun_uuid or "").strip()
    config.testrun_uuid = run_uuid or None
    if not run_uuid:
        return
    if not _is_uuid(run_uuid):  # `orangebeard-cli -x start` prints None when it could not start a run
        print(f"WARNING: '{run_uuid}' is not the UUID of a test run. Reporting to a new test run.")
        config.testrun_uuid = None
        return
    state = _get_state(config, run_uuid)
    if state == TestRunState.RUNNING:
        return
    if state is None:
        print(f"WARNING: Could not check whether test run {run_uuid} is still open. Reporting to it anyway.")
        return
    print(f"WARNING: Test run {run_uuid} is not open ({state.value}). Reporting to a new test run.")
    config.testrun_uuid = None
    config.attributes = [*(config.attributes or []), Attribute("replaces_run", run_uuid)]
