import customtkinter as ctk
import sqlite3
from datetime import datetime
from tkinter import messagebox, ttk
import os
import json
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn

class PeopleManagerUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # إعداد المظهر العام
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        # تحميل الترجمات
        self.translations = {}
        self.current_language = 'ar'
        self.load_translations()
        
        self.title(self.tr('people.title'))
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        self.db_name = "people_system.db"
        self.editing_id = None
        
        self._init_db()
        self._setup_ui()
        self._load_staff_data()
        
    def _init_db(self):
        """تهيئة قاعدة البيانات"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            
            # التحقق من وجود الجدول القديم
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='staff'")
            table_exists = cursor.fetchone()
            
            if table_exists:
                # التحقق من الأعمدة الموجودة
                cursor.execute("PRAGMA table_info(staff)")
                columns = [col[1] for col in cursor.fetchall()]
                
                # إذا لم تكن الأعمدة الجديدة موجودة، أضفها (بدون قيم افتراضية غير ثابتة)
                if 'phone' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN phone TEXT")
                if 'email' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN email TEXT")
                if 'address' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN address TEXT")
                if 'hire_date' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN hire_date TEXT")
                if 'status' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN status TEXT")
                if 'username' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN username TEXT")
                if 'password' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN password TEXT")
                if 'created_at' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN created_at TEXT")
                if 'updated_at' not in columns:
                    cursor.execute("ALTER TABLE staff ADD COLUMN updated_at TEXT")
                
                conn.commit()
            else:
                # إنشاء الجدول الجديد
                cursor.execute('''CREATE TABLE staff (
                                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                                    name TEXT NOT NULL,
                                    role TEXT NOT NULL,
                                    salary_base REAL NOT NULL,
                                    payment_type TEXT,
                                    phone TEXT,
                                    email TEXT,
                                    address TEXT,
                                    hire_date TEXT,
                                    status TEXT DEFAULT 'active',
                                    username TEXT,
                                    password TEXT,
                                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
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
        if choice == self.tr('language.arabic.ar'):
            self.current_language = 'ar'
        elif choice == self.tr('language.french.ar'):
            self.current_language = 'fr'
        self.refresh_ui()
    
    def refresh_ui(self):
        """تحديث الواجهة باللغة المختارة"""
        self.title(self.tr('people.title'))
        self.title_label.configure(text=self.tr('people.subtitle'))
        self.lang_frame.winfo_children()[0].configure(text=self.tr('language.label'))
        
        # Update statistics labels
        self.total_staff_label.configure(text=f"{self.tr('people.total_staff')} {self._get_total_staff()}")
        self.active_staff_label.configure(text=f"{self.tr('people.active_staff')} {self._get_active_staff()}")
        self.total_salary_label.configure(text=f"{self.tr('people.total_salary')} {self._get_total_salary():,.2f}")
        
        # Update form labels
        self._refresh_form_labels()
        
        # Update buttons
        self.save_btn.configure(text=f"➕ {self.tr('people.add_employee')}")
        self.update_btn.configure(text=f"✏️ {self.tr('people.update_employee')}")
        self.clear_btn.configure(text=f"🗑️ {self.tr('people.clear_form')}")
        
        # Update search and filter
        self.search_entry.configure(placeholder_text=self.tr('people.search_placeholder'))
        self.filter_combo.configure(values=[self.tr('people.all'), self.tr('people.active'), self.tr('people.inactive')])
        
        # Update table headers
        self.tree.heading("name", text=self.tr('people.name'))
        self.tree.heading("role", text=self.tr('people.role'))
        self.tree.heading("salary", text=self.tr('people.salary'))
        self.tree.heading("status", text=self.tr('people.status'))
        
        # Update toolbar buttons
        self._refresh_toolbar_buttons()
        
        # Reload data to update status display
        self._load_staff_data()
    
    def _get_total_staff(self):
        """الحصول على إجمالي الموظفين"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM staff")
                return cursor.fetchone()[0]
        except:
            return 0
    
    def _get_active_staff(self):
        """الحصول على عدد الموظفين النشطين"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM staff WHERE status = 'active'")
                return cursor.fetchone()[0]
        except:
            return 0
    
    def _get_total_salary(self):
        """الحصول على إجمالي الرواتب"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT SUM(salary_base) FROM staff WHERE status = 'active'")
                return cursor.fetchone()[0] or 0
        except:
            return 0
    
    def _refresh_form_labels(self):
        """تحديث تسميات النموذج"""
        field_labels = {
            "name": self.tr('people.full_name'),
            "role": self.tr('people.position'),
            "salary_base": self.tr('people.base_salary'),
            "payment_type": self.tr('people.payment_type'),
            "phone": self.tr('people.phone'),
            "email": self.tr('people.email'),
            "address": self.tr('people.address'),
            "username": self.tr('people.username'),
            "password": self.tr('people.password')
        }
        
        # Update form field labels
        for i, (field_name, label_text) in enumerate(field_labels.items()):
            if i < len(self.form_frame.winfo_children()):
                child = self.form_frame.winfo_children()[i]
                if isinstance(child, ctk.CTkLabel):
                    child.configure(text=label_text)
    
    def _refresh_toolbar_buttons(self):
        """تحديث أزرار شريط الأدوات"""
        toolbar_children = self.table_frame.winfo_children()
        for child in toolbar_children:
            if isinstance(child, ctk.CTkFrame):
                for btn in child.winfo_children():
                    if isinstance(btn, ctk.CTkButton):
                        btn_text = btn.cget('text')
                        if 'تعديل' in btn_text or 'Edit' in btn_text:
                            btn.configure(text=self.tr('people.edit'))
                        elif 'حذف' in btn_text or 'Delete' in btn_text:
                            btn.configure(text=self.tr('people.delete'))
                        elif 'تصدير' in btn_text or 'Export' in btn_text:
                            btn.configure(text=self.tr('people.export'))
                        elif 'بطاقة' in btn_text or 'Payslip' in btn_text:
                            btn.configure(text=self.tr('people.payslip'))
                        elif 'تحديث' in btn_text or 'Refresh' in btn_text:
                            btn.configure(text=self.tr('people.refresh'))
    
    def _setup_ui(self):
        """إعداد الواجهة الرئيسية"""
        # إطار رئيسي قابل للتمرير
        self.main_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # العنوان
        self.header_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=(0, 20))
        
        self.title_label = ctk.CTkLabel(
            self.header_frame, 
            text=self.tr('people.subtitle'),
            font=("Arial", 24, "bold")
        )
        self.title_label.pack(side="right", padx=10)
        
        # Language selector
        self.lang_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.lang_frame.pack(side="left", padx=10)
        
        ctk.CTkLabel(self.lang_frame, text=self.tr('language.label'), font=("Arial", 11)).pack(side="right", padx=5)
        self.lang_combo = ctk.CTkComboBox(self.lang_frame, 
                                          values=[self.tr('language.arabic.ar'), self.tr('language.french.ar')],
                                          command=self.change_language,
                                          width=100)
        self.lang_combo.pack(side="right", padx=5)
        self.lang_combo.set(self.tr('language.arabic.ar'))
        
        # إحصائيات سريعة
        self.stats_frame = ctk.CTkFrame(self.main_container, fg_color="#ECF0F1")
        self.stats_frame.pack(fill="x", pady=(0, 20))
        
        self.total_staff_label = ctk.CTkLabel(
            self.stats_frame, 
            text=f"{self.tr('people.total_staff')} 0",
            font=("Arial", 16, "bold"),
            text_color="#2C3E50"
        )
        self.total_staff_label.pack(side="right", padx=20, pady=15)
        
        self.active_staff_label = ctk.CTkLabel(
            self.stats_frame, 
            text=f"{self.tr('people.active_staff')} 0",
            font=("Arial", 16, "bold"),
            text_color="#27AE60"
        )
        self.active_staff_label.pack(side="right", padx=20, pady=15)
        
        self.total_salary_label = ctk.CTkLabel(
            self.stats_frame, 
            text=f"{self.tr('people.total_salary')} 0",
            font=("Arial", 16, "bold"),
            text_color="#E67E22"
        )
        self.total_salary_label.pack(side="right", padx=20, pady=15)
        
        # إطار المحتوى الرئيسي
        self.content_frame = ctk.CTkFrame(self.main_container)
        self.content_frame.pack(fill="both", expand=True)
        
        # إطار النموذج (يسار)
        self.form_frame = ctk.CTkScrollableFrame(self.content_frame, width=450)
        self.form_frame.pack(side="left", fill="both", padx=(0, 10), pady=10)
        
        # عنوان النموذج
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('people.staff_info'),
            font=("Arial", 18, "bold")
        ).pack(pady=(20, 15))
        
        # حقول الإدخال
        self._create_form_fields()
        
        # أزرار التحكم
        self._create_form_buttons()
        
        # إطار الجدول (يمين)
        self.table_frame = ctk.CTkFrame(self.content_frame)
        self.table_frame.pack(side="right", fill="both", expand=True, padx=(10, 0), pady=10)
        
        # شريط البحث والفلترة
        self._create_search_bar()
        
        # الجدول
        self._create_table()
    
    def _create_form_fields(self):
        """إنشاء حقول النموذج"""
        fields = [
            ("name", self.tr('people.full_name')),
            ("role", self.tr('people.position')),
            ("salary_base", self.tr('people.base_salary')),
            ("payment_type", self.tr('people.payment_type')),
            ("phone", self.tr('people.phone')),
            ("email", self.tr('people.email')),
            ("address", self.tr('people.address')),
            ("username", self.tr('people.username')),
            ("password", self.tr('people.password'))
        ]
        
        self.entries = {}
        for field_name, placeholder in fields:
            ctk.CTkLabel(
                self.form_frame, 
                text=placeholder,
                font=("Arial", 12, "bold"),
                anchor="e"
            ).pack(fill="x", pady=(8, 2), padx=15)
            
            if field_name == "password":
                entry = ctk.CTkEntry(
                    self.form_frame, 
                    placeholder_text=placeholder,
                    height=45,
                    show="•",
                    font=("Arial", 11)
                )
            else:
                entry = ctk.CTkEntry(
                    self.form_frame, 
                    placeholder_text=placeholder,
                    height=45,
                    font=("Arial", 11)
                )
            entry.pack(pady=(0, 8), padx=15, fill="x")
            self.entries[field_name] = entry
        
        # حالة الموظف
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('people.status'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2), padx=15)
        
        self.status_combo = ctk.CTkComboBox(
            self.form_frame,
            values=[self.tr('people.active'), self.tr('people.inactive'), self.tr('people.on_leave')],
            height=45,
            font=("Arial", 11)
        )
        self.status_combo.set(self.tr('people.active'))
        self.status_combo.pack(pady=(0, 8), padx=15, fill="x")
    
    def _create_form_buttons(self):
        """إنشاء أزرار النموذج"""
        buttons_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        buttons_frame.pack(fill="x", pady=(20, 30), padx=15)
        
        # عنوان قسم الأزرار
        ctk.CTkLabel(
            buttons_frame,
            text=self.tr('people.actions'),
            font=("Arial", 14, "bold")
        ).pack(pady=(0, 10), anchor="e")
        
        self.save_btn = ctk.CTkButton(
            buttons_frame,
            text=f"➕ {self.tr('people.add_employee')}",
            fg_color="#27AE60",
            hover_color="#229954",
            height=50,
            font=("Arial", 15, "bold"),
            command=self.save_staff
        )
        self.save_btn.pack(fill="x", pady=8)
        
        self.update_btn = ctk.CTkButton(
            buttons_frame,
            text=f"✏️ {self.tr('people.update_employee')}",
            fg_color="#3498DB",
            hover_color="#2980B9",
            height=50,
            font=("Arial", 15, "bold"),
            command=self.update_staff,
            state="disabled"
        )
        self.update_btn.pack(fill="x", pady=8)
        
        self.clear_btn = ctk.CTkButton(
            buttons_frame,
            text=f"🗑️ {self.tr('people.clear_form')}",
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=50,
            font=("Arial", 15, "bold"),
            command=self.clear_form
        )
        self.clear_btn.pack(fill="x", pady=8)
    
    def _create_search_bar(self):
        """إنشاء شريط البحث والفلترة"""
        search_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
        search_frame.pack(fill="x", pady=(10, 5), padx=10)
        
        ctk.CTkLabel(
            search_frame,
            text=f"{self.tr('people.search')}:",
            font=("Arial", 12, "bold")
        ).pack(side="right", padx=5)
        
        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text=self.tr('people.search_placeholder'),
            height=35,
            width=300
        )
        self.search_entry.pack(side="right", padx=5)
        self.search_entry.bind("<KeyRelease>", self._filter_table)
        
        self.filter_combo = ctk.CTkComboBox(
            search_frame,
            values=[self.tr('people.all'), self.tr('people.active'), self.tr('people.inactive')],
            width=150,
            height=35,
            command=self._filter_table
        )
        self.filter_combo.set(self.tr('people.all'))
        self.filter_combo.pack(side="right", padx=5)
        
        refresh_btn = ctk.CTkButton(
            search_frame,
            text=self.tr('people.refresh'),
            width=80,
            height=35,
            command=self._load_staff_data
        )
        refresh_btn.pack(side="right", padx=5)
    
    def _create_table(self):
        """إنشاء جدول عرض الموظفين"""
        # إطار الجدول
        table_container = ctk.CTkFrame(self.table_frame)
        table_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # استخدام Treeview من tkinter
        self.tree = ttk.Treeview(
            table_container,
            columns=("id", "name", "role", "salary", "status"),
            show="headings",
            height=20
        )
        
        # إعداد الأعمدة
        self.tree.heading("id", text="ID")
        self.tree.heading("name", text=self.tr('people.name'))
        self.tree.heading("role", text=self.tr('people.role'))
        self.tree.heading("salary", text=self.tr('people.salary'))
        self.tree.heading("status", text=self.tr('people.status'))
        
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("name", width=200, anchor="e")
        self.tree.column("role", width=150, anchor="e")
        self.tree.column("salary", width=100, anchor="center")
        self.tree.column("status", width=100, anchor="center")
        
        # شريط التمرير
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ربط حدد النقر
        self.tree.bind("<ButtonRelease-1>", self._on_row_select)
        
        # شريط الأدوات للجدول
        toolbar_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
        toolbar_frame.pack(fill="x", pady=(5, 10), padx=10)
        
        edit_btn = ctk.CTkButton(
            toolbar_frame,
            text=self.tr('people.edit'),
            fg_color="#F39C12",
            hover_color="#E67E22",
            width=100,
            height=35,
            command=self._edit_selected
        )
        edit_btn.pack(side="right", padx=5)
        
        delete_btn = ctk.CTkButton(
            toolbar_frame,
            text=self.tr('people.delete'),
            fg_color="#E74C3C",
            hover_color="#C0392B",
            width=100,
            height=35,
            command=self._delete_selected
        )
        delete_btn.pack(side="right", padx=5)
        
        export_btn = ctk.CTkButton(
            toolbar_frame,
            text=self.tr('people.export'),
            fg_color="#9B59B6",
            hover_color="#8E44AD",
            width=100,
            height=35,
            command=self._export_data
        )
        export_btn.pack(side="right", padx=5)
        
        salary_slip_btn = ctk.CTkButton(
            toolbar_frame,
            text=self.tr('people.payslip'),
            fg_color="#E67E22",
            hover_color="#D35400",
            width=120,
            height=35,
            command=self._generate_salary_slip
        )
        salary_slip_btn.pack(side="right", padx=5)
    
    def _load_staff_data(self):
        """تحميل بيانات الموظفين"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, role, salary_base, status FROM staff ORDER BY id DESC")
                staff_data = cursor.fetchall()
                
                # تحديث الجدول
                for item in self.tree.get_children():
                    self.tree.delete(item)
                
                for row in staff_data:
                    # Convert status to translated text
                    status_display = self.tr('people.active') if row[4] == 'active' else self.tr('people.inactive')
                    display_row = (row[0], row[1], row[2], row[3], status_display)
                    self.tree.insert("", "end", values=display_row)
                
                # تحديث الإحصائيات
                cursor.execute("SELECT COUNT(*) FROM staff")
                total = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM staff WHERE status = 'active'")
                active = cursor.fetchone()[0]
                
                cursor.execute("SELECT SUM(salary_base) FROM staff WHERE status = 'active'")
                total_salary = cursor.fetchone()[0] or 0
                
                self.total_staff_label.configure(text=f"{self.tr('people.total_staff')} {total}")
                self.active_staff_label.configure(text=f"{self.tr('people.active_staff')} {active}")
                self.total_salary_label.configure(text=f"{self.tr('people.total_salary')} {total_salary:,.2f}")
                
        except Exception as e:
            messagebox.showerror(self.tr('people.error'), f"{self.tr('people.load_error')} {str(e)}")
    
    def _filter_table(self, event=None):
        """فلترة الجدول"""
        search_text = self.search_entry.get().lower()
        filter_status = self.filter_combo.get()
        
        for item in self.tree.get_children():
            values = self.tree.item(item)["values"]
            name = str(values[1]).lower()
            role = str(values[2]).lower()
            status_display = str(values[4])
            
            # تحويل الفلتر - compare with translated status
            status_filter = ""
            if filter_status == self.tr('people.all'):
                status_filter = ""
            elif filter_status == self.tr('people.active'):
                status_filter = self.tr('people.active')
            elif filter_status == self.tr('people.inactive'):
                status_filter = self.tr('people.inactive')
            
            # تطبيق الفلترة
            match_search = search_text in name or search_text in role
            match_status = status_filter == "" or status_display == status_filter
            
            if match_search and match_status:
                self.tree.item(item, tags="visible")
            else:
                self.tree.delete(item)
    
    def _on_row_select(self, event):
        """عند تحديد صف"""
        pass
    
    def _edit_selected(self):
        """تعديل الموظف المحدد"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('people.warning'), self.tr('people.select_employee_edit'))
            return
        
        item = self.tree.item(selected[0])
        values = item["values"]
        
        self.editing_id = values[0]
        
        # تحميل البيانات في النموذج
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT name, role, salary_base, payment_type, phone, email, address, status, username, password FROM staff WHERE id = ?",
                    (self.editing_id,)
                )
                data = cursor.fetchone()
                
                if data:
                    self.entries["name"].delete(0, "end")
                    self.entries["name"].insert(0, data[0])
                    
                    self.entries["role"].delete(0, "end")
                    self.entries["role"].insert(0, data[1])
                    
                    self.entries["salary_base"].delete(0, "end")
                    self.entries["salary_base"].insert(0, str(data[2]))
                    
                    self.entries["payment_type"].delete(0, "end")
                    self.entries["payment_type"].insert(0, data[3] or "")
                    
                    self.entries["phone"].delete(0, "end")
                    self.entries["phone"].insert(0, data[4] or "")
                    
                    self.entries["email"].delete(0, "end")
                    self.entries["email"].insert(0, data[5] or "")
                    
                    self.entries["address"].delete(0, "end")
                    self.entries["address"].insert(0, data[6] or "")
                    
                    status_text = self.tr('people.active') if data[7] == "active" else self.tr('people.inactive')
                    self.status_combo.set(status_text)
                    
                    self.entries["username"].delete(0, "end")
                    self.entries["username"].insert(0, data[8] or "")
                    
                    self.entries["password"].delete(0, "end")
                    self.entries["password"].insert(0, data[9] or "")
                    
                    # تفعيل زر التحديث
                    self.save_btn.configure(state="disabled")
                    self.update_btn.configure(state="normal")
                    
        except Exception as e:
            messagebox.showerror(self.tr('people.error'), f"{self.tr('people.error')} {str(e)}")
    
    def _delete_selected(self):
        """حذف الموظف المحدد"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('people.warning'), self.tr('people.select_employee_delete'))
            return
        
        item = self.tree.item(selected[0])
        staff_id = item["values"][0]
        staff_name = item["values"][1]
        
        if messagebox.askyesno(
            self.tr('people.confirm_delete'),
            f"{self.tr('people.delete_confirm_msg')} {staff_name}?"
        ):
            try:
                with sqlite3.connect(self.db_name) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM staff WHERE id = ?", (staff_id,))
                    conn.commit()
                
                self._load_staff_data()
                messagebox.showinfo(self.tr('people.success'), self.tr('people.deleted_successfully'))
                
            except Exception as e:
                messagebox.showerror(self.tr('people.error'), f"{self.tr('people.error')} {str(e)}")
    
    def _export_data(self):
        """تصدير البيانات"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM staff")
                data = cursor.fetchall()
                
                # إنشاء ملف CSV
                import csv
                filename = f"staff_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                
                with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Name", "Role", "Salary", "Payment Type", "Phone", "Email", "Address", "Status", "Hire Date", "Created At", "Updated At"])
                    writer.writerows(data)
                
                messagebox.showinfo(self.tr('people.success'), f"{self.tr('people.exported_successfully')} {filename}")
                
        except Exception as e:
            messagebox.showerror(self.tr('people.error'), f"{self.tr('people.error')} {str(e)}")
    
    def _generate_salary_slip(self):
        """إنشاء بطاقة خلاص الموظف بصيغة HTML"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('people.warning'), self.tr('people.select_employee_payslip'))
            return
        
        item = self.tree.item(selected[0])
        staff_id = item["values"][0]
        
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM staff WHERE id = ?", (staff_id,))
                staff = cursor.fetchone()
                
                if not staff:
                    messagebox.showerror(self.tr('people.error'), self.tr('people.employee_not_found'))
                    return
                
                # إنشاء محتوى HTML
                
                html_content = f"""
                <html dir="rtl">
                <head>
                    <meta charset="UTF-8">
                    <title>بطاقة خلاص - {staff[1]}</title>
                    <style>
                        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
                        .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 20px rgba(0,0,0,0.1); }}
                        .header {{ text-align: center; border-bottom: 3px solid #3498DB; padding-bottom: 20px; margin-bottom: 30px; }}
                        .header h1 {{ color: #2C3E50; margin: 0; font-size: 28px; }}
                        .header p {{ color: #7F8C8D; margin: 10px 0 0 0; }}
                        .info-section {{ background: #ECF0F1; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
                        .info-section h2 {{ color: #3498DB; margin-top: 0; font-size: 20px; border-bottom: 2px solid #BDC3C7; padding-bottom: 10px; }}
                        .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-top: 15px; }}
                        .info-item {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #BDC3C7; }}
                        .info-item:last-child {{ border-bottom: none; }}
                        .label {{ font-weight: bold; color: #2C3E50; }}
                        .value {{ color: #34495E; }}
                        .salary-section {{ background: #27AE60; color: white; padding: 25px; border-radius: 8px; text-align: center; margin-top: 20px; }}
                        .salary-section h2 {{ margin: 0 0 10px 0; font-size: 24px; }}
                        .salary-amount {{ font-size: 36px; font-weight: bold; margin: 10px 0; }}
                        .footer {{ text-align: center; margin-top: 30px; padding-top: 20px; border-top: 2px solid #BDC3C7; color: #7F8C8D; }}
                        @media print {{ body {{ background: white; }} .container {{ box-shadow: none; }} button {{ display: none; }} }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h1>{self.tr('people.salary_slip_title')}</h1>
                            <p>Salary Slip / Fiche de Paie</p>
                        </div>
                        
                        <div class="info-section">
                            <h2>{self.tr('people.employee_info')}</h2>
                            <div class="info-grid">
                                <div class="info-item">
                                    <span class="label">{self.tr('people.full_name')}:</span>
                                    <span class="value">{staff[1] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.position')}:</span>
                                    <span class="value">{staff[2] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.phone')}:</span>
                                    <span class="value">{staff[5] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.email')}:</span>
                                    <span class="value">{staff[6] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.address')}:</span>
                                    <span class="value">{staff[7] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.status')}:</span>
                                    <span class="value">{self.tr('people.active') if staff[8] == 'active' else self.tr('people.inactive')}</span>
                                </div>
                            </div>
                        </div>
                        
                        <div class="info-section">
                            <h2>{self.tr('people.salary_info')}</h2>
                            <div class="info-grid">
                                <div class="info-item">
                                    <span class="label">{self.tr('people.base_salary')}:</span>
                                    <span class="value">{staff[3]:,.2f}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.payment_type')}:</span>
                                    <span class="value">{staff[4] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.hire_date')}:</span>
                                    <span class="value">{staff[9] or '-'}</span>
                                </div>
                                <div class="info-item">
                                    <span class="label">{self.tr('people.issue_date')}:</span>
                                    <span class="value">{datetime.now().strftime('%Y-%m-%d')}</span>
                                </div>
                            </div>
                        </div>
                        
                        <div class="salary-section">
                            <h2>{self.tr('people.net_salary')}</h2>
                            <div class="salary-amount">{staff[3]:,.2f}</div>
                        </div>
                        
                        <div class="footer">
                            <p>{self.tr('people.subtitle')} - SK</p>
                            <p>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                        </div>
                    </div>
                    <button onclick="window.print()" style="display: block; margin: 20px auto; padding: 15px 30px; font-size: 16px; cursor: pointer; background: #3498DB; color: white; border: none; border-radius: 5px;">طباعة | Print</button>
                </body>
                </html>
                """
                
                # حفظ الملف
                html_file = f"salary_slip_{staff_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
                with open(html_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                messagebox.showinfo(self.tr('people.success'), f"{self.tr('people.payslip_created')}\n{self.tr('people.saved_in')} {html_file}")
                
                # فتح الملف
                webbrowser.open(f'file://{os.path.abspath(html_file)}')
                
        except Exception as e:
            messagebox.showerror(self.tr('people.error'), f"{self.tr('people.error')} {str(e)}")
    
    def save_staff(self):
        """حفظ موظف جديد"""
        try:
            name = self.entries["name"].get()
            role = self.entries["role"].get()
            salary = self.entries["salary_base"].get()
            payment_type = self.entries["payment_type"].get()
            phone = self.entries["phone"].get()
            email = self.entries["email"].get()
            address = self.entries["address"].get()
            username = self.entries["username"].get()
            password = self.entries["password"].get()
            status = "active" if self.tr('people.active') in self.status_combo.get() or "active" in self.status_combo.get().lower() else "inactive"
            
            # التحقق من الحقول المطلوبة
            if not name or not role or not salary:
                messagebox.showwarning(self.tr('people.warning'), self.tr('people.required_fields'))
                return
            
            try:
                salary_float = float(salary)
            except ValueError:
                messagebox.showwarning(self.tr('people.warning'), self.tr('people.enter_valid_salary'))
                return
            
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO staff (name, role, salary_base, payment_type, phone, email, address, status, hire_date, username, password)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (name, role, salary_float, payment_type, phone, email, address, status, datetime.now().strftime('%Y-%m-%d'), username, password)
                )
                conn.commit()
            
            self._load_staff_data()
            self.clear_form()
            messagebox.showinfo(self.tr('people.success'), self.tr('people.saved_successfully'))
            
        except Exception as e:
            messagebox.showerror(self.tr('people.error'), f"{self.tr('people.error')} {str(e)}")
    
    def update_staff(self):
        """تحديث بيانات الموظف"""
        if not self.editing_id:
            return
        
        try:
            name = self.entries["name"].get()
            role = self.entries["role"].get()
            salary = self.entries["salary_base"].get()
            payment_type = self.entries["payment_type"].get()
            phone = self.entries["phone"].get()
            email = self.entries["email"].get()
            address = self.entries["address"].get()
            username = self.entries["username"].get()
            password = self.entries["password"].get()
            status = "active" if self.tr('people.active') in self.status_combo.get() or "active" in self.status_combo.get().lower() else "inactive"
            
            if not name or not role or not salary:
                messagebox.showwarning(self.tr('people.warning'), self.tr('people.required_fields'))
                return
            
            try:
                salary_float = float(salary)
            except ValueError:
                messagebox.showwarning(self.tr('people.warning'), self.tr('people.enter_valid_salary'))
                return
            
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """UPDATE staff SET name=?, role=?, salary_base=?, payment_type=?, phone=?, email=?, address=?, status=?, updated_at=?, username=?, password=?
                       WHERE id=?""",
                    (name, role, salary_float, payment_type, phone, email, address, status, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), username, password, self.editing_id)
                )
                conn.commit()
            
            self._load_staff_data()
            self.clear_form()
            messagebox.showinfo(self.tr('people.success'), self.tr('people.updated_successfully'))
            
        except Exception as e:
            messagebox.showerror(self.tr('people.error'), f"{self.tr('people.error')} {str(e)}")
    
    def clear_form(self):
        """مسح النموذج"""
        for entry in self.entries.values():
            entry.delete(0, "end")
        
        self.status_combo.set(self.tr('people.active'))
        self.editing_id = None
        self.save_btn.configure(state="normal")
        self.update_btn.configure(state="disabled")

if __name__ == "__main__":
    app = PeopleManagerUI()
    app.mainloop()