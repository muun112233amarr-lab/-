#لا تنسى ذكر الله 

import telebot
import os
import ujson as json
import subprocess
import sys
import psutil
import shutil
from telebot import types
from concurrent.futures import ThreadPoolExecutor

TOKEN = "8550467580:AAFkTQDXyLYFNhbU8XDYRyVTLos6KV0BXZQ"
ADMIN_ID = 8010716853

bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=160)
executor = ThreadPoolExecutor(max_workers=160)

DIRS = ["ELITE_HOST", "GHOST_VOLUMES", "SYSTEM_CORES", "LOGS"]
for d in DIRS: os.makedirs(d, exist_ok=True)

DB_FILE = "matrix_v111_ultra.json"

def load_db():
    default = {"auth": [str(ADMIN_ID)], "files": {}, "pending": []}
    if not os.path.exists(DB_FILE): return default
    try:
        with open(DB_FILE, 'r') as f: return json.load(f)
    except: return default

db = load_db()
def save():
    with open(DB_FILE, 'w') as f: json.dump(db, f)

def admin_kb():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        "⚡ استضافة Elite (بدون قيود)", "⚙️ التحكم في الحاويات",
        "💀 تدمير كافة العمليات", "📡 فحص موارد الـ VPS",
        "👥 إدارة التصاريح", "🧹 تطهير شامل للذاكرة"
    )
    return markup

def make_toggle_kb(filename):
    markup = types.InlineKeyboardMarkup()
    is_active = db["files"].get(filename, {}).get("active", True)
    btn_text = "إيقاف التشغيل 🌑" if is_active else "إعادة التشغيل 🌕"
    markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"tog_{filename}"))
    return markup

@bot.message_handler(commands=['start'])
def start(m):
    uid = str(m.from_user.id)
    if uid == str(ADMIN_ID):
        bot.send_message(m.chat.id, "🔱 **Architect System Active**", reply_markup=admin_kb())
    elif uid in db["auth"]:
        bot.send_message(m.chat.id, "✅ **النظام نشط.**")
    else:
        if uid not in db["pending"]:
            db["pending"].append(uid)
            save()
            bot.send_message(m.chat.id, "🚫 **الوصول مقيد.**")
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("✅ تفعيل VIP", callback_data=f"auth_{uid}"),
                       types.InlineKeyboardButton("❌ حظر نهائي", callback_data=f"ban_{uid}"))
            bot.send_message(ADMIN_ID, f"🚨 **طلب دخول جديد:**\nID: `{uid}`", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    if str(call.from_user.id) != str(ADMIN_ID): return
    data = call.data.split("_")
    action, target = data[0], data[1]
    if action == "auth":
        if target not in db["auth"]: db["auth"].append(target)
        if target in db["pending"]: db["pending"].remove(target)
        bot.send_message(target, "✅ **تمت الموافقة.**")
        bot.answer_callback_query(call.id, "Done")
    elif action == "tog":
        if target in db["files"]:
            db["files"][target]["active"] = not db["files"][target]["active"]
            state = "يعمل ✅" if db["files"][target]["active"] else "متوقف ❌"
            bot.edit_message_text(f"📝 السكريبت: `{target}`\nالحالة: {state}", ADMIN_ID, call.message.message_id, reply_markup=make_toggle_kb(target))
    save()

@bot.message_handler(content_types=['document'])
def handle_upload(m):
    uid = str(m.from_user.id)
    if uid not in db["auth"] and uid != str(ADMIN_ID): return
    def deploy():
        try:
            file_name = m.document.file_name
            ext = os.path.splitext(file_name)[1].lower()
            path = f"ELITE_HOST/{file_name}"
            raw = bot.download_file(bot.get_file(m.document.file_id).file_path)
            with open(path, 'wb') as f: f.write(raw)
            db["files"][file_name] = {"owner": uid, "active": True, "path": path}
            save()
            bot.reply_to(m, f"✅ **تم الرفع:** `{file_name}`", 
                         reply_markup=make_toggle_kb(file_name) if uid == str(ADMIN_ID) else None)
            if uid == str(ADMIN_ID) and db["files"][file_name]["active"]:
                if ext == ".py": subprocess.Popen([sys.executable, path], start_new_session=True)
                elif ext == ".js": subprocess.Popen(["node", path], start_new_session=True)
        except: pass
    executor.submit(deploy)

@bot.message_handler(func=lambda m: True)
def server_control(m):
    if str(m.from_user.id) != str(ADMIN_ID): return
    if m.text == "⚡ استضافة Elite (بدون قيود)":
        bot.reply_to(m, "⚡ **الاستضافة نشطة.**")
    elif m.text == "💀 تدمير كافة العمليات":
        os.system("pkill -9 -f python && pkill -9 -f node && pkill -9 -f php")
        bot.reply_to(m, "💀 **Done.**")
    elif m.text == "📡 فحص موارد الـ VPS":
        stats = f"🖥️ CPU: {psutil.cpu_percent()}% | RAM: {psutil.virtual_memory().percent}%"
        bot.reply_to(m, f"📊 **Stats:**\n{stats}\nThreads: 160")
    elif m.text == "⚙️ التحكم في الحاويات":
        if not db["files"]: return
        for name in db["files"]:
            state = "✅" if db["files"][name]["active"] else "❌"
            bot.send_message(m.chat.id, f"📄 `{name}` | {state}", reply_markup=make_toggle_kb(name))
    elif m.text == "👥 إدارة التصاريح":
        bot.reply_to(m, f"👥 **Users:** {len(db['auth'])}")
    elif m.text == "🧹 تطهير شامل للذاكرة":
        os.system("rm -rf ELITE_HOST/* && history -c")
        bot.reply_to(m, "🧹 **Cleaned.**")

if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True)
