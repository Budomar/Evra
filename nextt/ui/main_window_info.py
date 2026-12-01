"""
Информационные окна и внешние ссылки для главного окна NexTT.

Вынесено из MainWindow: обработчики меню «Информация», открытие
документов и внешних ресурсов, проверка обновлений по кнопке.

Все функции принимают `app` (экземпляр App) для доступа к root,
font_manager и другим менеджерам.
"""

import os
import subprocess
import platform
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox

from nextt.logger import get_logger
from nextt.config import get_resource_path

logger = get_logger(__name__)


# ======================================================================
# Открытие документов и ссылок
# ======================================================================

def open_file_native(path: str) -> bool:
    """
    Открывает файл средствами ОС (Windows/macOS/Linux).

    Returns:
        True — если удалось, False — если файл не найден или ошибка.
    """
    if not path or not os.path.exists(path):
        return False

    try:
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])
        return True
    except Exception as e:
        logger.error(f"Не удалось открыть файл {path}: {e}")
        return False


# ======================================================================
# Обработчики пунктов меню «Информация»
# ======================================================================

def on_license(app) -> None:
    """Показывает лицензионное соглашение."""
    agreement_text = """ЛИЦЕНЗИОННОЕ СОГЛАШЕНИЕ С КОНЕЧНЫМ ПОЛЬЗОВАТЕЛЕМ (EULA)
НА ИСПОЛЬЗОВАНИЕ ПРОГРАММНОГО ОБЕСПЕЧЕНИЯ "EVRA"

Настоящее Лицензионное соглашение (далее — «Соглашение») регулирует условия использования программного обеспечения «EVRA» (далее — «Программа»).

1. Правообладатель
1.1. Исключительные авторские права на Программу, включая её исходный код, дизайн интерфейса и алгоритмы, принадлежат физическому лицу — Абдуллину Олегу Маратовичу (далее — «Правообладатель»).
1.2. Программа не является собственностью каких-либо сторонних юридических лиц, если иное прямо не указано в отдельном договоре.
1.3. Любое несанкционированное копирование, модификация или распространение Программы запрещено.

2. Предоставление лицензии
2.1. Правообладатель предоставляет Пользователю неисключительное, непередаваемое право использовать Программу на территории всего мира для внутренних целей, включая коммерческое использование в рамках рабочих задач.
2.2. Пользователь вправе устанавливать и использовать Программу на любом количестве компьютеров, в том числе в локальной сети организации.
2.3. Использование Программы разрешено несколькими сотрудниками при условии соблюдения настоящего Соглашения.

3. Ограничения
3.1. Пользователь не имеет права:
- Распространять, продавать, сдавать в аренду или передавать Программу третьим лицам без письменного разрешения Правообладателя;
- Декомпилировать, дизассемблировать, модифицировать или иным образом пытаться извлечь исходный код Программы;
- Удалять или изменять уведомления об авторских правах внутри Программы;
- Использовать Программу для совершения незаконных действий или в целях, противоречащих действующему законодательству.

4. Назначение ПО
4.1. Программное обеспечение предназначено для формирования спецификаций на радиаторы и сопутствующего оборудования, а также для выполнения сопутствующих расчётов.
4.2. Результаты, полученные с использованием ПО, носят оценочный характер и не могут рассматриваться как точные данные без дополнительной проверки.
4.3. Использование ПО не освобождает Пользователя от соблюдения действующих отраслевых стандартов (DIN, ГОСТ), а также территориальных норм и правил.

5. Отказ от гарантий и ответственности
5.1. Программа предоставляется на условиях «КАК ЕСТЬ» (AS IS). Правообладатель не гарантирует, что Программа будет работать непрерывно и без ошибок.
5.2. В максимальной степени, разрешённой законом, Правообладатель не несёт ответственности за любые прямые или косвенные убытки (включая упущенную выгоду), возникшие в результате использования или невозможности использования Программы.
5.3. Пользователь самостоятельно несёт ответственность за:
- корректность подбора оборудования;
- соответствие материалов и компонентов требованиям проекта;
- последствия, вызванные некорректным использованием ПО.

6. Срок действия
6.1. Соглашение вступает в силу с момента начала использования Программы и действует бессрочно до момента нарушения Пользователем его условий.
6.2. Правообладатель оставляет за собой право вносить изменения в номенклатуру оборудования и функционал Программы без дополнительного уведомления Пользователей.

Правообладатель: Абдуллин Олег Маратович
(01.2026)"""

    from nextt.utils.window_manager import get_safe_geometry

    license_window = tk.Toplevel(app.root)
    license_window.title("Лицензионное соглашение")
    license_window.transient(app.root)
    license_window.grab_set()
    license_window.geometry(get_safe_geometry(license_window))

    main_frame = ttk.Frame(license_window)
    main_frame.pack(fill="both", expand=True, padx=15, pady=15)

    text_widget = tk.Text(main_frame, wrap="word", font=("Segoe UI", 10),
                          padx=10, pady=10)
    text_widget.pack(fill="both", expand=True)
    text_widget.insert("1.0", agreement_text)
    text_widget.config(state="disabled")

    scrollbar = ttk.Scrollbar(text_widget, command=text_widget.yview)
    scrollbar.pack(side="right", fill="y")
    text_widget.config(yscrollcommand=scrollbar.set)

    ttk.Button(main_frame, text="Закрыть",
               command=license_window.destroy).pack(pady=(10, 0))


