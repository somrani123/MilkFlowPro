import customtkinter as ctk
import sqlite3
from tkinter import ttk, messagebox
from datetime import datetime
import json
import os

class MaintenanceModuleUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # إعداد المظهر العام
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        # تحميل الترجمات
        self.translations = {}
        self.current_language = 'ar'
        self.load_translations()
        
        self.title(self.tr('fleet.title'))
        self.geometry("900x600")
        self._init_db()
        self.editing_id = None

        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True, padx=10, pady=10)

        # شريط اللغة
        self.setup_language_bar()

        # قسم تسجيل السيارات
        self.setup_vehicle_registration()
        
        # المدخلات
        self.setup_inputs()
        
        # الجدول
        self.setup_tree()
        self.refresh_tree()

    def load_translations(self):
        """تحميل ملف الترجمات"""
        try:
            if os.path.exists('lang.json'):
                with open('lang.json', 'r', encoding='utf-8') as f:
                    self.translations = json.load(f)
            else:
                print("Warning: lang.json not found")
        except Exception as e:
            print(f"Error loading translations: {e}")
    
    def tr(self, key):
        """الحصول على النص المترجم"""
        try:
            keys = key.split('.')
            value = self.translations
            for k in keys:
                value = value[k]
            if isinstance(value, dict):
                return value.get(self.current_language, value.get('ar', key))
            return str(value)
        except (KeyError, TypeError):
            return key
    
    def change_language(self, choice):
        """تغيير اللغة"""
        if choice == self.tr('language.arabic.ar'):
            self.current_language = 'ar'
        elif choice == self.tr('language.french.ar'):
            self.current_language = 'fr'
        self.refresh_ui()
    
    def refresh_ui(self):
        """تحديث الواجهة باللغة المختارة"""
        self.title(self.tr('fleet.title'))
        
        # Update language bar
        if hasattr(self, 'lang_frame'):
            self.lang_frame.winfo_children()[0].configure(text=self.tr('language.label'))
            self.lang_combo.configure(values=[self.tr('language.arabic.ar'), self.tr('language.french.ar')])
            self.lang_combo.set(self.tr('language.arabic.ar'))
        
        # Rebuild UI for simplicity
        for widget in self.container.winfo_children():
            widget.destroy()
        
        self.setup_language_bar()
        self.setup_vehicle_registration()
        self.setup_inputs()
        self.setup_tree()
        self.refresh_tree()

    def setup_language_bar(self):
        """إعداد شريط اختيار اللغة"""
        lang_frame = ctk.CTkFrame(self.container)
        lang_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(lang_frame, text=self.tr('language.label'), font=("Arial", 11)).pack(side="right", padx=5)
        self.lang_combo = ctk.CTkComboBox(lang_frame, 
                                          values=[self.tr('language.arabic.ar'), self.tr('language.french.ar')],
                                          command=self.change_language,
                                          width=100)
        self.lang_combo.pack(side="right", padx=5)
        self.lang_combo.set(self.tr('language.arabic.ar'))

    def _init_db(self):
        with sqlite3.connect("maintenance_system.db") as conn:
            # جدول السيارات
            conn.execute('''CREATE TABLE IF NOT EXISTS vehicles 
                            (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                             plate_number TEXT UNIQUE NOT NULL,
                             model TEXT,
                             year INTEGER,
                             owner TEXT,
                             status TEXT DEFAULT 'active',
                             created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
            
            # جدول الصيانة
            conn.execute('''CREATE TABLE IF NOT EXISTS maintenance 
                            (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                             vehicle_id INTEGER,
                             item TEXT, 
                             labor_cost REAL, 
                             part_name TEXT, 
                             qty REAL, 
                             part_cost REAL, 
                             total REAL, 
                             date TEXT,
                             FOREIGN KEY (vehicle_id) REFERENCES vehicles(id))''')
            conn.commit()

    def setup_vehicle_registration(self):
        """إعداد قسم تسجيل السيارات"""
        vehicle_frame = ctk.CTkFrame(self.container)
        vehicle_frame.pack(fill="x", pady=10)
        
        # عنوان
        ctk.CTkLabel(vehicle_frame, text=self.tr('fleet.vehicle_registration'), 
                     font=("Arial", 14, "bold")).pack(pady=5)
        
        inputs_frame = ctk.CTkFrame(vehicle_frame)
        inputs_frame.pack(fill="x", padx=10, pady=5)
        
        # رقم اللوحة
        ctk.CTkLabel(inputs_frame, text=self.tr('fleet.plate_number')).pack(side="left", padx=5)
        self.plate_entry = ctk.CTkEntry(inputs_frame, placeholder_text="مثال: 9875 تونس 145", width=150)
        self.plate_entry.pack(side="left", padx=5)
        
        # الموديل
        ctk.CTkLabel(inputs_frame, text=self.tr('fleet.model')).pack(side="left", padx=5)
        self.model_entry = ctk.CTkEntry(inputs_frame, placeholder_text=self.tr('fleet.model'), width=120)
        self.model_entry.pack(side="left", padx=5)
        
        # السنة
        ctk.CTkLabel(inputs_frame, text=self.tr('fleet.year')).pack(side="left", padx=5)
        self.year_entry = ctk.CTkEntry(inputs_frame, placeholder_text=self.tr('fleet.year'), width=80)
        self.year_entry.pack(side="left", padx=5)
        
        # المالك
        ctk.CTkLabel(inputs_frame, text=self.tr('fleet.owner')).pack(side="left", padx=5)
        self.owner_entry = ctk.CTkEntry(inputs_frame, placeholder_text=self.tr('fleet.owner'), width=120)
        self.owner_entry.pack(side="left", padx=5)
        
        # زر التسجيل
        ctk.CTkButton(inputs_frame, text=f"➕ {self.tr('fleet.register_vehicle')}", 
                      fg_color="#27AE60", hover_color="#229954",
                      command=self.register_vehicle).pack(side="left", padx=10)
        
        # زر عرض السيارات
        ctk.CTkButton(inputs_frame, text=f"📋 {self.tr('fleet.view_vehicles')}", 
                      fg_color="#3498DB", hover_color="#2980B9",
                      command=self.view_vehicles).pack(side="left", padx=5)

    def register_vehicle(self):
        """تسجيل سيارة جديدة"""
        try:
            plate = self.plate_entry.get()
            model = self.model_entry.get()
            year = self.year_entry.get()
            owner = self.owner_entry.get()
            
            if not plate:
                messagebox.showwarning(self.tr('fleet.warning'), self.tr('fleet.enter_plate'))
                return
            
            with sqlite3.connect("maintenance_system.db") as conn:
                conn.execute(
                    "INSERT INTO vehicles (plate_number, model, year, owner) VALUES (?, ?, ?, ?)",
                    (plate, model, year, owner)
                )
                conn.commit()
            
            # مسح الحقول
            self.plate_entry.delete(0, "end")
            self.model_entry.delete(0, "end")
            self.year_entry.delete(0, "end")
            self.owner_entry.delete(0, "end")
            
            messagebox.showinfo(self.tr('fleet.success'), f"{self.tr('fleet.registered_successfully')} {plate}")
            self._update_vehicle_combo()
            
        except sqlite3.IntegrityError:
            messagebox.showerror(self.tr('fleet.error'), self.tr('fleet.plate_registered'))
        except Exception as e:
            messagebox.showerror(self.tr('fleet.error'), f"{self.tr('fleet.error_occurred')} {str(e)}")
    
    def view_vehicles(self):
        """عرض السيارات المسجلة"""
        try:
            with sqlite3.connect("maintenance_system.db") as conn:
                cursor = conn.execute("SELECT id, plate_number, model, year, owner, status FROM vehicles ORDER BY id DESC")
                vehicles = cursor.fetchall()
                
                if not vehicles:
                    messagebox.showinfo(self.tr('fleet.info'), self.tr('fleet.no_vehicles'))
                    return
                
                # إنشاء نافذة عرض
                view_window = ctk.CTkToplevel(self)
                view_window.title(self.tr('fleet.registered_vehicles'))
                view_window.geometry("800x400")
                
                # جدول السيارات
                tree = ttk.Treeview(view_window, columns=("id", "plate", "model", "year", "owner", "status"), show='headings')
                tree.heading("id", text="ID")
                tree.heading("plate", text=self.tr('fleet.plate_number'))
                tree.heading("model", text=self.tr('fleet.model'))
                tree.heading("year", text=self.tr('fleet.year'))
                tree.heading("owner", text=self.tr('fleet.owner'))
                tree.heading("status", text=self.tr('fleet.status'))
                
                tree.column("id", width=50)
                tree.column("plate", width=150)
                tree.column("model", width=120)
                tree.column("year", width=80)
                tree.column("owner", width=150)
                tree.column("status", width=100)
                
                tree.pack(fill="both", expand=True, padx=10, pady=10)
                
                for vehicle in vehicles:
                    tree.insert("", "end", values=vehicle)
                    
        except Exception as e:
            messagebox.showerror(self.tr('fleet.error'), f"{self.tr('fleet.error_occurred')} {str(e)}")
    
    def _update_vehicle_combo(self):
        """تحديث قائمة السيارات في نموذج الصيانة"""
        try:
            with sqlite3.connect("maintenance_system.db") as conn:
                cursor = conn.execute("SELECT plate_number FROM vehicles WHERE status = 'active' ORDER BY plate_number")
                vehicles = [row[0] for row in cursor.fetchall()]
                
                if hasattr(self, 'vehicle_combo'):
                    self.vehicle_combo.configure(values=vehicles)
                    if vehicles:
                        self.vehicle_combo.set(vehicles[0])
        except Exception as e:
            print(f"Error updating vehicle combo: {e}")

    def setup_inputs(self):
        frame = ctk.CTkFrame(self.container)
        frame.pack(fill="x", pady=5)
        
        # المركبة - قائمة السيارات المسجلة
        ctk.CTkLabel(frame, text=self.tr('fleet.vehicle')).pack(side="left", padx=5)
        self.vehicle_combo = ctk.CTkComboBox(frame, values=[], width=150)
        self.vehicle_combo.pack(side="left", padx=5)
        
        # تحديث القائمة عند البدء
        self._update_vehicle_combo()
        
        # اليد العاملة (الأساس)
        self.labor_e = ctk.CTkEntry(frame, placeholder_text=self.tr('fleet.labor_cost'), width=100)
        self.labor_e.pack(side="left", padx=5)
        
        # القطع
        self.part_name_e = ctk.CTkEntry(frame, placeholder_text=self.tr('fleet.part_name'), width=120)
        self.part_name_e.pack(side="left", padx=5)
        
        self.qty_e = ctk.CTkEntry(frame, placeholder_text=self.tr('fleet.quantity'), width=60)
        self.qty_e.pack(side="left", padx=5)
        
        self.part_cost_e = ctk.CTkEntry(frame, placeholder_text=self.tr('fleet.part_price'), width=100)
        self.part_cost_e.pack(side="left", padx=5)
        
        self.source_combo = ctk.CTkComboBox(frame, values=[self.tr('fleet.outside_stock'), self.tr('fleet.from_stock')], width=100)
        self.source_combo.pack(side="left", padx=5)
        
        ctk.CTkButton(frame, text=self.tr('fleet.save_operation'), fg_color="#C0392B", command=self.save_op).pack(side="left", padx=5)
        ctk.CTkButton(frame, text=self.tr('fleet.edit_operation'), fg_color="#F39C12", command=self.edit_maintenance).pack(side="left", padx=5)
        ctk.CTkButton(frame, text=self.tr('fleet.delete_operation'), fg_color="#E74C3C", command=self.delete_maintenance).pack(side="left", padx=5)

    def setup_tree(self):
        self.tree = ttk.Treeview(self.container, columns=("id", "date", "item", "labor", "p_name", "qty", "p_cost", "total"), show='headings')
        self.tree.heading("id", text="ID")
        self.tree.heading("date", text=self.tr('fleet.date')); self.tree.heading("item", text=self.tr('fleet.item'))
        self.tree.heading("labor", text=self.tr('fleet.labor')); self.tree.heading("p_name", text=self.tr('fleet.part'))
        self.tree.heading("qty", text=self.tr('fleet.qty')); self.tree.heading("p_cost", text=self.tr('fleet.price'))
        self.tree.heading("total", text=self.tr('fleet.total'))
        self.tree.column("id", width=50)
        self.tree.pack(fill="both", expand=True, pady=10)

    def save_op(self):
        try:
            vehicle_plate = self.vehicle_combo.get()
            labor = float(self.labor_e.get() or 0) # اليد العاملة
            part_name = self.part_name_e.get()
            qty = float(self.qty_e.get() or 0)
            source = self.source_combo.get()
            
            if not vehicle_plate:
                messagebox.showwarning(self.tr('fleet.warning'), self.tr('fleet.select_vehicle'))
                return
            
            # حساب ثمن القطع
            unit_price = float(self.part_cost_e.get() or 0)
            part_total = unit_price * qty
            
            total = labor + part_total # الإجمالي = اليد العاملة + (ثمن القطعة × عدد القطع)
            date = datetime.now().strftime("%Y-%m-%d")
            
            # الحصول على vehicle_id
            with sqlite3.connect("maintenance_system.db") as conn:
                cursor = conn.execute("SELECT id FROM vehicles WHERE plate_number = ?", (vehicle_plate,))
                vehicle_row = cursor.fetchone()
                if not vehicle_row:
                    messagebox.showerror(self.tr('fleet.error'), self.tr('fleet.vehicle_not_found'))
                    return
                vehicle_id = vehicle_row[0]
                
                if self.editing_id:
                    # تحديث السجل الموجود
                    conn.execute(
                        "UPDATE maintenance SET vehicle_id=?, labor_cost=?, part_name=?, qty=?, part_cost=?, total=?, date=? WHERE id=?",
                        (vehicle_id, labor, part_name, qty, part_total, total, date, self.editing_id)
                    )
                    conn.commit()
                    self.editing_id = None
                    messagebox.showinfo(self.tr('fleet.success'), f"{self.tr('fleet.updated_successfully')} {total}")
                else:
                    # إضافة سجل جديد
                    conn.execute(
                        "INSERT INTO maintenance (vehicle_id, labor_cost, part_name, qty, part_cost, total, date) VALUES (?,?,?,?,?,?,?)",
                        (vehicle_id, labor, part_name, qty, part_total, total, date)
                    )
                    conn.commit()
                    messagebox.showinfo(self.tr('fleet.success'), f"{self.tr('fleet.saved_successfully')} {total}")
            
            self.refresh_tree()
            # مسح الحقول
            self.labor_e.delete(0, "end")
            self.part_name_e.delete(0, "end")
            self.qty_e.delete(0, "end")
            self.part_cost_e.delete(0, "end")
        except ValueError:
            messagebox.showerror(self.tr('fleet.error'), self.tr('fleet.invalid_number'))

    def refresh_tree(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        with sqlite3.connect("maintenance_system.db") as conn:
            for row in conn.execute("""SELECT m.id, m.date, v.plate_number, m.labor_cost, m.part_name, m.qty, m.part_cost, m.total 
                                         FROM maintenance m 
                                         JOIN vehicles v ON m.vehicle_id = v.id 
                                         ORDER BY m.id DESC"""):
                self.tree.insert("", "end", values=row)

    def edit_maintenance(self):
        """تعديل عملية الصيانة المحددة"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('fleet.warning'), self.tr('fleet.select_operation'))
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        record_id = values[0]
        vehicle_plate = values[2]  # vehicle plate from joined query
        
        # تحميل البيانات في الحقول
        self.vehicle_combo.set(vehicle_plate)
        self.labor_e.delete(0, "end")
        self.labor_e.insert(0, str(values[3]))  # labor_cost
        self.part_name_e.delete(0, "end")
        self.part_name_e.insert(0, values[4])  # part_name
        self.qty_e.delete(0, "end")
        self.qty_e.insert(0, str(values[5]))  # qty
        self.part_cost_e.delete(0, "end")
        self.part_cost_e.insert(0, str(values[6]))  # part_cost
        
        self.editing_id = record_id
        messagebox.showinfo(self.tr('fleet.info'), self.tr('fleet.data_loaded'))

    def delete_maintenance(self):
        """حذف عملية الصيانة المحددة"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('fleet.warning'), self.tr('fleet.select_to_delete'))
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        record_id = values[0]
        
        if messagebox.askyesno(self.tr('fleet.confirm'), self.tr('fleet.delete_confirm')):
            try:
                with sqlite3.connect("maintenance_system.db") as conn:
                    conn.execute("DELETE FROM maintenance WHERE id = ?", (record_id,))
                    conn.commit()
                self.refresh_tree()
                messagebox.showinfo(self.tr('fleet.success'), self.tr('fleet.deleted_successfully'))
            except Exception as e:
                messagebox.showerror(self.tr('fleet.error'), f"{self.tr('fleet.error_occurred')} {str(e)}")

if __name__ == "__main__":
    app = MaintenanceModuleUI()
    app.mainloop()