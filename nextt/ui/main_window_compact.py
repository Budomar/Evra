"""Компактный интерфейс NexTT. PBO — только изображение логотипа, не меню."""
import math
import re
import tkinter as tk
import tkinter.font as tf
from tkinter import ttk, messagebox
from pathlib import Path
from nextt.events import bus, Events
from nextt.logger import get_logger
from nextt.ui.main_window_totals_adapter import calculate

log = get_logger(__name__)
BG='#FFFFFF'; WHITE='#FFFFFF'; BORDER='#CFD8E3'; LINE='#DBE4EC'; BLUE='#0095C8'; BLUE_DARK='#084F85'; TEXT='#273543'; MUTED='#56616E'; HEADER='#FFF4EA'; ORANGE='#FF8E2E'; ORANGE_DARK='#DE7010'
HEAD_HI='#FFDDBF'; CELL_BORDER='#C4D4E1'; FILL='#e6f3ff'; FILL_BORDER='#8DBDE3'; NA_BG='#EEF1F4'; NA_FG='#A3ADB8'; CHIP_BG='#FFFFFF'; DANGER='#C62828'
CONNS=('VK-правое','VK-левое','K-боковое','HV-правое','HV-левое','H-боковое')
TYPES=('10','11','20','21','22','30','33')
ALLOWED={'VK-левое':('10','11','30','33'),'HV-левое':('10','30'),'HV-правое':('10','20','30'),'H-боковое':('10','20','30')}

def valid_qty(value):
    return not value.strip() or bool(re.fullmatch(r'[0-9]+(?:\+[0-9]+)*',value.strip()))

class Chip(tk.Canvas):
    def __init__(self,parent,text,command,font):
        self.label=text; self.command=command; self.active=False; self.enabled=True; self.hover=False; self.fnt=font
        f=tf.Font(font=font); self.ww=f.measure(text)+22; self.hh=f.metrics('linespace')+8
        super().__init__(parent,width=self.ww,height=self.hh,bg=WHITE,bd=0,highlightthickness=0,takefocus=True,cursor='hand2')
        self.bind('<Button-1>',self.invoke);self.bind('<space>',self.invoke);self.bind('<Return>',self.invoke)
        self.bind('<Enter>',lambda e:self._hover(True));self.bind('<Leave>',lambda e:self._hover(False));self.draw()
    def _hover(self,value):
        self.hover=value;self.draw()
    def invoke(self,event=None):
        if self.enabled:self.command()
        return 'break'
    def draw(self):
        self.delete('all');w=self.ww-2;h=self.hh-2;r=h/2
        if self.active:fill,outline,fg=ORANGE,ORANGE,TEXT
        elif not self.enabled:fill,outline,fg='#F7F8FA','#DDE2E7','#B9C1CA'
        else:fill,outline,fg=('#FFF3E6' if self.hover else CHIP_BG),(ORANGE if self.hover else BORDER),TEXT
        self.configure(cursor='hand2' if self.enabled else 'arrow')
        self.create_polygon(1+r,1,w-r,1,w,1,w,h,w-r,h,1+r,h,1,h,1,1,smooth=True,fill=fill,outline=outline,width=1)
        self.create_text(self.ww/2,self.hh/2,text=self.label,font=self.fnt,fill=fg)

