"""
Preferências do usuário (salvas em JSON local).

Permite guardar escolhas feitas na tela de Configurações (como janela de reação,
velocidade dos bots, tela cheia e modo desenvolvedor) entre uma execução e outra.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

SETTINGS_FILE = Path("vendado_settings.json")

REACTION_OPTIONS = (3.0, 5.0, 7.0)
BOT_SPEED_OPTIONS = ("lento", "normal", "rapido")
BOT_SPEED_LABELS = {
    "lento": "Lento",
    "normal": "Normal",
    "rapido": "Rápido",
}
DIFFICULTY_OPTIONS = ("facil", "medio", "dificil")
DIFFICULTY_LABELS = {
    "facil": "Fácil",
    "medio": "Médio",
    "dificil": "Difícil",
}


@dataclass
class UserSettings:
    reaction_seconds: float = 5.0
    bot_speed: str = "normal"
    difficulty: str = "medio"
    fullscreen: bool = False
    auto_compact: bool = False
    dev_mode: bool = False

    def cycle_reaction(self, step: int = 1) -> None:
        idx = REACTION_OPTIONS.index(self.reaction_seconds) if self.reaction_seconds in REACTION_OPTIONS else 1
        self.reaction_seconds = REACTION_OPTIONS[(idx + step) % len(REACTION_OPTIONS)]

    def cycle_bot_speed(self, step: int = 1) -> None:
        idx = BOT_SPEED_OPTIONS.index(self.bot_speed) if self.bot_speed in BOT_SPEED_OPTIONS else 1
        self.bot_speed = BOT_SPEED_OPTIONS[(idx + step) % len(BOT_SPEED_OPTIONS)]

    def cycle_difficulty(self, step: int = 1) -> None:
        idx = DIFFICULTY_OPTIONS.index(self.difficulty) if self.difficulty in DIFFICULTY_OPTIONS else 1
        self.difficulty = DIFFICULTY_OPTIONS[(idx + step) % len(DIFFICULTY_OPTIONS)]


def load_settings(path: Path = SETTINGS_FILE) -> UserSettings:
    """Carrega as preferências do disco; se não existir ou estiver inválido, usa o padrão."""
    if not path.exists():
        return UserSettings()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        reaction = float(data.get("reaction_seconds", 5.0))
        if reaction not in REACTION_OPTIONS:
            reaction = 5.0
        speed = str(data.get("bot_speed", "normal"))
        if speed not in BOT_SPEED_OPTIONS:
            speed = "normal"
        difficulty = str(data.get("difficulty", "medio"))
        if difficulty not in DIFFICULTY_OPTIONS:
            difficulty = "medio"
        return UserSettings(
            reaction_seconds=reaction,
            bot_speed=speed,
            difficulty=difficulty,
            fullscreen=bool(data.get("fullscreen", False)),
            auto_compact=bool(data.get("auto_compact", False)),
            dev_mode=bool(data.get("dev_mode", False)),
        )
    except (OSError, ValueError, TypeError):
        return UserSettings()


def save_settings(settings: UserSettings, path: Path = SETTINGS_FILE) -> None:
    """Salva as preferências em JSON (falhas de disco são ignoradas silenciosamente)."""
    try:
        path.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
