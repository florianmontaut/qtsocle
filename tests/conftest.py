import pytest

from qtsocle import testing

# tests lancés sans écran
testing.offscreen()


def pytest_addoption(parser):
    parser.addoption("--exe", action="store_true",
                     help="construit et lance un exécutable d'essai (1 à 2 minutes)")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--exe"):
        return
    skip = pytest.mark.skip(reason="lancer avec --exe")
    for item in items:
        if "exe" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def qapp():
    return testing.get_app()
