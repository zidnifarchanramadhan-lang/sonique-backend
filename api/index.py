import json
import httpx
from typing import Optional
from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from ytmusicapi import YTMusic
import yt_dlp

app = FastAPI(
    title="Sonique YouTube Music Cloud API",
    description="24/7 Ad-Free Audio Streaming Engine",
    version="1.2.0"
)

# Enable CORS for Flutter mobile & web
app.add_middleware(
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
    'extractor_args': {
        'youtube': {
            'player_client': ['android', 'ios', 'mweb']
        }
    }
}

@app.get("/")
def root():
    return {
        "status": "online",
        "service": "Sonique Vercel Serverless Engine",
        "version": "1.2.0"
    }

@app.get("/search")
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

@app.get("/stream/{video_id}")
def get_audio_stream(video_id: str):
    """
    Ekstrak direct audio stream URL (m4a/opus) menggunakan Android/iOS client yt-dlp
    """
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
        # Fallback method: Invidious / Piped audio stream
        try:
            r = httpx.get(f"https://pipedapi.kavin.rocks/streams/{video_id}", timeout=5.0)
            if r.status_code == 200:
                data = r.json()
                audio_streams = data.get("audioStreams", [])
                if audio_streams:
                    audio_url = audio_streams[-1].get("url")
                    return {
                        "id": video_id,
                        "url": audio_url,
                        "streamUrl": audio_url,
                        "audio_url": audio_url,
                    }
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"Failed to extract stream: {str(e)}")

@app.get("/audio-play/{video_id}")
def direct_play_audio(video_id: str):
    res = get_audio_stream(video_id)
    return RedirectResponse(url=res["url"], status_code=302)

@app.get("/user/playlists")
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

@app.get("/user/liked-songs")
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
