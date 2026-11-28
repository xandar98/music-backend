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

PIPED_HOSTS = [
    "https://pipedapi.kavin.rocks",
    "https://api.piped.private.coffee",
    "https://pipedapi.tokhmi.xyz"
]

def get_audio_info(query):
    clean_query = query.strip()
    for host in PIPED_HOSTS:
        try:
            s_res = requests.get(f"{host}/search?q={requests.utils.quote(clean_query)}&filter=music_songs", timeout=6)
            if s_res.status_code != 200:
                continue
            items = s_res.json().get('items', [])
            if not items:
                continue
            
            vid_url = items[0].get('url', '')
            vid_id = vid_url.replace('/watch?v=', '') if '/watch?v=' in vid_url else vid_url
            
            v_res = requests.get(f"{host}/streams/{vid_id}", timeout=6)
            if v_res.status_code != 200:
                continue
            v_data = v_res.json()
            
            audio_streams = v_data.get('audioStreams', [])
            if audio_streams:
                best_audio = audio_streams[-1].get('url')
                return {
                    "title": v_data.get('title', items[0].get('title')),
                    "channel": v_data.get('uploader', items[0].get('uploaderName')),
                    "thumbnail": v_data.get('thumbnailUrl', items[0].get('thumbnail')),
                    "stream_url": best_audio
                }
        except Exception:
            continue
    return None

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
    
    result = get_audio_info(query)
    if result:
        return jsonify(result), 200
    return jsonify({"error": "Track not available"}), 502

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
