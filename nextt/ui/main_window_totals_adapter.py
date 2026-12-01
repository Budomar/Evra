"""Итоги строго по строкам действующего генератора спецификации."""
from decimal import Decimal
import math
from nextt.ui.main_window_utils import parse_discount

def calculate(main_window):
    app = main_window.app
    dt = main_window._current_delta_t()
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError('Некорректный температурный график')
    bracket = main_window.bracket_var.get()
    if getattr(app, '_last_active_scenario', None) == 'section_to_panel':
        bracket = {'напольный':'Напольные кронштейны','без':'Без кронштейнов'}.get(getattr(app,'_last_mount_type_from_section',None),'Настенные кронштейны')
    df = app.spec_generator.prepare_spec_data(entry_values=dict(app.entry_values),bracket_type=bracket,
        radiator_discount=parse_discount(main_window.radiator_discount_var.get()),
        bracket_discount=parse_discount(main_window.bracket_discount_var.get()),delta_t=dt)
    if df is None or df.empty:
        return Decimal('0.00')
    total = Decimal('0')
    for value in df['Сумма, руб (с НДС)']:
        amount = Decimal(str(value))
        if not amount.is_finite():
            raise ValueError('Некорректная стоимость в спецификации')
        total += amount
    return total.quantize(Decimal('0.01'))
