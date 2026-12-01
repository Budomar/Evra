"""Верхняя панель главного окна (компактная, Orange Primary)."""

from tkinter import ttk
import tkinter as tk

from nextt.logger import get_logger
from nextt.ui import main_window_info
from nextt.events import bus, Events

logger = get_logger(__name__)


def create_top_menu(parent, main_window) -> None:
    app = main_window.app

    top_panel = tk.Frame(parent, bg='#FFF8F2')
    top_panel.pack(fill='x', padx=6, pady=(6, 2))

    left = ttk.Frame(top_panel)
    left.pack(side='left', fill='x', expand=True)

    ttk.Button(left, text='Создать спецификацию', style='Accent.TButton', command=main_window._on_create_spec).pack(side='left', padx=(0, 6))
    ttk.Button(left, text='Загрузить данные', style='Top.TButton', command=main_window._on_load_data).pack(side='left', padx=(0, 6))
    ttk.Button(left, text='Замена секционных', style='Top.TButton', command=main_window._on_section_to_panel).pack(side='left', padx=(0, 6))

    info_btn = ttk.Button(
        left,
        text='Информация',
        style='Top.TButton',
        command=lambda: main_window_info.show_info_dialog(app, main_window.root),
    )
    info_btn.pack(side='left')

    right = tk.Frame(top_panel, bg='#FFF8F2')
    right.pack(side='right')

    # Масштаб
    ttk.Button(right, text='A−', style='Top.TButton', command=main_window._decrease_font_scale, width=3).pack(side='left', padx=(0, 4))

    scale_var = tk.IntVar(value=int(round(app.font_manager.scale * 100)))

    def update_scale_text():
        try:
            scale_btn.configure(text=f"{scale_var.get()}%")
        except tk.TclError:
            pass

    scale_btn = ttk.Menubutton(right, text='100%', style='Top.TMenubutton', width=6)
    scale_menu = tk.Menu(scale_btn, tearoff=0)
    for pct in [80, 90, 100, 110, 120, 130, 140, 150]:
        scale_menu.add_radiobutton(
            label=f"{pct}%",
            variable=scale_var,
            value=pct,
            command=lambda p=pct: _on_scale_selected(main_window, p),
        )
    scale_btn['menu'] = scale_menu
    scale_btn.pack(side='left', padx=(0, 4))
    update_scale_text()

    ttk.Button(right, text='A+', style='Top.TButton', command=main_window._increase_font_scale, width=3).pack(side='left', padx=(0, 6))

    # Лого справа у края
    logo = tk.Label(
        right,
        text='PBO',
        bg='#FFF8F2',
        fg='#0095C8',
        font=('Verdana', 9, 'bold'),
        padx=8,
        pady=2,
        bd=1,
        relief='solid',
        highlightthickness=0,
    )
    logo.pack(side='left')

    def on_font_scale_changed(scale: float, **kwargs):
        try:
            if not scale_btn.winfo_exists():
                return
            scale_var.set(int(round(scale * 100)))
            update_scale_text()
        except Exception:
            pass

    if hasattr(main_window, '_on_font_scale_changed_handler'):
        try:
            bus.unsubscribe(Events.FONT_SCALE_CHANGED, main_window._on_font_scale_changed_handler)
        except Exception:
            pass

    main_window._on_font_scale_changed_handler = on_font_scale_changed
    bus.subscribe(Events.FONT_SCALE_CHANGED, on_font_scale_changed)


def _on_scale_selected(main_window, percent: int) -> None:
    target_scale = percent / 100.0
    app = main_window.app
    fm = app.font_manager

    try:
        # Если менеджер поддерживает точную установку масштаба
        if hasattr(fm, 'set_scale'):
            fm.set_scale(target_scale)
        else:
            while fm.scale < target_scale - 0.001:
                fm.increase()
            while fm.scale > target_scale + 0.001:
                fm.decrease()
    except Exception:
        logger.exception('Ошибка изменения масштаба шрифта')

    from nextt.ui.main_window_fonts import refresh_all_fonts
    refresh_all_fonts(main_window)
