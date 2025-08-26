import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler

TOKEN = "8490463932:AAE12BCMmtK5sR2eeEfSqg213E7TbydrrlI"
ADMIN_ID = 97369143

def load_menus():
    with open("menus.json", "r", encoding="utf-8") as f:
        return json.load(f)

MENUS = load_menus()

def find_node(path_list):
    node = MENUS.get("root", {})
    for p in path_list:
        children = node.get("children", [])
        node = next((c for c in children if c.get("id") == p), None)
        if node is None:
            return None
    return node

def build_keyboard(node, path_list):
    rows = []
    for child in node.get("children", []):
        if "url" in child:
            rows.append([InlineKeyboardButton(child.get("title", "—"), url=child["url"])])
        elif "file" in child:
            rows.append([InlineKeyboardButton(child.get("title", "—"), callback_data="FILE|" + "|".join(path_list + [child["id"]]))])
        else:
            rows.append([InlineKeyboardButton(child.get("title", "—"), callback_data="MENU|" + "|".join(path_list + [child["id"]]))])
    if path_list:
        prev = path_list[:-1]
        if prev:
            rows.append([InlineKeyboardButton("◀️ بازگشت", callback_data="MENU|" + "|".join(prev))])
        else:
            rows.append([InlineKeyboardButton("◀️ بازگشت به منوی اصلی", callback_data="MENU")])
    return InlineKeyboardMarkup(rows) if rows else None

async def start(update: Update, context) -> None:
    text = "به ربات دانشگاه علوم پزشکی شهید بهشتی خوش آمدید.\nاین ربات دسترسی سریع به دستورالعمل‌ها، فایل‌ها و سامانه‌های دانشگاه را فراهم می‌کند.\nبرای شروع روی دکمهٔ «شروع» بزنید."
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("شروع ▶️", callback_data="MENU")]])
    try:
        logo_path = "logo.jpg" if os.path.exists("logo.jpg") else ("logo.png" if os.path.exists("logo.png") else None)
        if logo_path:
            with open(logo_path, "rb") as photo:
                await update.message.reply_photo(photo=photo, caption=text, reply_markup=kb)
                return
    except Exception:
        pass
    await update.message.reply_text(text, reply_markup=kb)

async def menu_callback(update: Update, context) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data or ""
    if data.startswith("MENU"):
        parts = data.split("|")
        path = parts[1:] if len(parts) > 1 else []
        node = find_node(path)
        if node is None:
            await query.edit_message_text("منوی مورد نظر یافت نشد.")
            return
        if node.get("children"):
            markup = build_keyboard(node, path)
            title = node.get("title", "منو")
            if markup:
                await query.edit_message_text(title, reply_markup=markup)
            else:
                await query.edit_message_text("در این بخش آیتمی وجود ندارد.")
        elif node.get("file"):
            file_path = node["file"]
            if os.path.exists(file_path):
                with open(file_path, "rb") as f:
                    await query.message.reply_document(f)
            else:
                await query.edit_message_text("فایل مورد نظر یافت نشد.")
        elif node.get("url"):
            await query.edit_message_text(f'برای دسترسی روی این لینک کلیک کنید: {node["url"]}')
        else:
            await query.edit_message_text("این بخش به‌زودی تکمیل خواهد شد.")
    elif data.startswith("FILE"):
        parts = data.split("|")
        path = parts[1:]
        node = find_node(path)
        if node and node.get("file"):
            fp = node["file"]
            if os.path.exists(fp):
                with open(fp, "rb") as f:
                    await query.message.reply_document(f)
            else:
                await query.answer("فایل پیدا نشد.", show_alert=True)
        else:
            await query.answer("فایل پیدا نشد.", show_alert=True)

async def reload_menus(update: Update, context) -> None:
    user = update.effective_user
    if not user or user.id != ADMIN_ID:
        await update.message.reply_text("دسترسی غیرمجاز.")
        return
    global MENUS
    try:
        MENUS = load_menus()
        await update.message.reply_text("منوها بازخوانی شدند.")
    except Exception as e:
        await update.message.reply_text(f"خطا در بارگذاری منوها: {e}")

def main() -> None:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reload", reload_menus))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern="^(MENU|FILE)"))
    app.run_polling()

if __name__ == "__main__":
    main()

