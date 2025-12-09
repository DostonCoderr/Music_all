import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import subprocess
import os
import sys
import shutil
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler

# =========================================================================
# ⚠️ MUHIM SOZLAMALAR ⚠️
# =========================================================================

# 1. Telegram Bot Tokenini bu yerga joylashtiring!
BOT_TOKEN = "8246106795:AAHe-S7DBfh8YB0mIujAGrih8rlXPti2omE" 

# 2. Spotify API Kalitlarini joylashtiring
CLIENT_ID = "8e8e9ae5507d42c19f149ea5caf1e819"
CLIENT_SECRET = "71b8ac0fddf244bd87c4452ab0d1a768" 

# 3. Cookies fayli
COOKIES_FILE = "www.youtube.com_cookies.txt"

# Vaqtinchalik fayllar papkasi
TEMP_OUTPUT_DIR = "temp_downloads" 
# Oldin yuklangan MP3 fayllar papkasi
PERSISTENT_DOWNLOADS_DIR = "Yuklab_olingan_Qoshiqlar"

# =========================================================================
# SPOTIFY MANTIQI (o'zgarishsiz)
# =========================================================================

def get_artist_tracks(artist_name):
    """Spotify API yordamida artistning barcha treklarini (qo'shiqlarini) topadi."""
    try:
        sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=CLIENT_ID,
                                                                   client_secret=CLIENT_SECRET))
        results = sp.search(q='artist:' + artist_name, type='artist')
        items = results['artists']['items']
        if not items:
            return [], f"❌ Artist topilmadi: {artist_name}"
        
        artist_id = items[0]['id']
        found_artist_name = items[0]['name']

        # Albomlar va treklarni yig'ish
        albums = []
        results = sp.artist_albums(artist_id, album_type='album')
        albums.extend(results['items'])
        # ... (davomi) ...

        track_list = set()
        for album in albums:
            album_tracks = sp.album_tracks(album['id'])
            for track in album_tracks['items']:
                track_name = track['name']
                # Har bir trek uchun to'liq so'rovni qaytaramiz
                full_search_query = f"{found_artist_name} - {track_name}"
                track_list.add(full_search_query)

        return list(track_list), f"✅ Artist topildi: {found_artist_name}\n--- {len(track_list)} ta qo'shiq topildi. Iltimos, ro'yxatdan tanlang. ---"
        
    except Exception as e:
        return [], f"❌ Spotify bilan bog'lanishda xato: {e}"


# =========================================================================
# YOUTUBE/TELEGRAM YUKLAB OLISH (o'zgarishsiz, faqat chaqirish usuli o'zgaradi)
# =========================================================================

async def download_and_send_track(query, update: Update):
    """Qo'shiqni yuklab oladi, Telegramga yuboradi va keyin o'chiradi."""
    
    os.makedirs(TEMP_OUTPUT_DIR, exist_ok=True)
    output_template = os.path.join(TEMP_OUTPUT_DIR, "%(title)s.%(ext)s")
    
    command = [
        sys.executable,
        "-m", "yt_dlp",
        "--cookies", COOKIES_FILE, 
        "--extract-audio",
        "--audio-format", "mp3",
        "--default-search", "ytsearch",
        "-o", output_template,
        query
    ]
    
    try:
        # Chatni olish
        chat = update.effective_chat
        
        # Foydalanuvchiga yuklab olish boshlanganini bildirish
        await chat.send_message(f"⏳ Yuklab olinmoqda: {query}...")
        
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        
        if result.returncode != 0:
            await chat.send_message(f"❌ Yuklab olishda xato: {query}. Tafsilotlar: {result.stderr[:200]}...")
            return

        downloaded_files = os.listdir(TEMP_OUTPUT_DIR)
        mp3_file = next((f for f in downloaded_files if f.endswith('.mp3')), None)

        if mp3_file:
            file_path = os.path.join(TEMP_OUTPUT_DIR, mp3_file)
            
            # Telegram orqali faylni yuborish
            with open(file_path, 'rb') as audio_file:
                await chat.send_audio(audio=audio_file, caption=f"🎧 {query}")
            
            # Faylni yuborgandan so'ng o'chirish
            os.remove(file_path)
            
        else:
            await chat.send_message(f"⚠️ Fayl topilmadi: {query}")
            
    except Exception as e:
        await update.effective_chat.send_message(f"❌ Umumiy xato: {e}")


# =========================================================================
# TELEGRAM BUYRUQLARINI QAYTA ISHLASH (HANDLERS)
# =========================================================================

async def start_command(update: Update, context):
    """/start buyrug'i uchun javob beradi."""
    await update.message.reply_text("👋 Salom! Menga artist ismini yuboring (masalan, 'Miyagi'), men uning qo'shiqlarini ro'yxatini ko'rsataman. \n\nAgar oldin yuklangan qo'shiqlaringizni ko'rmoqchi bo'lsangiz: /show_all")

