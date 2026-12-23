import os
import subprocess
import sys

import pytest

from tests.fake_server import FakeOrangebeardServer


@pytest.fixture
def server():
    fake = FakeOrangebeardServer().start()
    yield fake
    fake.stop()


@pytest.fixture
def run(server, tmp_path):
    """Runs robot or pabot with the listener against the fake server, in a folder with the given suites."""

    def execute(tool, suites, *arguments):
        folder = tmp_path / 'suites'
        folder.mkdir()
        for name, content in suites.items():
            (folder / f'{name}.robot').write_text(content, encoding='utf-8')
        # these tests may themselves be reported to Orangebeard: keep that configuration away from the runs they do
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith('ORANGEBEARD_')}
        env.update(ORANGEBEARD_ENDPOINT=server.url, ORANGEBEARD_TOKEN='33333333-3333-3333-3333-333333333333',
                   ORANGEBEARD_PROJECT='demo', ORANGEBEARD_TESTSET='robot tests', ORANGEBEARD_ATTRIBUTES='smoke',
                   PYTHONIOENCODING='utf-8',
                   # pabot starts the first `robot` it finds: that has to be the one with this listener
                   PATH=os.path.dirname(sys.executable) + os.pathsep + env.get('PATH', ''))
        command = [sys.executable, *tool, '--listener', 'orangebeard_robotframework.listener',
                   *arguments, 'suites']
        return subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, encoding='utf-8',
                              timeout=60)

    return execute
