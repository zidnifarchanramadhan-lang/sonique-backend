import os
import json
from typing import Optional
from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from ytmusicapi import YTMusic
import yt_dlp
import gradio as gr

# Initialize FastAPI
api_app = FastAPI(
    title="Sonique YouTube Music Cloud API",
    description="24/7 Ad-Free Audio Streaming & Metadata Engine",
    version="2.0.0"
)

# Enable CORS for Flutter mobile/web
api_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ytmusic_public = YTMusic()

YDL_OPTIONS = {
    'format': 'bestaudio[ext=m4a]/bestaudio/best',
    'quiet': True,
    'no_warnings': True,
    'extract_flat': False,
    'cachedir': False,
}

# ==========================================
# REST API ENDPOINTS (For Flutter App)
# ==========================================

@api_app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "service": "Sonique 24/7 Audio Engine",
        "version": "2.0.0"
    }

@api_app.get("/search")
def search_songs(q: str = Query(..., description="Query search term")):
    try:
        results = ytmusic_public.search(query=q, filter="songs")
        songs = []
        for item in results:
            videoId = item.get("videoId")
            if not videoId:
                continue
            
            thumbnails = item.get("thumbnails", [])
            artworkUrl = thumbnails[-1]["url"] if thumbnails else None
            
            artists = item.get("artists", [])
            artist_name = artists[0]["name"] if artists else "Unknown Artist"
            
            album = item.get("album")
            album_name = album.get("name") if album else None

            songs.append({
                "id": videoId,
                "videoId": videoId,
                "title": item.get("title", "Unknown"),
                "artist": artist_name,
                "album": album_name,
                "duration": item.get("duration", "0:00"),
                "duration_seconds": item.get("duration_seconds", 0),
                "artworkUrl": artworkUrl,
            })
        return songs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_app.get("/stream/{video_id}")
def get_audio_stream(video_id: str):
    try:
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
            info = ydl.extract_info(video_url, download=False)
            audio_url = info.get("url")
            if not audio_url:
                raise HTTPException(status_code=404, detail="Audio stream not found")
            
            return {
                "id": video_id,
                "url": audio_url,
                "streamUrl": audio_url,
                "audio_url": audio_url,
                "codec": info.get("acodec", "aac/opus"),
                "bitrate": info.get("abr", 128),
                "duration": info.get("duration", 0),
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract stream: {str(e)}")

@api_app.get("/user/playlists")
def get_user_playlists(authorization: Optional[str] = Header(None)):
    try:
        if authorization and authorization.startswith("Bearer "):
            token = authorization.split(" ")[1]
            try:
                user_yt = YTMusic(auth=token)
                return user_yt.get_library_playlists()
            except Exception:
                pass
        return [
            {"id": "RDCLAK5uy_k", "title": "Your Liked Music", "itemCount": 0},
            {"id": "RDCLAK5uy_l", "title": "Top Studio Mixes", "itemCount": 25},
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_app.get("/user/liked-songs")
def get_user_liked_songs(authorization: Optional[str] = Header(None)):
    try:
        if authorization and authorization.startswith("Bearer "):
            token = authorization.split(" ")[1]
            try:
                user_yt = YTMusic(auth=token)
                liked = user_yt.get_liked_songs(limit=50)
                tracks = liked.get("tracks", [])
                return [
                    {
                        "id": t.get("videoId"),
                        "title": t.get("title"),
                        "artist": t.get("artists", [{}])[0].get("name", "Unknown"),
                        "artworkUrl": t.get("thumbnails", [{}])[-1].get("url"),
                        "duration_seconds": t.get("duration_seconds", 0),
                    }
                    for t in tracks if t.get("videoId")
                ]
            except Exception:
                pass
        return []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# GRADIO INTERACTIVE WEB DEMO UI
# ==========================================

def gradio_search_and_play(query):
    if not query:
        return "Please enter a search term", None, ""
    try:
        results = search_songs(query)
        if not results:
            return "No songs found", None, ""
        
        first_song = results[0]
        video_id = first_song["id"]
        stream_data = get_audio_stream(video_id)
        audio_url = stream_data["url"]
        
        details = (
            f"🎵 **Title:** {first_song['title']}\n"
            f"👤 **Artist:** {first_song['artist']}\n"
            f"⏱️ **Duration:** {first_song['duration']}\n"
            f"📡 **Direct Stream:** [Download/Listen Stream]({audio_url})"
        )
        return details, audio_url, json.dumps(results[:5], indent=2)
    except Exception as e:
        return f"Error: {str(e)}", None, ""

custom_css = """
body { background-color: #121414; color: #E3E2E2; }
.gradio-container { max-width: 900px !important; margin: 0 auto; }
button.primary { background-color: #FF0000 !important; color: white !important; }
"""

with gr.Blocks(css=custom_css, theme=gr.themes.Monochrome()) as demo:
    gr.Markdown("# ⚡ SONIQUE - YouTube Music Cloud Engine & Web Demo")
    gr.Markdown("Test live ad-free audio extraction, search YouTube Music, and inspect JSON endpoints for Flutter.")
    
    with gr.Row():
        query_input = gr.Textbox(
            label="Search Song / Artist",
            placeholder="e.g. Midnight City M83, Starboy The Weeknd...",
            value="Midnight City M83"
        )
        search_btn = gr.Button("Search & Stream", variant="primary")
    
    with gr.Row():
        song_info = gr.Markdown(label="Song Info")
        audio_player = gr.Audio(label="Ad-Free Audio Player", autoplay=True)
    
    json_output = gr.Code(label="JSON API Response (First 5 Results)", language="json")
    
    search_btn.click(
        fn=gradio_search_and_play,
        inputs=[query_input],
        outputs=[song_info, audio_player, json_output]
    )

# Mount Gradio app into FastAPI
app = gr.mount_gradio_app(api_app, demo, path="/")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 7860))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
