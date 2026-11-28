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

def extract_stream(query):
    # iOS WebKit client bypass — avoids YouTube IP blocks and sign-in gates
    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'default_search': 'ytsearch1:',
        'extract_flat': False,
        'extractor_args': {
            'youtube': {
                'player_client': ['ios', 'android']
            }
        },
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1'
        }
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(query, download=False)
        entry = info['entries'][0] if 'entries' in info and len(info['entries']) > 0 else info
        
        return {
            "title": entry.get('title', 'Unknown Title'),
            "channel": entry.get('uploader', 'Artist'),
            "thumbnail": entry.get('thumbnail', ''),
            "stream_url": entry.get('url', '')
        }

@app.route('/')
def home():
    return jsonify({"status": "active"}), 200

@app.route('/trending', methods=['GET'])
def trending_api():
    return jsonify([
        {"title": "DILRUBA DILNASHEEN", "thumbnail": "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=300"},
        {"title": "Kalyani Shreya Ghoshal", "thumbnail": "https://images.unsplash.com/photo-1470225620780-dba8ba36b745?w=300"},
        {"title": "Tujhe Kitna Chahne Lage", "thumbnail": "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=300"},
        {"title": "Vaari Jawan", "thumbnail": "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=300"}
    ])

@app.route('/info', methods=['GET'])
def info_api():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({"error": "No query"}), 400
    try:
        data = extract_stream(query)
        if data.get('stream_url'):
            return jsonify(data), 200
        return jsonify({"error": "Stream not found"}), 404
    except Exception as e:
        print(f"Extraction error: {e}")
        return jsonify({"error": str(e)}), 500

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("Open Music Player 🎵", web_app=WebAppInfo(url=MINI_APP_URL))]]
    await update.message.reply_text("Player khulte nicher button chapun:", reply_markup=InlineKeyboardMarkup(keyboard))

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

if __name__ == '__main__':
    threading.Thread(target=run_flask, daemon=True).start()
    bot_app = ApplicationBuilder().token(BOT_TOKEN).build()
    bot_app.add_handler(CommandHandler("start", start))
    bot_app.run_polling()