def on_instruction(app) -> None:
    """Открывает файл инструкции PDF."""
    try:
        pdf_path = get_resource_path("Инструкция.pdf")
        if not open_file_native(pdf_path):
            messagebox.showerror(
                "Ошибка",
                "Файл инструкции не найден.\n"
                "Поместите файл 'Инструкция.pdf' рядом с программой."
            )
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось открыть файл инструкции:\n{str(e)}")


def on_power_method(app) -> None:
    """Открывает окно с методикой пересчёта мощностей."""
    from nextt.ui.dialogs.methodology import MethodologyDialog
    dialog = MethodologyDialog(app)
    dialog.show()


def on_price_list(app) -> None:
    """Открывает прайс-лист."""
    try:
        path = get_resource_path("Прайс-лист.xlsx")
        if not open_file_native(path):
            messagebox.showerror("Ошибка", "Файл не найден")
    except Exception as e:
        messagebox.showerror("Ошибка", str(e))


def on_formulyar(app) -> None:
    """Открывает формуляр для регистрации проектов."""
    try:
        path = get_resource_path("Формуляр для регистрации проектов.xlsm")
        if not open_file_native(path):
            messagebox.showerror("Ошибка", "Файл не найден")
    except Exception as e:
        messagebox.showerror("Ошибка", str(e))


def on_catalog(app) -> None:
    """Открывает каталог оборудования на сайте."""
    webbrowser.open("https://evra.su/data/uploads/download/200_Evra_tech_catalogue_mini_02_2026.pdf")


def on_passport(app) -> None:
    """Открывает паспорт на радиатор."""
    webbrowser.open("https://evra.su/data/uploads/download/Radiatoryi_panelnyie_EVRA_proizvodstvo_OOO_EVRA_universalnyiy_tehnicheskiy_pasport_10_Bar_v1_0.pdf")


def on_certificate(app) -> None:
    """Открывает сертификат соответствия."""
    webbrowser.open("https://evra.su/data/uploads/download/Sertifikatyi_Evra_stalnyie_radiatoryi_10_Bar_2026.pdf")


def on_hygienic_certificate(app) -> None:
    """Открывает гигиенический сертификат."""
    webbrowser.open("https://b24.engpx.ru/~IPOCe")


def on_bim_models(app) -> None:
    """Открывает страницу с BIM-моделями."""
    webbrowser.open("https://bimlib.pro/manufacturer/evra/45e44d80-77fc-4ea0-876b-cc19e46965bb")


def on_check_update(app) -> None:
    """Проверяет наличие обновлений по кнопке."""
    from nextt.utils.update_checker import UpdateChecker
    checker = UpdateChecker(app.root, app.font_manager)
    update_data = checker.check_for_updates(show_no_update_message=True)
    if update_data:
        checker.show_update_dialog(update_data)