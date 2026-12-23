"""What a robot run without an existing run reports."""

ROBOT = ['-m', 'robot']
SUITE = '''*** Test Cases ***
Passing
    [Documentation]    Some documentation
    [Tags]    smoke
    Log    hello from robot

Failing
    Fail    this is wrong

Skipped
    Skip    not today
'''


def test_a_run_is_started_reported_and_finished(run, server):
    done = run(ROBOT, {'demo': SUITE})
    assert done.returncode == 1, done.stdout + done.stderr  # one failing test

    [start] = server.of('/test-run/start')
    [finish] = server.of('/test-run/finish/')
    assert start['body']['testSetName'] == 'robot tests'
    assert finish['path'].endswith(start['response'])
    assert server.index_of(finish) == len(server.requests) - 1
    assert not server.of('/test-run/state/')

    names = {r['response']: r['body']['testName'] for r in server.of('/test/start')}
    statuses = {names[r['path'].rsplit('/', 1)[1]]: r['body']['status'] for r in server.of('/test/finish/')}
    assert statuses == {'Passing': 'PASSED', 'Failing': 'FAILED', 'Skipped': 'SKIPPED'}
    messages = str([r['body'] for r in server.of('/log')])
    assert 'hello from robot' in messages and 'this is wrong' in messages


def test_suites_tags_and_steps_are_reported(run, server):
    run(ROBOT, {'demo': SUITE})
    assert ['Suites', 'Demo'] in [r['body']['suiteNames'] for r in server.of('/suite/start')]
    [passing] = [r['body'] for r in server.of('/test/start') if r['body']['testName'] == 'Passing']
    assert passing['description'] == 'Some documentation'
    assert 'smoke' in str(passing['attributes'])
    assert 'Log (hello from robot)' in str([r['body']['stepName'] for r in server.of('/step/start')])
