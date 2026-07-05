import customtkinter as ctk
import sqlite3
from datetime import datetime
from tkinter import messagebox, ttk
import os
import csv
import json

class InventorySystemUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # إعداد المظهر العام
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        # تحميل الترجمات
        self.translations = {}
        self.current_language = 'ar'
        self.load_translations()
        
        self.title(self.tr('inventory.title'))
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        self.db_name = "inventory_system.db"
        self.current_category = "maintenance"
        self.editing_id = None
        
        self._init_db()
        self._setup_ui()
        self._load_inventory_data()
        self._update_operation_items()
    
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
        
    def _init_db(self):
        """تهيئة قاعدة البيانات"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            
            # جدول المخزون
            cursor.execute('''CREATE TABLE IF NOT EXISTS stock (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                category TEXT NOT NULL,
                                item TEXT NOT NULL,
                                qty REAL NOT NULL,
                                price REAL NOT NULL,
                                min_qty REAL DEFAULT 0,
                                unit TEXT,
                                supplier TEXT,
                                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                                updated_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
            
            # جدول سجل العمليات
            cursor.execute('''CREATE TABLE IF NOT EXISTS history (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                category TEXT NOT NULL,
                                item TEXT NOT NULL,
                                qty REAL NOT NULL,
                                price REAL NOT NULL,
                                type TEXT NOT NULL,
                                info TEXT,
                                created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
            
            conn.commit()
    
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
            text=self.tr('inventory.title'),
            font=("Arial", 24, "bold")
        )
        self.title_label.pack(side="right", padx=10)
        
        # محدد اللغة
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
        
        self.total_items_label = ctk.CTkLabel(
            self.stats_frame, 
            text=f"{self.tr('inventory.total_items')} 0",
            font=("Arial", 16, "bold"),
            text_color="#2C3E50"
        )
        self.total_items_label.pack(side="right", padx=20, pady=15)
        
        self.total_value_label = ctk.CTkLabel(
            self.stats_frame, 
            text=f"{self.tr('inventory.total_value')} 0",
            font=("Arial", 16, "bold"),
            text_color="#27AE60"
        )
        self.total_value_label.pack(side="right", padx=20, pady=15)
        
        self.low_stock_label = ctk.CTkLabel(
            self.stats_frame, 
            text=f"{self.tr('inventory.low_stock')} 0",
            font=("Arial", 16, "bold"),
            text_color="#E74C3C"
        )
        self.low_stock_label.pack(side="right", padx=20, pady=15)
        
        # إطار المحتوى الرئيسي
        self.content_frame = ctk.CTkFrame(self.main_container)
        self.content_frame.pack(fill="both", expand=True)
        
        # إطار النموذج (يسار)
        self.form_frame = ctk.CTkScrollableFrame(self.content_frame, width=400)
        self.form_frame.pack(side="left", fill="both", padx=(0, 10), pady=10)
        
        # عنوان النموذج
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.item_info'),
            font=("Arial", 18, "bold")
        ).pack(pady=(20, 15))
        
        # اختيار القسم
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.category'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2), padx=15)
        
        self.category_combo = ctk.CTkComboBox(
            self.form_frame,
            values=[f"{self.tr('inventory.maintenance')} | Maintenance", f"{self.tr('inventory.agriculture')} | Agriculture"],
            height=45,
            font=("Arial", 11),
            command=self._on_category_change
        )
        self.category_combo.set(f"{self.tr('inventory.maintenance')} | Maintenance")
        self.category_combo.pack(pady=(0, 8), padx=15, fill="x")
        
        # حقول الإدخال
        self._create_form_fields()
        
        # قسم عمليات الدخول والخروج
        self._create_stock_operations()
        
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
            ("item", self.tr('inventory.item_name')),
            ("qty", self.tr('inventory.quantity')),
            ("price", self.tr('inventory.price')),
            ("min_qty", self.tr('inventory.min_qty')),
            ("unit", self.tr('inventory.unit')),
            ("supplier", self.tr('inventory.supplier'))
        ]
        
        self.entries = {}
        for field_name, placeholder in fields:
            ctk.CTkLabel(
                self.form_frame, 
                text=placeholder,
                font=("Arial", 12, "bold"),
                anchor="e"
            ).pack(fill="x", pady=(8, 2), padx=15)
            
            entry = ctk.CTkEntry(
                self.form_frame, 
                placeholder_text=placeholder,
                height=45,
                font=("Arial", 11)
            )
            entry.pack(pady=(0, 8), padx=15, fill="x")
            self.entries[field_name] = entry
    
    def _create_stock_operations(self):
        """إنشاء قسم عمليات الدخول والخروج"""
        # فاصل
        ctk.CTkFrame(self.form_frame, height=2, fg_color="#BDC3C7").pack(fill="x", pady=15, padx=15)
        
        # عنوان القسم
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.stock_operations'),
            font=("Arial", 16, "bold")
        ).pack(pady=(10, 15))
        
        # اختيار المادة للعملية
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.item'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2), padx=15)
        
        self.operation_item_combo = ctk.CTkComboBox(
            self.form_frame,
            values=[],
            height=45,
            font=("Arial", 11),
            command=self._on_operation_item_select
        )
        self.operation_item_combo.pack(pady=(0, 8), padx=15, fill="x")
        
        # حقل رقم السيارة (يظهر فقط في مخزن الصيانة)
        self.car_number_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        self.car_number_frame.pack(fill="x", padx=15)
        
        ctk.CTkLabel(
            self.car_number_frame, 
            text=self.tr('inventory.car_number'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2))
        
        self.car_number_entry = ctk.CTkEntry(
            self.car_number_frame, 
            placeholder_text="مثال: 9876 تونس 123",
            height=45,
            font=("Arial", 11)
        )
        self.car_number_entry.pack(pady=(0, 8), fill="x")
        
        # حقل اسم الفلاح (يظهر فقط في مخزن المواد الفلاحية)
        self.farmer_name_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        self.farmer_name_frame.pack(fill="x", padx=15)
        
        ctk.CTkLabel(
            self.farmer_name_frame, 
            text=self.tr('inventory.farmer_name'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2))
        
        self.farmer_name_entry = ctk.CTkEntry(
            self.farmer_name_frame, 
            placeholder_text=self.tr('inventory.farmer_name'),
            height=45,
            font=("Arial", 11)
        )
        self.farmer_name_entry.pack(pady=(0, 8), fill="x")
        
        # حقل الكمية للعملية
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.quantity'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2), padx=15)
        
        self.operation_qty_entry = ctk.CTkEntry(
            self.form_frame, 
            placeholder_text=self.tr('inventory.quantity'),
            height=45,
            font=("Arial", 11)
        )
        self.operation_qty_entry.pack(pady=(0, 8), padx=15, fill="x")
        
        # أزرار العمليات
        ops_buttons_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        ops_buttons_frame.pack(fill="x", pady=(15, 20), padx=15)
        
        self.stock_in_btn = ctk.CTkButton(
            ops_buttons_frame,
            text=f"📥 {self.tr('inventory.stock_in')}",
            fg_color="#27AE60",
            hover_color="#229954",
            height=50,
            font=("Arial", 14, "bold"),
            command=self._stock_in
        )
        self.stock_in_btn.pack(fill="x", pady=5)
        
        self.stock_out_btn = ctk.CTkButton(
            ops_buttons_frame,
            text=f"📤 {self.tr('inventory.stock_out')}",
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=50,
            font=("Arial", 14, "bold"),
            command=self._stock_out
        )
        self.stock_out_btn.pack(fill="x", pady=5)
        
        # تحديث عرض رقم السيارة بناءً على القسم
        self._update_car_number_visibility()
    
    def _update_car_number_visibility(self):
        """تحديث ظهور حقول رقم السيارة واسم الفلاح"""
        if self.current_category == "maintenance":
            self.car_number_frame.pack(fill="x", padx=15)
            self.farmer_name_frame.pack_forget()
        elif self.current_category == "agriculture":
            self.car_number_frame.pack_forget()
            self.farmer_name_frame.pack(fill="x", padx=15)
    
    def _on_operation_item_select(self, choice):
        """عند اختيار مادة للعملية"""
        pass
    
    def _update_operation_items(self):
        """تحديث قائمة المواد للعمليات"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT item FROM stock WHERE category = ? AND qty > 0 ORDER BY item",
                    (self.current_category,)
                )
                items = [row[0] for row in cursor.fetchall()]
                self.operation_item_combo.configure(values=items)
                if items:
                    self.operation_item_combo.set(items[0])
                else:
                    self.operation_item_combo.set("")
        except Exception as e:
            print(f"Error updating operation items: {e}")
    
    def _stock_in(self):
        """عملية دخول (شراء)"""
        try:
            item = self.operation_item_combo.get()
            qty = self.operation_qty_entry.get()
            
            if not item or not qty:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.select_item'))
                return
            
            try:
                qty_float = float(qty)
            except ValueError:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.enter_qty'))
                return
            
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                
                # الحصول على السعر الحالي
                cursor.execute("SELECT price FROM stock WHERE category = ? AND item = ?", (self.current_category, item))
                price_row = cursor.fetchone()
                if not price_row:
                    messagebox.showerror(self.tr('inventory.error'), self.tr('inventory.item_not_found'))
                    return
                price = price_row[0]
                
                # تحديث الكمية
                cursor.execute(
                    "UPDATE stock SET qty = qty + ?, updated_at = ? WHERE category = ? AND item = ?",
                    (qty_float, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), self.current_category, item)
                )
                
                # تسجيل العملية في السجل
                info = "دخول مخزون"
                cursor.execute(
                    """INSERT INTO history (category, item, qty, price, type, info)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (self.current_category, item, qty_float, price, "دخول", info)
                )
                
                conn.commit()
            
            self._load_inventory_data()
            self._update_operation_items()
            self.operation_qty_entry.delete(0, "end")
            messagebox.showinfo(self.tr('inventory.success'), f"{self.tr('inventory.stock_in_success')} {qty_float} {item} {self.tr('inventory.added_successfully')}")
            
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def _stock_out(self):
        """عملية خروج (بيع)"""
        try:
            item = self.operation_item_combo.get()
            qty = self.operation_qty_entry.get()
            
            if not item or not qty:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.select_item'))
                return
            
            # التحقق من رقم السيارة في مخزن الصيانة
            car_number = ""
            if self.current_category == "maintenance":
                car_number = self.car_number_entry.get()
                if not car_number:
                    messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.enter_car_number'))
                    return
                
                # التحقق من أن رقم السيارة مسجل في نظام الصيانة
                try:
                    with sqlite3.connect("maintenance_system.db") as conn:
                        cursor = conn.execute("SELECT plate_number FROM vehicles WHERE plate_number = ?", (car_number,))
                        if not cursor.fetchone():
                            messagebox.showerror(self.tr('inventory.error'), f"{self.tr('inventory.car_not_registered')}: {car_number}")
                            return
                except Exception as e:
                    messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ في التحقق من رقم السيارة: {str(e)}")
                    return
            
            # التحقق من اسم الفلاح في مخزن المواد الفلاحية
            farmer_name = ""
            if self.current_category == "agriculture":
                farmer_name = self.farmer_name_entry.get()
                if not farmer_name:
                    messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.enter_farmer_name'))
                    return
                
                # التحقق من أن اسم الفلاح مسجل في نظام الحليب
                try:
                    with sqlite3.connect("milk_operations.db") as conn:
                        cursor = conn.execute("SELECT name FROM farmers WHERE name = ?", (farmer_name,))
                        if not cursor.fetchone():
                            messagebox.showerror(self.tr('inventory.error'), f"{self.tr('inventory.farmer_not_registered')}: {farmer_name}")
                            return
                except Exception as e:
                    messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ في التحقق من اسم الفلاح: {str(e)}")
                    return
            
            try:
                qty_float = float(qty)
            except ValueError:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.enter_qty'))
                return
            
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                
                # التحقق من الكمية المتاحة
                cursor.execute("SELECT qty, price FROM stock WHERE category = ? AND item = ?", (self.current_category, item))
                row = cursor.fetchone()
                if not row:
                    messagebox.showerror(self.tr('inventory.error'), self.tr('inventory.item_not_found'))
                    return
                
                current_qty, price = row
                if current_qty < qty_float:
                    messagebox.showerror(self.tr('inventory.error'), self.tr('inventory.insufficient_stock'))
                    return
                
                # تحديث الكمية
                cursor.execute(
                    "UPDATE stock SET qty = qty - ?, updated_at = ? WHERE category = ? AND item = ?",
                    (qty_float, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), self.current_category, item)
                )
                
                # تسجيل العملية في السجل مع رقم السيارة أو اسم الفلاح
                info = ""
                if car_number:
                    info = f"خروج مخزون - {car_number}"
                elif farmer_name:
                    info = f"خروج مخزون - {farmer_name}"
                else:
                    info = "خروج مخزون"
                
                cursor.execute(
                    """INSERT INTO history (category, item, qty, price, type, info)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (self.current_category, item, qty_float, price, "خروج", info)
                )
                
                conn.commit()
            
            self._load_inventory_data()
            self._update_operation_items()
            self.operation_qty_entry.delete(0, "end")
            if self.current_category == "maintenance":
                self.car_number_entry.delete(0, "end")
            elif self.current_category == "agriculture":
                self.farmer_name_entry.delete(0, "end")
            messagebox.showinfo(self.tr('inventory.success'), f"{self.tr('inventory.stock_out_success')} {qty_float} {item} {self.tr('inventory.added_successfully')}")
            
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def _create_form_buttons(self):
        """إنشاء أزرار النموذج"""
        buttons_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        buttons_frame.pack(fill="x", pady=(20, 30), padx=15)
        
        # عنوان قسم الأزرار
        ctk.CTkLabel(
            buttons_frame,
            text=self.tr('inventory.actions'),
            font=("Arial", 14, "bold")
        ).pack(pady=(0, 10), anchor="e")
        
        self.save_btn = ctk.CTkButton(
            buttons_frame,
            text=f"➕ {self.tr('inventory.add_item')}",
            fg_color="#27AE60",
            hover_color="#229954",
            height=50,
            font=("Arial", 15, "bold"),
            command=self.save_item
        )
        self.save_btn.pack(fill="x", pady=8)
        
        self.update_btn = ctk.CTkButton(
            buttons_frame,
            text=f"✏️ {self.tr('inventory.update_item')}",
            fg_color="#3498DB",
            hover_color="#2980B9",
            height=50,
            font=("Arial", 15, "bold"),
            command=self.update_item,
            state="disabled"
        )
        self.update_btn.pack(fill="x", pady=8)
        
        self.clear_btn = ctk.CTkButton(
            buttons_frame,
            text=f"🗑️ {self.tr('inventory.clear_form')}",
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
            text=f"{self.tr('inventory.search')}:",
            font=("Arial", 12, "bold")
        ).pack(side="right", padx=5)
        
        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text=self.tr('inventory.search_placeholder'),
            height=35,
            width=300
        )
        self.search_entry.pack(side="right", padx=5)
        self.search_entry.bind("<KeyRelease>", self._filter_table)
        
        refresh_btn = ctk.CTkButton(
            search_frame,
            text=self.tr('inventory.refresh'),
            width=80,
            height=35,
            command=self._load_inventory_data
        )
        refresh_btn.pack(side="right", padx=5)
    
    def _create_table(self):
        """إنشاء جدول عرض المواد"""
        # إطار الجدول
        table_container = ctk.CTkFrame(self.table_frame)
        table_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # استخدام Treeview من tkinter
        self.tree = ttk.Treeview(
            table_container,
            columns=("id", "item", "qty", "price", "unit", "supplier"),
            show="headings",
            height=20
        )
        
        # إعداد الأعمدة
        self.tree.heading("id", text="ID")
        self.tree.heading("item", text=self.tr('inventory.item'))
        self.tree.heading("qty", text=self.tr('inventory.quantity'))
        self.tree.heading("price", text=self.tr('inventory.price'))
        self.tree.heading("unit", text=self.tr('inventory.unit'))
        self.tree.heading("supplier", text=self.tr('inventory.supplier'))
        
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("item", width=200, anchor="e")
        self.tree.column("qty", width=100, anchor="center")
        self.tree.column("price", width=100, anchor="center")
        self.tree.column("unit", width=80, anchor="center")
        self.tree.column("supplier", width=150, anchor="e")
        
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
            text=self.tr('inventory.edit'),
            fg_color="#F39C12",
            hover_color="#E67E22",
            width=100,
            height=35,
            command=self._edit_selected
        )
        edit_btn.pack(side="right", padx=5)
        
        delete_btn = ctk.CTkButton(
            toolbar_frame,
            text=self.tr('inventory.delete'),
            fg_color="#E74C3C",
            hover_color="#C0392B",
            width=100,
            height=35,
            command=self._delete_selected
        )
        delete_btn.pack(side="right", padx=5)
        
        export_btn = ctk.CTkButton(
            toolbar_frame,
            text=self.tr('inventory.export'),
            fg_color="#9B59B6",
            hover_color="#8E44AD",
            width=100,
            height=35,
            command=self._export_data
        )
        export_btn.pack(side="right", padx=5)
    
    def _on_category_change(self, choice):
        """عند تغيير القسم"""
        if self.tr('inventory.maintenance') in choice or "Maintenance" in choice:
            self.current_category = "maintenance"
        else:
            self.current_category = "agriculture"
        self._load_inventory_data()
        self._update_operation_items()
        self._update_car_number_visibility()
    
    def change_language(self, choice):
        """تغيير اللغة"""
        if choice == self.tr('language.arabic.ar'):
            self.current_language = 'ar'
        elif choice == self.tr('language.french.ar'):
            self.current_language = 'fr'
        self.refresh_ui()
    
    def refresh_ui(self):
        """تحديث الواجهة باللغة المختارة"""
        self.title(self.tr('inventory.title'))
        self.title_label.configure(text=self.tr('inventory.title'))
        self.lang_frame.winfo_children()[0].configure(text=self.tr('language.label'))
        self.lang_combo.configure(values=[self.tr('language.arabic.ar'), self.tr('language.french.ar')])
        
        # تحديث الإحصائيات
        self._load_inventory_data()
        
        # تحديث حقول النموذج
        self._refresh_form_fields()
        
        # تحديث قسم العمليات
        self._refresh_stock_operations()
        
        # تحديث الأزرار
        self._refresh_buttons()
        
        # تحديث شريط البحث
        self._refresh_search_bar()
        
        # تحديث الجدول
        self._refresh_table()
        
        # تحديث القائمة المنسدلة للقسم
        self.category_combo.configure(values=[f"{self.tr('inventory.maintenance')} | Maintenance", f"{self.tr('inventory.agriculture')} | Agriculture"])
        current_value = self.category_combo.get()
        if self.tr('inventory.maintenance') in current_value or "Maintenance" in current_value:
            self.category_combo.set(f"{self.tr('inventory.maintenance')} | Maintenance")
        else:
            self.category_combo.set(f"{self.tr('inventory.agriculture')} | Agriculture")
    
    def _refresh_form_fields(self):
        """تحديث حقول النموذج"""
        # إعادة إنشاء حقول النموذج لتحديث النصوص
        for widget in self.form_frame.winfo_children():
            widget.destroy()
        
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.item_info'),
            font=("Arial", 18, "bold")
        ).pack(pady=(20, 15))
        
        ctk.CTkLabel(
            self.form_frame, 
            text=self.tr('inventory.category'),
            font=("Arial", 12, "bold"),
            anchor="e"
        ).pack(fill="x", pady=(8, 2), padx=15)
        
        self.category_combo = ctk.CTkComboBox(
            self.form_frame,
            values=[f"{self.tr('inventory.maintenance')} | Maintenance", f"{self.tr('inventory.agriculture')} | Agriculture"],
            height=45,
            font=("Arial", 11),
            command=self._on_category_change
        )
        if self.current_category == "maintenance":
            self.category_combo.set(f"{self.tr('inventory.maintenance')} | Maintenance")
        else:
            self.category_combo.set(f"{self.tr('inventory.agriculture')} | Agriculture")
        self.category_combo.pack(pady=(0, 8), padx=15, fill="x")
        
        self._create_form_fields()
        self._create_stock_operations()
        self._create_form_buttons()
    
    def _refresh_stock_operations(self):
        """تحديث قسم العمليات"""
        # يتم تحديثه في _refresh_form_fields
        pass
    
    def _refresh_buttons(self):
        """تحديث الأزرار"""
        # يتم تحديثه في _refresh_form_fields
        pass
    
    def _refresh_search_bar(self):
        """تحديث شريط البحث"""
        # يتم تحديثه في _create_search_bar
        pass
    
    def _refresh_table(self):
        """تحديث الجدول"""
        # تحديث عناوين الأعمدة
        self.tree.heading("item", text=self.tr('inventory.item'))
        self.tree.heading("qty", text=self.tr('inventory.quantity'))
        self.tree.heading("price", text=self.tr('inventory.price'))
        self.tree.heading("unit", text=self.tr('inventory.unit'))
        self.tree.heading("supplier", text=self.tr('inventory.supplier'))
    
    def _load_inventory_data(self):
        """تحميل بيانات المخزون"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, item, qty, price, unit, supplier FROM stock WHERE category = ? ORDER BY id DESC",
                    (self.current_category,)
                )
                inventory_data = cursor.fetchall()
                
                # تحديث الجدول
                for item in self.tree.get_children():
                    self.tree.delete(item)
                
                for row in inventory_data:
                    self.tree.insert("", "end", values=row)
                
                # تحديث الإحصائيات
                cursor.execute("SELECT COUNT(*) FROM stock WHERE category = ?", (self.current_category,))
                total = cursor.fetchone()[0]
                
                cursor.execute("SELECT SUM(qty * price) FROM stock WHERE category = ?", (self.current_category,))
                total_value = cursor.fetchone()[0] or 0
                
                cursor.execute("SELECT COUNT(*) FROM stock WHERE category = ? AND qty <= min_qty", (self.current_category,))
                low_stock = cursor.fetchone()[0]
                
                self.total_items_label.configure(text=f"{self.tr('inventory.total_items')} {total}")
                self.total_value_label.configure(text=f"{self.tr('inventory.total_value')} {total_value:,.2f}")
                self.low_stock_label.configure(text=f"{self.tr('inventory.low_stock')} {low_stock}")
                
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ في تحميل البيانات: {str(e)}")
    
    def _filter_table(self, event=None):
        """فلترة الجدول"""
        search_text = self.search_entry.get().lower()
        
        for item in self.tree.get_children():
            values = self.tree.item(item)["values"]
            item_name = str(values[1]).lower()
            
            if search_text in item_name:
                self.tree.item(item, tags="visible")
            else:
                self.tree.delete(item)
    
    def _on_row_select(self, event):
        """عند تحديد صف"""
        pass
    
    def _edit_selected(self):
        """تعديل المادة المحددة"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.select_to_edit'))
            return
        
        item = self.tree.item(selected[0])
        values = item["values"]
        
        self.editing_id = values[0]
        
        # تحميل البيانات في النموذج
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT item, qty, price, min_qty, unit, supplier FROM stock WHERE id = ?",
                    (self.editing_id,)
                )
                data = cursor.fetchone()
                
                if data:
                    self.entries["item"].delete(0, "end")
                    self.entries["item"].insert(0, data[0])
                    
                    self.entries["qty"].delete(0, "end")
                    self.entries["qty"].insert(0, str(data[1]))
                    
                    self.entries["price"].delete(0, "end")
                    self.entries["price"].insert(0, str(data[2]))
                    
                    self.entries["min_qty"].delete(0, "end")
                    self.entries["min_qty"].insert(0, str(data[3]) if data[3] else "")
                    
                    self.entries["unit"].delete(0, "end")
                    self.entries["unit"].insert(0, data[4] or "")
                    
                    self.entries["supplier"].delete(0, "end")
                    self.entries["supplier"].insert(0, data[5] or "")
                    
                    # تفعيل زر التحديث
                    self.save_btn.configure(state="disabled")
                    self.update_btn.configure(state="normal")
                    
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def _delete_selected(self):
        """حذف المادة المحددة"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.select_to_delete'))
            return
        
        item = self.tree.item(selected[0])
        item_id = item["values"][0]
        item_name = item["values"][1]
        
        if messagebox.askyesno(
            self.tr('inventory.confirm_delete'),
            f"{self.tr('inventory.delete_confirm_msg')} {item_name}؟"
        ):
            try:
                with sqlite3.connect(self.db_name) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM stock WHERE id = ?", (item_id,))
                    conn.commit()
                
                self._load_inventory_data()
                messagebox.showinfo(self.tr('inventory.success'), self.tr('inventory.deleted_successfully'))
                
            except Exception as e:
                messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def _export_data(self):
        """تصدير البيانات"""
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM stock WHERE category = ?", (self.current_category,))
                data = cursor.fetchall()
                
                # إنشاء ملف CSV
                filename = f"inventory_export_{self.current_category}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                
                with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Category", "Item", "Qty", "Price", "Min Qty", "Unit", "Supplier", "Created At", "Updated At"])
                    writer.writerows(data)
                
                messagebox.showinfo(self.tr('inventory.success'), f"{self.tr('inventory.exported_successfully')} {filename}")
                
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def save_item(self):
        """حفظ مادة جديدة"""
        try:
            item = self.entries["item"].get()
            qty = self.entries["qty"].get()
            price = self.entries["price"].get()
            min_qty = self.entries["min_qty"].get()
            unit = self.entries["unit"].get()
            supplier = self.entries["supplier"].get()
            
            # التحقق من الحقول المطلوبة
            if not item or not qty or not price:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.required_fields'))
                return
            
            try:
                qty_float = float(qty)
                price_float = float(price)
                min_qty_float = float(min_qty) if min_qty else 0
            except ValueError:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.invalid_number'))
                return
            
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO stock (category, item, qty, price, min_qty, unit, supplier)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (self.current_category, item, qty_float, price_float, min_qty_float, unit, supplier)
                )
                conn.commit()
            
            self._load_inventory_data()
            self.clear_form()
            messagebox.showinfo(self.tr('inventory.success'), self.tr('inventory.added_successfully'))
            
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def update_item(self):
        """تحديث بيانات المادة"""
        if not self.editing_id:
            return
        
        try:
            item = self.entries["item"].get()
            qty = self.entries["qty"].get()
            price = self.entries["price"].get()
            min_qty = self.entries["min_qty"].get()
            unit = self.entries["unit"].get()
            supplier = self.entries["supplier"].get()
            
            if not item or not qty or not price:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.required_fields'))
                return
            
            try:
                qty_float = float(qty)
                price_float = float(price)
                min_qty_float = float(min_qty) if min_qty else 0
            except ValueError:
                messagebox.showwarning(self.tr('inventory.warning'), self.tr('inventory.invalid_number'))
                return
            
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """UPDATE stock SET item=?, qty=?, price=?, min_qty=?, unit=?, supplier=?, updated_at=?
                       WHERE id=?""",
                    (item, qty_float, price_float, min_qty_float, unit, supplier, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), self.editing_id)
                )
                conn.commit()
            
            self._load_inventory_data()
            self.clear_form()
            messagebox.showinfo(self.tr('inventory.success'), self.tr('inventory.updated_successfully'))
            
        except Exception as e:
            messagebox.showerror(self.tr('inventory.error'), f"حدث خطأ: {str(e)}")
    
    def clear_form(self):
        """مسح النموذج"""
        for entry in self.entries.values():
            entry.delete(0, "end")
        
        self.editing_id = None
        self.save_btn.configure(state="normal")
        self.update_btn.configure(state="disabled")

if __name__ == "__main__":
    app = InventorySystemUI()
    app.mainloop()