async def show_all_downloads(update: Update, context):
    """'Yuklab_olingan_Qoshiqlar' papkasidagi barcha mavjud MP3 fayllarni yuboradi."""
    
    if not os.path.exists(PERSISTENT_DOWNLOADS_DIR):
        await update.message.reply_text(f"❌ '{PERSISTENT_DOWNLOADS_DIR}' papkasi topilmadi. Avval u yerda qo'shiqlar bo'lishi kerak.")
        return

    all_files = [f for f in os.listdir(PERSISTENT_DOWNLOADS_DIR) if f.endswith('.mp3')]
    
    if not all_files:
        await update.message.reply_text("⚠️ Papkada hali hech qanday MP3 fayl yo'q.")
        return

    await update.message.reply_text(f"✅ '{PERSISTENT_DOWNLOADS_DIR}' dan {len(all_files)} ta MP3 fayl yuborilmoqda. Iltimos, kuting...")

    sent_count = 0
    # Yuklab olish va yuborish mantiqi (avvalgi javobdagi kabi)
    # ... (kod avvalgidek qoladi) ...
    for filename in all_files:
        file_path = os.path.join(PERSISTENT_DOWNLOADS_DIR, filename)
        
        try:
            with open(file_path, 'rb') as audio_file:
                await update.message.reply_audio(audio=audio_file, caption=f"💾 Oldindan yuklangan: {filename}")
                sent_count += 1
                
        except Exception as e:
            await update.message.reply_text(f"❌ Faylni yuborishda xato: {filename}. Detal: {e}")
            
    await update.message.reply_text(f"🎉 Hammasi tugadi! {sent_count} ta qo'shiq yuborildi.")


async def handle_message(update: Update, context):
    """Foydalanuvchidan matn xabarini (artist nomini) qabul qiladi va tugmalarni ko'rsatadi."""
    artist_name = update.message.text.strip()
    
    await update.message.reply_text(f"🔎 Qidirilmoqda: {artist_name}...")
    
    # 1. Spotify'dan qo'shiqlarni olish
    track_queries, status_message = get_artist_tracks(artist_name)
    
    await update.message.reply_text(status_message)
    
    if not track_queries:
        return

    # 2. Qo'shiqlarni Inline Tugmalar sifatida tayyorlash
    # Faqat eng yaxshi 10 tasini ko'rsatamiz
    keyboard = []
    
    # Har bir tugma uchun qator (row) yaratish
    for query in track_queries[:10]: 
        # Tugma matni: Artist nomi - Qo'shiq nomi
        button_text = query.split(' - ', 1)[-1] 
        
        # Tugma ma'lumoti (callback_data) - yuklab olish uchun to'liq so'rov
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"DOWNLOAD_{query}")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "🎧 Qaysi qo'shiqni yuklab olmoqchisiz? Tanlang:",
        reply_markup=reply_markup
    )
    
    # temp papkani tozalash
    if os.path.exists(TEMP_OUTPUT_DIR) and not os.listdir(TEMP_OUTPUT_DIR):
        shutil.rmtree(TEMP_OUTPUT_DIR)

# =========================================================================
# CALLBACK FUNKSIYASI (Tugma bosilganda ishlaydi)
# =========================================================================

async def button_callback_handler(update: Update, context):
    """Inline Tugma bosilganda ishga tushadi."""
    query = update.callback_query
    
    # Bosilgan tugmaning xabarini yangilash
    await query.answer()
    
    callback_data = query.data
    
    if callback_data.startswith("DOWNLOAD_"):
        # Yuklab olish buyrug'i keldi
        track_query = callback_data.replace("DOWNLOAD_", "", 1)
        
        # Tugma matnini 'Yuklab olinmoqda...' qilib o'zgartirish
        await query.edit_message_text(text=f"📥 Tanlandi: {track_query}\nYuklab olish jarayoni boshlandi...")
        
        # Yuklab olish funksiyasini chaqirish
        await download_and_send_track(track_query, update)
        
    else:
        # Boshqa callbacklar
        await query.edit_message_text(text=f"Noma'lum buyruq: {callback_data}")


def main():
    """Botni ishga tushirish uchun asosiy funksiya."""
    
    # Bot tokeni to'g'ri ekanligini tekshirish
    if BOT_TOKEN == "SIZNING_TELEGRAM_BOT_TOKENINGIZ_BU_YERGA":
        print("❌ Xato: Iltimos, BOT_TOKENni o'zingizning Telegram tokeningiz bilan almashtiring!")
        sys.exit(1)
        
    application = Application.builder().token(BOT_TOKEN).build()

    # Buyruqlar
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("show_all", show_all_downloads)) 

    # Tugma bosilishini qayta ishlash uchun yangi handler
    application.add_handler(CallbackQueryHandler(button_callback_handler))

    # Boshqa barcha xabarlarni (artist nomlarini) qayta ishlash
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("🤖 Bot ishlamoqda... (Terminalni yopmang!)")
    
    # Botni ishga tushirish (long polling orqali)
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()