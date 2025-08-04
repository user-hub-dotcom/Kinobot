import os
import json
import telebot
from telebot import types
import time
from datetime import datetime

# Asosiy sozlamalar
TOKEN = "7987077916:AAFLpL3S4zXFj5qv8cY7XRu5hatfBxf2ZwU"
ADMIN_ID = "1408342614"

# Bot obyektini yaratish
bot = telebot.TeleBot(TOKEN)

# Fayl va papkalar yo'llari
class FilePaths:
    USERS = "users.txt"
    BLOCKED = "blocked.txt"
    CHANNELS = "channels.txt"
    MOVIE_CHANNEL = "movie_channel.txt"
    STATUS = "bot_status.txt"
    STEP_DIR = "steps"
    MOVIES_DIR = "movies"

# Papkalarni yaratish
os.makedirs(FilePaths.STEP_DIR, exist_ok=True)
os.makedirs(FilePaths.MOVIES_DIR, exist_ok=True)

# Boshlang'ich fayllarni yaratish
for file in [FilePaths.USERS, FilePaths.BLOCKED, FilePaths.CHANNELS, FilePaths.MOVIE_CHANNEL]:
    if not os.path.exists(file):
        open(file, 'w').close()

if not os.path.exists(FilePaths.STATUS):
    with open(FilePaths.STATUS, 'w') as f:
        f.write("Yoqilgan")

class BotUtils:
    """Bot uchun yordamchi funksiyalar"""
    
    @staticmethod
    def add_user(user_id):
        """Yangi foydalanuvchi qo'shish"""
        with open(FilePaths.USERS, 'r+') as f:
            if str(user_id) not in f.read().splitlines():
                f.write(f"\n{user_id}")
    
    @staticmethod
    def add_blocked(user_id):
        """Bloklanganlar ro'yxatiga qo'shish"""
        with open(FilePaths.BLOCKED, 'r+') as f:
            if str(user_id) not in f.read().splitlines():
                f.write(f"\n{user_id}")
    
    @staticmethod
    def get_channels():
        """Obuna kanallarini olish"""
        with open(FilePaths.CHANNELS, 'r') as f:
            return f.read().strip()
    
    @staticmethod
    def get_movie_channel():
        """Kino kanalini olish"""
        with open(FilePaths.MOVIE_CHANNEL, 'r') as f:
            return f.read().strip()
    
    @staticmethod
    def get_status():
        """Bot holatini olish"""
        with open(FilePaths.STATUS, 'r') as f:
            return f.read().strip()
    
    @staticmethod
    def set_status(status):
        """Bot holatini o'zgartirish"""
        with open(FilePaths.STATUS, 'w') as f:
            f.write(status)
    
    @staticmethod
    def get_step(user_id):
        """Foydalanuvchi bosqichini olish"""
        step_file = f"{FilePaths.STEP_DIR}/{user_id}.step"
        if os.path.exists(step_file):
            with open(step_file, 'r') as f:
                return f.read().strip()
        return ""
    
    @staticmethod
    def set_step(user_id, step):
        """Foydalanuvchi bosqichini o'rnatish"""
        step_file = f"{FilePaths.STEP_DIR}/{user_id}.step"
        with open(step_file, 'w') as f:
            f.write(step)
    
    @staticmethod
    def clear_step(user_id):
        """Foydalanuvchi bosqichini tozalash"""
        step_file = f"{FilePaths.STEP_DIR}/{user_id}.step"
        if os.path.exists(step_file):
            os.remove(step_file)
    
    @staticmethod
    def check_subscription(user_id):
        """Obunani tekshirish"""
        channels = BotUtils.get_channels()
        if not channels:
            return True
        
        keyboard = types.InlineKeyboardMarkup()
        unsubscribed = False
        
        for channel in channels.split('\n'):
            if not channel:
                continue
                
            channel = channel.replace('@', '')
            try:
                chat_member = bot.get_chat_member(f"@{channel}", user_id)
                status = chat_member.status
                channel_info = bot.get_chat(f"@{channel}")
                channel_title = channel_info.title
                
                if status in ['creator', 'administrator', 'member']:
                    button = types.InlineKeyboardButton(f"✅ {channel_title}", url=f"https://t.me/{channel}")
                else:
                    button = types.InlineKeyboardButton(f"❌ {channel_title}", url=f"https://t.me/{channel}")
                    unsubscribed = True
                    
                keyboard.add(button)
            except Exception as e:
                print(f"Xatolik: {e}")
        
        if unsubscribed:
            check_button = types.InlineKeyboardButton("🔄 Tekshirish", callback_data="check_sub")
            keyboard.add(check_button)
            
            bot.send_message(
                user_id,
                "<b>⚠️ Botdan to'liq foydalanish uchun quyidagi kanallarga obuna bo'ling!</b>",
                parse_mode='HTML',
                reply_markup=keyboard
            )
            return False
        return True

