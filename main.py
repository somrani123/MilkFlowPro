import customtkinter as ctk
import webbrowser
import subprocess
import os
import json
import sqlite3
from tkinter import messagebox

class MainSystem(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # إعداد المظهر العام
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        # تحميل الترجمات
        self.translations = {}
        self.current_language = 'ar'
        self.load_translations()
        
        self.title(self.tr('app.title'))
        self.geometry("1000x600")
        self.minsize(800, 500)
        
        self.main_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # شريط العنوان ومحدد اللغة
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=(0, 15))
        
        self.title_label = ctk.CTkLabel(self.header_frame, text=self.tr('app.subtitle'), font=("Arial", 18, "bold"))
        self.title_label.pack(side="right", padx=10)
        
        self.lang_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.lang_frame.pack(side="left", padx=10)
        
        ctk.CTkLabel(self.lang_frame, text=self.tr('language.label'), font=("Arial", 11)).pack(side="right", padx=5)
        self.lang_combo = ctk.CTkComboBox(self.lang_frame, 
                                          values=[self.tr('language.arabic.ar'), self.tr('language.french.ar')],
                                          command=self.change_language,
                                          width=100)
        self.lang_combo.pack(side="right", padx=5)
        self.lang_combo.set(self.tr('language.arabic.ar'))
        
        # 1. شريط البحث (محرك البحث)
        self.search_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.search_frame.pack(fill="x", pady=(0, 20))

        self.search_entry = ctk.CTkEntry(self.search_frame, placeholder_text=self.tr('search.placeholder'), height=50, font=("Arial", 12))
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.search_entry.bind("<Return>", lambda e: self.search_google())

        # زر بحث جوجل
        self.google_btn = ctk.CTkButton(self.search_frame, text=self.tr('search.google_btn'), fg_color="#EA4335", hover_color="#C5221F", width=120, height=50, font=("Arial", 11, "bold"), command=self.search_google)
        self.google_btn.pack(side="right", padx=5)

        # زر Gemini
        self.gemini_btn = ctk.CTkButton(self.search_frame, text=self.tr('search.gemini_btn'), fg_color="#4285F4", hover_color="#3367D6", width=120, height=50, font=("Arial", 11, "bold"), command=self.open_gemini)
        self.gemini_btn.pack(side="right", padx=5)

        # 2. حاوية الأزرار الرئيسية (المكعبات)
        self.main_buttons_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.main_buttons_frame.pack(fill="x", pady=(0, 15))

        btn_data = [
            ("inventory", "#27AE60", "#229954", "inventory_module_ui.py"),
            ("milk", "#F39C12", "#E67E22", "milk_module.py"),
            ("people", "#8E44AD", "#7D3C98", "people_module.py"),
            ("fleet", "#C0392B", "#A93226", "fleet_module.py")
        ]

        for i, (key, color, hover_color, filename) in enumerate(btn_data):
            btn = ctk.CTkButton(self.main_buttons_frame, text=self.tr(f'modules.{key}'), fg_color=color, hover_color=hover_color, height=90, font=("Arial", 16, "bold"), corner_radius=15,
                                command=lambda f=filename: self.open_module(f))
            btn.grid(row=0, column=i, padx=10, sticky="ew")
            self.main_buttons_frame.grid_columnconfigure(i, weight=1)
        
        # 3. حاوية الأزرار الإضافية
        self.extra_buttons_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.extra_buttons_frame.pack(fill="x")
        
        extra_btn_data = [
            ("account", "#E67E22", "#D35400", self.show_account),
            ("billing", "#9B59B6", "#8E44AD", self.show_billing),
            ("settings", "#3498DB", "#2980B9", self.show_settings),
            ("about", "#16A085", "#138D75", self.show_about),
            ("exit", "#7F8C8D", "#6C7A7D", self.exit_app)
        ]
        
        for i, (key, color, hover_color, command) in enumerate(extra_btn_data):
            btn = ctk.CTkButton(self.extra_buttons_frame, text=self.tr(f'modules.{key}'), fg_color=color, hover_color=hover_color, height=50, font=("Arial", 12, "bold"), corner_radius=10,
                                command=command)
            btn.grid(row=0, column=i, padx=10, sticky="ew")
            self.extra_buttons_frame.grid_columnconfigure(i, weight=1)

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
        self.title(self.tr('app.title'))
        self.title_label.configure(text=self.tr('app.subtitle'))
        self.lang_frame.winfo_children()[0].configure(text=self.tr('language.label'))
        self.search_entry.configure(placeholder_text=self.tr('search.placeholder'))
        self.google_btn.configure(text=self.tr('search.google_btn'))
        self.gemini_btn.configure(text=self.tr('search.gemini_btn'))
        
        # تحديث الأزرار الرئيسية
        btn_keys = ['inventory', 'milk', 'people', 'fleet']
        for i, key in enumerate(btn_keys):
            self.main_buttons_frame.winfo_children()[i].configure(text=self.tr(f'modules.{key}'))
        
        # تحديث الأزرار الإضافية
        extra_btn_keys = ['account', 'billing', 'settings', 'about', 'exit']
        for i, key in enumerate(extra_btn_keys):
            self.extra_buttons_frame.winfo_children()[i].configure(text=self.tr(f'modules.{key}'))
    
    # دالة البحث في جوجل
    def search_google(self):
        query = self.search_entry.get()
        if query:
            encoded_query = query.replace(" ", "+")
            url = f"https://www.google.com/search?q={encoded_query}"
            webbrowser.open(url)
        else:
            messagebox.showwarning(self.tr('messages.search_empty'), self.tr('messages.search_empty'))

    # دالة فتح Gemini
    def open_gemini(self):
        query = self.search_entry.get()
        if query:
            encoded_query = query.replace(" ", "+")
            url = f"https://gemini.google.com/app?q={encoded_query}"
        else:
            url = "https://gemini.google.com"
        webbrowser.open(url)

    # دالة فتح الموديلات
    def open_module(self, filename):
        if os.path.exists(filename):
            subprocess.Popen(["python", filename])
        else:
            messagebox.showerror(self.tr('messages.file_not_found'), f"{self.tr('messages.file_not_found')}: {filename}")
    
    # دالة عرض كشف الحساب
    def show_account(self):
        account_window = ctk.CTkToplevel(self)
        account_window.title(self.tr('modules.account'))
        account_window.geometry("800x600")
        
        # إطار البحث
        search_frame = ctk.CTkFrame(account_window)
        search_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(search_frame, text="اسم الفلاح / Nom du fermier:", font=("Arial", 12, "bold")).pack(side="right", padx=10)
        
        farmer_entry = ctk.CTkEntry(search_frame, placeholder_text="أدخل اسم الفلاح...", width=300, height=40)
        farmer_entry.pack(side="right", padx=10)
        
        def search_farmer():
            farmer_name = farmer_entry.get()
            if not farmer_name:
                messagebox.showwarning("تحذير", "الرجاء إدخال اسم الفلاح")
                return
            
            try:
                conn = sqlite3.connect('milk_operations.db')
                cursor = conn.cursor()
                
                # البحث عن الفلاح
                cursor.execute("SELECT id, name, zone FROM farmers WHERE name LIKE ?", (f'%{farmer_name}%',))
                farmer = cursor.fetchone()
                
                if not farmer:
                    messagebox.showinfo("نتيجة", "لم يتم العثور على الفلاح")
                    conn.close()
                    return
                
                farmer_id, farmer_name, zone = farmer
                
                # جلب المعاملات
                cursor.execute("""
                    SELECT date, item, qty, price, total 
                    FROM milk_transactions 
                    WHERE farmer_id = ? 
                    ORDER BY date DESC
                """, (farmer_id,))
                transactions = cursor.fetchall()
                
                # حساب المجموع
                cursor.execute("SELECT SUM(total) FROM milk_transactions WHERE farmer_id = ?", (farmer_id,))
                total_amount = cursor.fetchone()[0] or 0
                
                conn.close()
                
                # عرض النتائج
                result_frame = ctk.CTkFrame(account_window)
                result_frame.pack(fill="both", expand=True, padx=20, pady=10)
                
                # معلومات الفلاح
                info_frame = ctk.CTkFrame(result_frame)
                info_frame.pack(fill="x", pady=10)
                
                ctk.CTkLabel(info_frame, text=f"الاسم: {farmer_name}", font=("Arial", 14, "bold")).pack(side="right", padx=20)
                ctk.CTkLabel(info_frame, text=f"المنطقة: {zone}", font=("Arial", 12)).pack(side="right", padx=20)
                ctk.CTkLabel(info_frame, text=f"المجموع الكلي: {total_amount:.2f}", font=("Arial", 14, "bold"), text_color="#27AE60").pack(side="right", padx=20)
                
                # جدول المعاملات
                if transactions:
                    headers_frame = ctk.CTkFrame(result_frame)
                    headers_frame.pack(fill="x", pady=5)
                    
                    ctk.CTkLabel(headers_frame, text="التاريخ", width=150, font=("Arial", 11, "bold")).pack(side="right", padx=5)
                    ctk.CTkLabel(headers_frame, text="الصنف", width=100, font=("Arial", 11, "bold")).pack(side="right", padx=5)
                    ctk.CTkLabel(headers_frame, text="الكمية", width=80, font=("Arial", 11, "bold")).pack(side="right", padx=5)
                    ctk.CTkLabel(headers_frame, text="السعر", width=80, font=("Arial", 11, "bold")).pack(side="right", padx=5)
                    ctk.CTkLabel(headers_frame, text="المجموع", width=100, font=("Arial", 11, "bold")).pack(side="right", padx=5)
                    
                    for trans in transactions:
                        trans_frame = ctk.CTkFrame(result_frame)
                        trans_frame.pack(fill="x", pady=2)
                        
                        ctk.CTkLabel(trans_frame, text=trans[0], width=150).pack(side="right", padx=5)
                        ctk.CTkLabel(trans_frame, text=trans[1] or "-", width=100).pack(side="right", padx=5)
                        ctk.CTkLabel(trans_frame, text=str(trans[2]), width=80).pack(side="right", padx=5)
                        ctk.CTkLabel(trans_frame, text=str(trans[3]), width=80).pack(side="right", padx=5)
                        ctk.CTkLabel(trans_frame, text=str(trans[4]), width=100).pack(side="right", padx=5)
                else:
                    ctk.CTkLabel(result_frame, text="لا توجد معاملات", font=("Arial", 12)).pack(pady=20)
                
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
        
        search_btn = ctk.CTkButton(search_frame, text="بحث", command=search_farmer, width=100, height=40)
        search_btn.pack(side="right", padx=10)
        
        print_btn = ctk.CTkButton(search_frame, text="طباعة", command=lambda: print_transactions(farmer_entry), width=100, height=40, fg_color="#27AE60", hover_color="#229954")
        print_btn.pack(side="right", padx=10)
        
        def print_transactions(entry):
            farmer_name = entry.get()
            if not farmer_name:
                messagebox.showwarning("تحذير", "الرجاء إدخال اسم الفلاح أولاً")
                return
            
            try:
                conn = sqlite3.connect('milk_operations.db')
                cursor = conn.cursor()
                
                cursor.execute("SELECT id, name, zone FROM farmers WHERE name LIKE ?", (f'%{farmer_name}%',))
                farmer = cursor.fetchone()
                
                if not farmer:
                    messagebox.showinfo("نتيجة", "لم يتم العثور على الفلاح")
                    conn.close()
                    return
                
                farmer_id, farmer_name, zone = farmer
                
                cursor.execute("""
                    SELECT date, item, qty, price, total 
                    FROM milk_transactions 
                    WHERE farmer_id = ? 
                    ORDER BY date DESC
                """, (farmer_id,))
                transactions = cursor.fetchall()
                
                cursor.execute("SELECT SUM(total) FROM milk_transactions WHERE farmer_id = ?", (farmer_id,))
                total_amount = cursor.fetchone()[0] or 0
                
                conn.close()
                
                # إنشاء ملف HTML للطباعة
                html_content = f"""
                <html dir="rtl">
                <head>
                    <meta charset="UTF-8">
                    <title>كشف حساب - {farmer_name}</title>
                    <style>
                        body {{ font-family: Arial, sans-serif; margin: 20px; }}
                        h1 {{ text-align: center; color: #2C3E50; }}
                        .info {{ background: #ECF0F1; padding: 15px; border-radius: 5px; margin: 20px 0; }}
                        .info p {{ margin: 10px 0; font-size: 16px; }}
                        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                        th, td {{ border: 1px solid #BDC3C7; padding: 10px; text-align: center; }}
                        th {{ background: #3498DB; color: white; }}
                        tr:nth-child(even) {{ background: #F9F9F9; }}
                        .total {{ font-size: 20px; font-weight: bold; color: #27AE60; text-align: center; margin: 20px 0; }}
                        @media print {{ button {{ display: none; }} }}
                    </style>
                </head>
                <body>
                    <h1>كشف حساب الفلاح</h1>
                    <div class="info">
                        <p><strong>الاسم:</strong> {farmer_name}</p>
                        <p><strong>المنطقة:</strong> {zone}</p>
                        <p><strong>تاريخ التقرير:</strong> {str(__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M'))}</p>
                    </div>
                    
                    <table>
                        <tr>
                            <th>التاريخ</th>
                            <th>الصنف</th>
                            <th>الكمية</th>
                            <th>السعر</th>
                            <th>المجموع</th>
                        </tr>
                """
                
                for trans in transactions:
                    html_content += f"""
                        <tr>
                            <td>{trans[0]}</td>
                            <td>{trans[1] or '-'}</td>
                            <td>{trans[2]}</td>
                            <td>{trans[3]}</td>
                            <td>{trans[4]}</td>
                        </tr>
                    """
                
                html_content += f"""
                    </table>
                    <div class="total">المجموع الكلي: {total_amount:.2f}</div>
                    <button onclick="window.print()" style="padding: 10px 20px; font-size: 16px; cursor: pointer;">طباعة</button>
                </body>
                </html>
                """
                
                # حفظ الملف وفتحه
                html_file = "account_report.html"
                with open(html_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                webbrowser.open(f'file://{os.path.abspath(html_file)}')
                
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
    
    # دالة عرض الفوترة
    def show_billing(self):
        messagebox.showinfo(self.tr('modules.billing'), "ميزة الفوترة قيد التطوير\nFeature under development")
    
    # دالة عرض الإعدادات
    def show_settings(self):
        messagebox.showinfo(self.tr('modules.settings'), "ميزة الإعدادات قيد التطوير\nFeature under development")
    
    # دالة عرض معلومات البرنامج
    def show_about(self):
        about_text = f"{self.tr('about.title')}\n\n"
        about_text += f"{self.tr('about.version')} 1.0.0\n"
        about_text += f"{self.tr('about.developer')} SK\n\n"
        about_text += f"{self.tr('about.description')}"
        messagebox.showinfo(self.tr('about.title'), about_text)
    
    # دالة الخروج
    def exit_app(self):
        if messagebox.askyesno(self.tr('modules.exit'), "هل تريد الخروج من البرنامج؟\nVoulez-vous quitter l'application?"):
            self.destroy()

if __name__ == "__main__":
    app = MainSystem()
    app.mainloop()