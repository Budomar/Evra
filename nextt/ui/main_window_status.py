"""Статистика по всему заказу; денежный итог через явный адаптер схемы."""
import math
from decimal import Decimal
from nextt.ui.main_window_utils import parse_qty,parse_discount
from nextt.logger import get_logger
logger=get_logger(__name__)


def install(mw):
    if getattr(mw.app,"compact_total_resolver",None) is None:
        from nextt.ui.main_window_totals_adapter import extract_total
        mw.app.compact_total_resolver=extract_total
    mw._status_signature=None
    def poll():
        mw._status_poll_job=None
        if not mw.root.winfo_exists(): return
        # Catch imports and other dialogs that modify entry_values directly.
        signature=(tuple(sorted((repr(k),str(v)) for k,v in mw.app.entry_values.items())),mw.bracket_var.get(),mw.radiator_discount_var.get(),mw.bracket_discount_var.get(),str(mw.app.temperature_graph),getattr(mw.app,"_last_active_scenario",None),getattr(mw.app,"_last_mount_type_from_section",None),bool(getattr(mw.app,"spec_generator",None)))
        if signature!=mw._status_signature:
            mw._status_signature=signature; schedule(mw)
        mw._status_poll_job=mw.root.after(700,poll)
    poll(); schedule(mw)


def dispose(mw):
    for name in ("_status_poll_job","_status_refresh_job"):
        job=getattr(mw,name,None)
        if job:
            try: mw.root.after_cancel(job)
            except Exception: pass
        setattr(mw,name,None)


def schedule(mw):
    old=getattr(mw,"_status_refresh_job",None)
    if old:
        try: mw.root.after_cancel(old)
        except Exception: pass
    mw._status_refresh_job=mw.root.after(160,lambda:refresh(mw))


def request_refresh(mw):
    mw._status_signature=None
    schedule(mw)


def resolve_total(app,spec_data):
    """Read the exact supplied SpecGenerator monetary schema via its adapter."""
    resolver=getattr(app,"compact_total_resolver",None)
    if resolver is None: return None
    value=resolver(spec_data)
    if value is None: return None
    value=Decimal(str(value))
    if not value.is_finite() or value<0: raise ValueError("Некорректная итоговая стоимость")
    return value


def refresh(mw):
    mw._status_refresh_job=None
    if not hasattr(mw,"_status_vars"): return
    from nextt.ui.main_window_matrix import valid_expression
    from nextt.ui.main_window_temperature import current_delta_t
    values=list(mw.app.entry_values.values())
    quantities=[parse_qty(v) for v in values]
    mw._status_vars["positions"].set("Позиций: "+str(sum(q>0 for q in quantities)))
    mw._status_vars["quantity"].set("Шт.: "+str(sum(quantities)))
    delta=current_delta_t(mw)
    valid=math.isfinite(delta) and delta>0
    mw._status_vars["delta"].set(f"Δt: {delta:g} °C" if math.isfinite(delta) else "Δt: —")
    mw._status_total_note="Итог недоступен. Проверьте загрузку каталога и генератора спецификаций."
    total=None
    if not any(quantities): total=Decimal(0)
    elif not valid: mw._status_total_note="Проверьте температурный напор: Δt должен быть положительным."
    elif not all(valid_expression(v) for v in values): mw._status_total_note="Завершите ввод количества, например 2+3."
    elif getattr(mw.app,"compact_total_resolver",None) is not None and hasattr(mw.app,"spec_generator"):
        try:
            bracket=mw.bracket_var.get()
            if getattr(mw.app,"_last_active_scenario",None)=="section_to_panel":
                mount=getattr(mw.app,"_last_mount_type_from_section",None)
                bracket={"напольный":"Напольные кронштейны","без":"Без кронштейнов"}.get(mount,"Настенные кронштейны")
            data=mw.app.spec_generator.prepare_spec_data(entry_values=mw.app.entry_values,bracket_type=bracket,radiator_discount=parse_discount(mw.radiator_discount_var.get()),bracket_discount=parse_discount(mw.bracket_discount_var.get()),delta_t=delta)
            if data is not None and not data.empty: total=resolve_total(mw.app,data)
            mw._status_total_note="Итог рассчитан вашим SpecGenerator с выбранными кронштейнами и скидками." if total is not None else "Адаптер не вернул итоговую стоимость."
        except Exception as exc:
            logger.warning("Итоговая стоимость недоступна: %s",exc)
            mw._status_total_note="Не удалось вычислить итог через адаптер: "+str(exc)
    text="Итого: —" if total is None else "Итого: "+f"{total:,.2f}".replace(","," ").replace(".",",")+" ₽"
    mw._status_vars["total"].set(text)