class RoundedButton(tk.Canvas):
    """Rounded, keyboard accessible button without native platform bevels."""
    def __init__(self,parent,text,command,font,primary=False,padx=9):
        self.text=text;self.command=command;self.fnt=font;self.primary=primary;self.pad=padx
        self.face=ORANGE if primary else WHITE;self.ink=TEXT;self.over=False
        super().__init__(parent,bg=parent.cget('bg'),highlightthickness=0,bd=0,takefocus=True,cursor='hand2')
        self.bind('<ButtonRelease-1>',self._click)
        self.bind('<space>',self.invoke);self.bind('<Return>',self.invoke)
        self.bind('<Enter>',lambda e:self.hover(True));self.bind('<Leave>',lambda e:self.hover(False))
        self.bind('<FocusIn>',lambda e:self.draw());self.bind('<FocusOut>',lambda e:self.draw())
        self.draw()
    def _click(self,event):
        if 0<=event.x<self.winfo_width() and 0<=event.y<self.winfo_height():self.invoke()
        return 'break'
    def hover(self,value):self.over=value;self.draw()
    def invoke(self,event=None):
        if self.command:self.command()
        return 'break'
    def configure(self,cnf=None,**kw):
        if isinstance(cnf,dict):kw={**cnf,**kw};cnf=None
        for name,attr in [('text','text'),('font','fnt'),('fg','ink'),('foreground','ink')]:
            if name in kw:setattr(self,attr,kw.pop(name))
        result=super().configure(cnf,**kw)
        if hasattr(self,'text'):self.draw()
        return result
    config=configure
    def cget(self,key):
        if key=='text':return self.text
        if key=='font':return self.fnt
        if key in ('fg','foreground'):return self.ink
        return super().cget(key)
    def draw(self):
        f=tf.Font(font=self.fnt);w=f.measure(self.text)+self.pad*2+2;h=f.metrics('linespace')+9
        super().configure(width=w,height=h)
        self.delete('all');r=7
        fill=(ORANGE_DARK if self.primary else '#FFF3E6') if self.over else self.face
        edge=ORANGE_DARK if self.focus_get() is self else (ORANGE if self.primary or self.over else BORDER)
        self.create_polygon(r,1,w-r,1,w-1,1,w-1,r,w-1,h-r,w-1,h-1,w-r,h-1,r,h-1,1,h-1,1,h-r,1,r,1,1,smooth=True,fill=fill,outline=edge)
        self.create_text(w/2,h/2,text=self.text,font=self.fnt,fill=self.ink)

