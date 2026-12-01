"""Панель подключений/типов в формате 2 рядов чипов."""

import tkinter as tk
from tkinter import ttk

from nextt.events import bus, Events


_ALL_TYPES = ['10', '11', '20', '21', '22', '33']


def _chip_style(button: tk.Radiobutton, active: bool, accent: str = '#0095C8') -> None:
    if active:
        button.configure(
            bg='#FFE7D1',
            fg='#1F2328',
            relief='solid',
            bd=1,
            activebackground='#FFD7B3',
            activeforeground='#1F2328',
            highlightthickness=0,
        )
    else:
        button.configure(
            bg='#FFFFFF',
            fg=accent,
            relief='solid',
            bd=1,
            activebackground='#F7F8FA',
            activeforeground=accent,
            highlightthickness=0,
        )


def _create_chip(parent, text, var, value, command, width=11, accent='#0095C8'):
    rb = tk.Radiobutton(
        parent,
        text=text,
        variable=var,
        value=value,
        indicatoron=False,
        command=command,
        width=width,
        padx=6,
        pady=2,
        font=('Verdana', 8, 'bold'),
        cursor='hand2',
        selectcolor='#FFE7D1',
    )
    _chip_style(rb, False, accent=accent)
    return rb


def create_settings_row(parent, main_window) -> None:
    zone = tk.Frame(parent, bg='#FFFFFF', bd=1, relief='solid', highlightthickness=0)
    zone.pack(fill='x', padx=6, pady=(0, 4))

    # ---------------------------
    # Row 1: Подключение
    # ---------------------------
    row1 = tk.Frame(zone, bg='#FFFFFF')
    row1.pack(fill='x', padx=6, pady=(4, 2))

    tk.Label(
        row1,
        text='ПОДКЛЮЧЕНИЕ',
        bg='#FFFFFF',
        fg='#8C959F',
        font=('Verdana', 7, 'bold'),
    ).pack(side='left', padx=(0, 6))

    # Левая (Classic) и правая (Hygiene) группы
    main_window._classic_frame = tk.Frame(row1, bg='#FFFFFF')
    main_window._classic_frame.pack(side='left')

    main_window._hygiene_frame = tk.Frame(row1, bg='#FFFFFF')
    main_window._hygiene_frame.pack(side='left', padx=(8, 0))

    current_conn = 'VK-правое'
    if hasattr(main_window, '_conn_var') and main_window._conn_var is not None:
        try:
            v = main_window._conn_var.get().strip()
            if v:
                current_conn = v
        except Exception:
            pass
    main_window._conn_var = tk.StringVar(value=current_conn)
    main_window._connection_radio_buttons = []

    conn_specs = [
        ('VK-правое', main_window._classic_frame, '#0095C8', '_vk_right_tooltip'),
        ('VK-левое', main_window._classic_frame, '#0095C8', '_vk_left_tooltip'),
        ('K-боковое', main_window._classic_frame, '#0095C8', '_k_side_tooltip'),
        ('HV-правое', main_window._hygiene_frame, '#0095C8', None),
        ('HV-левое', main_window._hygiene_frame, '#0095C8', None),
        ('H-боковое', main_window._hygiene_frame, '#0095C8', None),
    ]

    for text, frame, accent, tip_attr in conn_specs:
        rb = _create_chip(
            frame,
            text=text,
            var=main_window._conn_var,
            value=text,
            command=main_window._on_connection_changed,
            width=11,
            accent=accent,
        )
        rb.pack(side='left', padx=2)
        rb._is_hygiene = text.startswith('HV') or text.startswith('H-')
        main_window._connection_radio_buttons.append(rb)

        if tip_attr:
            tooltip = getattr(main_window, tip_attr, None)
            rb.bind('<Enter>', lambda e, tt=tooltip, w=rb: main_window._show_image_tooltip(tt, w))
            rb.bind('<Leave>', lambda e, tt=tooltip: main_window._hide_image_tooltip(tt))

    # Правая часть 1-й строки
    right_row1 = tk.Frame(row1, bg='#FFFFFF')
    right_row1.pack(side='right')

    tk.Checkbutton(
        right_row1,
        text='Подсказки',
        variable=main_window.show_tooltips_var,
        bg='#FFFFFF',
        fg='#57606A',
        activebackground='#FFFFFF',
        font=('Verdana', 8),
    ).pack(side='left', padx=(0, 10))

    tk.Button(
        right_row1,
        text='Темп. график',
        command=main_window._on_graph_show,
        bg='#FFFFFF',
        fg='#57606A',
        relief='solid',
        bd=1,
        padx=8,
        pady=2,
        font=('Verdana', 8),
        cursor='hand2',
    ).pack(side='left', padx=(0, 6))

    # ---------------------------
    # Row 2: Тип радиатора
    # ---------------------------
    row2 = tk.Frame(zone, bg='#FFFFFF')
    row2.pack(fill='x', padx=6, pady=(2, 5))

    tk.Label(
        row2,
        text='ТИП',
        bg='#FFFFFF',
        fg='#8C959F',
        font=('Verdana', 7, 'bold'),
        width=11,
        anchor='w',
    ).pack(side='left', padx=(0, 6))

    main_window._types_frame = tk.Frame(row2, bg='#FFFFFF')
    main_window._types_frame.pack(side='left')

    current_type = '10'
    if hasattr(main_window, '_type_var') and main_window._type_var is not None:
        try:
            v = main_window._type_var.get().strip()
            if v:
                current_type = v
        except Exception:
            pass
    main_window._type_var = tk.StringVar(value=current_type)
    main_window._type_radio_buttons = {}

    for rt in _ALL_TYPES:
        rb = _create_chip(
            main_window._types_frame,
            text=rt,
            var=main_window._type_var,
            value=rt,
            command=main_window._on_type_changed,
            width=4,
            accent='#1F2328',
        )
        rb.pack(side='left', padx=2)
        main_window._type_radio_buttons[rt] = rb

    update_type_buttons_visibility(main_window)
    update_type_block_highlight(main_window)
    update_connection_block_highlight(main_window)


