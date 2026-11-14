import pytest
from PyQt6 import QtGui

from qtsocle import theme


@pytest.fixture(autouse=True)
def restore_icon_dirs():
    saved = list(theme._icon_dirs)
    yield
    theme._icon_dirs[:] = saved
    theme._icon_cache.clear()


def test_apply_clair_et_sombre(qapp):
    theme.apply(qapp, dark_mode=True)
    assert theme.colors() is theme.DARK
    assert theme.DARK["window"] in qapp.styleSheet()
    assert theme.color("accent") == QtGui.QColor(theme.DARK["accent"])
    theme.apply(qapp, dark_mode=False)
    # sans l'option, le thème suit celui du système
    assert theme.colors() is (theme.DARK if theme.is_dark() else theme.LIGHT)


def test_feuille_de_style_complementaire(qapp):
    theme.apply(qapp, extra_qss=theme.ITEM_VIEW_QSS)
    assert theme.ITEM_VIEW_QSS in qapp.styleSheet()


def test_icones_du_paquet(qapp):
    for name in ("open", "save", "settings", "moon", "play", "stop", "trash"):
        assert not theme.icon(name).isNull()
    assert theme.icon("save") is theme.icon("save")                 # cache
    assert theme.icon("save", "#ff0000") is not theme.icon("save")  # une par teinte


def test_icone_inconnue(qapp):
    with pytest.raises(FileNotFoundError, match="inexistante"):
        theme.icon("inexistante")


def test_icones_de_l_application_prioritaires(qapp, tmp_path):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           '<rect width="24" height="24" fill="currentColor"/></svg>')
    (tmp_path / "radiateur.svg").write_text(svg, encoding="utf-8")
    (tmp_path / "save.svg").write_text(svg, encoding="utf-8")
    theme.add_icon_dir(tmp_path)
    assert not theme.icon("radiateur").isNull()
    assert theme.icon_path("save") == tmp_path / "save.svg"      # remplace celle du paquet
    assert theme.icon_path("open") == theme.ICONS / "open.svg"   # les autres restent
    # icône pleine : le pixel central est à la teinte demandée
    image = theme.icon("radiateur", "#ff0000").pixmap(16, 16).toImage()
    assert image.pixelColor(8, 8) == QtGui.QColor("#ff0000")


def test_action_reteintee_au_changement_de_theme(qapp):
    action = QtGui.QAction("Enregistrer")
    theme.apply(qapp, dark_mode=False)
    theme.set_action_icon(action, "save")
    before = action.icon().cacheKey()
    theme.apply(qapp, dark_mode=True)
    assert action.icon().cacheKey() != before or theme.is_dark()
    theme.apply(qapp, dark_mode=False)
