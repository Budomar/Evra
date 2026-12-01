"""Матрица радиаторов: компактная, контрастная, с улучшенной навигацией."""

import tkinter as tk
from tkinter import ttk

from nextt.events import bus, Events


def build_matrix(main_window, connection: str, rad_type: str) -> None:
    for w in main_window._matrix_frame.winfo_children():
        w.destroy()

    main_window._cell_entries.clear()
    main_window._col_headers.clear()
    main_window._row_headers.clear()

    main_window._current_connection = connection
    main_window._current_type = rad_type

    data = main_window.app.filter_radiators(connection, rad_type)
    if data.empty:
        ttk.Label(
            main_window._matrix_frame,
            text=f'Нет данных для {connection} / тип {rad_type}',
            font=('Verdana', 10, 'bold'),
        ).pack(pady=30)
        return

    lengths = main_window.LENGTHS
    heights = main_window._get_heights_for_connection_and_type(connection, rad_type)

    holder = tk.Frame(main_window._matrix_frame, bg='#FFFFFF', bd=1, relief='solid')
    holder.pack(fill='both', expand=True)

    canvas = tk.Canvas(holder, bg='#FFFFFF', highlightthickness=0)
    x_scroll = tk.Scrollbar(holder, orient='horizontal', command=canvas.xview)
    y_scroll = tk.Scrollbar(holder, orient='vertical', command=canvas.yview)
    canvas.configure(xscrollcommand=x_scroll.set, yscrollcommand=y_scroll.set)

    canvas.grid(row=0, column=0, sticky='nsew')
    y_scroll.grid(row=0, column=1, sticky='ns')
    x_scroll.grid(row=1, column=0, sticky='ew')
    holder.grid_rowconfigure(0, weight=1)
    holder.grid_columnconfigure(0, weight=1)

    grid = tk.Frame(canvas, bg='#FFFFFF')
    win_id = canvas.create_window((0, 0), window=grid, anchor='nw')

    def _sync_scrollregion(_event=None):
        canvas.configure(scrollregion=canvas.bbox('all'))

    def _resize_inner(_event):
        # Если матрица уже, чем видимая область — растянуть по ширине
        bbox = canvas.bbox('all')
        if not bbox:
            return
        content_w = bbox[2] - bbox[0]
        if content_w < canvas.winfo_width():
            canvas.itemconfigure(win_id, width=canvas.winfo_width())
        else:
            canvas.itemconfigure(win_id, width=content_w)

    grid.bind('<Configure>', _sync_scrollregion)
    canvas.bind('<Configure>', _resize_inner)

    main_window.root.update_idletasks()
    available_width = max(main_window._matrix_frame.winfo_width(), 900)
    num_cols = len(lengths) + 1
    cell_width = max(38, min(64, available_width // num_cols))

    base_cell_height = 22
    cell_height = max(16, int(base_cell_height * main_window.app.font_manager.scale))

    default_font = main_window.app.font_manager.get_default_font()
    heading_font = main_window.app.font_manager.get_heading_font()

    # Заголовок пересечения
    tk.Label(
        grid,
        text='Выс.\Дл.',
        font=heading_font,
        bg='#FFE7D1',
        fg='#57606A',
        relief='solid',
        bd=1,
    ).grid(row=0, column=0, sticky='nsew')

    # Заголовки длин
    for j, length in enumerate(lengths, start=1):
        lbl = tk.Label(
            grid,
            text=str(length),
            font=heading_font,
            bg='#FFE7D1',
            fg='#57606A',
            relief='solid',
            bd=1,
        )
        lbl.grid(row=0, column=j, sticky='nsew')
        main_window._col_headers[j] = lbl

    # Строки высот
    for i, height in enumerate(heights, start=1):
        rh = tk.Label(
            grid,
            text=str(height),
            font=heading_font,
            bg='#FFE7D1',
            fg='#57606A',
            relief='solid',
            bd=1,
        )
        rh.grid(row=i, column=0, sticky='nsew')
        main_window._row_headers[i] = rh

        for j, length in enumerate(lengths, start=1):
            create_matrix_cell_adaptive_with_font(
                main_window, data, length, height, i, j, default_font, grid
            )

    # Геометрия сетки
    grid.columnconfigure(0, minsize=max(42, cell_width), weight=0)
    for c in range(1, len(lengths) + 1):
        grid.columnconfigure(c, minsize=cell_width, weight=1)
    for r in range(0, len(heights) + 1):
        grid.rowconfigure(r, minsize=cell_height)

    if not main_window._first_build_done:
        main_window._first_build_done = True


def create_matrix_cell_adaptive_with_font(main_window, data, length: int,
                                          height: int, row: int, col: int,
                                          font, parent) -> None:
    pattern = f'/{height}/{length}'
    match = data[data['Наименование'].astype(str).str.contains(pattern, na=False, regex=False)]

    if match.empty:
        e = tk.Entry(
            parent,
            width=5,
            justify='center',
            state='disabled',
            disabledbackground='#F4F5F7',
            disabledforeground='#A0A7AE',
            relief='solid',
            bd=1,
            font=font,
        )
        e.grid(row=row, column=col, sticky='nsew')
        return

    product = match.iloc[0]
    art = str(product['Артикул']).strip()
    conn = product.get('Connection', '')
    rt = product.get('RadiatorType', '')
    key = (f"{conn} {rt}", art) if conn and rt else ('', art)

    current_value = str(main_window.app.entry_values.get(key, '')).strip()
    has_any = any(str(v).strip() not in ('', '0') for v in main_window.app.entry_values.values())

    entry = tk.Entry(
        parent,
        width=5,
        justify='center',
        bg='#E6F3FF' if has_any else '#FFFFFF',
        fg='#1F2328',
        relief='solid',
        bd=1,
        highlightthickness=1,
        highlightbackground='#E6EAEF',
        highlightcolor='#0095C8',
        font=font,
        validate='key',
        validatecommand=(main_window.root.register(main_window._validate_input), '%P'),
    )
    if current_value and current_value != '0':
        entry.insert(0, current_value)

    entry.grid(row=row, column=col, sticky='nsew')

    entry.bind('<FocusIn>', lambda e, r=row, c=col: highlight_headers(main_window, r, c))
    entry.bind('<FocusOut>', lambda e, k=key, ent=entry: on_cell_changed(main_window, k, ent))
    entry.bind('<Return>', lambda e, k=key, ent=entry: on_cell_changed(main_window, k, ent))

    entry.bind('<Up>', lambda e, r=row, c=col: navigate_matrix(main_window, e, r, c, 'up'))
    entry.bind('<Down>', lambda e, r=row, c=col: navigate_matrix(main_window, e, r, c, 'down'))
    entry.bind('<Left>', lambda e, r=row, c=col: navigate_matrix(main_window, e, r, c, 'left'))
    entry.bind('<Right>', lambda e, r=row, c=col: navigate_matrix(main_window, e, r, c, 'right'))

    entry.bind('<Enter>', lambda e, p=product: on_show_tooltip(main_window, e, p))
    entry.bind('<Leave>', lambda e: on_hide_tooltip(main_window, e))

    main_window._cell_entries[(row, col)] = entry


def on_show_tooltip(main_window, event, product) -> None:
    if bool(main_window.show_tooltips_var.get()):
        main_window._show_cell_tooltip(event, product)


def on_hide_tooltip(main_window, event=None) -> None:
    main_window._hide_cell_tooltip(event)


def _safe_call(obj, method_names):
    for m in method_names:
        fn = getattr(obj, m, None)
        if callable(fn):
            try:
                fn()
                return True
            except Exception:
                pass
    return False


def on_cell_changed(main_window, key: tuple, entry: tk.Entry) -> None:
    raw = (entry.get() or '').strip()

    if raw == '':
        main_window.app.entry_values.pop(key, None)
    else:
        try:
            qty = int(raw)
            if qty <= 0:
                main_window.app.entry_values.pop(key, None)
                entry.delete(0, tk.END)
            else:
                main_window.app.entry_values[key] = str(qty)
                if str(qty) != raw:
                    entry.delete(0, tk.END)
                    entry.insert(0, str(qty))
        except Exception:
            # Невалидное значение убираем
            main_window.app.entry_values.pop(key, None)
            entry.delete(0, tk.END)

    # Голубая заливка всей активной матрицы при наличии хотя бы одной позиции
    has_any = any(str(v).strip() not in ('', '0') for v in main_window.app.entry_values.values())
    color = '#E6F3FF' if has_any else '#FFFFFF'
    for ent in main_window._cell_entries.values():
        try:
            if ent.winfo_exists() and str(ent['state']) != 'disabled':
                ent.configure(bg=color)
        except Exception:
            pass

    # Статусные значения
    positions = 0
    qty_total = 0
    for v in main_window.app.entry_values.values():
        try:
            iv = int(str(v).strip())
            if iv > 0:
                positions += 1
                qty_total += iv
        except Exception:
            pass

    if hasattr(main_window, '_status_positions_var'):
        main_window._status_positions_var.set(str(positions))
    if hasattr(main_window, '_status_qty_var'):
        main_window._status_qty_var.set(str(qty_total))

    # Пытаемся обновить денежный итог штатными методами приложения
    _safe_call(main_window.app, ['update_total', 'update_sum', 'recalculate_total'])
    _safe_call(main_window, ['_update_total', '_update_sum'])

    bus.emit(Events.MATRIX_CELL_CHANGED, key=key, value=main_window.app.entry_values.get(key, ''))


def highlight_headers(main_window, row: int, col: int) -> None:
    clear_highlights(main_window)
    if col in main_window._col_headers:
        main_window._col_headers[col].configure(bg='#FFD7B3')
    if row in main_window._row_headers:
        main_window._row_headers[row].configure(bg='#FFD7B3')


def clear_highlights(main_window) -> None:
    for h in main_window._col_headers.values():
        h.configure(bg='#FFE7D1')
    for h in main_window._row_headers.values():
        h.configure(bg='#FFE7D1')


def navigate_matrix(main_window, event, current_row: int, current_col: int, direction: str) -> str:
    dr, dc = 0, 0
    if direction == 'up':
        dr = -1
    elif direction == 'down':
        dr = 1
    elif direction == 'left':
        dc = -1
    elif direction == 'right':
        dc = 1
    else:
        return 'break'

    target = (current_row + dr, current_col + dc)
    ent = main_window._cell_entries.get(target)
    if ent is not None:
        try:
            if ent.winfo_exists() and str(ent['state']) != 'disabled':
                ent.focus_set()
                ent.select_range(0, tk.END)
                highlight_headers(main_window, target[0], target[1])
        except Exception:
            pass

    return 'break'