def update_type_buttons_visibility(main_window) -> None:
    conn = main_window._conn_var.get()
    visible_types = list(_ALL_TYPES)

    # Запоминаем последний выбор по подключению
    if conn not in main_window._last_type_per_connection:
        main_window._last_type_per_connection[conn] = main_window._type_var.get()

    for rt, rb in main_window._type_radio_buttons.items():
        if rt in visible_types:
            if not rb.winfo_ismapped():
                rb.pack(side='left', padx=2)
        else:
            if rb.winfo_ismapped():
                rb.pack_forget()

    current = main_window._type_var.get()
    if current not in visible_types:
        new_type = main_window._last_type_per_connection.get(conn) or visible_types[0]
        if new_type not in visible_types:
            new_type = visible_types[0]
        main_window._type_var.set(new_type)


def update_type_block_highlight(main_window) -> None:
    active_type = main_window._type_var.get()
    for rt, rb in main_window._type_radio_buttons.items():
        _chip_style(rb, active=(rt == active_type), accent='#1F2328')


def update_connection_block_highlight(main_window) -> None:
    conn = main_window._conn_var.get()
    is_classic = conn in ('VK-правое', 'VK-левое', 'K-боковое')

    set_frame_bg_recursive(main_window._classic_frame, '#FFF1E3' if is_classic else '#FFFFFF')
    set_frame_bg_recursive(main_window._hygiene_frame, '#FFF1E3' if not is_classic else '#FFFFFF')

    for rb in main_window._connection_radio_buttons:
        _chip_style(rb, active=(rb.cget('value') == conn), accent='#0095C8')


def set_frame_bg_recursive(widget, color: str) -> None:
    try:
        if not widget.winfo_exists():
            return
    except Exception:
        return

    if isinstance(widget, tk.Frame):
        try:
            widget.configure(bg=color)
        except Exception:
            pass

    try:
        for child in widget.winfo_children():
            set_frame_bg_recursive(child, color)
    except Exception:
        pass


def on_connection_changed(main_window) -> None:
    conn = main_window._conn_var.get()
    update_type_buttons_visibility(main_window)
    update_connection_block_highlight(main_window)
    update_type_block_highlight(main_window)
    main_window._build_matrix(conn, main_window._type_var.get())
    bus.emit(Events.CONNECTION_CHANGED, connection=conn)


def on_type_changed(main_window) -> None:
    conn = main_window._conn_var.get()
    rt = main_window._type_var.get()
    main_window._last_type_per_connection[conn] = rt
    update_type_block_highlight(main_window)
    main_window._build_matrix(conn, rt)
    bus.emit(Events.TYPE_CHANGED, rad_type=rt)
