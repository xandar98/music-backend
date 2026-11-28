import os
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
from yt_dlp import YoutubeDL
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

app = Flask(__name__)
CORS(app)

BOT_TOKEN = "9018979785:AAF1zJRlrsDaZ94ddQsVShhhi7faZmm1Ooo"
MINI_APP_URL = "https://xandar98.github.io/Must-Player/"

def search_yt(query, max_results=1):
    ydl_opts = {
        'format': 'bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'default_search': f'ytsearch{max_results}:',
        'cookiefile': 'cookies.txt' if os.path.exists('cookies.txt') else None,
        'extract_flat': False if max_results == 1 else 'in_playlist',
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(query, download=False)
        entries = info.get('entries', [info])
        results = []
        for e in entries:
            if not e: continue
            results.append({
                "id": e.get('id'),
                "title": e.get('title', 'Unknown Title'),
                "channel": e.get('uploader', 'YouTube Artist'),
                "thumbnail": e.get('thumbnail') or (e.get('thumbnails', [{}])[-1].get('url', '')),
                "stream_url": e.get('url', '')
            })
        return results

@app.route('/')
def home():
    return jsonify({"status": "running"}), 200

# Trending Songs API
@app.route('/trending', methods=['GET'])
def trending_api():
    try:
        # Trending Hindi/Global hit songs fetch korbe
        songs = search_yt("trending songs india music", max_results=8)
        return jsonify(songs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Direct Search / Play API
@app.route('/search', methods=['GET'])
def search_api():
    query = request.args.get('q')
    if not query:
        return jsonify({"error": "No query"}), 400
    try:
        songs = search_yt(query, max_results=1)
        if songs:
            return jsonify(songs[0])
        return jsonify({"error": "Not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("Open Music Player 🎵", web_app=WebAppInfo(url=MINI_APP_URL))]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Gaan shunte ebong equalizer control korte nicher button-e click korun:",
        reply_markup=reply_markup
    )

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

if __name__ == '__main__':
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    bot_app = ApplicationBuilder().token(BOT_TOKEN).build()
    bot_app.add_handler(CommandHandler("start", start))
    bot_app.run_polling()
