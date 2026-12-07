"""Tkinter integration for VIN read and OEM programming handoff.

UI only. The device may be queried using read-only OBD Mode09. This file
contains NO flash or VIN-writing commands.
"""
import json
from tkinter import filedialog, messagebox
from .vin_programming import compare_vins, make_vin_programming_job, format_vin_job
from .core import Simulator

class VinWorkflowMixin:
    def reset_vin_session(self):
        """Prevent accidentally reusing an OBD VIN from a previous connection."""
        self.last_identity = {}
        if hasattr(self, "repair_obd_vin"):
            self.repair_obd_vin.set("")
        self.vin_job = None
        self.handoff = None
        for name in ("repair_authorized",):
            if hasattr(self,name):
                getattr(self,name).set(False)
        for name in ("repair_oem_vin","repair_target_cal"):
            if hasattr(self,name):
                getattr(self,name).set("")

    def vin_identity_received(self, identity):
        self.last_identity = dict(identity or {})
        vin = self.last_identity.get("vin")
        if (vin and self.last_identity.get("vin_status") == "obd_mode09_read_unverified"
                and self.last_identity.get("vin_source") == "read_only_obd_mode09_pid02"):
            self.repair_obd_vin.set(vin)
            self.note("OBD Mode09 VIN o'qildi: kuzovdagi VIN bilan mustaqil tekshiring")
        else:
            self.repair_obd_vin.set("")
            self.note("VIN OBD orqali o'qilmadi yoki javob to'liq emas. ECUga yozish yo'q.")
        self.vin_job = None

    def read_vin_to_workflow(self):
        if not self.active or self.backend is None:
            messagebox.showinfo("VIN o'qish", "Avval Scanmatik 2 Pro adapterini ulang.")
            return
        if isinstance(self.backend, Simulator):
            messagebox.showinfo("VIN o'qish", "DEMO haqiqiy VIN o'qimaydi. J2534 USB rejimini tanlang.")
            return
        if self.busy:
            messagebox.showinfo("VIN o'qish", "Adapter hozir band. O'qish tugagach qayta urinib ko'ring.")
            return
        self.read_identity()

    def compare_vin_ui(self):
        match = compare_vins(self.vin.get(), self.repair_obd_vin.get(), self.repair_oem_vin.get())
        self.repair_view.delete("1.0", "end")
        status = "UCHTA VIN MOS (faqat hujjatli tekshiruv)" if match["match"] else "VIN MOS EMAS / YETISHMAYDI"
        lines = [
            "VIN MOSLIGINI TEKSHIRISH", "="*50,
            "Kuzovdagi VIN: " + (match["vins"]["physical_plate"] or "Kiritilmagan"),
            "OBD Mode09 VIN: " + (match["vins"]["obd_mode09"] or "O'qilmagan"),
            "OEMda tanlangan VIN: " + (match["vins"]["oem_selected"] or "Kiritilmagan"),
            "",
            "HOLAT: " + status
        ]
        lines += ["- "+x for x in match["blockers"]]
        lines += ["", "Dastur VIN yozish yoki ECU proshivkalashni bajarmaydi.",
                  "OEM mos kalibrovkani alohida tekshirishi shart."]
        self.repair_view.insert("end", "\n".join(lines))
        self.note(status)
        return match

    def make_vin_job_ui(self):
        try:
            job=make_vin_programming_job(
                self.model.get(),self.year.get(),self.repair_module.get(),
                plate_vin=self.vin.get(),
                obd_vin=self.repair_obd_vin.get(),
                oem_vin=self.repair_oem_vin.get(),
                ecu_part_number=self.repair_part.get(),
                current_calibration=self.repair_cal.get(),
                target_calibration=self.repair_target_cal.get(),
                oem_procedure=self.repair_oem_ref.get(),
                authorized_service=self.repair_authorized.get(),
                note=self.repair_note.get(),
            )
        except (ValueError,TypeError) as exc:
            messagebox.showerror("VIN bo'yicha ish varaqasi",str(exc))
            return
        self.vin_job=job
        self.repair_view.delete("1.0","end")
        self.repair_view.insert("end",format_vin_job(job))
        status=("OEMga tekshirish uchun hujjat tayyor"
                if job["work_order_ready_for_external_oem_review"] else
                "VIN/kalibrovka/avtorizatsiya bo'yicha cheklovlar bor")
        self.note(status + "; ECUga yozish o'chirilgan")

    def save_vin_job_ui(self):
        if not self.vin_job:
            messagebox.showinfo("VIN ish varaqasi","Avval VIN bo'yicha ish varaqasini tuzing.")
            return
        path=filedialog.asksaveasfilename(
            title="OEM dasturlash ish varaqasini JSON formatida saqlash",
            defaultextension=".json",filetypes=[("JSON files","*.json")])
        if not path:
            return
        with open(path,"w",encoding="utf-8") as fp:
            json.dump(self.vin_job,fp,ensure_ascii=False,indent=2)
        self.note("VIN bo'yicha OEMga topshiriq JSON faylga saqlandi; ECUga yozilmadi")
