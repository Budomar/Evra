"""
Скрипт сборки EVRA в EXE.

Режимы:
    • protected   (по умолчанию) — наш пакет nextt компилируется Nuitka
                  в нативный модуль .pyd (машинный код), дальше сборку
                  упаковывает PyInstaller. В EXE нет ни .py, ни .pyc
                  с логикой программы — декомпилировать нечего.
    • pyinstaller (запасной)     — старый способ: код лежит в сборке
                  байткодом и разбирается обратно за минуту.

Запуск:
    python build.py                  # защищённая сборка
    python build.py --pyinstaller    # старый способ

Дополнительно скрипт:
    • не берёт в сборку внутреннюю документацию и временные файлы,
      но сохраняет все рабочие данные (.xlsx, .png, иконки, инструкции).
"""

import ast
import fnmatch
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ============================================================================
# БАЗОВЫЕ ПУТИ
# ============================================================================
base_dir = os.path.dirname(os.path.abspath(__file__))          # корень проекта
resources_dir = os.path.join(base_dir, "resources")            # папка с ресурсами
main_script = os.path.join(base_dir, "nextt", "main.py")       # точка входа
dist_dir = os.path.join(base_dir, "dist")

APP_NAME = "DEMO"                 # ← ИМЯ ВЫХОДНОГО EXE (можно менять)
APP_VERSION = "1.0"
COMPANY_NAME = "EVRA"

# --console: собирать EXE с окном консоли, чтобы видеть трейсбеки.
# Файл получается с именем DEMO_test.exe и итоговый артефакт не трогает.
CONSOLE_MODE = "--console" in sys.argv

# ============================================================================
# ИСКЛЮЧЕНИЯ ИЗ СБОРКИ
# ============================================================================
# Исключается только то, что не является данными программы: внутренняя
# документация по устройству кода, служебные и временные файлы.
# Рабочие данные (Мономатрица.xlsx, Все_категории.xlsx, картинки .png,
# иконки, инструкции) в сборке ОБЯЗАТЕЛЬНЫ — на них работает приложение.
BUNDLE_EXCLUDE_PATTERNS = [
    "*.md",                # ARCHITECTURE.md, README.md
    ".gitignore",
    "~$*",                 # временные lock-файлы открытого Excel
    "*.tmp",
    "*.log",
    "*.py", "*.pyc", "*.pyo",
]


def is_excluded(filename: str) -> bool:
    """True — файл не должен попадать в собранную программу."""
    return any(fnmatch.fnmatch(filename, pattern) for pattern in BUNDLE_EXCLUDE_PATTERNS)


