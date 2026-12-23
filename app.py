from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
import yt_dlp
import os
import tempfile
import uuid

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

@app.route('/')
def index():
    """Serve the 3D frontend website."""
    return app.send_static_file('index.html')

@app.route('/api/search')
def search_songs():
    """Search the entire YouTube catalog for full-length songs."""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'results': []})

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,
        'skip_download': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch10:{query} audio", download=False)
            results = []
            for entry in info.get('entries', []):
                if not entry:
                    continue
                results.append({
                    'id': entry.get('id'),
                    'title': entry.get('title', 'Unknown Title'),
                    'artist': entry.get('uploader', 'Unknown Artist'),
                    'duration': entry.get('duration'),
                    'artwork': (
                        entry.get('thumbnails', [{}])[-1].get('url')
                        if entry.get('thumbnails')
                        else f"https://img.youtube.com/vi/{entry.get('id')}/hqdefault.jpg"
                    ),
                    'url': f"https://www.youtube.com/watch?v={entry.get('id')}"
                })
        return jsonify({'results': results})
    except Exception as e:
        return jsonify({'error': str(e), 'results': []}), 500

@app.route('/api/stream')
def stream_audio():
    """Stream the FULL audio directly to the website's built-in audio player."""
    video_id = request.args.get('id', '').strip()
    if not video_id:
        return jsonify({'error': 'Missing video id'}), 400

    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'no_warnings': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
            audio_url = info.get('url')
            if not audio_url:
                return jsonify({'error': 'Could not extract audio stream'}), 404
        return jsonify({'stream_url': audio_url, 'title': info.get('title')})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download')
def download_mp3():
    """Download the FULL song as a real MP3 file directly from the website."""
    video_id = request.args.get('id', '').strip()
    title = request.args.get('title', 'song').strip()
    if not video_id:
        return jsonify({'error': 'Missing video id'}), 400

    safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip() or 'song'
    temp_dir = tempfile.gettempdir()
    unique_id = str(uuid.uuid4())
    output_template = os.path.join(temp_dir, f"{unique_id}.%(ext)s")
    final_mp3 = os.path.join(temp_dir, f"{unique_id}.mp3")

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_template,
        'quiet': True,
        'no_warnings': True,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([f"https://www.youtube.com/watch?v={video_id}"])

        @after_this_request
        def cleanup(response):
            try:
                if os.path.exists(final_mp3):
                    os.remove(final_mp3)
            except Exception:
                pass
            return response

        return send_file(
            final_mp3,
            as_attachment=True,
            download_name=f"{safe_title}.mp3",
            mimetype='audio/mpeg'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Music Bot 3D Server running at http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
