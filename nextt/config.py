"""
Центральная конфигурация приложения NextT.
Все пути, константы и параметры загружаются здесь.
"""

import os
import sys
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


# ============================================================================
# ПУТИ В СОБРАННОЙ ПРОГРАММЕ
# ============================================================================
# Nuitka (в отличие от PyInstaller) не устанавливает sys.frozen и sys._MEIPASS,
# а sys.executable в onefile-режиме указывает на временный python.exe внутри
# распаковки, а не на наш EXE. Поэтому каталог программы определяем по argv[0],
# а ресурсы ищем перебором подходящих каталогов.

def get_app_dir() -> Path:
    """
    Каталог, где лежит запущенная программа (EXE) или точка входа в dev-режиме.
    Сюда пишется settings.json и сохраняются пользовательские шаблоны.

    Работает по явной проверке:
    - Если argv[0] — существующий файл (EXE), возвращаем его директорию.
    - Если argv[0] — существующий каталог (dev/скрипт), возвращаем его.
    - Иначе — dev-режим: на уровень выше пакета nextt.
    """
    argv0 = sys.argv[0] if sys.argv and sys.argv[0] else ""
    if argv0:
        launched = Path(argv0).resolve()
        # Путь к файлу (EXE или скрипт)
        if launched.is_file():
            return launched.parent
        # Путь к каталогу (запуск из папки)
        if launched.is_dir():
            return launched

    # Dev-режим: на уровень выше пакета nextt
    return Path(__file__).resolve().parent.parent


def _resource_search_dirs() -> List[Path]:
    """
    Каталог, где лежат ресурсы сборки, в порядке приоритета.

    Для Nuitka onefile ресурсы распаковываются во временный каталог рядом
    с модулями пакета; для PyInstaller — в sys._MEIPASS; в dev-режиме —
    в папку resources/ у корня проекта.
    """
    dirs: List[Path] = []

    # PyInstaller
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.append(Path(meipass))

    # Nuitka onefile / standalone: рядом с пакетом nextt
    package_root = Path(__file__).resolve().parent.parent
    dirs.append(package_root)                    # собранная программа
    dirs.append(package_root / "resources")      # dev-режим

    # Рядом с EXE (если ресурсы вынесены наружу)
    app_dir = get_app_dir()
    dirs.append(app_dir / "resources")
    dirs.append(app_dir)

    # Убираем дубликаты, сохраняя порядок
    seen = set()
    unique = []
    for directory in dirs:
        key = str(directory).lower()
        if key not in seen:
            seen.add(key)
            unique.append(directory)
    return unique


def get_resource_path(relative_path: str) -> str:
    """
    Возвращает абсолютный путь к ресурсу.

    Работает в трёх режимах: запуск скриптом, сборка PyInstaller,
    сборка Nuitka (onefile и standalone). Если файл не найден,
    возвращает путь dev-режима — чтобы сообщение об ошибке было понятным.
    """
    for base in _resource_search_dirs():
        candidate = base / relative_path
        if candidate.exists():
            return str(candidate)

    # Не найдено — отдаём канонический путь для понятной диагностики
    return str(Path(__file__).resolve().parent.parent / "resources" / relative_path)


def get_data_file_path(filename: str) -> str:
    """
    Возвращает путь к рабочему файлу данных рядом с EXE.

    Если файл уже существует рядом с программой — возвращает его путь.
    Если файла нет — копирует стартовый образец из ресурсов сборки.
    При ошибке копирования возвращает путь к образцу.
    """
    import shutil

    app_dir = get_app_dir()
    target = app_dir / filename

    if target.exists():
        return str(target)

    # Файла нет — копируем образец из ресурсов сборки
    source = get_resource_path(filename)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, str(target))
    except OSError:
        pass

    return source


class AppConfig:
    """Загружает и хранит настройки приложения."""

    # Стандартные значения
    DEFAULTS = {
        "window_geometry": {
            "x": 0,
            "y": 0,
            "width": 1915,
            "height": 402,
            "zoomed": False,
        },
        "font_scale_factor": 1.05,  # Коэффициент масштабирования шрифтов
        "preview_show_images": True,  # Показывать подсказки-картинки в окне предпросмотра
    }

    def __init__(self, config_path: Optional[str] = None):
        """Загружает конфигурацию из JSON-файла."""
        if config_path:
            self._config_path = Path(config_path)
        else:
            # Рядом с EXE (или рядом с проектом в dev-режиме)
            self._config_path = get_app_dir() / "settings.json"

        self._data: Dict[str, Any] = self.DEFAULTS.copy()
        self._load()

    def _load(self) -> None:
        """Читает настройки из файла, если он существует."""
        if self._config_path.exists():
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Мержим: сохранённые значения перезаписывают дефолтные
                for key, value in saved.items():
                    if key in self._data and isinstance(self._data[key], dict) and isinstance(value, dict):
                        self._data[key].update(value)
                    else:
                        self._data[key] = value
            except json.JSONDecodeError:
                pass  # Файл поврежден — используем дефолты

    def save(self) -> None:
        """Сохраняет текущие настройки в файл."""
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._config_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default: Any = None) -> Any:
        """Получает значение по ключу."""
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Устанавливает значение и сразу сохраняет."""
        self._data[key] = value
        self.save()

    # --- Удобные свойства ---
    @property
    def templates_path(self) -> str:
        """Путь к рабочему templates.json (рядом с EXE или образец из сборки)."""
        return get_data_file_path("templates.json")

    @property
    def settings_path(self) -> Path:
        """Путь к файлу настроек."""
        return self._config_path

    @property
    def window_geometry(self) -> Dict[str, Any]:
        return self._data.get("window_geometry", {})

    @property
    def font_scale_factor(self) -> float:
        """Коэффициент масштабирования шрифтов."""
        return self._data.get("font_scale_factor", 1.0)


# Экземпляр конфигурации (будет создан один раз при старте)
config = AppConfig()