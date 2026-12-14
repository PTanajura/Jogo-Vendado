"""Testes das preferências do usuário (vendado/settings.py)."""

from vendado.settings import UserSettings, load_settings, save_settings


def test_carrega_padrao_quando_arquivo_nao_existe(tmp_path):
    s = load_settings(tmp_path / "nao_existe.json")
    assert s == UserSettings(
        reaction_seconds=5.0,
        bot_speed="normal",
        difficulty="medio",
        fullscreen=False,
        auto_compact=False,
        dev_mode=False,
    )


def test_salva_e_carrega_preferencias(tmp_path):
    path = tmp_path / "prefs.json"
    original = UserSettings(
        reaction_seconds=7.0,
        bot_speed="lento",
        difficulty="dificil",
        fullscreen=True,
        auto_compact=True,
        dev_mode=True,
    )
    save_settings(original, path)
    loaded = load_settings(path)
    assert loaded == original


def test_arquivo_corrompido_volta_para_padrao(tmp_path):
    path = tmp_path / "quebrado.json"
    path.write_text("{json invalido", encoding="utf-8")
    assert load_settings(path) == UserSettings()


def test_ciclos_de_opcoes():
    s = UserSettings()
    s.cycle_reaction()
    assert s.reaction_seconds == 7.0
    s.cycle_reaction()
    assert s.reaction_seconds == 3.0
    s.cycle_bot_speed()
    assert s.bot_speed == "rapido"
    s.cycle_difficulty()
    assert s.difficulty == "dificil"
