import tkinter.font as tkfont
from tkinter import ttk

from nextt.logger import get_logger

logger = get_logger(__name__)


def setup_styles(font_manager) -> None:
    """Настраивает стили главного окна в теме Orange Primary."""
    style = ttk.Style()
    style.theme_use('clam')

    # Бренд-палитра EVRA
    BG_MAIN = '#FFF8F2'
    BG_PANEL = '#FFFFFF'
    BG_HEADER = '#FFE7D1'
    BG_HEADER_ACTIVE = '#FFD7B3'
    FG_MAIN = '#1F2328'
    FG_MUTED = '#6A737D'
    ACCENT_ORANGE = '#FF8E2E'
    ACCENT_ORANGE_HOVER = '#E57B1E'
    ACCENT_BLUE = '#0095C8'
    BORDER = '#E9DCCF'

    default_font = font_manager.get_default_font()
    heading_font = font_manager.get_heading_font()
    bold_font = font_manager.get_bold_font()

    # База
    style.configure('.', background=BG_MAIN, foreground=FG_MAIN)
    style.configure('TFrame', background=BG_MAIN)
    style.configure('TLabel', background=BG_MAIN, foreground=FG_MAIN, font=default_font)
    style.configure('TEntry', font=default_font, fieldbackground=BG_PANEL, foreground=FG_MAIN)
    style.configure('TCheckbutton', background=BG_MAIN, foreground=FG_MAIN, font=default_font)

    # Радиокнопки (совместимость со старым кодом)
    font_obj = tkfont.Font(font=default_font)
    row_height = font_obj.metrics('linespace') * 2 + 8

    style.configure('TRadiobutton', background=BG_MAIN, foreground=FG_MAIN, font=bold_font, height=row_height)
    style.configure('Green.TRadiobutton', background=BG_MAIN, foreground=ACCENT_BLUE, font=bold_font, height=row_height)
    style.configure('Active.TRadiobutton', background=BG_HEADER, foreground=FG_MAIN, font=bold_font, height=row_height)
    style.configure('Active.Green.TRadiobutton', background=BG_HEADER, foreground=ACCENT_BLUE, font=bold_font, height=row_height)

    style.configure('Type.TRadiobutton', background=BG_MAIN, foreground=FG_MAIN, font=bold_font, height=row_height)
    style.configure('Active.Type.TRadiobutton', background=BG_HEADER_ACTIVE, foreground=FG_MAIN, font=bold_font, height=row_height)

    # Кнопки
    style.configure('TButton',
                    font=default_font,
                    padding=(10, 5),
                    background=BG_HEADER,
                    foreground=FG_MAIN,
                    bordercolor=BORDER,
                    relief='flat')
    style.map('TButton',
              background=[('active', '#FFE0C2')],
              foreground=[('disabled', FG_MUTED)])

    style.configure('Top.TButton',
                    font=default_font,
                    padding=(10, 5),
                    background=BG_PANEL,
                    foreground=FG_MAIN,
                    bordercolor=BORDER,
                    relief='flat')
    style.map('Top.TButton', background=[('active', '#FDF1E6')])

    style.configure('Accent.TButton',
                    font=bold_font,
                    padding=(11, 5),
                    background=ACCENT_ORANGE,
                    foreground='white',
                    bordercolor=ACCENT_ORANGE,
                    relief='flat')
    style.map('Accent.TButton', background=[('active', ACCENT_ORANGE_HOVER)])

    style.configure('DangerOutline.TButton',
                    font=default_font,
                    padding=(10, 5),
                    background=BG_PANEL,
                    foreground='#B42318',
                    bordercolor='#F0B5AE',
                    relief='solid')
    style.map('DangerOutline.TButton', background=[('active', '#FFF0EE')])

    style.configure('Top.TMenubutton',
                    font=default_font,
                    padding=(10, 5),
                    background=BG_PANEL,
                    foreground=FG_MAIN,
                    bordercolor=BORDER,
                    relief='flat')
    style.map('Top.TMenubutton', background=[('active', '#FDF1E6')])

    style.configure('TCombobox', font=default_font, fieldbackground=BG_PANEL)

    # Toolbutton (для переключателей кронштейнов)
    style.configure('Toolbutton',
                    font=default_font,
                    padding=(7, 3),
                    background=BG_PANEL,
                    foreground=FG_MAIN,
                    bordercolor=BORDER,
                    relief='solid')
    style.map('Toolbutton',
              background=[('selected', ACCENT_ORANGE), ('active', '#FFE7D1')],
              foreground=[('selected', 'white')])

    style.configure('Active.Toolbutton',
                    font=default_font,
                    padding=(7, 3),
                    background=ACCENT_ORANGE,
                    foreground='white',
                    bordercolor=ACCENT_ORANGE,
                    relief='solid')
    style.map('Active.Toolbutton',
              background=[('selected', ACCENT_ORANGE), ('active', ACCENT_ORANGE_HOVER)],
              foreground=[('selected', 'white')])

    # Treeview
    style.configure('Treeview',
                    font=default_font,
                    rowheight=font_obj.metrics('linespace') + 8,
                    background=BG_PANEL,
                    fieldbackground=BG_PANEL)
    style.configure('Treeview.Heading',
                    font=heading_font,
                    background=BG_HEADER,
                    foreground=FG_MAIN)
    style.map('Treeview.Heading', background=[('active', '#FFD9BA')])

    logger.debug('ttk-стили Orange Primary применены')
