from qtsocle import options_panel, testing

SCHEMA = {
    "Général": {"type": "group", "children": {
        "Répertoire": {"type": "str", "default": "C:/lib", "key": "library_dir"},
        "Avancé": {"type": "group", "children": {
            "Points": {"type": "int", "default": 200, "key": "points"},
            "Automatique": {"type": "bool", "default": True, "key": "auto"},
        }},
    }},
    "Affichage": {"type": "group", "children": {
        "Grille": {"type": "bool", "default": False, "key": "grid"},
    }},
}
DEFAULTS = {"library_dir": "C:/lib", "points": 200, "auto": True, "grid": False}


def test_valeurs_par_defaut():
    assert options_panel.schema_defaults(SCHEMA) == DEFAULTS


def test_fenetre_un_onglet_par_groupe(qapp):
    dialog = options_panel.OptionsPannel(SCHEMA)
    assert [dialog.tabWidget.tabText(i) for i in range(dialog.tabWidget.count())] \
        == ["Général", "Affichage"]
    assert dialog.getOptions() == DEFAULTS
    testing.dispose(dialog)


def test_options_enregistrees_restaurees_puis_modifiees(qapp):
    dialog = options_panel.OptionsPannel(SCHEMA, {"points": 801, "grid": True,
                                                  "inconnue": 1})
    assert dialog.getOptions() == {**DEFAULTS, "points": 801, "grid": True}
    dialog.parameter_roots["Général"].child("Avancé", "Automatique").setValue(False)
    assert dialog.getOptions()["auto"] is False
    testing.dispose(dialog)