class Keyboards:
    """Bot uchun klaviaturalar"""
    
    @staticmethod
    def main_menu():
        """Asosiy menyu"""
        movie_channel = BotUtils.get_movie_channel().replace('@', '')
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("🔎 Kinolarni qidirish", url=f"https://t.me/{movie_channel}"))
        return keyboard
    
    @staticmethod
    def admin_panel():
        """Admin paneli"""
        keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        keyboard.row(types.KeyboardButton("📢 Kanallarni sozlash"))
        keyboard.row(types.KeyboardButton("📊 Statistika"), types.KeyboardButton("✉ Xabar Yuborish"))
        keyboard.row(types.KeyboardButton("📤 Kino Yuklash"))
        keyboard.row(types.KeyboardButton("🤖 Bot holati"), types.KeyboardButton("◀️ Orqaga"))
        return keyboard
    
    @staticmethod
    def back():
        """Orqaga tugmasi"""
        keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        keyboard.row(types.KeyboardButton("◀️ Orqaga"))
        return keyboard
    
    @staticmethod
    def management():
        """Boshqarish tugmasi"""
        keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        keyboard.row(types.KeyboardButton("🗄 Boshqarish"))
        return keyboard

class MovieHandler:
    """Kinolarni boshqarish uchun klass"""
    
    @staticmethod
    def send_movie(user_id, movie_id):
        """Kinoni yuborish"""
        movie_path = f"{FilePaths.MOVIES_DIR}/{movie_id}"
        if not os.path.exists(movie_path):
            bot.send_message(user_id, "❌ Kino topilmadi!")
            return
        
        try:
            # Kino ma'lumotlarini o'qib olish
            with open(f"{movie_path}/nomi.txt", 'r') as f:
                nomi = f.read().strip()
            with open(f"{movie_path}/tili.txt", 'r') as f:
                tili = f.read().strip()
            with open(f"{movie_path}/formati.txt", 'r') as f:
                formati = f.read().strip()
            with open(f"{movie_path}/janri.txt", 'r') as f:
                janri = f.read().strip()
            with open(f"{movie_path}/yosh.txt", 'r') as f:
                yosh = f.read().strip()
            with open(f"{movie_path}/film.txt", 'r') as f:
                video_id = f.read().strip()
            
            # Yuklab olishlar sonini yangilash
            with open(f"{movie_path}/downcount.txt", 'r+') as f:
                downcount = int(f.read().strip()) + 1
                f.seek(0)
                f.write(str(downcount))
            
            movie_channel = BotUtils.get_movie_channel()
            
            # Kino uchun tavsif matni
            caption = f"""<b>🍿 Kino Nomi: {nomi}
➖➖➖➖➖➖➖➖➖➖➖➖
🇺🇿 Tili: {tili}
💾 Sifati: {formati}
🎞️ Janri: {janri}
⛔️ Yosh chegarasi: {yosh}

🔰 Kanal: {movie_channel}
🗂 Yuklashlar: {downcount}

🤖 Bizning bot: @{bot.get_me().username}</b>"""
            
            # Ulashish tugmasi
            keyboard = types.InlineKeyboardMarkup()
            keyboard.add(types.InlineKeyboardButton(
                "📋 Ulashish", 
                url=f"https://t.me/share/url?url=https://t.me/{bot.get_me().username}?start={movie_id}"
            ))
            
            # Videoni yuborish
            bot.send_video(
                user_id,
                video_id,
                caption=caption,
                parse_mode='HTML',
                reply_markup=keyboard
            )
        except Exception as e:
            print(f"Xatolik: {e}")
            bot.send_message(user_id, "❌ Kino yuborishda xatolik yuz berdi!")

# ==================== BOSHQARUVCHILAR (HANDLERS) ====================

@bot.message_handler(commands=['start'])
def start_handler(message):
    """Start komandasi uchun handler"""
    user_id = message.from_user.id
    chat_id = message.chat.id
    
    # Foydalanuvchini qo'shish
    BotUtils.add_user(user_id)
    
    # Obunani tekshirish
    if not BotUtils.check_subscription(user_id):
        # Agar startda kino ID bo'lsa, saqlab qo'yish
        if len(message.text.split()) > 1:
            movie_id = message.text.split()[1]
            with open(f"{FilePaths.STEP_DIR}/{user_id}.movie_id", 'w') as f:
                f.write(movie_id)
        return
    
    # Agar startda kino ID bo'lsa
    if len(message.text.split()) > 1:
        movie_id = message.text.split()[1]
        MovieHandler.send_movie(user_id, movie_id)
    else:
        # Oddiy start
        bot.send_message(
            chat_id,
            f"👋 Salom, {message.from_user.first_name}!\n\nMarhamat, kino kodini yuboring:",
            parse_mode='HTML',
            reply_markup=Keyboards.main_menu()
        )

@bot.callback_query_handler(func=lambda call: call.data == 'check_sub')
def check_subscription_callback(call):
    """Obunani tekshirish uchun callback"""
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    message_id = call.message.message_id
    
    bot.delete_message(chat_id, message_id)
    
    if BotUtils.check_subscription(user_id):
        # Agar saqlangan kino ID bo'lsa
        movie_id_file = f"{FilePaths.STEP_DIR}/{user_id}.movie_id"
        if os.path.exists(movie_id_file):
            with open(movie_id_file, 'r') as f:
                movie_id = f.read().strip()
            os.remove(movie_id_file)
            MovieHandler.send_movie(user_id, movie_id)
        else:
            bot.send_message(
                chat_id,
                "<b>✅ Obunangiz tasdiqlandi!</b>",
                parse_mode='HTML'
            )
            bot.send_message(
                chat_id,
                f"👋 Salom, {call.from_user.first_name}!\n\nMarhamat, kino kodini yuboring:",
                parse_mode='HTML',
                reply_markup=Keyboards.main_menu()
            )

# ... (qolgan handlerlar shu tarzda davom etadi)

if __name__ == '__main__':
    print("Bot ishga tushdi...")
    bot.infinity_polling()