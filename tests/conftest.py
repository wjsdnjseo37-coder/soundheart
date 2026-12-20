"""시험마다 시도 제한 카운터를 비웁니다 — 서버를 새로 띄운 것처럼."""

import pytest


@pytest.fixture(autouse=True)
def _reset_auth_rate_limits():
    from server import app as appmod

    appmod._AUTH_HITS.clear()
    appmod._LOGIN_FAILS.clear()
    yield
