import customtkinter as ctk
import sqlite3
from tkinter import ttk, messagebox
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import calendar
import os
import json

class MilkSystem(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Load translations
        self.translations = {}
        self.current_language = 'ar'
        self.load_translations()
        
        self.title(self.tr('milk.title'))
        self.geometry("1000x700")
        self._init_db()
        
        # فحص وتصدير في آخر يوم من الشهر
        self.check_and_export_monthly()

        # Language selector frame
        self.lang_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.lang_frame.pack(side="top", fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(self.lang_frame, text=self.tr('milk.language_label'), font=("Arial", 11)).pack(side="right", padx=5)
        self.lang_combo = ctk.CTkComboBox(self.lang_frame, 
                                          values=[self.tr('milk.arabic'), self.tr('milk.french')],
                                          command=self.change_language,
                                          width=100)
        self.lang_combo.pack(side="right", padx=5)
        self.lang_combo.set(self.tr('milk.arabic'))

        # الإطارات الرئيسية
        self.left_frame = ctk.CTkFrame(self)
        self.left_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.right_frame = ctk.CTkFrame(self)
        self.right_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # --- قسم تسجيل الفلاحين ---
        ctk.CTkLabel(self.left_frame, text=self.tr('milk.register_farmer'), font=("Arial", 16, "bold")).pack(pady=10)
        self.name_e = ctk.CTkEntry(self.left_frame, placeholder_text=self.tr('milk.farmer_name'))
        self.name_e.pack(pady=5, fill="x")
        self.zone_e = ctk.CTkEntry(self.left_frame, placeholder_text=self.tr('milk.zone'))
        self.zone_e.pack(pady=5, fill="x")
        
        # أزرار التحكم بالفلاحين
        self.btn_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        self.btn_frame.pack(pady=10, fill="x")
        
        self.save_farmer_btn = ctk.CTkButton(self.btn_frame, text=self.tr('milk.save_farmer'), fg_color="#27AE60", command=self.add_farmer)
        self.save_farmer_btn.pack(side="left", padx=5, expand=True, fill="x")
        self.edit_farmer_btn = ctk.CTkButton(self.btn_frame, text=self.tr('milk.edit'), fg_color="#F39C12", command=self.edit_farmer)
        self.edit_farmer_btn.pack(side="left", padx=5, expand=True, fill="x")
        self.delete_farmer_btn = ctk.CTkButton(self.btn_frame, text=self.tr('milk.delete'), fg_color="#C0392B", command=self.delete_farmer)
        self.delete_farmer_btn.pack(side="left", padx=5, expand=True, fill="x")

        # --- قسم التوريد ---
        ctk.CTkLabel(self.left_frame, text=self.tr('milk.supply_registration'), font=("Arial", 14)).pack(pady=20)
        self.id_e = ctk.CTkEntry(self.left_frame, placeholder_text=self.tr('milk.farmer_id'))
        self.id_e.pack(pady=5, fill="x")
        self.qty_e = ctk.CTkEntry(self.left_frame, placeholder_text=self.tr('milk.quantity'))
        self.qty_e.pack(pady=5, fill="x")
        self.price_e = ctk.CTkEntry(self.left_frame, placeholder_text=self.tr('milk.price_per_liter'))
        self.price_e.pack(pady=5, fill="x")
        self.item_e = ctk.CTkEntry(self.left_frame, placeholder_text=self.tr('milk.item_from_stock'))
        self.item_e.pack(pady=5, fill="x")
        ctk.CTkButton(self.left_frame, text=self.tr('milk.complete_supply'), fg_color="#C0392B", command=self.process_supply).pack(pady=10)

        # --- سجل الفلاحين والبحث ---
        ctk.CTkLabel(self.right_frame, text=self.tr('milk.farmers_record'), font=("Arial", 14, "bold")).pack(pady=5)
        self.search_e = ctk.CTkEntry(self.right_frame, placeholder_text=self.tr('milk.search_placeholder'))
        self.search_e.pack(fill="x", pady=5)
        self.search_e.bind("<KeyRelease>", self.refresh_table)

        self.tree = ttk.Treeview(self.right_frame, columns=("id", "name", "zone"), show='headings')
        self.tree.heading("id", text=self.tr('milk.id')); self.tree.heading("name", text=self.tr('milk.name')); self.tree.heading("zone", text=self.tr('milk.zone_column'))
        self.tree.column("id", width=50); self.tree.pack(fill="both", expand=True, pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.copy_id)
        self.refresh_table()
        
        # زر الأرشيف
        archive_frame = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        archive_frame.pack(fill="x", pady=10)
        
        ctk.CTkButton(archive_frame, text=self.tr('milk.archive'), fg_color="#9B59B6", hover_color="#8E44AD", 
                     command=self.open_archive_window).pack(fill="x", padx=5)

    def _init_db(self):
        # قاعدة بيانات الحليب
        with sqlite3.connect("milk_operations.db") as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS farmers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, zone TEXT)''')
            conn.execute('''CREATE TABLE IF NOT EXISTS milk_transactions 
                            (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                             farmer_id INTEGER, 
                             qty REAL, 
                             price REAL, 
                             total REAL, 
                             date TEXT, 
                             item TEXT)''')
            conn.commit()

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
        if choice == self.tr('milk.arabic'):
            self.current_language = 'ar'
        elif choice == self.tr('milk.french'):
            self.current_language = 'fr'
        self.refresh_ui()
    
    def refresh_ui(self):
        """تحديث الواجهة باللغة المختارة"""
        self.title(self.tr('milk.title'))
        self.lang_frame.winfo_children()[0].configure(text=self.tr('milk.language_label'))
        self.lang_combo.configure(values=[self.tr('milk.arabic'), self.tr('milk.french')])
        
        # Update all labels and placeholders
        self.refresh_ui_elements()
    
    def refresh_ui_elements(self):
        """تحديث جميع عناصر الواجهة"""
        # Update farmer registration section
        self.left_frame.winfo_children()[0].configure(text=self.tr('milk.register_farmer'))
        self.name_e.configure(placeholder_text=self.tr('milk.farmer_name'))
        self.zone_e.configure(placeholder_text=self.tr('milk.zone'))
        
        # Update farmer buttons
        self.save_farmer_btn.configure(text=self.tr('milk.save_farmer'))
        self.edit_farmer_btn.configure(text=self.tr('milk.edit'))
        self.delete_farmer_btn.configure(text=self.tr('milk.delete'))
        
        # Update supply section
        self.left_frame.winfo_children()[2].configure(text=self.tr('milk.supply_registration'))
        self.id_e.configure(placeholder_text=self.tr('milk.farmer_id'))
        self.qty_e.configure(placeholder_text=self.tr('milk.quantity'))
        self.price_e.configure(placeholder_text=self.tr('milk.price_per_liter'))
        self.item_e.configure(placeholder_text=self.tr('milk.item_from_stock'))
        self.left_frame.winfo_children()[7].configure(text=self.tr('milk.complete_supply'))
        
        # Update farmers record section
        self.right_frame.winfo_children()[0].configure(text=self.tr('milk.farmers_record'))
        self.search_e.configure(placeholder_text=self.tr('milk.search_placeholder'))
        
        # Update tree headers
        self.tree.heading("id", text=self.tr('milk.id'))
        self.tree.heading("name", text=self.tr('milk.name'))
        self.tree.heading("zone", text=self.tr('milk.zone_column'))
        
        # Update archive button
        archive_frame = self.right_frame.winfo_children()[2]
        archive_frame.winfo_children()[0].configure(text=self.tr('milk.archive'))

    def add_farmer(self):
        name = self.name_e.get().strip()
        zone = self.zone_e.get().strip()
        
        if not name or not zone:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.enter_name_zone'))
            return
        
        try:
            with sqlite3.connect("milk_operations.db") as conn:
                # التحقق من عدم وجود فلاح بنفس الاسم ونفس الزون
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM farmers WHERE name = ? AND zone = ?", (name, zone))
                existing = cursor.fetchone()
                
                if existing:
                    messagebox.showerror(self.tr('milk.error'), self.tr('milk.farmer_exists'))
                    return
                
                # إضافة الفلاح الجديد
                conn.execute("INSERT INTO farmers (name, zone) VALUES (?, ?)", (name, zone))
                conn.commit()
            
            self.refresh_table()
            messagebox.showinfo(self.tr('milk.success'), self.tr('milk.farmer_registered'))
            
            # تفريغ الحقول بعد التسجيل الناجح
            self.name_e.delete(0, 'end')
            self.zone_e.delete(0, 'end')
            
        except Exception as e:
            messagebox.showerror(self.tr('milk.error'), f"{self.tr('milk.registration_error')}: {e}")
    
    def edit_farmer(self):
        selected = self.tree.focus()
        if not selected:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.select_farmer_edit'))
            return
        
        # الحصول على بيانات الفلاح المختار
        farmer_data = self.tree.item(selected, 'values')
        f_id = farmer_data[0]
        current_name = farmer_data[1]
        current_zone = farmer_data[2]
        
        # إنشاء نافذة التعديل
        edit_win = ctk.CTkToplevel(self)
        edit_win.title(self.tr('milk.edit_farmer_data'))
        edit_win.geometry("400x300")
        
        ctk.CTkLabel(edit_win, text=self.tr('milk.edit_farmer_data'), font=("Arial", 16, "bold")).pack(pady=10)
        
        # حقول الإدخال
        frame = ctk.CTkFrame(edit_win)
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        ctk.CTkLabel(frame, text=self.tr('milk.name_label')).pack(pady=5)
        name_e = ctk.CTkEntry(frame)
        name_e.insert(0, current_name)
        name_e.pack(fill="x", pady=5)
        
        ctk.CTkLabel(frame, text=self.tr('milk.zone_label')).pack(pady=5)
        zone_e = ctk.CTkEntry(frame)
        zone_e.insert(0, current_zone)
        zone_e.pack(fill="x", pady=5)
        
        # زر الحفظ
        def save_edit():
            new_name = name_e.get().strip()
            new_zone = zone_e.get().strip()
            
            if not new_name or not new_zone:
                messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.enter_name_zone'))
                return
            
            with sqlite3.connect("milk_operations.db") as conn:
                # التحقق من عدم وجود فلاح آخر بنفس الاسم والمنطقة
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM farmers WHERE name = ? AND zone = ? AND id != ?", (new_name, new_zone, f_id))
                existing = cursor.fetchone()
                
                if existing:
                    messagebox.showerror(self.tr('milk.error'), self.tr('milk.another_farmer_exists'))
                    return
                
                # تحديث بيانات الفلاح
                conn.execute("UPDATE farmers SET name = ?, zone = ? WHERE id = ?", (new_name, new_zone, f_id))
                conn.commit()
            
            self.refresh_table()
            messagebox.showinfo(self.tr('milk.success'), self.tr('milk.farmer_updated'))
            edit_win.destroy()
        
        ctk.CTkButton(frame, text=self.tr('milk.save_changes'), fg_color="#27AE60", hover_color="#229954", 
                     command=save_edit).pack(pady=10)
    
    def delete_farmer(self):
        selected = self.tree.focus()
        if not selected:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.select_farmer_delete'))
            return
        
        # الحصول على بيانات الفلاح المختار
        farmer_data = self.tree.item(selected, 'values')
        f_id = farmer_data[0]
        farmer_name = farmer_data[1]
        farmer_zone = farmer_data[2]
        
        # التحقق من وجود معاملات مرتبطة بالفلاح
        with sqlite3.connect("milk_operations.db") as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM milk_transactions WHERE farmer_id = ?", (f_id,))
            transaction_count = cursor.fetchone()[0]
        
        if transaction_count > 0:
            messagebox.showerror(self.tr('milk.error'), f"{self.tr('milk.cannot_delete')} {transaction_count} {self.tr('milk.supply_transactions')}. {self.tr('milk.delete_first')}")
            return
        
        # طلب تأكيد الحذف
        if messagebox.askyesno(self.tr('milk.confirm_delete'), f"{self.tr('milk.sure_delete_farmer')}:\n{farmer_name} - {farmer_zone}؟\n\n{self.tr('milk.irreversible')}"):
            with sqlite3.connect("milk_operations.db") as conn:
                conn.execute("DELETE FROM farmers WHERE id = ?", (f_id,))
                conn.commit()
            
            self.refresh_table()
            messagebox.showinfo(self.tr('milk.success'), self.tr('milk.farmer_deleted'))
            
            # تفريغ الحقول
            self.name_e.delete(0, 'end')
            self.zone_e.delete(0, 'end')

    def refresh_table(self, event=None):
        for i in self.tree.get_children(): self.tree.delete(i)
        query = f"%{self.search_e.get()}%"
        with sqlite3.connect("milk_operations.db") as conn:
            rows = conn.execute("SELECT * FROM farmers WHERE name LIKE ? OR zone LIKE ?", (query, query))
            for row in rows: self.tree.insert("", "end", values=row)

    def copy_id(self, event):
        selected = self.tree.focus()
        if selected:
            f_id = self.tree.item(selected, 'values')[0]
            self.id_e.delete(0, 'end')
            self.id_e.insert(0, f_id)

    def process_supply(self):
        try:
            f_id = self.id_e.get()
            qty_str = self.qty_e.get()
            price_str = self.price_e.get()
            item = self.item_e.get()
            
            # التحقق من البيانات
            if not f_id:
                messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.select_farmer_first'))
                return
            
            if not qty_str:
                messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.enter_quantity'))
                return
            
            if not price_str:
                messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.enter_price'))
                return
            
            qty = float(qty_str)
            price = float(price_str)
            
            if qty <= 0:
                messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.quantity_positive'))
                return
            
            if price <= 0:
                messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.price_positive'))
                return
            
            total = qty * price
            date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # خصم المادة من المخزن إذا تم إدخال اسمها
            if item:
                with sqlite3.connect("inventory_system.db") as conn:
                    cur = conn.cursor()
                    # خصم الكمية من جدول stock كما هو موضح في ملف inventory_system.db 
                    cur.execute("UPDATE stock SET qty = qty - 1 WHERE item = ?", (item,))
                    conn.commit()

            # تسجيل عملية التوريد
            with sqlite3.connect("milk_operations.db") as conn:
                conn.execute("INSERT INTO milk_transactions (farmer_id, qty, price, total, date, item) VALUES (?,?,?,?,?,?)", 
                           (f_id, qty, price, total, date, item))
                conn.commit()
            
            self.show_farmer_report(f_id)
        except ValueError as e:
            messagebox.showerror(self.tr('milk.error'), self.tr('milk.enter_valid_numbers'))
        except Exception as e:
            messagebox.showerror(self.tr('milk.error'), f"{self.tr('milk.unexpected_error')}: {e}")

    def show_farmer_report(self, f_id):
        win = ctk.CTkToplevel(self)
        win.title(self.tr('milk.farmer_report'))
        win.geometry("750x550")
        
        with sqlite3.connect("milk_operations.db") as conn:
            farmer = conn.execute("SELECT name, zone FROM farmers WHERE id = ?", (f_id,)).fetchone()
            trans = conn.execute("SELECT id, date, qty, price, total, item FROM milk_transactions WHERE farmer_id = ? ORDER BY date DESC", (f_id,)).fetchall()
            total_qty = sum(t[2] for t in trans)
            total_due = sum(t[4] for t in trans)

        ctk.CTkLabel(win, text=f"{self.tr('milk.farmer_zone')}: {farmer[0]} - {self.tr('milk.zone_label_report')}: {farmer[1]}", font=("Arial", 14, "bold")).pack(pady=10)
        
        # معلومات الملخص
        summary_frame = ctk.CTkFrame(win, fg_color="#F0F0F0")
        summary_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(summary_frame, text=f"{self.tr('milk.transactions_count')}: {len(trans)}", font=("Arial", 11)).pack(side="right", padx=10)
        ctk.CTkLabel(summary_frame, text=f"{self.tr('milk.total_quantity')}: {total_qty} {self.tr('milk.liter')}", font=("Arial", 11)).pack(side="right", padx=10)
        
        # جدول المعاملات
        tree = ttk.Treeview(win, columns=("id", "date", "qty", "price", "total", "item"), show='headings')
        tree.heading("id", text=self.tr('milk.id'))
        tree.heading("date", text=self.tr('milk.date'))
        tree.heading("qty", text=self.tr('milk.quantity_column'))
        tree.heading("price", text=self.tr('milk.price_column'))
        tree.heading("total", text=self.tr('milk.total_column'))
        tree.heading("item", text=self.tr('milk.item_column'))
        
        tree.column("id", width=50)
        tree.column("date", width=150)
        tree.column("qty", width=100)
        tree.column("price", width=100)
        tree.column("total", width=100)
        tree.column("item", width=150)
        
        tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        for t in trans:
            item_display = t[5] if t[5] else "-"
            tree.insert("", "end", values=(t[0], t[1], t[2], t[3], t[4], item_display))
        
        # زر حذف وتعديل المعاملة
        btn_frame = ctk.CTkFrame(win, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(btn_frame, text=self.tr('milk.edit_transaction'), fg_color="#F39C12", hover_color="#E67E22", 
                     command=lambda: self.edit_transaction(f_id, tree, win)).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text=self.tr('milk.delete_transaction'), fg_color="#C0392B", hover_color="#A93226", 
                     command=lambda: self.delete_transaction(f_id, tree, win)).pack(side="right", padx=5)
        
        # الإجمالي النهائي
        total_frame = ctk.CTkFrame(win, fg_color="#E8F5E9")
        total_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(total_frame, text=f"{self.tr('milk.total_due')}: {total_due:.2f}", text_color="#2E7D32", font=("Arial", 18, "bold")).pack(pady=10)
    
    def delete_transaction(self, f_id, tree, win):
        selected = tree.focus()
        if not selected:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.select_transaction_delete'))
            return
        
        transaction_data = tree.item(selected, 'values')
        trans_id = transaction_data[0]
        trans_date = transaction_data[1]
        trans_qty = transaction_data[2]
        trans_total = transaction_data[4]
        
        # طلب تأكيد الحذف
        if messagebox.askyesno(self.tr('milk.confirm_delete'), f"{self.tr('milk.sure_delete_transaction')}:\n{self.tr('milk.date')}: {trans_date}\n{self.tr('milk.quantity_column')}: {trans_qty} {self.tr('milk.liter')}\n{self.tr('milk.total_column')}: {trans_total}\n\n{self.tr('milk.irreversible')}"):
            try:
                with sqlite3.connect("milk_operations.db") as conn:
                    conn.execute("DELETE FROM milk_transactions WHERE id = ?", (trans_id,))
                    conn.commit()
                
                messagebox.showinfo(self.tr('milk.success'), self.tr('milk.transaction_deleted'))
                
                # إغلاق النافذة الحالية وإعادة فتح الكشف
                win.destroy()
                self.show_farmer_report(f_id)
                
            except Exception as e:
                messagebox.showerror(self.tr('milk.error'), f"{self.tr('milk.delete_error')}: {e}")
    
    def edit_transaction(self, f_id, tree, win):
        selected = tree.focus()
        if not selected:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.select_transaction_edit'))
            return
        
        transaction_data = tree.item(selected, 'values')
        trans_id = transaction_data[0]
        trans_date = transaction_data[1]
        trans_qty = transaction_data[2]
        trans_price = transaction_data[3]
        trans_total = transaction_data[4]
        trans_item = transaction_data[5] if transaction_data[5] else ""
        
        # إنشاء نافذة التعديل
        edit_win = ctk.CTkToplevel(self)
        edit_win.title(self.tr('milk.edit_transaction_title'))
        edit_win.geometry("400x350")
        
        ctk.CTkLabel(edit_win, text=self.tr('milk.edit_transaction_data'), font=("Arial", 16, "bold")).pack(pady=10)
        
        # حقول الإدخال
        frame = ctk.CTkFrame(edit_win)
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        ctk.CTkLabel(frame, text=f"{self.tr('milk.date_label')} {trans_date}").pack(pady=5)
        
        ctk.CTkLabel(frame, text=self.tr('milk.quantity_label')).pack(pady=5)
        qty_e = ctk.CTkEntry(frame)
        qty_e.insert(0, str(trans_qty))
        qty_e.pack(fill="x", pady=5)
        
        ctk.CTkLabel(frame, text=self.tr('milk.price_label')).pack(pady=5)
        price_e = ctk.CTkEntry(frame)
        price_e.insert(0, str(trans_price))
        price_e.pack(fill="x", pady=5)
        
        ctk.CTkLabel(frame, text=self.tr('milk.item_label')).pack(pady=5)
        item_e = ctk.CTkEntry(frame)
        item_e.insert(0, trans_item)
        item_e.pack(fill="x", pady=5)
        
        # زر الحفظ
        def save_edit():
            try:
                new_qty = float(qty_e.get())
                new_price = float(price_e.get())
                new_item = item_e.get().strip()
                
                if new_qty <= 0:
                    messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.quantity_positive'))
                    return
                
                if new_price <= 0:
                    messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.price_positive'))
                    return
                
                new_total = new_qty * new_price
                
                with sqlite3.connect("milk_operations.db") as conn:
                    conn.execute("UPDATE milk_transactions SET qty = ?, price = ?, total = ?, item = ? WHERE id = ?", 
                               (new_qty, new_price, new_total, new_item, trans_id))
                    conn.commit()
                
                messagebox.showinfo(self.tr('milk.success'), self.tr('milk.transaction_updated'))
                edit_win.destroy()
                win.destroy()
                self.show_farmer_report(f_id)
                
            except ValueError:
                messagebox.showerror(self.tr('milk.error'), self.tr('milk.enter_valid_number'))
            except Exception as e:
                messagebox.showerror(self.tr('milk.error'), f"{self.tr('milk.unexpected_error')}: {e}")
        
        ctk.CTkButton(frame, text=self.tr('milk.save_changes'), fg_color="#27AE60", hover_color="#229954", 
                     command=save_edit).pack(pady=10)
    
    def is_last_day_of_month(self):
        """التحقق مما إذا كان اليوم هو آخر يوم في الشهر"""
        today = datetime.now()
        last_day = calendar.monthrange(today.year, today.month)[1]
        return today.day == last_day
    
    def export_monthly_reports(self):
        """تصدير كشوف جميع الفلاحين إلى ملف Word في آخر يوم من الشهر"""
        try:
            today = datetime.now()
            month_name = calendar.month_name[today.month]
            year = today.year
            
            # إنشاء مجلد الشهر والسنة
            folder_name = f"{month_name}_{year}"
            if not os.path.exists(folder_name):
                os.makedirs(folder_name)
            
            # إنشاء ملف Word
            doc = Document()
            
            # إضافة العنوان الرئيسي
            title = doc.add_heading(f'كشوف حساب الفلاحين - {month_name} {year}', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # الحصول على جميع الفلاحين
            with sqlite3.connect("milk_operations.db") as conn:
                farmers = conn.execute("SELECT id, name, zone FROM farmers ORDER BY name").fetchall()
                
                for farmer in farmers:
                    f_id, f_name, f_zone = farmer
                    
                    # الحصول على معاملات الفلاح
                    trans = conn.execute("SELECT date, qty, price, total, item FROM milk_transactions WHERE farmer_id = ? ORDER BY date", (f_id,)).fetchall()
                    
                    if trans:  # تصدير فقط إذا كان هناك معاملات
                        # إضافة عنوان الفلاح
                        farmer_title = doc.add_heading(f'الفلاح: {f_name} - المنطقة: {f_zone}', level=2)
                        
                        # إنشاء جدول المعاملات
                        table = doc.add_table(rows=1, cols=5)
                        table.style = 'Table Grid'
                        
                        # إضافة عناوين الأعمدة
                        headers = table.rows[0].cells
                        headers[0].text = 'التاريخ'
                        headers[1].text = 'الكمية (لتر)'
                        headers[2].text = 'السعر'
                        headers[3].text = 'الإجمالي'
                        headers[4].text = 'المادة'
                        
                        # إضافة البيانات
                        total_qty = 0
                        total_due = 0
                        
                        for t in trans:
                            row_cells = table.add_row().cells
                            row_cells[0].text = t[0]
                            row_cells[1].text = str(t[1])
                            row_cells[2].text = str(t[2])
                            row_cells[3].text = str(t[3])
                            row_cells[4].text = t[4] if t[4] else '-'
                            
                            total_qty += t[1]
                            total_due += t[3]
                        
                        # إضافة الملخص
                        doc.add_paragraph(f'إجمالي الكمية: {total_qty} لتر')
                        doc.add_paragraph(f'إجمالي المستحقات: {total_due:.2f}')
                        doc.add_paragraph()  # سطر فارغ
            
            # حفظ الملف
            filename = os.path.join(folder_name, f'كشوف_الفلاحين_{month_name}_{year}.docx')
            doc.save(filename)
            
            return True, filename
        except Exception as e:
            return False, str(e)
    
    def clear_old_transactions(self):
        """حذف جميع المعاملات القديمة مع الاحتفاظ بالفلاحين"""
        try:
            with sqlite3.connect("milk_operations.db") as conn:
                conn.execute("DELETE FROM milk_transactions")
                conn.commit()
            return True
        except Exception as e:
            return False, str(e)
    
    def check_and_export_monthly(self):
        """فحص وتصدير في آخر يوم من الشهر"""
        if self.is_last_day_of_month():
            success, result = self.export_monthly_reports()
            
            if success:
                messagebox.showinfo(self.tr('milk.monthly_export'), f"{self.tr('milk.export_success')}\n{self.tr('milk.file')}: {result}\n\n{self.tr('milk.will_delete_old')}")
                
                # حذف المعاملات القديمة
                clear_success = self.clear_old_transactions()
                if clear_success:
                    messagebox.showinfo(self.tr('milk.success'), f"{self.tr('milk.new_month_started')}\n{self.tr('milk.old_transactions_deleted')}")
                else:
                    messagebox.showerror(self.tr('milk.error'), self.tr('milk.delete_old_error'))
            else:
                messagebox.showerror(self.tr('milk.error'), f"{self.tr('milk.export_error')}: {result}")
    
    def open_archive_window(self):
        """فتح نافذة استعراض الأرشيف"""
        archive_win = ctk.CTkToplevel(self)
        archive_win.title(self.tr('milk.archive_title'))
        archive_win.geometry("800x600")
        
        # الإطار الرئيسي
        main_frame = ctk.CTkFrame(archive_win, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(main_frame, text=self.tr('milk.monthly_archive'), font=("Arial", 18, "bold")).pack(pady=10)
        
        # إطار المجلدات
        folders_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        folders_frame.pack(fill="both", expand=True, pady=10)
        
        # الحصول على المجلدات المحفوظة
        folders = []
        for item in os.listdir('.'):
            if os.path.isdir(item) and '_' in item:
                folders.append(item)
        
        folders.sort(reverse=True)  # ترتيب تنازلي (الأحدث أولاً)
        
        if not folders:
            ctk.CTkLabel(folders_frame, text=self.tr('milk.no_archive'), font=("Arial", 14)).pack(pady=50)
        else:
            for folder in folders:
                folder_frame = ctk.CTkFrame(folders_frame, fg_color="#F0F0F0", corner_radius=10)
                folder_frame.pack(fill="x", pady=5, padx=5)
                
                # اسم المجلد
                ctk.CTkLabel(folder_frame, text=folder, font=("Arial", 12, "bold")).pack(side="right", padx=10, pady=10)
                
                # زر فتح المجلد
                ctk.CTkButton(folder_frame, text=self.tr('milk.open'), fg_color="#3498DB", hover_color="#2980B9", width=80,
                             command=lambda f=folder: self.open_folder_archive(f, archive_win)).pack(side="left", padx=10, pady=10)
                
                # زر فتح ملف Word
                ctk.CTkButton(folder_frame, text=self.tr('milk.word_file'), fg_color="#27AE60", hover_color="#229954", width=100,
                             command=lambda f=folder: self.open_word_file(f)).pack(side="left", padx=10, pady=10)
    
    def open_folder_archive(self, folder_name, parent_win):
        """فتح محتوى مجلد الأرشيف"""
        folder_win = ctk.CTkToplevel(parent_win)
        folder_win.title(f"{self.tr('milk.archive_title')} - {folder_name}")
        folder_win.geometry("700x500")
        
        main_frame = ctk.CTkFrame(folder_win, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(main_frame, text=f"{self.tr('milk.archive_content')}: {folder_name}", font=("Arial", 16, "bold")).pack(pady=10)
        
        # إطار الملفات
        files_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        files_frame.pack(fill="both", expand=True, pady=10)
        
        # الحصول على الملفات في المجلد
        files = []
        if os.path.exists(folder_name):
            for item in os.listdir(folder_name):
                if item.endswith('.docx'):
                    files.append(item)
        
        files.sort(reverse=True)
        
        if not files:
            ctk.CTkLabel(files_frame, text=self.tr('milk.no_files'), font=("Arial", 14)).pack(pady=50)
        else:
            for file in files:
                file_frame = ctk.CTkFrame(files_frame, fg_color="#F0F0F0", corner_radius=10)
                file_frame.pack(fill="x", pady=5, padx=5)
                
                ctk.CTkLabel(file_frame, text=file, font=("Arial", 11)).pack(side="right", padx=10, pady=10)
                
                ctk.CTkButton(file_frame, text=self.tr('milk.open'), fg_color="#27AE60", hover_color="#229954", width=80,
                             command=lambda f=file, fn=folder_name: self.open_specific_word_file(fn, f)).pack(side="left", padx=10, pady=10)
    
    def open_word_file(self, folder_name):
        """فتح ملف Word الرئيسي للمجلد"""
        filename = os.path.join(folder_name, f'كشوف_الفلاحين_{folder_name}.docx')
        if os.path.exists(filename):
            os.startfile(filename)
        else:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.file_not_found'))
    
    def open_specific_word_file(self, folder_name, filename):
        """فتح ملف Word محدد"""
        filepath = os.path.join(folder_name, filename)
        if os.path.exists(filepath):
            os.startfile(filepath)
        else:
            messagebox.showwarning(self.tr('milk.warning'), self.tr('milk.file_not_found'))

if __name__ == "__main__":
    app = MilkSystem()
    app.mainloop()