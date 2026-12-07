"""Tkinter offline UI; no writes to ECU/BCM."""
import csv
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from .core import MODELS,PIDS,DTC_DESCRIPTIONS,Simulator
from .j2534 import registered_drivers,J2534OBD
from .diagnosis import analyze,format_report
from .storage import record_session,get_sessions

class GUI:
    def __init__(self,root):
        self.root=root
        root.title('Chevrolet Diagnostic Pro — OFFLINE v0.3')
        root.geometry('1000x710')
        self.backend=None
        self.active=False
        self.busy=False
        self.q=queue.Queue()
        self.log=[]
        self.last_codes=[]
        self.last_values={}
        self.vin=tk.StringVar(value='')
        self.points=[]
        self.model=tk.StringVar(value='Cobalt')
        self.year=tk.StringVar(value='2020')
        self.mode=tk.StringVar(value='DEMO')
        self.driver=tk.StringVar()
        self.fault=tk.StringVar(value="Yo'q")
        self.load=tk.DoubleVar(value=24)
        self.status=tk.StringVar(value='Tayyor. DEMO yoki J2534 USB ni tanlang.')
        self.build()
        self.refresh()
        self.root.after(100,self.events)
        root.protocol('WM_DELETE_WINDOW',self.close)
    def build(self):
        frame=ttk.Frame(self.root,padding=12)
        frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='CHEVROLET DIAGNOSTIC PRO',font=('Segoe UI',18,'bold')).pack(anchor='w')
        ttk.Label(frame,text='Offline | Read-only OBD-II | ECU yozish va avtozavod faollashtirish YO‘Q').pack(anchor='w',pady=(0,12))
        top=ttk.Frame(frame)
        top.pack(fill='x')
        for label,var,choices,width in [
            ('Model',self.model,MODELS,12),
            ('Yil',self.year,[str(i) for i in range(2013,2027)],7),
            ('Rejim',self.mode,['DEMO','J2534 USB'],12)]:
            ttk.Label(top,text=label).pack(side='left',padx=3)
            ttk.Combobox(top,textvariable=var,values=choices,width=width,state='readonly').pack(side='left',padx=5)
        ttk.Button(top,text='Ulash',command=self.connect).pack(side='left',padx=5)
        ttk.Button(top,text='Uzish',command=self.disconnect).pack(side='left',padx=5)
        ttk.Button(top,text='CSV',command=self.export).pack(side='right')
        drv=ttk.Frame(frame)
        drv.pack(fill='x',pady=8)
        ttk.Label(drv,text='J2534 DLL').pack(side='left')
        self.drivers=ttk.Combobox(drv,textvariable=self.driver,state='readonly',width=73)
        self.drivers.pack(side='left',fill='x',expand=True,padx=8)
        ttk.Button(drv,text='Yangilash',command=self.refresh).pack(side='left')
        tabs=ttk.Notebook(frame)
        tabs.pack(fill='both',expand=True)
        live=ttk.Frame(tabs,padding=10)
        dtc=ttk.Frame(tabs,padding=10)
        auto=ttk.Frame(tabs,padding=10)
        history=ttk.Frame(tabs,padding=10)
        guide=ttk.Frame(tabs,padding=10)
        tabs.add(live,text='Jonli sensorlar')
        tabs.add(dtc,text='DTC xatolar')
        tabs.add(auto,text='Cobalt AutoStart')
        tabs.add(history,text='Jurnal')
        tabs.add(guide,text='Nosozlikni bartaraf etish')
        controls=ttk.Frame(live)
        controls.pack(fill='x')
        ttk.Label(controls,text='Demo yuklama').pack(side='left')
        ttk.Scale(controls,from_=0,to=100,variable=self.load,length=180).pack(side='left',padx=8)
        ttk.Label(controls,text='Demo xato').pack(side='left',padx=12)
        ttk.Combobox(controls,textvariable=self.fault,values=["Yo'q",'P0300','P0171','P0106','P0117'],state='readonly',width=12).pack(side='left')
        self.table=ttk.Treeview(live,columns=('sensor','value','unit'),show='headings')
        for key,label,width in [('sensor','Sensor',260),('value','Qiymat',160),('unit','Birlik',120)]:
            self.table.heading(key,text=label)
            self.table.column(key,width=width)
        self.table.pack(fill='both',expand=True,pady=10)
        for key,(pid,label,unit) in PIDS.items():
            self.table.insert('','end',iid=key,values=(label,'—',unit))
        self.graph=tk.Canvas(live,height=130,bg='#132039')
        self.graph.pack(fill='x')
        ttk.Button(dtc,text='Xatolarni o‘qish (Mode 03)',command=self.read_dtcs).pack(anchor='w',pady=8)
        ttk.Button(dtc,text='Tekshirish yo‘riqnomasi',command=self.troubleshoot).pack(anchor='w')
        self.dtcview=tk.Text(dtc,height=20)
        self.dtcview.pack(fill='both',expand=True)
        note=('Cobalt 2013–2026, avtomat uzatma, zavod kalit pulti.\n\n'
              'MOSLIK HALI TASDIQLANMAGAN.\n\n'
              'BCM part number, kalibrovka va zavod remote-start imkoniyati alohida tekshiriladi.\n'
              'P, kapot, immobilayzer himoyasi avtomobilning zavod tizimida saqlanishi shart.\n\n'
              'Ushbu dasturda faollashtirish, ECU yozish va xavfsizlikni chetlab o‘tish YO‘Q.')
        ttk.Label(auto,text=note,justify='left',wraplength=790).pack(anchor='w',pady=16)
        guidebar=ttk.Frame(guide)
        guidebar.pack(fill='x')
        ttk.Label(guidebar,text='DTC kodi').pack(side='left')
        self.manual_code=tk.StringVar()
        ttk.Entry(guidebar,textvariable=self.manual_code,width=12).pack(side='left',padx=7)
        ttk.Button(guidebar,text='Tahlil',command=self.troubleshoot).pack(side='left')
        ttk.Button(guidebar,text='Servis tashrifini saqlash',command=self.save_visit).pack(side='right')
        vinbar=ttk.Frame(guide)
        vinbar.pack(fill='x',pady=8)
        ttk.Label(vinbar,text='VIN (ixtiyoriy)').pack(side='left')
        ttk.Entry(vinbar,textvariable=self.vin,width=22).pack(side='left',padx=8)
        self.guideview=tk.Text(guide,wrap='word',height=20)
        self.guideview.pack(fill='both',expand=True)
        self.history=tk.Text(history,height=20)
        self.history.pack(fill='both',expand=True)
        ttk.Label(frame,textvariable=self.status,relief='sunken',padding=7).pack(fill='x',pady=5)
    def refresh(self):
        try:
            self.detected=registered_drivers()
            items=[f'{name} | {path}' for name,path in self.detected]
            self.drivers['values']=items
            if items:
                self.driver.set(next((x for x in items if 'scanmatik' in x.lower()),items[0]))
            else:
                self.driver.set('J2534 drayver topilmadi')
        except Exception as exc:
            self.status.set(str(exc))
    def note(self,msg):
        self.status.set(msg)
        self.history.insert('end',f'[{datetime.now().strftime("%H:%M:%S")}] {msg}\n')
        self.history.see('end')
    def connect(self):
        if self.active or self.busy: return
        if self.mode.get()=='DEMO':
            self.backend=Simulator()
            self.active=True
            self.note('DEMO ulandi')
            self.root.after(100,self.tick)
            return
        selected=self.driver.get()
        paths=[path for name,path in getattr(self,'detected',[]) if selected==f'{name} | {path}']
        if not paths:
            messagebox.showerror('J2534','Scanmatik J2534 drayveri topilmadi')
            return
        if 'scanmatik' not in selected.lower():
            messagebox.showwarning('Adapter','Scanmatik drayverini tanlang.')
            return
        self.busy=True
        def job():
            adapter=None
            try:
                adapter=J2534OBD(paths[0])
                result=adapter.connect()
                self.q.put(('connected',(adapter,result)))
            except Exception as exc:
                if adapter:adapter.close()
                self.q.put(('error',str(exc)))
        threading.Thread(target=job,daemon=True).start()
    def disconnect(self):
        self.active=False
        if self.backend and not self.busy:
            try:self.backend.close()
            except Exception:pass
        self.backend=None
        self.note('Ulanish uzildi')
    def tick(self):
        if not self.active or not self.backend:return
        backend=self.backend
        if isinstance(backend,Simulator):
            backend.load=self.load.get()
            backend.set_fault(self.fault.get())
            self.values(backend.read())
            delay=1000
        else:
            delay=2500
            if not self.busy:
                self.busy=True
                def job():
                    try:self.q.put(('data',backend.read()))
                    except Exception as exc:self.q.put(('error',str(exc)))
                threading.Thread(target=job,daemon=True).start()
        self.root.after(delay,self.tick)
    def events(self):
        try:
            while True:
                typ,data=self.q.get_nowait()
                if typ=='connected':
                    self.backend,msg=data
                    self.busy=False
                    self.active=True
                    self.note(msg)
                    self.root.after(200,self.tick)
                elif typ=='data':
                    self.busy=False
                    if self.active:self.values(data)
                elif typ=='dtcs':
                    self.busy=False
                    self.show_dtcs(data)
                elif typ=='error':
                    self.busy=False
                    self.note('Xato: '+data)
                    messagebox.showerror('Diagnostika xatosi',data)
        except queue.Empty:
            pass
        self.root.after(100,self.events)
    def values(self,data):
        for key,(_,label,unit) in PIDS.items():
            val=data.get(key)
            self.table.item(key,values=(label,'—' if val is None else f'{val:.1f}',unit))
        if data.get('rpm') is not None:
            self.points=(self.points+[data['rpm']])[-100:]
        self.graph.delete('all')
        w=max(250,self.graph.winfo_width())
        h=130
        self.graph.create_text(12,10,text='RPM',fill='white',anchor='nw')
        if len(self.points)>1:
            maximum=max(3500,max(self.points)*1.15)
            coords=[]
            for i,v in enumerate(self.points):
                coords.extend([10+i*(w-20)/99,h-12-v/maximum*(h-38)])
            self.graph.create_line(*coords,fill='#4bddab',width=2)
        record={'vaqt':datetime.now().isoformat(timespec='seconds'),
                'model':self.model.get(),'yil':self.year.get(),
                'rejim':self.mode.get(),**data}
        self.log.append(record)
        self.log=self.log[-5000:]
        self.last_values=dict(data)
        self.status.set(f'{self.model.get()} | {self.mode.get()} | RPM: {data.get("rpm")} | Antifriz: {data.get("coolant")} °C')
    def read_dtcs(self):
        if not self.active or not self.backend or self.busy:
            messagebox.showinfo('Ulanish','Avval avtomobil yoki DEMO ni ulang.')
            return
        if isinstance(self.backend,Simulator):
            self.show_dtcs(self.backend.dtcs())
            return
        self.busy=True
        backend=self.backend
        def job():
            try:self.q.put(('dtcs',backend.dtcs()))
            except Exception as exc:self.q.put(('error',str(exc)))
        threading.Thread(target=job,daemon=True).start()
    def show_dtcs(self,codes):
        self.last_codes=list(codes)
        self.dtcview.delete('1.0','end')
        if not codes:
            self.dtcview.insert('end','Xato topilmadi yoki ECU javob qaytarmadi. Barcha bloklar tekshirildi degani emas.')
        for code in codes:
            self.dtcview.insert('end',code+' — '+DTC_DESCRIPTIONS.get(code,'Mahalliy bazada tavsif yo‘q')+'\n\n')
        self.note('DTC o‘qildi: '+(', '.join(codes) if codes else 'natija bo‘sh'))
    def troubleshoot(self):
        custom=self.manual_code.get().upper().strip()
        codes=[custom] if custom else self.last_codes
        if not codes:
            messagebox.showinfo('DTC','Avval xatolarni o‘qing yoki DTC kodini kiriting.')
            return
        reports=analyze(codes,self.last_values,self.model.get(),self.year.get())
        self.guideview.delete('1.0','end')
        self.guideview.insert('end','\\n\\n'+'='*62+'\\n\\n'.join(format_report(r) for r in reports))
        self.note('Offline tekshirish yo‘riqnomasi tayyor: '+', '.join(codes))
    def save_visit(self):
        try:
            db=record_session(self.model.get(),self.year.get(),self.mode.get(),
                              self.last_codes,self.vin.get(),
                              'Read-only diagnostika; yakuniy tashxis ustada')
            self.note('Servis tarixi saqlandi: '+str(db))
            messagebox.showinfo('Saqlandi','Diagnostika tarixi SQLite bazasiga saqlandi.')
        except Exception as exc:
            messagebox.showerror('Saqlash xatosi',str(exc))
    def export(self):
        if not self.log:
            messagebox.showinfo('CSV','Hali yozuv yo‘q')
            return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        with open(path,'w',newline='',encoding='utf-8-sig') as fp:
            writer=csv.DictWriter(fp,fieldnames=['vaqt','model','yil','rejim',*PIDS])
            writer.writeheader()
            writer.writerows(self.log)
        self.note('CSV saqlandi: '+path)
    def close(self):
        self.active=False
        if self.backend and not self.busy:
            try:self.backend.close()
            except Exception:pass
        self.root.destroy()

def main():
    root=tk.Tk()
    GUI(root)
    root.mainloop()