# ============================================================================
# СПИСОК РЕСУРСОВ ДЛЯ СБОРКИ
# ============================================================================
def collect_resource_files() -> list:
    """
    Возвращает список пар (путь_источника, путь_внутри_сборки).
    Структура подпапок сохраняется, исключаемые файлы отбрасываются.
    """
    items = []
    for root, dirs, files in os.walk(resources_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for file in sorted(files):
            if is_excluded(file):
                continue
            src = os.path.join(root, file)
            rel_dir = os.path.relpath(root, resources_dir)
            dst = file if rel_dir == "." else os.path.join(rel_dir, file)
            items.append((src, dst.replace("\\", "/")))
    return items


def list_excluded_files() -> list:
    """Список пропущенных файлов — для отчёта в консоли."""
    skipped = []
    for root, dirs, files in os.walk(resources_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for file in files:
            if is_excluded(file):
                rel = os.path.relpath(os.path.join(root, file), resources_dir)
                skipped.append(rel.replace("\\", "/"))
    return sorted(skipped)


# ============================================================================
# СПИСКИ МОДУЛЕЙ
# ============================================================================
# Сторонние библиотеки, которые нужно явно забрать в сборку
THIRD_PARTY_MODULES = [
    "pandas",
    "openpyxl",
    "tkinter",
    "tkinter.ttk",
    "pyperclip",
    "numpy",
    "xlrd",
    "chardet",
    "fitz",
    "pymupdf",
    "pdfplumber",
    "PIL",
    "PIL.Image",
    "PIL.ImageTk",
]

# Модули приложения (hidden imports для PyInstaller / явные для Nuitka)
APP_MODULES = [
    "nextt",
    "nextt.app",
    "nextt.config",
    "nextt.logger",
    "nextt.events",
    "nextt.core.data_provider",
    "nextt.core.brackets",
    "nextt.core.normalizer",
    "nextt.core.power_recalculator",
    "nextt.core.radiator_selector",           
    "nextt.patterns.template_manager",
    "nextt.parsing.excel_parser",
    "nextt.parsing.pdf_parser",
    "nextt.parsing.column_selector",
    "nextt.parsing.word_parser",
    "nextt.utils.dpi",
    "nextt.utils.window_manager",
    "nextt.utils.font_manager",
    "nextt.utils.update_checker",

    # UI — главное окно и его модули (после рефакторинга)
    "nextt.ui.main_window",
    "nextt.ui.main_window_styles",
    "nextt.ui.main_window_info",
    "nextt.ui.main_window_utils",
    "nextt.ui.main_window_top_menu",
    "nextt.ui.main_window_bottom",
    "nextt.ui.main_window_state",
    "nextt.ui.main_window_fonts",
    "nextt.ui.main_window_temperature",
    "nextt.ui.main_window_settings",
    "nextt.ui.main_window_matrix_tooltip",
    "nextt.ui.main_window_matrix",
    "nextt.ui.main_window_import",
    "nextt.ui.main_window_export",

    # Диалоги
    "nextt.ui.dialogs.correspondence",
    "nextt.ui.dialogs.meteor_selector",
    "nextt.ui.dialogs.preview",
    "nextt.ui.dialogs.page_selector",
    "nextt.ui.dialogs.methodology",
    "nextt.ui.dialogs.power_reference",
    "nextt.ui.dialogs.section_to_panel",        
    "nextt.ui.dialogs.section_to_panel_model",  

    # Экспорт
    "nextt.export.excel_writer",
    "nextt.export.spec_generator",

    # Экспериментальные модули
    "nextt.experimental",
    "nextt.experimental.paste_handler",
    "nextt.experimental.paste_dialog",
    "nextt.experimental.equipment_searcher",
    "nextt.experimental.equipment_dialog",
    "nextt.experimental.equipment_normalizer",
    "nextt.experimental.product_normalizer",
    "nextt.experimental.universal_parser",
    "nextt.experimental.boiler_parser",
]

# ============================================================================
# ИСКЛЮЧАЕМ НЕНУЖНЫЕ БОЛЬШИЕ БИБЛИОТЕКИ (уменьшают размер EXE)
# ============================================================================
excludes = [
    "matplotlib",
    "scipy",
    "pytest",
    "PyQt5",
    "PySide2",
    "wx",
]


# ============================================================================
# АВТОМАТИЧЕСКИЙ СБОР ЗАВИСИМОСТЕЙ ИЗ ИСХОДНИКОВ
# ============================================================================
# Когда наш пакет собран в нативный .pyd, PyInstaller не видит, какие
# модули импортирует наш код, и не берёт их в сборку (вплоть до
# logging.handlers из стандартной библиотеки). Поэтому список зависимостей
# собираем сами — разбором исходников на этапе сборки.
# В EXE исходники при этом не попадают: используется только их AST.

def collect_source_imports() -> list:
    """
    Обходит nextt/**/*.py и собирает все импортируемые модули.

    Возвращает отсортированный список имён модулей, которые реально
    существуют в текущем окружении Python (чтобы не тащить мусор вида
    'logging.handlers.RotatingFileHandler').
    """
    candidates = set()
    package_dir = os.path.join(base_dir, "nextt")

    # Динамические импорты: AST их не видит
    dynamic_re = re.compile(
        r"""(?:__import__|import_module)\s*\(\s*['"]([A-Za-z_][\w.]*)['"]"""
    )

    for root, dirs, files in os.walk(package_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fname in files:
            if not fname.endswith(".py"):
                continue
            path = os.path.join(root, fname)
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    source = handle.read()
                tree = ast.parse(source, filename=path)
            except (SyntaxError, UnicodeDecodeError) as exc:
                print(f"ВНИМАНИЕ: не удалось разобрать {path}: {exc}")
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        candidates.add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    # Относительный импорт — это наш же пакет, пропускаем
                    if node.level and node.level > 0:
                        continue
                    if node.module:
                        candidates.add(node.module)
                        # from tkinter import ttk -> tkinter.ttk
                        for alias in node.names:
                            candidates.add(node.module + "." + alias.name)

            for match in dynamic_re.finditer(source):
                candidates.add(match.group(1))

    # Оставляем только существующие модули, кроме наших собственных
    import importlib.util

    resolved = set()
    for name in candidates:
        top = name.split(".")[0]
        if top in ("nextt", "launcher"):
            continue
        if top in excludes:
            continue
        try:
            if importlib.util.find_spec(name) is not None:
                resolved.add(name)
        except (ImportError, ValueError, AttributeError, TypeError):
            continue

    return sorted(resolved)


# ============================================================================
# БЭКЕНД: КОМПИЛЯЦИЯ НАШЕГО КОДА В NATIVE (.pyd) ЧЕРЕЗ NUITKA
# ============================================================================
# Почему не full-Nuitka:
#   Nuitka standalone компилирует в C ВСЁ, что попадает в сборку, включая
#   сторонние библиотеки. pymupdf/mupdf.py — это 2.7 МБ SWIG-обёртки,
#   из которой Nuitka делает 2.35 млн строк C, и MSVC падает с C1002
#   (нехватка кучи). Плюс ~1300 модулей компилируются около часа.
#   Защищать сторонние библиотеки бессмысленно — они и так открытые.
#   Поэтому компилируется только наш пакет nextt (70 модулей, ~3 минуты),
#   а упаковкой занимается PyInstaller.
# ============================================================================

STAGE_DIR = os.path.join(base_dir, "build_stage")
PYD_DIR = os.path.join(base_dir, "build_pyd")

# Точка входа собранной программы — тонкая обёртка поверх nextt.app.
LAUNCHER_SOURCE = '''\
"""
Точка входа собранной программы EVRA.

Сам код приложения лежит в нативном модуле nextt.*.pyd (Nuitka),
поэтому в EXE нет ни .py, ни .pyc с нашей логикой.
"""

import os
import sys

# Модуль nextt лежит рядом с этим скриптом (в каталоге сборки)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    from nextt.app import App
    app = App()
    app.run()


if __name__ == "__main__":
    main()
'''


def compile_package_with_nuitka() -> str:
    """
    Компилирует пакет nextt в нативный расширение-модуль (.pyd).

    Возвращает путь к созданному .pyd.
    """
    os.makedirs(PYD_DIR, exist_ok=True)

    args = [
        sys.executable, "-m", "nuitka",
        "--module",
        "nextt",
        "--include-package=nextt",
        "--python-flag=no_docstrings",     # докстринги с описанием логики не попадают в код
        "--python-flag=no_asserts",
        "--deployment",
        "--lto=no",
        "--assume-yes-for-downloads",
        "--output-dir=" + PYD_DIR,
        "--remove-output",
    ]

    print("=" * 72)
    print("Шаг 1/2: компиляция пакета nextt в нативный код (Nuitka)")
    print("=" * 72)

    code = subprocess.call(args, cwd=base_dir)
    if code != 0:
        raise SystemExit(f"Компиляция nextt завершилась с ошибкой (код {code})")

    # Имя модуля зависит от версии Python: nextt.cp314-win_amd64.pyd
    import glob
    produced = glob.glob(os.path.join(PYD_DIR, "nextt*.pyd"))
    if not produced:
        raise SystemExit("Nuitka не создал .pyd — проверьте вывод компилятора")

    pyd_path = max(produced, key=os.path.getmtime)
    print(f"Создан нативный модуль: {os.path.basename(pyd_path)} "
          f"({os.path.getsize(pyd_path) // 1024} КБ)")
    return pyd_path


def make_stage(pyd_path: str) -> str:
    """
    Готовит каталог-«затравку» для PyInstaller.

    В нём лежат ТОЛЬКО скомпилированный модуль и точка входа — исходники
    nextt на пути поиска оказаться не должны, иначе PyInstaller снова
    соберёт их как байткод и вся защита теряет смысл.
    """
    if os.path.exists(STAGE_DIR):
        shutil.rmtree(STAGE_DIR)
    os.makedirs(STAGE_DIR)

    shutil.copy2(pyd_path, os.path.join(STAGE_DIR, os.path.basename(pyd_path)))
    with open(os.path.join(STAGE_DIR, "launcher.py"), "w", encoding="utf-8") as handle:
        handle.write(LAUNCHER_SOURCE)

    return STAGE_DIR


# ============================================================================
# БЭКЕНД: Нuitka (.pyd для нашего кода) + PyInstaller (упаковка)
# ============================================================================
def build_protected(resources: list) -> int:
    """
    Защищенная сборка: наш код — машинный (.pyd), упаковка — PyInstaller.

    Внутри EXE нет исходников и байткода модулей nextt.
    """
    from PyInstaller.__main__ import run as pyinstaller_run

    pyd_path = compile_package_with_nuitka()
    stage = make_stage(pyd_path)

    pyd_name = os.path.basename(pyd_path)
    module_name = pyd_name.split(".")[0]

    # --console — диагностическая сборка с окном консоли: видно трейсбеки.
    # Итоговый артефакт при этом не перезаписывается (другое имя файла).
    if CONSOLE_MODE:
        gui_flag = "--console"
        out_name = APP_NAME + "_test"
    else:
        gui_flag = "--windowed"
        out_name = APP_NAME

    args = [
        os.path.join(stage, "launcher.py"),
        f"--name={out_name}",
        "--onefile",
        gui_flag,
        "--clean",
        "--noconfirm",
        "--distpath=" + dist_dir,
        "--workpath=" + os.path.join(base_dir, "build"),
        "--specpath=" + base_dir,
        "--optimize=2",
        "--paths=" + stage,
    ]

    icon_path = os.path.join(resources_dir, "icon.ico")
    if os.path.exists(icon_path):
        args.append("--icon=" + icon_path)

    # Нативный модуль нашего кода
    args.append(f"--add-binary={pyd_path}{os.pathsep}.")

    # Рабочие данные программы.
    # ВАЖНО: у PyInstaller вторая часть --add-data трактуется как КАТАЛОГ
    # назначения, а не как имя файла. Если передать имя файла, PyInstaller
    # создаст папку с таким именем внутри архива, и приложение получит
    # PermissionError, пытаясь открыть её как документ.
    for src, dst in resources:
        dest_dir = os.path.dirname(dst) or "."
        args.append(f"--add-data={src}{os.pathsep}{dest_dir}")

    templates_file = os.path.join(base_dir, "templates.json")
    if os.path.exists(templates_file):
        args.append(f"--add-data={templates_file}{os.pathsep}.")
    else:
        print("ВНИМАНИЕ: templates.json не найден, будет создан при первом запуске")

    # Сторонние библиотеки (явный список + всё найденное разбором исходников).
    # Это критично: наш пакет скрыт от анализа (--exclude-module=nextt),
    # поэтому PyInstaller не видит НИ ОДНОГО импорта из нашего кода —
    # включая стандартную библиотеку (logging.handlers, ctypes, ssl, …).
    source_imports = collect_source_imports()
    print(f"Найдено импортов в исходниках nextt: {len(source_imports)}")

    needed = sorted(set(source_imports) | set(THIRD_PARTY_MODULES))
    for mod in needed:
        args.append(f"--hidden-import={mod}")

    # Наш пакет собирается ИЗ .pyd, а не из исходников.
    # Явно запрещаем анализ исходного каталога nextt.
    args.append(f"--exclude-module={module_name}")
    # .pyd уже содержит все подмодули, отдельно их тащить не нужно
    for mod in APP_MODULES:
        if mod != "nextt":
            args.append(f"--exclude-module={mod}")

    for mod in excludes:
        args.append(f"--exclude-module={mod}")

    print("=" * 72)
    print("Шаг 2/2: упаковка через PyInstaller")
    print("Внутри EXE: нативный nextt.*.pyd + рабочие данные, без .py/.pyc нашего кода")
    print("=" * 72)

    pyinstaller_run(args)
    return 0


# ============================================================================
# БЭКЕНД: PYINSTALLER (запасной, без компиляции — код остаётся байткодом)
# ============================================================================
def build_with_pyinstaller(resources: list) -> int:
    """Сборка через PyInstaller. Код в файле остаётся байткодом."""
    from PyInstaller.__main__ import run as pyinstaller_run

    args = [
        main_script,
        f"--name={APP_NAME}",
        "--onefile",
        "--windowed",
        "--clean",
        "--noconfirm",
        "--distpath=" + dist_dir,
        "--optimize=2",           # без докстрингов в байткоде
    ]

    icon_path = os.path.join(resources_dir, "icon.ico")
    if os.path.exists(icon_path):
        args.append("--icon=" + icon_path)

    for src, dst in resources:
        dest_dir = os.path.dirname(dst) or "."
        args.append(f"--add-data={src}{os.pathsep}{dest_dir}")

    templates_file = os.path.join(base_dir, "templates.json")
    if os.path.exists(templates_file):
        args.append(f"--add-data={templates_file}{os.pathsep}.")

    for mod in APP_MODULES + THIRD_PARTY_MODULES:
        args.append(f"--hidden-import={mod}")

    for mod in excludes:
        args.append(f"--exclude-module={mod}")

    print("=" * 72)
    print("Сборка через PyInstaller (код остаётся байткодом — менее стойко)")
    print("=" * 72)

    pyinstaller_run(args)
    return 0


# ============================================================================
# ЗАПУСК СБОРКИ
# ============================================================================
def choose_backend() -> str:
    """Бэкенд из аргументов командной строки или переменной окружения."""
    if "--pyinstaller" in sys.argv:
        return "pyinstaller"
    return os.environ.get("EVRA_BUILD_BACKEND", "protected").strip().lower()


def main() -> int:
    backend = choose_backend()
    resources = collect_resource_files()
    skipped = list_excluded_files()

    print("=" * 72)
    print(f"Сборка EVRA {APP_VERSION} | режим: {backend}")
    print("=" * 72)
    print(f"Главный скрипт    : {main_script}")
    print(f"Ресурсов в сборке : {len(resources)}")
    if skipped:
        print(f"Исключено как документация/мусор: {len(skipped)}")
        for name in skipped:
            print(f"   - {name}")
    print("=" * 72)

    os.makedirs(dist_dir, exist_ok=True)

    if backend == "pyinstaller":
        return build_with_pyinstaller(resources)

    code = build_protected(resources)

    if code == 0:
        exe_path = os.path.join(dist_dir, APP_NAME + ".exe")
        print("\n" + "=" * 72)
        if os.path.exists(exe_path):
            print(f"Готово: {exe_path} ({os.path.getsize(exe_path) // 1024 // 1024} МБ)")
        else:
            print(f"Сборка завершилась, но {exe_path} не найден — проверьте вывод выше")
        print("=" * 72)
    else:
        print(f"\nСборка завершилась с ошибкой (код {code}).")
    return code


if __name__ == "__main__":
    sys.exit(main())