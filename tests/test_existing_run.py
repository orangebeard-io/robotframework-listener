"""Reporting into a run that was started elsewhere (orangebeard-cli), alone and with pabot."""
import pytest

RUN = '44444444-4444-4444-4444-444444444444'
SUITE = '''*** Test Cases ***
Test Of {name}
    Log    hello
'''
ONE = {'one': SUITE.format(name='One')}
FOUR = {name: SUITE.format(name=name.title()) for name in ('one', 'two', 'three', 'four')}
JOIN = ['--variable', f'orangebeard_testrun:{RUN}']
ROBOT = ['-m', 'robot']
PABOT = ['-c', 'import sys; from pabot.pabot import main; sys.exit(main())', '--processes', '2']


def runs_of_tests(server):
    return [r['body']['testRunUUID'] for r in server.of('/test/start')]


@pytest.mark.parametrize('states', [['RUNNING'], ['UNKNOWN', 'RUNNING']], ids=['open', 'open-after-a-second-look'])
def test_an_open_run_is_joined_and_left_open(run, server, states):
    server.run_states = states
    done = run(ROBOT, ONE, *JOIN)
    assert done.returncode == 0, done.stdout + done.stderr
    assert not server.of('/test-run/start') and not server.of('/test-run/finish')
    assert runs_of_tests(server) == [RUN]
    assert len(server.of('/test/finish/')) == 1
    assert 'WARNING' not in done.stdout


@pytest.mark.parametrize('state', ['FINISHED', 'PROCESSED', 'UNKNOWN'])
def test_a_run_that_is_not_open_is_replaced_by_a_new_one(run, server, state):
    server.run_states = [state]
    done = run(ROBOT, ONE, *JOIN)
    assert done.returncode == 0, done.stdout + done.stderr

    [start] = server.of('/test-run/start')
    [finish] = server.of('/test-run/finish/')
    assert start['body']['testSetName'] == 'robot tests'
    attributes = [(a.get('key'), a['value']) for a in start['body']['attributes']]
    assert attributes == [(None, 'smoke'), ('replaces_run', RUN)]
    assert runs_of_tests(server) == [start['response']]
    assert finish['path'].endswith(start['response'])
    assert 'WARNING' in done.stdout and RUN in done.stdout and state in done.stdout


def test_without_a_usable_answer_the_run_is_joined_with_a_warning(run, server):
    server.run_states = [None]
    done = run(ROBOT, ONE, *JOIN)
    assert not server.of('/test-run/start') and not server.of('/test-run/finish')
    assert runs_of_tests(server) == [RUN]
    assert 'WARNING' in done.stdout


def test_a_value_that_is_no_uuid_starts_a_new_run(run, server):
    done = run(ROBOT, ONE, '--variable', 'orangebeard_testrun:None')  # what a failed `orangebeard-cli -x start` prints
    [start] = server.of('/test-run/start')
    assert not server.of('/test-run/state/')
    assert runs_of_tests(server) == [start['response']]
    assert 'WARNING' in done.stdout


def test_all_pabot_processes_report_into_an_open_run(run, server):
    done = run(PABOT, FOUR, *JOIN)
    assert done.returncode == 0, done.stdout + done.stderr
    assert not server.of('/test-run/start') and not server.of('/test-run/finish')
    assert runs_of_tests(server) == [RUN] * 4
    assert len(server.of('/test/finish/')) == 4


def test_with_pabot_no_result_is_lost_when_the_run_is_finished(run, server):
    server.run_states = ['FINISHED']
    done = run(PABOT, FOUR, *JOIN)
    assert done.returncode == 0, done.stdout + done.stderr
    started = [r['response'] for r in server.of('/test-run/start')]
    assert len(started) == 4  # the processes cannot agree on one run: none of them knows when the last one is done
    assert sorted(runs_of_tests(server)) == sorted(started)
    assert sorted(r['path'].rsplit('/', 1)[1] for r in server.of('/test-run/finish/')) == sorted(started)
