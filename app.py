import os
import threading
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

app = Flask(__name__)
CORS(app)

BOT_TOKEN = "9018979785:AAF1zJRlrsDaZ94ddQsVShhhi7faZmm1Ooo"
MINI_APP_URL = "https://xandar98.github.io/Must-Player/"

# Public Piped instances for direct stream resolving
PIPED_INSTANCES = [
    "https://pipedapi.kavin.rocks",
    "https://api.piped.private.coffee",
    "https://piped-api.lunar.icu"
]

def search_piped(query):
    for base in PIPED_INSTANCES:
        try:
            res = requests.get(f"{base}/search?q={requests.utils.quote(query)}&filter=music_songs", timeout=6).json()
            items = res.get('items', [])
            if items:
                first = items[0]
                vid_id = first.get('url', '').replace('/watch?v=', '')
                
                # Fetch stream details
                stream_res = requests.get(f"{base}/streams/{vid_id}", timeout=6).json()
                audio_streams = stream_res.get('audioStreams', [])
                if audio_streams:
                    # Pick the best audio stream
                    best_audio = audio_streams[-1].get('url')
                    return {
                        "title": stream_res.get('title', first.get('title')),
                        "channel": stream_res.get('uploader', first.get('uploaderName')),
                        "thumbnail": stream_res.get('thumbnailUrl', first.get('thumbnail')),
                        "stream_url": best_audio
                    }
        except Exception:
            continue
    return None

@app.route('/')
def home():
    return jsonify({"status": "running"}), 200

@app.route('/trending', methods=['GET'])
def trending_api():
    # Fast reliable response
    return jsonify([
        {"title": "DILRUBA DILNASHEEN", "thumbnail": "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=300"},
        {"title": "Kalyani Shreya Ghoshal", "thumbnail": "https://images.unsplash.com/photo-1470225620780-dba8ba36b745?w=300"},
        {"title": "Tujhe Kitna Chahne Lage", "thumbnail": "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=300"},
        {"title": "Vaari Jawan", "thumbnail": "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=300"}
    ])

@app.route('/info', methods=['GET'])
def info_api():
    query = request.args.get('q')
    if not query:
        return jsonify({"error": "No query"}), 400
    
    data = search_piped(query)
    if data and data.get("stream_url"):
        return jsonify(data)
    
    return jsonify({"error": "Failed to extract stream"}), 502

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("Open Music Player 🎵", web_app=WebAppInfo(url=MINI_APP_URL))]]
    await update.message.reply_text("Tap to open player:", reply_markup=InlineKeyboardMarkup(keyboard))

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

if __name__ == '__main__':
    threading.Thread(target=run_flask, daemon=True).start()
    bot_app = ApplicationBuilder().token(BOT_TOKEN).build()
    bot_app.add_handler(CommandHandler("start", start))
    bot_app.run_polling()
