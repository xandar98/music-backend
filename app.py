import os
import threading
import requests
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from yt_dlp import YoutubeDL
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

app = Flask(__name__)
CORS(app)

BOT_TOKEN = "9018979785:AAF1zJRlrsDaZ94ddQsVShhhi7faZmm1Ooo"
MINI_APP_URL = "https://xandar98.github.io/Must-Player/"

def get_yt_info(query):
    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'default_search': 'ytsearch1:',
        'extract_flat': False,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(query, download=False)
        entry = info['entries'][0] if 'entries' in info and len(info['entries']) > 0 else info
        return {
            "title": entry.get('title', 'Unknown Title'),
            "channel": entry.get('uploader', 'YouTube Artist'),
            "thumbnail": entry.get('thumbnail', ''),
            "raw_stream_url": entry.get('url', '')
        }

@app.route('/')
def home():
    return jsonify({"status": "running"}), 200

# Trending Songs API
@app.route('/trending', methods=['GET'])
def trending_api():
    try:
        ydl_opts = {
            'extract_flat': 'in_playlist',
            'quiet': True,
            'default_search': 'ytsearch8:'
        }
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info("trending hindi songs", download=False)
            results = []
            for e in info.get('entries', []):
                if not e: continue
                results.append({
                    "title": e.get('title', 'Music'),
                    "thumbnail": e.get('thumbnails', [{}])[-1].get('url', '') if e.get('thumbnails') else ''
                })
            return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Info API
@app.route('/info', methods=['GET'])
def info_api():
    query = request.args.get('q')
    if not query:
        return jsonify({"error": "No query"}), 400
    try:
        data = get_yt_info(query)
        # Frontend-ke amader server-er direct proxy stream link pathabo
        return jsonify({
            "title": data['title'],
            "channel": data['channel'],
            "thumbnail": data['thumbnail'],
            "stream_url": f"https://music-backend-7nrd.onrender.com/stream?url={requests.utils.quote(data['raw_stream_url'])}"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Proxy Audio Stream (Bypasses YouTube 403 Forbidden & CORS)
@app.route('/stream', methods=['GET'])
def stream_proxy():
    target_url = request.args.get('url')
    if not target_url:
        return "Missing URL", 400
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    req = requests.get(target_url, headers=headers, stream=True)
    return Response(
        req.iter_content(chunk_size=1024 * 32),
        content_type=req.headers.get('content-type', 'audio/mp4')
    )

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
