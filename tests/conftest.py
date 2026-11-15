import pytest

from qtsocle import testing

# tests lancés sans écran
testing.offscreen()


def pytest_addoption(parser):
    parser.addoption("--exe", action="store_true",
                     help="construit et lance un exécutable d'essai (1 à 2 minutes)")
    parser.addoption("--jupyter", action="store_true",
                     help="lance un vrai serveur JupyterLab (30 secondes)")


def pytest_collection_modifyitems(config, items):
    for option in ("exe", "jupyter"):
        if config.getoption(f"--{option}"):
            continue
        skip = pytest.mark.skip(reason=f"lancer avec --{option}")
        for item in items:
            if option in item.keywords:
                item.add_marker(skip)


@pytest.fixture
def qapp():
    return testing.get_app()
