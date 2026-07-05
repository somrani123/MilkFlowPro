import customtkinter as ctk
import os
import json
import hashlib
import secrets
from datetime import datetime, timedelta
import sqlite3

# --- الإعدادات ---
DB_FILE = "license.json"
ADMIN_KEY = "admin19A"
LOG_FILE = "activity_log.json"
USERS_DB = "users.db"

# --- تهيئة قاعدة بيانات المستخدمين ---
def init_users_db():
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            details TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    conn.commit()
    
    # التحقق من وجود مستخدم admin وإنشاؤه إذا لم يكن موجوداً
    cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    admin_count = cursor.fetchone()[0]
    
    if admin_count == 0:
        admin_password = hash_password("admin123")
        cursor.execute("""
            INSERT INTO users (username, password_hash, role, is_active)
            VALUES (?, ?, ?, 1)
        """, ("admin", admin_password, "admin"))
        conn.commit()
        print("تم إنشاء مستخدم admin افتراضي: admin / admin123")
    
    conn.close()

# --- دوال التشفير ---
def hash_password(password):
    """تشفير كلمة المرور باستخدام SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    """التحقق من كلمة المرور"""
    return hash_password(password) == hashed

def generate_secure_code(length=16):
    """توليد كود آمن"""
    return secrets.token_urlsafe(length)

# --- دوال إدارة البيانات ---
def get_data():
    if not os.path.exists(DB_FILE):
        return {"status": "demo", "user_code": "user123", "license_key": None, "expires_at": None}
    with open(DB_FILE, "r") as f: 
        try:
            return json.load(f)
        except:
            return {"status": "demo", "user_code": "user123", "license_key": None, "expires_at": None}

def save_data(data):
    with open(DB_FILE, "w") as f: 
        json.dump(data, f, indent=4)

# --- دوال إدارة المستخدمين ---
def add_user(username, password, role='user', expires_days=None):
    """إضافة مستخدم جديد"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    try:
        password_hash = hash_password(password)
        expires_at = None
        if expires_days:
            expires_at = (datetime.now() + timedelta(days=expires_days)).isoformat()
        
        cursor.execute("""
            INSERT INTO users (username, password_hash, role, expires_at)
            VALUES (?, ?, ?, ?)
        """, (username, password_hash, role, expires_at))
        conn.commit()
        log_activity(None, f"User created: {username}", f"Role: {role}")
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def verify_user(username, password):
    """التحقق من بيانات المستخدم"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, password_hash, role, expires_at, is_active 
            FROM users 
            WHERE username = ?
        """, (username,))
        result = cursor.fetchone()
        
        if not result:
            return None
        
        user_id, password_hash, role, expires_at, is_active = result
        
        # التحقق من كلمة المرور
        if not verify_password(password, password_hash):
            return None
        
        # التحقق من حالة الحساب
        if not is_active:
            return {"error": "account_disabled"}
        
        # التحقق من تاريخ الانتهاء
        if expires_at:
            expires_date = datetime.fromisoformat(expires_at)
            if datetime.now() > expires_date:
                return {"error": "account_expired"}
        
        return {"id": user_id, "username": username, "role": role}
    finally:
        conn.close()

def get_all_users():
    """جلب جميع المستخدمين"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, username, role, created_at, expires_at, is_active 
        FROM users 
        ORDER BY created_at DESC
    """)
    users = cursor.fetchall()
    conn.close()
    return users

def delete_user(user_id):
    """حذف مستخدم"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def toggle_user_status(user_id):
    """تفعيل/تعطيل مستخدم"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE users 
        SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END 
        WHERE id = ?
    """, (user_id,))
    conn.commit()
    conn.close()

# --- دوال سجل النشاطات ---
def log_activity(user_id, action, details=None):
    """تسجيل نشاط"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO activity_log (user_id, action, details)
        VALUES (?, ?, ?)
    """, (user_id, action, details))
    conn.commit()
    conn.close()

def get_activity_log(limit=50):
    """جلب سجل النشاطات"""
    conn = sqlite3.connect(USERS_DB)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.timestamp, a.action, a.details, u.username 
        FROM activity_log a
        LEFT JOIN users u ON a.user_id = u.id
        ORDER BY a.timestamp DESC
        LIMIT ?
    """, (limit,))
    logs = cursor.fetchall()
    conn.close()
    return logs

