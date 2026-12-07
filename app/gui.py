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
from .advanced import scan_blocks,snapshot,compare_snapshots,summarize_series,system_capabilities
from .selftest import check_environment
from .customers import add_visit,list_visits
from .software_diagnostics import inspect_software
from .software_repair import create_repair_plan, check_oem_handoff, format_repair_plan
from .vin_gui import VinWorkflowMixin
from .technician import format_workflow,guidance_text,connection_help
from .ui_theme import DesktopTheme, NAVIGATION
from .ui_scroll import ScrollablePage
import json

class GUI(VinWorkflowMixin):
    def __init__(self,root):
        self.root=root
        root.title('Chevrolet Diagnostic Pro — Usta rejimi — OFFLINE v0.9')
        root.minsize(1020,700)
        root.geometry('1280x840')
        self.theme=DesktopTheme(root)
        self.theme_button_text=tk.StringVar(value='Kunduzgi ko‘rinish')
        self.car_summary=tk.StringVar(value='Cobalt / 2020')
        self.connection_summary=tk.StringVar(value='Ulanmagan')
        self.codes_summary=tk.StringVar(value='Hali o‘qilmadi')
        self.backend=None
        self.active=False
        self.busy=False
        self.q=queue.Queue()
        self.log=[]
        self.last_codes=[]
        self.last_values={}
        self.vin=tk.StringVar(value='')
        self.customer=tk.StringVar(value='')
        self.phone=tk.StringVar(value='')
        self.plate=tk.StringVar(value='')
        self.mileage=tk.StringVar(value='')
        self.points=[]
        self.before_snapshot=None
        self.after_snapshot=None
        self.last_identity={}
        self.repair_plan=None
        self.handoff=None
        self.codes_read=False
        self.compared=False
        self.series=[]
        self.plot_x=tk.StringVar(value='rpm')
        self.plot_y=tk.StringVar(value='coolant')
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
        shell=ttk.Frame(self.root,style='Shell.TFrame')
        shell.pack(fill='both',expand=True)
        self.sidebar=ttk.Frame(shell,style='Sidebar.TFrame',width=215)
        self.sidebar.pack(side='left',fill='y')
        self.sidebar.pack_propagate(False)
        frame=ttk.Frame(shell,style='Shell.TFrame',padding=(16,12))
        frame.pack(side='left',fill='both',expand=True)
        header=ttk.Frame(frame,style='Header.TFrame',padding=(15,9))
        header.pack(fill='x',pady=(0,10))
        identity=ttk.Frame(header,style='Header.TFrame')
        identity.pack(side='left',fill='x',expand=True)
        ttk.Label(identity,text='CHEVROLET DIAGNOSTIC PRO',
                  style='HeaderTitle.TLabel').pack(anchor='w')
        ttk.Label(identity,text='USTA BOSHQARUV PANELI  /  OFFLINE  /  FAQAT O‘QISH',
                  style='HeaderHint.TLabel').pack(anchor='w')
        ttk.Button(header,textvariable=self.theme_button_text,
                   command=self.toggle_theme).pack(side='right',padx=3,pady=6)
        top=ttk.Frame(frame,style='Panel.TFrame',padding=(11,10))
        top.pack(fill='x')
        for label,var,choices,width in [
            ('Model',self.model,MODELS,12),
            ('Yil',self.year,[str(i) for i in range(2013,2027)],7),
            ('Rejim',self.mode,['DEMO','J2534 USB'],12)]:
            ttk.Label(top,text=label,style='HeaderHint.TLabel').pack(side='left',padx=3)
            ttk.Combobox(top,textvariable=var,values=choices,width=width,state='readonly').pack(side='left',padx=5)
        ttk.Button(top,text='Ulash',style='Primary.TButton',command=self.connect).pack(side='left',padx=5)
        ttk.Button(top,text='Uzish',command=self.disconnect).pack(side='left',padx=5)
        ttk.Button(top,text='CSV',command=self.export).pack(side='right')
        drv=ttk.Frame(frame,padding=(8,5))
        drv.pack(fill='x',pady=(3,6))
        ttk.Label(drv,text='J2534 drayver',style='Subtle.TLabel').pack(side='left')
        self.drivers=ttk.Combobox(drv,textvariable=self.driver,state='readonly',width=60)
        self.drivers.pack(side='left',fill='x',expand=True,padx=8)
        ttk.Button(drv,text='Yangilash',command=self.refresh).pack(side='left')
        tabs=ttk.Notebook(frame,style='Sidebar.TNotebook')
        tabs.pack(fill='both',expand=True)
        live=ttk.Frame(tabs,padding=10)
        dtc=ttk.Frame(tabs,padding=10)
        auto=ttk.Frame(tabs,padding=10)
        history=ttk.Frame(tabs,padding=10)
        guide=ttk.Frame(tabs,padding=10)
        home=ttk.Frame(tabs,padding=12)
        tabs.add(home,text='USTA REJIMI')
        tabs.add(live,text='Jonli sensorlar')
        tabs.add(dtc,text='DTC xatolar')
        tabs.add(auto,text='Cobalt AutoStart')
        tabs.add(history,text='Jurnal')
        tabs.add(guide,text='Nosozlikni bartaraf etish')
        advanced=ttk.Frame(tabs,padding=10)
        tabs.add(advanced,text='Kengaytirilgan tekshiruv')
        repairpage=ttk.Frame(tabs)
        tabs.add(repairpage,text='Dasturiy ta’mir')
        self.repair_tab=repairpage
        self.repair_scroller=ScrollablePage(repairpage)
        self.repair_scroller.pack(fill='both',expand=True)
        repair=self.repair_scroller.inner
        self.tabs=tabs
        self.home_tab=home
        ttk.Label(home,text='Diagnostika boshqaruv paneli',
                  style='PageTitle.TLabel').pack(anchor='w',pady=(2,10))
        ttk.Label(home,text='Model va yilni yuqoridan tanlang. DEMO — o‘rganish uchun; J2534 USB — haqiqiy adapter.',
                  wraplength=850).pack(anchor='w')
        stats=ttk.Frame(home)
        stats.pack(fill='x',pady=(12,5))
        for idx,(name,value) in enumerate((
            ('AVTOMOBIL',self.car_summary),
            ('ULANISH',self.connection_summary),
            ('DTC HOLATI',self.codes_summary))):
            card=ttk.Frame(stats,style='Card.TFrame',padding=(14,10))
            card.grid(row=0,column=idx,sticky='nsew',padx=(0,8))
            stats.columnconfigure(idx,weight=1)
            ttk.Label(card,text=name,style='CardTitle.TLabel').pack(anchor='w')
            ttk.Label(card,textvariable=value,style='CardValue.TLabel').pack(anchor='w',pady=(4,0))
        actions=ttk.Frame(home)
        actions.pack(fill='x',pady=(8,8))
        items=[
            ("01  Avtomobilni ulash",self.connect),
            ("02  Xato kodlarini o‘qish",self.read_dtcs),
            ("03  Nosozlik sababini ko‘rish",self.mechanic_guidance),
            ("04  Ta’mirdan avval saqlash",lambda:self.capture('before')),
            ("05  Ta’mirdan keyin saqlash",lambda:self.capture('after')),
            ("06  Natijalarni solishtirish",self.mechanic_compare),
            ("VIN / ECU dasturiy ta’mir rejasi",self.open_repair)]
        for i,(label,command) in enumerate(items):
            ttk.Button(actions,text=label,command=command,
                       style='Primary.TButton' if i==0 else 'TButton').grid(
                row=i//2,column=i%2,sticky='ew',padx=(0,8),pady=3)
        actions.columnconfigure(0,weight=1)
        actions.columnconfigure(1,weight=1)
        self.homeview=tk.Text(home,wrap='word',font=('Segoe UI',10),height=8)
        self.homeview.pack(fill='both',expand=True)
        ttk.Button(home,text='Ulanish muammosini tekshirish',command=self.mechanic_connection_help).pack(anchor='e',pady=5)
        self.update_home()
        for page,title,subtitle in (
            (live,'Jonli sensorlar','RPM, harorat, MAP va boshqa parametrlarni kuzatish'),
            (dtc,'Xato kodlari (DTC)','Saqlangan kodlarni o‘qing va sababini tekshiring'),
            (history,'Mijozlar va servis tarixi','Avtomobil tashriflari va bajarilgan ishlar'),
            (guide,'Nosozlik sabablarini tekshirish','Offline qoidalar va bosqichma-bosqich yordam'),
            (advanced,'Kengaytirilgan diagnostika','Standart OBD, Freeze Frame va taqqoslash'),
        ):
            ttk.Label(page,text=title,style='PageTitle.TLabel').pack(
                anchor='w',pady=(1,3))
            ttk.Label(page,text=subtitle,style='Subtle.TLabel').pack(
                anchor='w',pady=(0,10))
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
        selectors=ttk.Frame(live)
        selectors.pack(fill='x')
        ttk.Label(selectors,text='Grafik 1').pack(side='left')
        ttk.Combobox(selectors,textvariable=self.plot_x,values=list(PIDS),width=12,state='readonly').pack(side='left',padx=5)
        ttk.Label(selectors,text='Grafik 2').pack(side='left')
        ttk.Combobox(selectors,textvariable=self.plot_y,values=list(PIDS),width=12,state='readonly').pack(side='left',padx=5)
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
        buttons=ttk.Frame(advanced)
        buttons.pack(fill='x',pady=(2,10))
        extra_actions=[
            ('Bloklar holati',self.scan_all),
            ('Adapter sinovi',self.self_check),
            ('Ta’mirdan avval',lambda:self.capture('before')),
            ('Ta’mirdan keyin',lambda:self.capture('after')),
            ('Solishtirish',self.compare),
            ('Freeze Frame / DTC',self.freeze_status),
            ('VIN / Calibration',self.read_identity),
            ('Dasturiy xato tahlili',self.software_check)]
        for i,(caption,callback) in enumerate(extra_actions):
            ttk.Button(buttons,text=caption,command=callback).grid(
                row=i//4,column=i%4,sticky='ew',padx=3,pady=3)
        for i in range(4):
            buttons.columnconfigure(i,weight=1)
        self.advancedview=tk.Text(advanced,wrap='word',height=25)
        self.advancedview.pack(fill='both',expand=True,pady=8)
        # Technician-directed software repair workflow. NO ECU writes.
        ttk.Label(repair,text="DASTURIY NOSOZLIKNI TUZATISH REJASI",
                  font=("Segoe UI",15,"bold")).pack(anchor="w",pady=(0,6))
        ttk.Label(repair,text="Bu bo‘lim xatoni tekshirish, OEM mosligini baholash va "
                  "ta’mirdan keyin qayta diagnostika qilish uchun. ECUga yozish YO‘Q.",
                  wraplength=850).pack(anchor="w",pady=(0,9))
        self.repair_module=tk.StringVar(value="ECM")
        self.repair_codes=tk.StringVar()
        self.repair_part=tk.StringVar()
        self.repair_cal=tk.StringVar()
        self.repair_oem_vin=tk.StringVar()
        self.repair_oem_ref=tk.StringVar()
        self.repair_note=tk.StringVar()
        self.repair_obd_vin=tk.StringVar()
        self.repair_target_cal=tk.StringVar()
        self.repair_authorized=tk.BooleanVar(value=False)
        self.vin_job=None
        inputs=ttk.Frame(repair)
        inputs.pack(fill="x",pady=2)
        for i,(label,var,width,values) in enumerate((
             ("Blok",self.repair_module,9,("ECM","TCM","BCM","ABS","SRS")),
             ("DTC kodlari",self.repair_codes,17,None),
             ("ECU raqami",self.repair_part,18,None),
             ("Kalibrovka ID",self.repair_cal,18,None))):
            cell=ttk.Frame(inputs)
            cell.grid(row=0,column=i,sticky="ew",padx=4)
            ttk.Label(cell,text=label).pack(anchor="w")
            if values:
                ttk.Combobox(cell,textvariable=var,state="readonly",
                             values=values,width=width).pack(fill="x")
            else:
                ttk.Entry(cell,textvariable=var,width=width).pack(fill="x")
            inputs.columnconfigure(i,weight=1)
        oemrow=ttk.Frame(repair)
        oemrow.pack(fill="x",pady=6)
        for i,(label,var,width) in enumerate((
             ("OEM byulleten raqami",self.repair_oem_ref,22),
             ("Usta izohi",self.repair_note,25))):
            cell=ttk.Frame(oemrow)
            cell.grid(row=0,column=i,padx=4,sticky="ew")
            ttk.Label(cell,text=label).pack(anchor="w")
            ttk.Entry(cell,textvariable=var,width=width).pack(fill="x")
            oemrow.columnconfigure(i,weight=1)
        # VIN sources are intentionally distinct. The physical VIN is never
        # populated from an OBD response, and the OEM selected VIN is manual.
        vinframe=ttk.LabelFrame(repair,text="VINni o‘qish va VIN bo‘yicha OEM dasturlashga tayyorlash")
        vinframe.pack(fill="x",pady=5)
        vininputs=ttk.Frame(vinframe)
        vininputs.pack(fill="x",padx=6,pady=4)
        for i,(label,var,is_readonly) in enumerate((
             ("Kuzovdagi VIN (ustaning o‘zi)",self.vin,False),
             ("OBD Mode 09 VIN (avtomatik)",self.repair_obd_vin,True),
             ("OEM dasturida tanlangan VIN",self.repair_oem_vin,False))):
            cell=ttk.Frame(vininputs)
            cell.grid(row=0,column=i,sticky="ew",padx=4)
            ttk.Label(cell,text=label).pack(anchor="w")
            ttk.Entry(cell,textvariable=var,width=25,
                      state="readonly" if is_readonly else "normal").pack(fill="x")
            vininputs.columnconfigure(i,weight=1)
        vinmeta=ttk.Frame(vinframe)
        vinmeta.pack(fill="x",padx=8,pady=4)
        ttk.Label(vinmeta,text="OEM maqsad kalibrovkasi").pack(side="left")
        ttk.Entry(vinmeta,textvariable=self.repair_target_cal,width=24).pack(side="left",padx=6)
        ttk.Checkbutton(vinmeta,text="Egasi yoki vakolatli servis ruxsati bor (usta tasdig‘i)",
                        variable=self.repair_authorized).pack(side="left",padx=10)
        vinactions=ttk.Frame(vinframe)
        vinactions.pack(fill="x",padx=7,pady=5)
        for i,(label,command) in enumerate((
            ("1. VINni avtomobildan o‘qish",self.read_vin_to_workflow),
            ("2. VINlarni solishtirish",self.compare_vin_ui),
            ("3. OEM ish varaqasi",self.make_vin_job_ui),
            ("4. Ish varaqasini saqlash",self.save_vin_job_ui))):
            ttk.Button(vinactions,text=label,command=command).grid(
                row=i//2,column=i%2,sticky="ew",padx=3,pady=3)
        vinactions.columnconfigure(0,weight=1)
        vinactions.columnconfigure(1,weight=1)
        ttk.Label(repair,text="VINga mos proshivka tanlash va yozish faqat rasmiy OEM "
                  "vositasi orqali bajariladi; bu dastur yozmaydi.",
                  wraplength=850).pack(anchor="w",padx=8,pady=4)
        ttk.Label(repair,text="Quyidagi bandlar ustaning qo‘lda belgilagan ma’lumoti; "
                  "dastur ularni avtomatik tasdiqlamaydi.",
                  wraplength=850).pack(anchor="w")
        self.repair_checks={}
        checks=(
          ("recorded_baseline","DTC va sensorlar saqlandi"),
          ("power_supply","Barqaror quvvat manbai bor"),
          ("vehicle_secure","Avtomobil xavfsiz holatda"),
          ("authorized_tool","Litsenziyali OEM dastur mavjud"),
          ("matching_calibration","VIN/ECU uchun OEM moslik tekshirildi"),
          ("recovery_procedure","OEM tiklash tartibi ma’lum"))
        checkframe=ttk.Frame(repair)
        checkframe.pack(fill="x",pady=7)
        for i,(key,label) in enumerate(checks):
            state=tk.BooleanVar(value=False)
            self.repair_checks[key]=state
            ttk.Checkbutton(checkframe,text=label,variable=state).grid(
                row=i//2,column=i%2,sticky="w",padx=5,pady=3)
        buttons_repair=ttk.Frame(repair)
        buttons_repair.pack(fill="x",pady=5)
        for i,(label,command) in enumerate((
            ("1. Tuzatish rejasini tuzish",self.create_software_plan),
            ("2. OEM tayyorligini tekshirish",self.verify_oem_handoff),
            ("3. Hisobotni JSON saqlash",self.save_software_repair_report),
            ("4. Ta’mirdan keyin solishtirish",self.review_software_repair))):
            ttk.Button(buttons_repair,text=label,command=command).grid(
                row=i//2,column=i%2,sticky="ew",padx=3,pady=3)
        buttons_repair.columnconfigure(0,weight=1)
        buttons_repair.columnconfigure(1,weight=1)
        self.repair_view=tk.Text(repair,wrap="word",height=14,font=("Segoe UI",10))
        self.repair_view.pack(fill="both",expand=True,pady=5)
        self.repair_view.insert("end","1. DTC kodlari va ECU identifikatorlarini kiriting.\n"
                                "2. Tuzatish rejasini oling.\n"
                                "3. OEM mosligi va quvvat shartlarini tekshiring.\n"
                                "4. Zarur bo‘lsa rasmiy OEM vositasida vakolatli usta ishlaydi.\n"
                                "5. Dastur oldin/keyin natijalarni solishtiradi.\n"
                                "PROSHIVKA YOZISH FUNKSIYASI MAVJUD EMAS.")
        visitbar=ttk.Frame(history)
        visitbar.pack(fill='x',pady=4)
        for label,var,width in [('Mijoz',self.customer,18),('Telefon',self.phone,14),
                                 ('Davlat raqami',self.plate,12),('Km',self.mileage,9)]:
            ttk.Label(visitbar,text=label).pack(side='left',padx=3)
            ttk.Entry(visitbar,textvariable=var,width=width).pack(side='left',padx=3)
        visitbuttons=ttk.Frame(history)
        visitbuttons.pack(fill='x')
        ttk.Button(visitbuttons,text='Tashrifni saqlash',command=self.save_customer).pack(side='left',padx=4)
        ttk.Button(visitbuttons,text='Tashriflar tarixi',command=self.show_customers).pack(side='left',padx=4)
        self.history=tk.Text(history,height=20)
        self.history.pack(fill='both',expand=True)
        statusbar=ttk.Frame(frame,style='Panel.TFrame',padding=(13,9))
        statusbar.pack(fill='x',pady=(8,0))
        ttk.Label(statusbar,textvariable=self.status,style='Status.TLabel').pack(side='left',fill='x',expand=True)
        ttk.Label(statusbar,text='● OFFLINE  ·  Read-only',
                  style='Status.TLabel').pack(side='right')
        for widget in (self.homeview,self.dtcview,self.guideview,
                       self.advancedview,self.repair_view,self.history):
            self.theme.register_text(widget)
        self.theme.register_canvas(self.graph)
        self.theme.register_canvas(self.repair_scroller.canvas,role='page')
        self.install_navigation()
    def install_navigation(self):
        pane=self.sidebar
        title=ttk.Frame(pane,style='Sidebar.TFrame',padding=(15,16))
        title.pack(fill='x',pady=(5,10))
        ttk.Label(title,text='CDP / PRO',style='Brand.TLabel').pack(anchor='w')
        ttk.Label(title,text='DIAGNOSTIKA  ·  v0.9',style='SidebarHint.TLabel').pack(anchor='w')
        ttk.Label(pane,text='BO‘LIMLAR',style='SidebarHint.TLabel').pack(
            anchor='w',padx=18,pady=(8,8))
        self.nav_buttons={}
        for label,index in NAVIGATION:
            button=ttk.Button(pane,text='  '+label,style='Nav.TButton',
                              command=lambda page=index:self.tabs.select(page))
            button.pack(fill='x',padx=9,pady=2)
            self.nav_buttons[index]=button
        ttk.Separator(pane).pack(fill='x',padx=14,pady=(18,12))
        ttk.Label(pane,text='SCANMATIK 2 PRO',style='SidebarHint.TLabel').pack(
            anchor='w',padx=18,pady=(2,3))
        ttk.Label(pane,text='USB / J2534 / DEMO',style='SidebarHint.TLabel').pack(
            anchor='w',padx=18)
        ttk.Label(pane,text='ECU ga yozish mavjud emas',style='SidebarHint.TLabel').pack(
            anchor='w',padx=18,pady=(4,0))
        self.tabs.bind('<<NotebookTabChanged>>',self.sync_navigation)
        self.sync_navigation()

    def sync_navigation(self,_event=None):
        try:
            selected=self.tabs.index(self.tabs.select())
        except Exception:
            selected=0
        for index,button in getattr(self,'nav_buttons',{}).items():
            button.configure(style='NavSelected.TButton' if index==selected else 'Nav.TButton')

    def toggle_theme(self):
        mode=self.theme.toggle()
        self.theme_button_text.set('Tungi ko‘rinish' if mode=='light' else 'Kunduzgi ko‘rinish')
        self.sync_navigation()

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
        self.reset_vin_session()
        if self.mode.get()=='DEMO':
            self.backend=Simulator()
            self.active=True
            self.codes_read=False
            self.compared=False
            self.note('DEMO ulandi')
            self.update_home()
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
        self.reset_vin_session()
        self.note('Ulanish uzildi')
        self.codes_read=False
        self.update_home()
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
                    self.codes_read=False
                    self.update_home()
                    self.root.after(200,self.tick)
                elif typ=='data':
                    self.busy=False
                    if self.active:self.values(data)
                elif typ=='identity':
                    self.busy=False
                    origin,identity=data
                    if self.active and self.backend is origin and not isinstance(origin,Simulator):
                        self.vin_identity_received(identity)
                        self.advanced_text('VIN / ECU calibration (tekshirilmagan)\\n'
                                           +json.dumps(identity,ensure_ascii=False,indent=2))
                    else:
                        self.note('Eski ulanishdan kelgan VIN javobi e’tiborga olinmadi')
                elif typ=='advanced':
                    self.busy=False
                    title,result=data
                    self.advanced_text(title+'\\n'+json.dumps(result,ensure_ascii=False,indent=2))
                elif typ=='dtcs':
                    self.busy=False
                    self.show_dtcs(data)
                elif typ=='error':
                    self.busy=False
                    self.note('Xato: '+data)
                    self.homeview.insert('end','\nUlanishda muammo: '+connection_help(data))
                    messagebox.showerror('Diagnostika xatosi',data+'\n\n'+connection_help(data))
        except queue.Empty:
            pass
        self.root.after(100,self.events)
    def values(self,data):
        for key,(_,label,unit) in PIDS.items():
            val=data.get(key)
            self.table.item(key,values=(label,'—' if val is None else f'{val:.1f}',unit))
        self.series=(self.series+[dict(data)])[-100:]
        self.graph.delete('all')
        w=max(250,self.graph.winfo_width())
        h=130
        for key,color in ((self.plot_x.get(),'#4bddab'),(self.plot_y.get(),'#fac963')):
            readings=[sample.get(key) for sample in self.series]
            available=[v for v in readings if isinstance(v,(int,float))]
            if len(available)<2:continue
            high=max(available); low=min(available)
            span=max(1,high-low)
            coords=[]
            for i,val in enumerate(readings):
                if not isinstance(val,(int,float)):continue
                coords.extend([10+i*(w-20)/99,h-12-(val-low)/span*(h-38)])
            if len(coords)>=4:self.graph.create_line(*coords,fill=color,width=2)
        self.graph.create_text(12,10,text=self.plot_x.get()+' / '+self.plot_y.get(),fill='white',anchor='nw')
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
        self.codes_read=True
        self.update_home()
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
    def save_customer(self):
        try:
            visit_id=add_visit(self.customer.get(),self.model.get(),self.year.get(),
                vin=self.vin.get(),plate=self.plate.get(),phone=self.phone.get(),
                mileage_km=self.mileage.get(),dtcs=self.last_codes,
                phase='after' if self.after_snapshot else 'before',
                note='Read-only; repair not independently verified',source=self.mode.get())
            self.note('Servis tashrifi saqlandi: #'+str(visit_id))
            self.show_customers()
        except Exception as exc:
            messagebox.showerror('Servis tarixi',str(exc))
    def show_customers(self):
        try:
            items=list_visits()
            self.history.delete('1.0','end')
            for row in items:
                self.history.insert('end',f'#{row[0]} | {row[1]} | {row[2]} | '
                    f'{row[3]} {row[4]} | {row[6]} | {row[8]} | {row[9]}\\n')
        except Exception as exc:
            messagebox.showerror('Servis tarixi',str(exc))
    def advanced_text(self,value):
        self.advancedview.delete('1.0','end')
        self.advancedview.insert('end',value)
    def self_check(self):
        self.advanced_text(json.dumps(check_environment(),ensure_ascii=False,indent=2))
    def scan_all(self):
        if not self.active or self.backend is None:
            self.advanced_text('Adapter ulanmagan. ECM, TCM, ABS, SRS va BCM holatini tasdiqlab bo‘lmaydi.')
            return
        if self.busy:
            self.advanced_text('Adapter band: sensor o‘qish tugagach qayta urinib ko‘ring.')
            return
        if isinstance(self.backend,Simulator):
            self.advanced_text('DEMO natijasi:\\n'+json.dumps(scan_blocks(None,True),ensure_ascii=False,indent=2))
            return
        self.busy=True
        backend=self.backend
        def worker():
            try:self.q.put(('advanced',('Standart OBD avtomatik tekshiruv',scan_blocks(backend))))
            except Exception as exc:self.q.put(('error',str(exc)))
        threading.Thread(target=worker,daemon=True).start()
    def freeze_status(self):
        if not self.active or not self.backend:
            self.advanced_text('Adapter ulanmagan.')
            return
        if isinstance(self.backend,Simulator):
            self.advanced_text('DEMO: haqiqiy Freeze Frame ma’lumotlari yo‘q.\\n'
                               'Stored/pending/permanent DTC holatlari real ECU o‘lchovi emas.')
            return
        if self.busy:return
        self.busy=True
        backend=self.backend
        def worker():
            try:
                result={'dtc_status':backend.dtc_status(),'freeze_frame_mode02':backend.freeze_frame(),
                        'warning':'Eksperimental standart OBD o‘qish; modelga xos tasdiq talab qilinadi'}
                self.q.put(('advanced',('DTC holatlari va Freeze Frame',result)))
            except Exception as exc:self.q.put(('error',str(exc)))
        threading.Thread(target=worker,daemon=True).start()
    def read_identity(self):
        if not self.active or not self.backend:
            self.advanced_text('Adapter ulanmagan.')
            return
        if isinstance(self.backend,Simulator):
            self.advanced_text('DEMO: haqiqiy VIN yoki ECU kalibrovkasi aniqlanmagan.')
            return
        if self.busy:return
        self.busy=True
        backend=self.backend
        def worker():
            try:self.q.put(('identity',(backend,backend.identity())))
            except Exception as exc:self.q.put(('error',str(exc)))
        threading.Thread(target=worker,daemon=True).start()
    def software_check(self):
        typed=self.manual_code.get().strip().upper()
        codes=[typed] if typed else self.last_codes
        report=inspect_software(codes,self.last_identity)
        self.advanced_text('Offline dasturiy nosozliklar tahlili (read-only)\\n'
                           +json.dumps(report,ensure_ascii=False,indent=2))
        self.note('Dasturiy xatolarni tekshirish yo‘riqnomasi tayyor')
    def capture(self,phase):
        if not self.active or self.backend is None:
            messagebox.showinfo('Ulanish','Avval DEMO yoki J2534 ga ulang.')
            return
        snap=snapshot(self.model.get(),self.year.get(),self.mode.get(),
                      self.last_values,self.last_codes,self.vin.get(),
                      phase=phase,source='simulated' if isinstance(self.backend,Simulator) else 'generic-obd')
        if phase=='before':self.before_snapshot=snap
        else:self.after_snapshot=snap
        self.advanced_text(json.dumps(snap,ensure_ascii=False,indent=2))
        self.note(phase+' diagnostika tasviri saqlandi (operativ xotirada)')
        self.update_home()
    def compare(self):
        if not self.before_snapshot or not self.after_snapshot:
            messagebox.showinfo('Solishtirish','Avval oldingi va keyingi holatni saqlang.')
            return
        try:
            result=compare_snapshots(self.before_snapshot,self.after_snapshot)
            self.advanced_text(json.dumps(result,ensure_ascii=False,indent=2))
            self.compared=True
            self.update_home()
        except ValueError as exc:
            messagebox.showerror('Solishtirish xatosi',str(exc))
    def update_home(self):
        self.car_summary.set(self.model.get()+'  /  '+self.year.get())
        self.connection_summary.set(
            ('DEMO · Simulyator' if isinstance(self.backend,Simulator) else
             'J2534 USB · Ulangan') if self.active else 'Ulanmagan')
        self.codes_summary.set(
            (str(len(self.last_codes))+' ta xato kodi' if self.last_codes else
             'Kod topilmadi yoki javob yo‘q') if self.codes_read else 'Hali o‘qilmadi')
        if not hasattr(self,'homeview'):return
        txt=format_workflow(connected=self.active,codes_read=self.codes_read,
                            before=self.before_snapshot is not None,
                            after=self.after_snapshot is not None,compared=self.compared,
                            demo=self.mode.get()=='DEMO')
        self.homeview.delete('1.0','end')
        self.homeview.insert('end',txt)
    def mechanic_guidance(self):
        if not self.last_codes and not self.manual_code.get().strip():
            messagebox.showinfo('Usta yordamchisi',
                'Avval xatolarni o‘qing yoki Nosozlikni bartaraf etish bo‘limida DTC kodini kiriting.')
            return
        self.troubleshoot()
        self.tabs.select(5)
    def mechanic_compare(self):
        self.compare()
        self.tabs.select(6)
    def mechanic_connection_help(self):
        report=check_environment()
        helptext=connection_help('DLL' if not report['scanmatik_detected'] else '')
        self.homeview.insert('end','\n\nULANISHNI TEKSHIRISH:\n'+helptext+
            '\nAdapter ro‘yxatda: '+('Ha' if report['scanmatik_detected'] else 'Yo‘q')+
            '\nJarayon arxitekturasi: '+str(report['process_bits'])+'-bit')
        self.homeview.see('end')
    def open_repair(self):
        if self.last_codes and not self.repair_codes.get().strip():
            self.repair_codes.set(", ".join(self.last_codes))
        self.tabs.select(self.repair_tab)
    def create_software_plan(self):
        try:
            typed=[x.strip() for x in self.repair_codes.get().replace(";",",").split(",") if x.strip()]
            codes=typed or list(self.last_codes)
            self.repair_plan=create_repair_plan(
                self.model.get(),self.year.get(),self.repair_module.get(),
                codes=codes,vin=self.vin.get(),ecu_part=self.repair_part.get(),
                calibration=self.repair_cal.get(),technician_note=self.repair_note.get(),
                identity=self.last_identity)
            self.handoff=None
            self.repair_view.delete("1.0","end")
            self.repair_view.insert("end",format_repair_plan(self.repair_plan))
            self.note("Dasturiy nosozlikni tuzatish rejasi tuzildi (yozish yo‘q)")
        except Exception as exc:
            messagebox.showerror("Dasturiy tuzatish",str(exc))
    def verify_oem_handoff(self):
        if not self.repair_plan:
            messagebox.showinfo("Reja","Avval tuzatish rejasini yarating.")
            return
        state={name:var.get() for name,var in self.repair_checks.items()}
        self.handoff=check_oem_handoff(
            self.repair_plan,state,
            reference_vin=self.repair_oem_vin.get(),
            oem_reference=self.repair_oem_ref.get(),
            scanned_vin=self.repair_obd_vin.get())
        self.repair_view.delete("1.0","end")
        self.repair_view.insert("end",format_repair_plan(self.repair_plan,self.handoff))
        self.note("OEM tayyorgarlik tekshirildi: faqat ma’lumot, yozish bloklangan")
    def save_software_repair_report(self):
        if not self.repair_plan:
            messagebox.showinfo("Reja","Avval tuzatish rejasini yarating.")
            return
        path=filedialog.asksaveasfilename(
            title="Dasturiy tuzatish rejasini saqlash",
            defaultextension=".json",filetypes=[("JSON","*.json")])
        if not path:return
        with open(path,"w",encoding="utf-8") as fp:
            json.dump({"plan":self.repair_plan,"oem_handoff":self.handoff},
                      fp,ensure_ascii=False,indent=2)
        self.note("Dasturiy tuzatish rejasining lokal hisoboti saqlandi")
    def review_software_repair(self):
        if not self.before_snapshot or not self.after_snapshot:
            messagebox.showinfo("Tekshirish","Avval va keyin sensor/DTC snapshotlarini oling. "
                                "Bu bo‘lim ECUga yozmaydi.")
            self.tabs.select(6)
            return
        self.compare()
        self.tabs.select(6)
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
