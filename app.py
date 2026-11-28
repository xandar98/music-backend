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

# Direct YouTube with yt-dlp + Invidious fallback
def fetch_audio_stream(query):
    # 1. First try yt-dlp
    try:
        ydl_opts = {
            'format': 'bestaudio[ext=m4a]/bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'default_search': 'ytsearch1:',
            'extract_flat': False,
            'socket_timeout': 10,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
            }
        }
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(query, download=False)
            entry = info['entries'][0] if 'entries' in info and len(info['entries']) > 0 else info
            if entry.get('url'):
                return {
                    "title": entry.get('title', 'Music Track'),
                    "channel": entry.get('uploader', 'Artist'),
                    "thumbnail": entry.get('thumbnail', ''),
                    "raw_url": entry.get('url')
                }
    except Exception:
        pass

    # 2. Fallback: Invidious API (No IP block)
    try:
        s_res = requests.get(f"https://inv.nadeko.net/api/v1/search?q={requests.utils.quote(query)}&type=video", timeout=10).json()
        if s_res and len(s_res) > 0:
            vid_id = s_res[0]['videoId']
            v_res = requests.get(f"https://inv.nadeko.net/api/v1/videos/{vid_id}", timeout=10).json()
            audio_formats = [f for f in v_res.get('formatStreams', []) if 'audio' in f.get('type', '') or 'mp4' in f.get('container', '')]
            stream_url = audio_formats[-1]['url'] if audio_formats else v_res['formatStreams'][0]['url']
            return {
                "title": v_res.get('title'),
                "channel": v_res.get('author'),
                "thumbnail": v_res.get('videoThumbnails', [{}])[-1].get('url', ''),
                "raw_url": stream_url
            }
    except Exception as e:
        raise Exception(f"Streaming error: {str(e)}")

@app.route('/')
def home():
    return jsonify({"status": "running"}), 200

@app.route('/trending', methods=['GET'])
def trending_api():
    try:
        res = requests.get("https://inv.nadeko.net/api/v1/trending?region=IN&type=music", timeout=10).json()
        songs = []
        for v in res[:10]:
            songs.append({
                "title": v.get('title', 'Music Track'),
                "thumbnail": v.get('videoThumbnails', [{}])[-1].get('url', '')
            })
        return jsonify(songs)
    except Exception:
        # Static backup if API rate-limited
        return jsonify([
            {"title": "Kalyani Shreya Ghoshal", "thumbnail": "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=300"},
            {"title": "Dilruba Dilnasheen", "thumbnail": "https://images.unsplash.com/photo-1470225620780-dba8ba36b745?w=300"},
            {"title": "Trending Hindi Hit Songs", "thumbnail": "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=300"}
        ])

@app.route('/info', methods=['GET'])
def info_api():
    query = request.args.get('q')
    if not query:
        return jsonify({"error": "No query"}), 400
    try:
        data = fetch_audio_stream(query)
        return jsonify({
            "title": data['title'],
            "channel": data['channel'],
            "thumbnail": data['thumbnail'],
            "stream_url": f"https://music-backend-7nrd.onrender.com/stream?url={requests.utils.quote(data['raw_url'])}"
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
        req = requests.get(target_url, headers=headers, stream=True, timeout=20)
        return Response(
            req.iter_content(chunk_size=1024 * 64),
            content_type=req.headers.get('content-type', 'audio/mp4')
        )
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
