"""Нижняя панель: управление, скидки, статус, итог, логотип."""

import os
import tkinter as tk
from tkinter import ttk

from nextt.config import get_resource_path


def create_bottom_panel(parent, main_window) -> None:
    app = main_window.app
    default_font = app.font_manager.get_default_font()

    bar = tk.Frame(parent, bg='#FFFFFF', bd=1, relief='solid')
    bar.pack(fill='x', padx=6, pady=(4, 6))

    # Левый блок действий
    left = tk.Frame(bar, bg='#FFFFFF')
    left.pack(side='left', padx=6, pady=4)

    ttk.Button(left, text='Предпросмотр', style='Top.TButton', command=main_window._on_preview).pack(side='left', padx=(0, 6))
    ttk.Button(left, text='Создать спецификацию', style='Accent.TButton', command=main_window._on_create_spec).pack(side='left', padx=(0, 6))

    # Центр: кронштейны и скидки
    center = tk.Frame(bar, bg='#FFFFFF')
    center.pack(side='left', padx=8, pady=4)
    _create_bracket_discount_row(center, main_window, default_font)

    # Правый блок: статус + итог + сброс + логотип
    right = tk.Frame(bar, bg='#FFFFFF')
    right.pack(side='right', padx=6, pady=4)

    main_window._status_positions_var = tk.StringVar(value='0')
    main_window._status_qty_var = tk.StringVar(value='0')
    dt = 70.0
    try:
        dt = float(main_window._current_delta_t())
    except Exception:
        pass
    main_window._status_dt_var = tk.StringVar(value=f'{int(round(dt))}°C')

    def chip(parent, label, var=None, bg='#F7F8FA', fg='#1F2328', width=11):
        box = tk.Frame(parent, bg=bg, bd=1, relief='solid')
        box.pack(side='left', padx=3)
        txt = label if var is None else f"{label}: "
        tk.Label(box, text=txt, bg=bg, fg=fg, font=('Verdana', 8)).pack(side='left', padx=(6, 2), pady=2)
        if var is not None:
            tk.Label(box, textvariable=var, bg=bg, fg=fg, font=('Verdana', 8, 'bold'), width=4, anchor='w').pack(side='left', padx=(0, 6), pady=2)
        return box

    chip(right, 'Позиций', main_window._status_positions_var)
    chip(right, 'Шт.', main_window._status_qty_var)
    chip(right, 'Δt', main_window._status_dt_var, bg='#E6F3FF', fg='#0095C8')

    # Итог
    if not hasattr(main_window, '_sum_var') or main_window._sum_var is None:
        main_window._sum_var = tk.StringVar(value='0 ₽')
    total_box = tk.Frame(right, bg='#FF8E2E', bd=1, relief='solid')
    total_box.pack(side='left', padx=(6, 6))
    tk.Label(total_box, text='Итого: ', bg='#FF8E2E', fg='white', font=('Verdana', 8, 'bold')).pack(side='left', padx=(8, 1), pady=2)
    tk.Label(total_box, textvariable=main_window._sum_var, bg='#FF8E2E', fg='white', font=('Verdana', 8, 'bold')).pack(side='left', padx=(0, 8), pady=2)

    ttk.Button(right, text='Сброс', style='DangerOutline.TButton', command=main_window._on_reset).pack(side='left', padx=(0, 6))

    _create_right_block(right, main_window, default_font)


def _create_bracket_discount_row(parent, main_window, default_font) -> None:
    frame = tk.Frame(parent, bg='#FFFFFF')
    frame.pack(side='left')

    main_window._bracket_title_label = ttk.Label(frame, text='Кронштейны и скидки:', font=default_font)
    main_window._bracket_title_label.pack(side='left', padx=(0, 6))

    options_frame = ttk.Frame(frame)
    options_frame.pack(side='left')

    for text, value in [
        ('Настенные', 'Настенные кронштейны'),
        ('Напольные', 'Напольные кронштейны'),
        ('Без', 'Без кронштейнов'),
    ]:
        ttk.Radiobutton(
            options_frame,
            text=text,
            variable=main_window.bracket_var,
            value=value,
            style='Toolbutton',
        ).pack(side='left', padx=2)

    main_window._radiator_discount_label = ttk.Label(frame, text='Радиаторы, %:', font=default_font)
    main_window._radiator_discount_label.pack(side='left', padx=(8, 2))

    ttk.Entry(
        frame,
        textvariable=main_window.radiator_discount_var,
        width=4,
        validate='key',
        validatecommand=(main_window.root.register(lambda v: _validate_discount(v, main_window)), '%P'),
    ).pack(side='left', padx=(0, 4))

    main_window._bracket_discount_label = ttk.Label(frame, text='Кронштейны, %:', font=default_font)
    main_window._bracket_discount_label.pack(side='left', padx=(4, 2))

    ttk.Entry(
        frame,
        textvariable=main_window.bracket_discount_var,
        width=4,
        validate='key',
        validatecommand=(main_window.root.register(lambda v: _validate_discount(v, main_window)), '%P'),
    ).pack(side='left')


def _validate_discount(value: str, main_window) -> bool:
    from nextt.ui.main_window_utils import validate_number
    return validate_number(value)


def _create_right_block(parent, main_window, default_font) -> None:
    """Логотип PBO у правого края."""
    try:
        logo_path = get_resource_path('PBO3.png')
        if os.path.exists(logo_path):
            main_window._logo_img = tk.PhotoImage(file=logo_path)
            tk.Label(parent, image=main_window._logo_img, bg='#FFFFFF', bd=0).pack(side='right', padx=(2, 0))
            return
    except Exception:
        pass

    tk.Label(
        parent,
        text='PBO',
        bg='#FFFFFF',
        fg='#0095C8',
        font=('Verdana', 9, 'bold'),
        bd=1,
        relief='solid',
        padx=7,
        pady=2,
    ).pack(side='right', padx=(2, 0))