class CompactUI:
    def __init__(self,mw):
        self.mw=mw;self.root=mw.root;self.app=mw.app;self.pending=None;self.popup=None;self.frame=None;self.traces=[]
        self.error='';self.last_total=None
        mw._conn_var=tk.StringVar(self.root,value='VK-правое');mw._type_var=tk.StringVar(self.root,value='10')
        for attr,key,default in [('_graph_supply_var','supply',95),('_graph_return_var','return',85),('_graph_room_var','room',20)]:
            setattr(mw,attr,tk.StringVar(self.root,value=str(self.app.temperature_graph.get(key,default))))
        for var in [mw.bracket_var,mw.radiator_discount_var,mw.bracket_discount_var,mw.project_var,mw._graph_supply_var,mw._graph_return_var,mw._graph_room_var]:
            self.traces.append((var,var.trace_add('write',lambda *a:self.graph_changed())))
        self.root.bind('<Button-1>',self.outside,add='+');self.root.bind('<Escape>',lambda e:self.close_popup(),add='+')
        self.root.minsize(720,230)
    def font(self,size=9,bold=False):
        fm=self.app.font_manager
        try:return fm.get_bold_font(size) if bold else fm.get_font(size)
        except Exception:return ('Verdana',max(6,int(size*fm.scale)),'bold' if bold else 'normal')
    def heading_font(self):
        try:return self.app.font_manager.get_heading_font()
        except Exception:return self.font(10,True)
    def cell_font_normal(self):
        try:return self.app.font_manager.get_default_font()
        except Exception:return self.font(9)
    def button(self,parent,text,command,primary=False):
        return RoundedButton(parent,text,command,self.font(8,primary),primary)
    def label(self,parent,text,**kwargs):
        return tk.Label(parent,text=text,bg=WHITE,fg=MUTED,font=self.font(8),**kwargs)
    def close_popup(self):
        if self.popup is not None:
            try:self.popup.destroy()
            except tk.TclError:pass
        self.popup=None
    def outside(self,event):
        if self.popup is not None:
            try:
                if event.widget.winfo_toplevel()!=self.popup and event.widget not in self.setting_buttons:self.close_popup()
            except tk.TclError:self.popup=None
    def build(self):
        self.close_popup();self.ensure_tooltips()
        self.cell_leave()
        # Drop references before destroying widgets: focus/leave callbacks can run
        # while the previous matrix is being torn down during scale changes.
        self.mw._cell_entries.clear()
        self.mw._row_headers.clear()
        self.mw._col_headers.clear()
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None
        if self.frame is not None and self.frame.winfo_exists():self.frame.destroy()
        m=self.mw;self.frame=tk.Frame(self.root,bg=WHITE);self.frame.pack(fill='both',expand=True)
        self.top=tk.Frame(self.frame,bg='#F9FBFD');self.top.pack(fill='x')
        self.row1=tk.Frame(self.top,bg=WHITE);self.row1.pack(fill='x',padx=8,pady=(6,2))
        self.label(self.row1,'Подключение',width=13,anchor='w').pack(side='left')
        self.conn_buttons={}
        for conn in CONNS:
            btn=Chip(self.row1,conn,lambda c=conn:self.select(c,None),self.font(8))
            btn.pack(side='left',padx=(0,5));self.conn_buttons[conn]=btn
            btn.bind('<Enter>',lambda e,c=conn,w=btn:self.conn_enter(c,w),add='+')
            btn.bind('<Leave>',lambda e:self.conn_leave(),add='+')
        self.menu_btn=self.button(self.row1,'Меню ▾',self.show_menu);self.menu_btn.pack(side='right')
        self.tooltips_check=tk.Checkbutton(self.row1,text='Подсказки',variable=m.show_tooltips_var,bg=WHITE,fg=TEXT,
            activebackground=WHITE,selectcolor=WHITE,font=self.font(8),bd=0,highlightthickness=0,cursor='hand2')
        self.tooltips_check.pack(side='right',padx=10)
        self.row2=tk.Frame(self.top,bg=WHITE);self.row2.pack(fill='x',padx=8,pady=(2,6))
        self.types_frame=tk.Frame(self.row2,bg=WHITE);self.types_frame.pack(side='left')
        self.label(self.types_frame,'Тип',width=13,anchor='w').pack(side='left');self.type_buttons={}
        for typ in TYPES:
            btn=Chip(self.types_frame,typ,lambda t=typ:self.select(None,t),self.font(8))
            btn.pack(side='left',padx=(0,5));self.type_buttons[typ]=btn
        self.settings=tk.Frame(self.top,bg=WHITE)
        self.temp_btn=self.button(self.settings,'Δt',lambda:self.open_popup('temp',self.temp_btn));self.temp_btn.pack(side='left',padx=(0,5))
        self.bracket_btn=self.button(self.settings,'Кроншт.',lambda:self.open_popup('bracket',self.bracket_btn));self.bracket_btn.pack(side='left',padx=(0,5))
        self.project_btn=self.button(self.settings,'Проект',lambda:self.open_popup('project',self.project_btn));self.project_btn.pack(side='left',padx=(0,5))
        self.button(self.settings,'−',m._decrease_font_scale).pack(side='left')
        self.scale=self.label(self.settings,f'{self.app.font_manager.scale:.0%}');self.scale.pack(side='left',padx=5)
        self.button(self.settings,'+',m._increase_font_scale).pack(side='left',padx=(0,6))
        self.logo=tk.Label(self.settings,bg=WHITE,bd=0,takefocus=False)
        path=Path(__file__).parent/'assets'/'PBO3.png'
        try:
            self.logo_img=tk.PhotoImage(master=self.root,file=str(path))
            factor=max(1,math.ceil(self.logo_img.height()/25));self.logo_img=self.logo_img.subsample(factor,factor)
            self.logo.configure(image=self.logo_img)
        except tk.TclError:self.logo.configure(text='PBO',fg=TEXT,font=self.font(11,True))
        self.logo.pack(side='right')
        self.setting_buttons=[self.temp_btn,self.bracket_btn,self.project_btn]
        self._setting_host=None
        def reflow(event=None):
            if not self.frame.winfo_exists():return
            need=self.types_frame.winfo_reqwidth()+self.settings.winfo_reqwidth()+22
            host=self.row2 if self.frame.winfo_width()>=need else self.top
            if self._setting_host is host:return
            self.settings.pack_forget();self._setting_host=host
            if host is self.row2:self.settings.pack(in_=host,side='right')
            else:self.settings.pack(in_=host,fill='x',padx=8,pady=(0,5))
        self.frame.bind('<Configure>',reflow,add='+');self.root.after_idle(reflow)
        tk.Frame(self.top,bg=LINE,height=1).pack(side='bottom',fill='x')
        bottom=tk.Frame(self.frame,bg='#FAFCFE');bottom.pack(side='bottom',fill='x');self.bottom=bottom
        tk.Frame(bottom,bg=LINE,height=1).pack(side='top',fill='x')
        self.preview_btn=self.button(bottom,'Предпросмотр',m._on_preview);self.preview_btn.pack(side='left',padx=(8,5),pady=4)
        self.create_btn=self.button(bottom,'Создать спецификацию',m._on_create_spec,True);self.create_btn.pack(side='left',padx=(0,8),pady=4)
        self.button(bottom,'Сброс',self.reset).pack(side='right',padx=(5,8),pady=4)
        self.total_label=tk.Label(bottom,text='Итого: —',bg=BLUE,fg=WHITE,font=self.font(8,True),padx=9,pady=4)
        self.total_label.pack(side='right',padx=(5,0))
        self.count_label=tk.Label(bottom,bg=WHITE,fg=TEXT,font=self.font(8),padx=8,pady=3,highlightthickness=1,highlightbackground=BORDER)
        self.count_label.pack(side='left',padx=(0,5))
        self.delta_label=tk.Label(bottom,bg=WHITE,fg=TEXT,font=self.font(8),padx=8,pady=3,highlightthickness=1,highlightbackground=BORDER)
        self.delta_label.pack(side='left')
        wrap=tk.Frame(self.frame,bg=WHITE);wrap.pack(fill='both',expand=True,padx=8,pady=6)
        self.canvas=tk.Canvas(wrap,bg=WHITE,highlightthickness=1,highlightbackground=LINE,bd=0)
        self.canvas.grid(row=0,column=0,sticky='nsew');wrap.rowconfigure(0,weight=1);wrap.columnconfigure(0,weight=1)
        self.xbar=ttk.Scrollbar(wrap,orient='horizontal',command=self.canvas.xview);self.xbar.grid(row=1,column=0,sticky='ew')
        self.ybar=ttk.Scrollbar(wrap,orient='vertical',command=self.canvas.yview);self.ybar.grid(row=0,column=1,sticky='ns')
        self.canvas.configure(xscrollcommand=self.xbar.set,yscrollcommand=self.ybar.set)
        m._matrix_frame=tk.Frame(self.canvas,bg=LINE);self.window_id=self.canvas.create_window(0,0,window=m._matrix_frame,anchor='nw')
        self.canvas.bind('<Configure>',self.fit)
        self.matrix(m._conn_var.get(),m._type_var.get());self.graph_changed()
    def fit(self,event=None):
        if not getattr(self,'canvas',None) or not self.canvas.winfo_exists():return
        f=self.mw._matrix_frame;f.update_idletasks();w=max(f.winfo_reqwidth(),self.canvas.winfo_width()-2);h=f.winfo_reqheight()
        self.canvas.itemconfigure(self.window_id,width=w,height=h);self.canvas.configure(scrollregion=(0,0,w,h))
        if f.winfo_reqwidth()<=self.canvas.winfo_width():self.xbar.grid_remove()
        else:self.xbar.grid()
        if f.winfo_reqheight()<=self.canvas.winfo_height():self.ybar.grid_remove()
        else:self.ybar.grid()
    def select(self,conn,typ):
        m=self.mw;old=m._conn_var.get()
        if conn:
            m._last_type_per_connection[old]=m._type_var.get();m._conn_var.set(conn)
            allowed=ALLOWED.get(conn,TYPES);saved=m._last_type_per_connection.get(conn,'10');m._type_var.set(saved if saved in allowed else allowed[0])
        if typ and typ in ALLOWED.get(m._conn_var.get(),TYPES):m._type_var.set(typ)
        m._last_type_per_connection[m._conn_var.get()]=m._type_var.get()
        bus.emit(Events.CONNECTION_CHANGED,connection=m._conn_var.get());bus.emit(Events.TYPE_CHANGED,rad_type=m._type_var.get())
        self.matrix(m._conn_var.get(),m._type_var.get())
    def paint(self):
        m=self.mw
        for c,b in self.conn_buttons.items():b.active=c==m._conn_var.get();b.draw()
        for t,b in self.type_buttons.items():b.enabled=t in ALLOWED.get(m._conn_var.get(),TYPES);b.active=t==m._type_var.get();b.draw()
    def matrix(self,connection,typ):
        self.cell_leave()
        m=self.mw;m._current_connection=connection;m._current_type=typ
        for widget in m._matrix_frame.winfo_children():widget.destroy()
        m._cell_entries.clear();m._col_headers.clear();m._row_headers.clear();self.cell_vars=[]
        self.entry_vars={}
        frame=m._matrix_frame
        self.cell_font=self.cell_font_normal();self.cell_font_bold=self.font(9,True)
        vfun=getattr(m,'_validate_input',None) or valid_qty
        if getattr(self,'_validator_name',None):
            self.root.deletecommand(self._validator_name)
        self._validator_name=self.root.register(lambda P:bool(vfun(P)))
        self.vcmd=(self._validator_name,'%P')
        # A previously displayed sixth row must not leave a blank row behind.
        for row in range(7):frame.rowconfigure(row,weight=0,minsize=0)
        self.row_height=max(round(22*self.app.font_manager.scale),tf.Font(font=self.cell_font).metrics('linespace')+4)
        frame.rowconfigure(0,weight=0,minsize=self.row_height)
        data=self.app.filter_radiators(connection,typ);frame=m._matrix_frame;heights=m._get_heights_for_connection_and_type(connection,typ)
        for j,L in enumerate([None]+m.LENGTHS):
            label=tk.Label(frame,text='В / Д' if L is None else str(L),bg=HEADER,fg=TEXT,font=self.heading_font(),padx=1,pady=0)
            label.grid(row=0,column=j,sticky='nsew',padx=(0,1),pady=(0,1));frame.columnconfigure(j,weight=1 if j else 0,minsize=35 if j else 42)
            if j:m._col_headers[j]=label
        for i,H in enumerate(heights,1):
            frame.rowconfigure(i,weight=0,minsize=self.row_height)
            head=tk.Label(frame,text=H,bg=HEADER,fg=TEXT,font=self.heading_font());head.grid(row=i,column=0,sticky='nsew',padx=(0,1),pady=(0,1));m._row_headers[i]=head
            for j,L in enumerate(m.LENGTHS,1):
                product=None
                if not data.empty:
                    if 'Height' in data.columns and 'Length' in data.columns:
                        import pandas as pd
                        matched=data[(pd.to_numeric(data['Height'],errors='coerce')==H)&(pd.to_numeric(data['Length'],errors='coerce')==L)]
                    else:matched=data[data['Наименование'].astype(str).str.contains(f'/{H}/{L}',regex=False,na=False)]
                    if not matched.empty:product=matched.iloc[0]
                if product is None:
                    tk.Label(frame,text='—',bg=NA_BG,fg=NA_FG,font=self.cell_font).grid(row=i,column=j,sticky='nsew',padx=(0,1),pady=(0,1));continue
                art=str(product['Артикул']).strip();c=str(product.get('Connection',connection));t=str(product.get('RadiatorType',typ));key=(f'{c} {t}',art)
                var=tk.StringVar(self.root,value=self.app.entry_values.get(key,''));self.cell_vars.append(var)
                ent=tk.Entry(frame,textvariable=var,width=3,justify='center',relief='flat',bd=0,font=self.cell_font,bg=WHITE,fg=TEXT,
                    highlightthickness=1,highlightbackground=CELL_BORDER,highlightcolor=BLUE,insertbackground=TEXT,cursor='xterm',
                    validate='key',validatecommand=self.vcmd)
                ent.grid(row=i,column=j,sticky='nsew',padx=(0,1),pady=(0,1));m._cell_entries[i,j]=ent;self.entry_vars[i,j]=var
                def change(*args,k=key,v=var,e=ent,row=i):
                    value=v.get().strip()
                    if value:self.app.entry_values[k]=value
                    else:self.app.entry_values.pop(k,None)
                    self.refresh_matrix_colors()
                    self.schedule()
                var.trace_add('write',change)
                ent.bind('<FocusIn>',lambda e,r=i,c=j:self.highlight(r,c))
                ent.bind('<FocusOut>',lambda e:self.highlight(0,0))
                ent.bind('<Button-1>',lambda e:e.widget.focus_set(),add='+')
                ent.bind('<Enter>',lambda e,p=product,r=i,c=j:self.cell_enter(e,p,r,c),add='+')
                ent.bind('<Leave>',lambda e:self.cell_leave(),add='+')
                for direction in ['Up','Down','Left','Right']:
                    ent.bind('<'+direction+'>',lambda e,r=i,c=j,d=direction:self.navigate(r,c,d))
        self.refresh_matrix_colors();self.paint();self.root.after_idle(self.fit);self.schedule()
    def refresh_matrix_colors(self):
        """Общая голубая заливка для ВСЕХ матриц, если заполнена хотя бы одна ячейка."""
        has_data=any(value is not None and str(value).strip() for value in self.app.entry_values.values())
        background=FILL if has_data else WHITE
        for entry in self.mw._cell_entries.values():
            if not entry.winfo_exists():continue
            value=entry.get().strip();invalid=not valid_qty(value)
            entry.configure(bg=background,fg=BLUE_DARK if value else TEXT,font=self.cell_font_bold if value else self.cell_font,
                highlightbackground=DANGER if invalid else (FILL_BORDER if has_data else CELL_BORDER),
                highlightcolor=DANGER if invalid else BLUE)
        self.has_matrix_data=bool(has_data)
    # ---------------- подсказки ----------------
    def ensure_tooltips(self):
        m=self.mw
        if getattr(m,'_tooltips_ready',False):return
        m._tooltips_ready=True
        try:m._create_image_tooltips()
        except Exception:log.exception('Ошибка _create_image_tooltips')
        m.show_tooltips_var.trace_add('write',lambda *a:(None if m.show_tooltips_var.get() else (self.cell_leave(),self.conn_leave())))
    def conn_enter(self,conn,widget):
        if not self.mw.show_tooltips_var.get():return
        attr={'VK-правое':'_vk_right_tooltip','VK-левое':'_vk_left_tooltip','K-боковое':'_k_side_tooltip'}.get(conn)
        tip=getattr(self.mw,attr,None) if attr else None
        if tip is not None:
            try:self.mw._show_image_tooltip(tip,widget);tip.lift()
            except tk.TclError:pass
    def conn_leave(self):
        for attr in ('_vk_right_tooltip','_vk_left_tooltip','_k_side_tooltip'):
            try:self.mw._hide_image_tooltip(getattr(self.mw,attr,None))
            except (tk.TclError,AttributeError):pass
    def cell_enter(self,event,product,r,c):
        self.highlight(r,c)
        if not self.mw.show_tooltips_var.get():return
        m=self.mw
        # Окно подсказки строит сам show_cell_tooltip (_build_tooltip_widgets, поля _tip_*).
        # Окно старого формата без _tip_name уничтожаем, чтобы оно пересоздалось.
        tw=getattr(m,'_tooltip_window',None)
        if tw is not None and not hasattr(m,'_tip_name'):
            try:tw.destroy()
            except tk.TclError:pass
            m._tooltip_window=None
        try:m._show_cell_tooltip(event,product)
        except Exception:
            if not getattr(m,'_tip_err_logged',False):
                m._tip_err_logged=True
                log.exception('Ошибка оригинальной подсказки ячейки')
    def cell_leave(self):
        try:self.mw._hide_cell_tooltip()
        except Exception:pass
        focus=self.root.focus_get()
        for pos,e in self.mw._cell_entries.items():
            if e is focus:self.highlight(*pos);return
        self.highlight(0,0)

    def highlight(self,r,c):
        for row,label in list(self.mw._row_headers.items()):
            if label.winfo_exists():label.configure(bg=HEAD_HI if row==r else HEADER)
        for col,label in list(self.mw._col_headers.items()):
            if label.winfo_exists():label.configure(bg=HEAD_HI if col==c else HEADER)
    def navigate(self,r,c,d):
        dr,dc={'Up':(-1,0),'Down':(1,0),'Left':(0,-1),'Right':(0,1)}[d]
        for _ in range(28):
            r+=dr;c+=dc
            if r<1 or c<1 or r>6 or c>27:break
            ent=self.mw._cell_entries.get((r,c))
            if ent:
                ent.focus_set();ent.selection_range(0,'end');self.root.update_idletasks()
                self.canvas.xview_moveto(max(0,(ent.winfo_x()-self.canvas.winfo_width()/2)/max(1,self.mw._matrix_frame.winfo_width())))
                self.canvas.yview_moveto(max(0,(ent.winfo_y()-self.canvas.winfo_height()/2)/max(1,self.mw._matrix_frame.winfo_height())));break
        return 'break'
    def delta(self):
        try:
            values=[float(getattr(self.mw,n).get().replace(',','.')) for n in ['_graph_supply_var','_graph_return_var','_graph_room_var']]
            if not all(math.isfinite(v) for v in values):return 0.0
            from nextt.core.power_recalculator import PowerRecalculator
            return PowerRecalculator.delta_t_from(*values)
        except (ValueError,TypeError,OverflowError):return 0.0
    def graph_changed(self):
        m=self.mw;dt=self.delta()
        if dt>0:
            self.app.temperature_graph.update(dict(zip(['supply','return','room'],[float(v.get().replace(',','.')) for v in [m._graph_supply_var,m._graph_return_var,m._graph_room_var]])))
        if self.frame is not None and self.frame.winfo_exists():
            self.temp_btn.configure(text='Δt  '+ '/'.join(v.get() or '—' for v in [m._graph_supply_var,m._graph_return_var,m._graph_room_var])+' ▾',fg=TEXT if dt>0 else DANGER)
            names={'Настенные кронштейны':'Наст.','Напольные кронштейны':'Нап.','Без кронштейнов':'Без'}
            self.bracket_btn.configure(text=f"Кроншт. {names.get(m.bracket_var.get(),'—')} · {m.radiator_discount_var.get()}%/{m.bracket_discount_var.get()}% ▾")
            project=m.project_var.get();self.project_btn.configure(text='Проект: '+((project[:14]+'…') if len(project)>14 else project or '—')+' ▾')
        self.schedule()
    def reset_graph(self):
        for n,value in [('_graph_supply_var','95'),('_graph_return_var','85'),('_graph_room_var','20')]:getattr(self.mw,n).set(value)
    def schedule(self):
        if self.pending is not None:
            try:self.root.after_cancel(self.pending)
            except tk.TclError:pass
        self.pending=self.root.after(300,self.status)
    def status(self):
        self.pending=None
        if self.frame is None or not self.frame.winfo_exists():return
        self.refresh_matrix_colors()
        values=[str(v).strip() for v in self.app.entry_values.values() if str(v).strip()];positions=0;qty=0;bad=False
        for v in values:
            if not valid_qty(v):bad=True;continue
            q=sum(int(x) for x in v.split('+'))
            if q>0:positions+=1;qty+=q
        dt=self.delta();self.count_label.configure(text=f'Позиций: {positions}  ·  Шт.: {qty}')
        self.delta_label.configure(text=f'Δt: {dt:g} °C',fg=TEXT if dt>0 else DANGER)
        self.error=''
        if bad or dt<=0:
            self.total_label.configure(text='Итого: —',bg=DANGER);return
        try:
            total=calculate(self.mw);self.last_total=total
            self.total_label.configure(text='Итого: '+f'{total:,.2f}'.replace(',',' ').replace('.',',')+' ₽',bg=BLUE)
        except Exception as exc:
            self.error=str(exc);log.warning('Итог не рассчитан: %s',exc);self.total_label.configure(text='Итого: —',bg=DANGER)
    def validate(self):
        if any(not valid_qty(str(v)) for v in self.app.entry_values.values()):
            messagebox.showwarning('Количество','Введите целое количество или сумму, например 1+2.',parent=self.root);return False
        if self.delta()<=0:
            messagebox.showwarning('Температурный график','Проверьте температуры: значения должны быть числами, Δt должен быть больше нуля.',parent=self.root);return False
        return True
    def reset(self):
        self.close_popup();self.mw._on_reset();self.schedule()
    def open_popup(self,kind,anchor):
        self.close_popup();win=tk.Toplevel(self.root);self.popup=win;win.transient(self.root);win.resizable(False,False);win.configure(bg=BORDER)
        win.title({'temp':'Температурный график','bracket':'Кронштейны и скидки','project':'Проект'}[kind])
        try:win.attributes('-toolwindow',True)
        except tk.TclError:pass
        win.protocol('WM_DELETE_WINDOW',self.close_popup)
        inner=tk.Frame(win,bg=WHITE,padx=12,pady=10);inner.pack(padx=1,pady=1)
        self.label(inner,{'temp':'ТЕМПЕРАТУРНЫЙ ГРАФИК','bracket':'КРОНШТЕЙНЫ И СКИДКИ','project':'ПРОЕКТ'}[kind]).pack(anchor='w',pady=(0,7))
        m=self.mw
        def field(label,var):
            row=tk.Frame(inner,bg=WHITE);row.pack(fill='x',pady=3);self.label(row,label).pack(side='left',padx=(0,12));e=tk.Entry(row,textvariable=var,width=9,font=self.font(9),relief='solid',bd=1,bg=WHITE,fg=TEXT,insertbackground=TEXT);e.pack(side='right');return e
        if kind=='temp':
            for label,var in [('Подача',m._graph_supply_var),('Обратка',m._graph_return_var),('Помещение',m._graph_room_var)]:field(label,var)
            self.button(inner,'95 / 85 / 20',self.reset_graph).pack(fill='x',pady=5)
            self.button(inner,'Пересчёт мощностей',m._on_graph_show).pack(fill='x')
        elif kind=='bracket':
            for name in ['Настенные кронштейны','Напольные кронштейны','Без кронштейнов']:
                tk.Radiobutton(inner,text=name,variable=m.bracket_var,value=name,bg=WHITE,font=self.font(9),anchor='w',selectcolor=WHITE).pack(fill='x')
            field('Радиаторы, %',m.radiator_discount_var);field('Кронштейны, %',m.bracket_discount_var)
        else:
            e=tk.Entry(inner,textvariable=m.project_var,width=34,font=self.font(9));e.pack(fill='x');m._project_entry=e;e.focus_set()
        self.button(inner,'Закрыть',self.close_popup).pack(anchor='e',pady=(7,0))
        win.update_idletasks();x=min(anchor.winfo_rootx(),self.root.winfo_screenwidth()-win.winfo_reqwidth()-8);y=anchor.winfo_rooty()+anchor.winfo_height()+3
        if y+win.winfo_reqheight()>self.root.winfo_screenheight():y=max(0,anchor.winfo_rooty()-win.winfo_reqheight())
        win.geometry(f'+{max(0,x)}+{max(0,y)}');win.bind('<Escape>',lambda e:self.close_popup());win.lift();win.focus_force()
        if kind=='project':m._project_entry.focus_set();m._project_entry.icursor('end')
    def show_menu(self):
        self.close_popup();m=self.mw;menu=tk.Menu(self.root,tearoff=False,font=self.font(9))
        menu.add_command(label='Загрузить данные…',command=m._on_load_data)
        menu.add_command(label='Замена секционных…',command=m._on_section_to_panel)
        menu.add_command(label='Таблица соответствия…',command=m._on_edit_correspondence)
        try:
            from nextt.experimental.paste_handler import EXPERIMENTAL_ENABLED
            if EXPERIMENTAL_ENABLED:menu.add_command(label='Вставить из буфера',command=m._on_paste_experimental)
        except ImportError:pass
        menu.add_checkbutton(label='Подсказки',variable=m.show_tooltips_var)
        info=tk.Menu(menu,tearoff=False)
        from nextt.ui import main_window_info
        for label,name in [('Инструкция','on_instruction'),('Прайс-лист','on_price_list'),('Методика пересчёта','on_power_method'),('Лицензия','on_license')]:
            fn=getattr(main_window_info,name,None)
            if fn:info.add_command(label=label,command=lambda f=fn:f(self.app))
        menu.add_cascade(label='Информация',menu=info);self.menu=menu
        try:menu.tk_popup(self.menu_btn.winfo_rootx(),self.menu_btn.winfo_rooty()+self.menu_btn.winfo_height())
        finally:menu.grab_release()