# --- التحقق من الترخيص ---
def check_license():
    """التحقق من حالة الترخيص"""
    data = get_data()
    
    # التحقق من تاريخ الانتهاء
    if data.get("expires_at"):
        expires_date = datetime.fromisoformat(data["expires_at"])
        if datetime.now() > expires_date:
            return {"status": "expired", "message": "انتهت صلاحية الترخيص"}
    
    return {"status": data.get("status", "demo"), "message": "الترخيص ساري"}

# --- الواجهة ---
class MilkSystem(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # إعداد المظهر
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        self.title("MILK SYSTEM - نظام الترخيص")
        self.geometry("600x500")
        self.minsize(500, 400)
        
        # تهيئة قاعدة البيانات
        init_users_db()
        
        # التحقق من الترخيص
        license_status = check_license()
        if license_status["status"] == "expired":
            self.show_expired_license(license_status["message"])
            return
        
        # المتغيرات
        self.current_user = None
        self.login_success = False
        
        # إنشاء الحاوية الرئيسية
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # شريط العنوان
        self.header_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=(0, 20))
        
        self.title_label = ctk.CTkLabel(self.header_frame, text="نظام الترخيص - MILK SYSTEM", 
                                        font=("Arial", 20, "bold"), text_color="#2C3E50")
        self.title_label.pack()
        
        # حالة الترخيص
        license_text = f"حالة الترخيص: {license_status['message']}"
        self.license_label = ctk.CTkLabel(self.header_frame, text=license_text, 
                                          font=("Arial", 11), text_color="#27AE60")
        self.license_label.pack(pady=5)
        
        # إنشاء التبويبات
        self.tabview = ctk.CTkTabview(self.main_container)
        self.tabview.pack(fill="both", expand=True)
        
        tab_login = self.tabview.add("تسجيل الدخول")
        tab_admin = self.tabview.add("لوحة المدير")
        tab_users = self.tabview.add("إدارة المستخدمين")
        tab_logs = self.tabview.add("سجل النشاطات")
        
        # --- محتوى تبويب تسجيل الدخول ---
        self.setup_login_tab(tab_login)
        
        # --- محتوى تبويب المدير ---
        self.setup_admin_tab(tab_admin)
        
        # --- محتوى تبويب إدارة المستخدمين ---
        self.setup_users_tab(tab_users)
        
        # --- محتوى تبويب سجل النشاطات ---
        self.setup_logs_tab(tab_logs)
    
    def setup_login_tab(self, tab):
        """إعداد تبويب تسجيل الدخول"""
        login_frame = ctk.CTkFrame(tab, fg_color="transparent")
        login_frame.pack(fill="both", expand=True, pady=20)
        
        ctk.CTkLabel(login_frame, text="اسم المستخدم:", font=("Arial", 14, "bold")).pack(pady=10)
        self.username_entry = ctk.CTkEntry(login_frame, width=300, height=40, placeholder_text="أدخل اسم المستخدم")
        self.username_entry.pack(pady=5)
        
        ctk.CTkLabel(login_frame, text="كلمة المرور:", font=("Arial", 14, "bold")).pack(pady=10)
        self.password_entry = ctk.CTkEntry(login_frame, width=300, height=40, show="*", placeholder_text="أدخل كلمة المرور")
        self.password_entry.pack(pady=5)
        
        ctk.CTkButton(login_frame, text="تسجيل الدخول", command=self.login_user, 
                      height=50, width=200, font=("Arial", 14, "bold"), 
                      fg_color="#27AE60", hover_color="#229954").pack(pady=20)
        
        self.login_msg = ctk.CTkLabel(login_frame, text="", font=("Arial", 12))
        self.login_msg.pack(pady=10)
        
        # معلومات إضافية
        info_frame = ctk.CTkFrame(login_frame, fg_color="#ECF0F1")
        info_frame.pack(fill="x", pady=20, padx=20)
        
        ctk.CTkLabel(info_frame, text="معلومات الدخول الافتراضية:", font=("Arial", 11, "bold")).pack(pady=5)
        ctk.CTkLabel(info_frame, text="المستخدم: admin | كلمة المرور: admin123", font=("Arial", 10)).pack(pady=2)
    
    def setup_admin_tab(self, tab):
        """إعداد تبويب المدير"""
        # إضافة العناصر مباشرة إلى التبويب
        ctk.CTkLabel(tab, text="كود المبرمج (Admin):", font=("Arial", 14, "bold")).pack(pady=10)
        self.a_code = ctk.CTkEntry(tab, show="*", width=300, height=40)
        self.a_code.pack(pady=5)
        
        ctk.CTkLabel(tab, text="تغيير كود المستخدم (اختياري):", font=("Arial", 14, "bold")).pack(pady=10)
        self.new_user_code = ctk.CTkEntry(tab, width=300, height=40)
        self.new_user_code.pack(pady=5)
        
        ctk.CTkLabel(tab, text="مدة الترخيص (أيام):", font=("Arial", 14, "bold")).pack(pady=10)
        self.license_days = ctk.CTkEntry(tab, width=300, height=40, placeholder_text="مثال: 365")
        self.license_days.pack(pady=5)
        
        self.update_btn = ctk.CTkButton(tab, text="تحديث وتفعيل (Full)", command=self.update_system, 
                      height=50, width=250, font=("Arial", 14, "bold"), 
                      fg_color="#E67E22", hover_color="#D35400")
        self.update_btn.pack(pady=20)
        
        self.a_msg = ctk.CTkLabel(tab, text="", font=("Arial", 12))
        self.a_msg.pack(pady=10)
    
    def setup_users_tab(self, tab):
        """إعداد تبويب إدارة المستخدمين"""
        users_frame = ctk.CTkFrame(tab, fg_color="transparent")
        users_frame.pack(fill="both", expand=True, pady=20)
        
        # قسم إضافة مستخدم
        add_frame = ctk.CTkFrame(users_frame, fg_color="#ECF0F1")
        add_frame.pack(fill="x", pady=10, padx=10)
        
        ctk.CTkLabel(add_frame, text="إضافة مستخدم جديد", font=("Arial", 14, "bold")).pack(pady=10)
        
        input_frame = ctk.CTkFrame(add_frame, fg_color="transparent")
        input_frame.pack(pady=5)
        
        ctk.CTkLabel(input_frame, text="اسم المستخدم:").grid(row=0, column=0, padx=5, pady=5)
        self.new_username = ctk.CTkEntry(input_frame, width=150)
        self.new_username.grid(row=0, column=1, padx=5, pady=5)
        
        ctk.CTkLabel(input_frame, text="كلمة المرور:").grid(row=0, column=2, padx=5, pady=5)
        self.new_password = ctk.CTkEntry(input_frame, width=150, show="*")
        self.new_password.grid(row=0, column=3, padx=5, pady=5)
        
        ctk.CTkLabel(input_frame, text="الدور:").grid(row=1, column=0, padx=5, pady=5)
        self.new_role = ctk.CTkComboBox(input_frame, values=["user", "admin"], width=150)
        self.new_role.set("user")
        self.new_role.grid(row=1, column=1, padx=5, pady=5)
        
        ctk.CTkLabel(input_frame, text="المدة (أيام):").grid(row=1, column=2, padx=5, pady=5)
        self.new_expires = ctk.CTkEntry(input_frame, width=150, placeholder_text="اختياري")
        self.new_expires.grid(row=1, column=3, padx=5, pady=5)
        
        ctk.CTkButton(add_frame, text="إضافة مستخدم", command=self.add_new_user, 
                      fg_color="#27AE60", hover_color="#229954").pack(pady=10)
        
        self.user_msg = ctk.CTkLabel(add_frame, text="", font=("Arial", 11))
        self.user_msg.pack(pady=5)
        
        # قسم قائمة المستخدمين
        list_frame = ctk.CTkFrame(users_frame)
        list_frame.pack(fill="both", expand=True, pady=10, padx=10)
        
        ctk.CTkLabel(list_frame, text="قائمة المستخدمين", font=("Arial", 14, "bold")).pack(pady=10)
        
        ctk.CTkButton(list_frame, text="تحديث القائمة", command=self.refresh_users_list, 
                      width=150).pack(pady=5)
        
        self.users_list_frame = ctk.CTkScrollableFrame(list_frame, height=200)
        self.users_list_frame.pack(fill="both", expand=True, pady=10)
        
        self.refresh_users_list()
    
    def setup_logs_tab(self, tab):
        """إعداد تبويب سجل النشاطات"""
        logs_frame = ctk.CTkFrame(tab, fg_color="transparent")
        logs_frame.pack(fill="both", expand=True, pady=20)
        
        ctk.CTkLabel(logs_frame, text="سجل النشاطات", font=("Arial", 14, "bold")).pack(pady=10)
        
        ctk.CTkButton(logs_frame, text="تحديث السجل", command=self.refresh_logs, 
                      width=150).pack(pady=5)
        
        self.logs_frame = ctk.CTkScrollableFrame(logs_frame, height=300)
        self.logs_frame.pack(fill="both", expand=True, pady=10)
        
        self.refresh_logs()
    
    def show_expired_license(self, message):
        """عرض رسالة انتهاء الترخيص"""
        self.title("انتهت صلاحية الترخيص")
        self.geometry("400x300")
        
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(frame, text="⚠️", font=("Arial", 48), text_color="#E74C3C").pack(pady=20)
        ctk.CTkLabel(frame, text=message, font=("Arial", 16, "bold"), text_color="#E74C3C").pack(pady=10)
        ctk.CTkLabel(frame, text="يرجى التواصل مع المدير لتجديد الترخيص", font=("Arial", 12)).pack(pady=10)
        
        ctk.CTkButton(frame, text="إغلاق", command=self.destroy, 
                      fg_color="#E74C3C", hover_color="#C0392B").pack(pady=20)
    
    def login_user(self):
        """تسجيل دخول المستخدم"""
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            self.login_msg.configure(text="يرجى إدخال جميع البيانات", text_color="#E74C3C")
            return
        
        result = verify_user(username, password)
        
        if result is None:
            self.login_msg.configure(text="اسم المستخدم أو كلمة المرور غير صحيحة", text_color="#E74C3C")
            log_activity(None, "Failed login attempt", f"Username: {username}")
        elif result.get("error") == "account_disabled":
            self.login_msg.configure(text="الحساب معطل، يرجى التواصل مع المدير", text_color="#E74C3C")
            log_activity(None, "Login attempt - disabled account", f"Username: {username}")
        elif result.get("error") == "account_expired":
            self.login_msg.configure(text="انتهت صلاحية الحساب", text_color="#E74C3C")
            log_activity(None, "Login attempt - expired account", f"Username: {username}")
        else:
            self.current_user = result
            self.login_success = True
            self.login_msg.configure(text=f"مرحباً {username}! تم تسجيل الدخول بنجاح", text_color="#27AE60")
            log_activity(result["id"], "Successful login", f"Username: {username}, Role: {result['role']}")
            
            # فتح النظام الرئيسي
            self.open_main_system()
    
    def open_main_system(self):
        """فتح النظام الرئيسي"""
        if self.login_success:
            self.destroy()
            # استيراد وتشغيل main.py
            try:
                import main
                app = main.MainSystem()
                app.mainloop()
            except Exception as e:
                print(f"Error opening main system: {e}")
    
    def update_system(self):
        """تحديث النظام"""
        if self.a_code.get() == ADMIN_KEY:
            data = get_data()
            data["status"] = "full"
            
            # تحديث الكود
            new_code = self.new_user_code.get()
            data["user_code"] = new_code if new_code else generate_secure_code()
            
            # تحديث تاريخ الانتهاء
            days = self.license_days.get()
            if days and days.isdigit():
                expires_at = (datetime.now() + timedelta(days=int(days))).isoformat()
                data["expires_at"] = expires_at
            
            save_data(data)
            self.a_msg.configure(text="تم التحديث والترقية للـ Full بنجاح", text_color="#27AE60")
            log_activity(None, "System updated to Full", f"License expires: {data.get('expires_at', 'Never')}")
        else:
            self.a_msg.configure(text="كود المدير خاطئ", text_color="#E74C3C")
            log_activity(None, "Failed admin attempt", "Invalid admin code")
    
    def add_new_user(self):
        """إضافة مستخدم جديد"""
        username = self.new_username.get()
        password = self.new_password.get()
        role = self.new_role.get()
        expires = self.new_expires.get()
        
        if not username or not password:
            self.user_msg.configure(text="يرجى إدخال اسم المستخدم وكلمة المرور", text_color="#E74C3C")
            return
        
        expires_days = int(expires) if expires and expires.isdigit() else None
        
        if add_user(username, password, role, expires_days):
            self.user_msg.configure(text="تم إضافة المستخدم بنجاح", text_color="#27AE60")
            self.new_username.delete(0, 'end')
            self.new_password.delete(0, 'end')
            self.new_expires.delete(0, 'end')
            self.refresh_users_list()
        else:
            self.user_msg.configure(text="اسم المستخدم موجود بالفعل", text_color="#E74C3C")
    
    def refresh_users_list(self):
        """تحديث قائمة المستخدمين"""
        # مسح القائمة الحالية
        for widget in self.users_list_frame.winfo_children():
            widget.destroy()
        
        users = get_all_users()
        
        if not users:
            ctk.CTkLabel(self.users_list_frame, text="لا يوجد مستخدمين").pack(pady=10)
            return
        
        for user in users:
            user_id, username, role, created_at, expires_at, is_active = user
            
            user_frame = ctk.CTkFrame(self.users_list_frame)
            user_frame.pack(fill="x", pady=5, padx=5)
            
            info_text = f"{username} ({role}) - {'نشط' if is_active else 'معطل'}"
            ctk.CTkLabel(user_frame, text=info_text, font=("Arial", 11)).pack(side="right", padx=10)
            
            btn_frame = ctk.CTkFrame(user_frame, fg_color="transparent")
            btn_frame.pack(side="left")
            
            ctk.CTkButton(btn_frame, text="تفعيل/تعطيل", width=80, height=30,
                         command=lambda uid=user_id: self.toggle_user(uid)).pack(side="left", padx=2)
            
            ctk.CTkButton(btn_frame, text="حذف", width=60, height=30, fg_color="#E74C3C", hover_color="#C0392B",
                         command=lambda uid=user_id: self.delete_user(uid)).pack(side="left", padx=2)
    
    def toggle_user(self, user_id):
        """تفعيل/تعطيل مستخدم"""
        toggle_user_status(user_id)
        self.refresh_users_list()
    
    def delete_user(self, user_id):
        """حذف مستخدم"""
        delete_user(user_id)
        self.refresh_users_list()
    
    def refresh_logs(self):
        """تحديث سجل النشاطات"""
        # مسح السجل الحالي
        for widget in self.logs_frame.winfo_children():
            widget.destroy()
        
        logs = get_activity_log()
        
        if not logs:
            ctk.CTkLabel(self.logs_frame, text="لا يوجد نشاطات").pack(pady=10)
            return
        
        for log in logs:
            timestamp, action, details, username = log
            
            log_frame = ctk.CTkFrame(self.logs_frame, fg_color="#ECF0F1")
            log_frame.pack(fill="x", pady=2, padx=5)
            
            user_text = username if username else "نظام"
            log_text = f"[{timestamp}] {user_text}: {action}"
            if details:
                log_text += f" - {details}"
            
            ctk.CTkLabel(log_frame, text=log_text, font=("Arial", 10)).pack(side="right", padx=10)

if __name__ == "__main__":
    app = MilkSystem()
    app.mainloop()