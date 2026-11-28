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

# Multiple reliable Invidious / Piped instances
FALLBACK_APIS = [
    "https://inv.tux.pizza/api/v1",
    "https://invidious.nerdvpn.de/api/v1",
    "https://invidious.projectsegfau.lt/api/v1"
]

def search_and_get_audio(query):
    # 1. Primary: yt-dlp with Android client spoofing (IP block bypass)
    try:
        ydl_opts = {
            'format': 'bestaudio[ext=m4a]/bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'default_search': 'ytsearch1:',
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'web']
                }
            },
            'socket_timeout': 8
        }
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(query, download=False)
            entry = info['entries'][0] if 'entries' in info and len(info['entries']) > 0 else info
            if entry and entry.get('url'):
                return {
                    "title": entry.get('title', 'Unknown Title'),
                    "channel": entry.get('uploader', 'Artist'),
                    "thumbnail": entry.get('thumbnail', ''),
                    "raw_url": entry.get('url')
                }
    except Exception as e:
        print(f"yt-dlp error: {e}")

    # 2. Secondary: Public API fallback
    for base_url in FALLBACK_APIS:
        try:
            s_url = f"{base_url}/search?q={requests.utils.quote(query)}&type=video"
            s_data = requests.get(s_url, timeout=5).json()
            if s_data and len(s_data) > 0:
                vid_id = s_data[0]['videoId']
                v_data = requests.get(f"{base_url}/videos/{vid_id}", timeout=5).json()
                audio_streams = [f for f in v_data.get('formatStreams', []) if 'audio' in f.get('type', '') or 'mp4' in f.get('container', '')]
                stream_url = audio_streams[-1]['url'] if audio_streams else v_data['formatStreams'][0]['url']
                return {
                    "title": v_data.get('title'),
                    "channel": v_data.get('author'),
                    "thumbnail": v_data.get('videoThumbnails', [{}])[-1].get('url', ''),
                    "raw_url": stream_url
                }
        except Exception:
            continue

    raise Exception("Streaming source not available")

@app.route('/')
def home():
    return jsonify({"status": "running"}), 200

@app.route('/trending', methods=['GET'])
def trending_api():
    # Reliable trending backup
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
    try:
        data = search_and_get_audio(query)
        proxy_url = f"https://music-backend-7nrd.onrender.com/stream?url={requests.utils.quote(data['raw_url'])}"
        return jsonify({
            "title": data['title'],
            "channel": data['channel'],
            "thumbnail": data['thumbnail'],
            "stream_url": proxy_url
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/stream', methods=['GET'])
def stream_proxy():
    target_url = request.args.get('url')
    if not target_url:
        return "Missing URL", 400
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15'
        }
        # Audio stream forward
        req = requests.get(target_url, headers=headers, stream=True, timeout=15)
        response_headers = {
            'Content-Type': req.headers.get('content-type', 'audio/mp4'),
            'Accept-Ranges': 'bytes',
            'Access-Control-Allow-Origin': '*'
        }
        return Response(req.iter_content(chunk_size=1024 * 32), headers=response_headers)
    except Exception as e:
        return str(e), 500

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
