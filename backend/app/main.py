from fastapi import FastAPI, HTTPException, Query, BackgroundTasks, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse, FileResponse
from starlette.concurrency import run_in_threadpool
import httpx
import os
import urllib.parse
import asyncio

from .schemas import FetchRequest, VideoDetails
from .downloader import get_video_details, get_format_download_url, download_and_merge

# Dynamically add WinGet's FFmpeg binary directory to the system PATH at startup
def auto_load_ffmpeg_path():
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        winget_packages_dir = os.path.join(local_appdata, "Microsoft", "WinGet", "Packages")
        if os.path.exists(winget_packages_dir):
            for folder in os.listdir(winget_packages_dir):
                if "Gyan.FFmpeg" in folder:
                    pkg_path = os.path.join(winget_packages_dir, folder)
                    for root, dirs, files in os.walk(pkg_path):
                        if "ffmpeg.exe" in files:
                            if root not in os.environ["PATH"]:
                                os.environ["PATH"] += os.pathsep + root
                            return

auto_load_ffmpeg_path()

# Purge any orphaned temporary files left over from interrupted downloads on boot
def purge_temp_dir():
    try:
        import tempfile
        temp_dir = os.path.join(tempfile.gettempdir(), "streamforge")
        if os.path.exists(temp_dir):
            for file in os.listdir(temp_dir):
                file_path = os.path.join(temp_dir, file)
                if os.path.isfile(file_path):
                    os.remove(file_path)
            print("Purged orphaned temp files successfully at startup.")
    except Exception as e:
        print(f"Error purging temp directory: {e}")

purge_temp_dir()

app = FastAPI(title="StreamForge API")

# Enable CORS for local development when running frontend on separate dev servers
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/fetch", response_model=VideoDetails)
def fetch_video(payload: FetchRequest):
    try:
        details = get_video_details(payload.url)
        return details
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Active download trackers for cancellation support
active_downloads = {}

@app.post("/api/cancel")
def cancel_download(download_id: str = Query(...)):
    if download_id in active_downloads:
        active_downloads[download_id] = True
        return {"status": "cancelled"}
    return {"status": "not found"}

def cleanup_temp_file(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        print(f"Error deleting temporary file {path}: {e}")

@app.get("/api/download")
async def download_video(
    url: str = Query(...), 
    format_id: str = Query(...),
    download_id: str = Query(...),
    request: Request = None,
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    try:
        # Register the download tracker
        active_downloads[download_id] = False
        
        # Spawn an async watcher to monitor client disconnection in the background
        async def watch_disconnection():
            try:
                while not active_downloads.get(download_id, False):
                    if await request.is_disconnected():
                        print(f"Client disconnected for download {download_id}. Cancelling...")
                        active_downloads[download_id] = True
                        break
                    await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                pass

        disconnect_watcher = asyncio.create_task(watch_disconnection())
        
        # Thread-safe cancellation checker callback
        def check_cancelled():
            return active_downloads.get(download_id, False)

        try:
            # If the format requires merging (e.g. video + audio, signified by '+')
            if "+" in format_id:
                import tempfile
                temp_dir = os.path.join(tempfile.gettempdir(), "streamforge")
                os.makedirs(temp_dir, exist_ok=True)
                
                # Download and merge using yt-dlp + ffmpeg inside a worker thread, checking for cancellation
                temp_filepath, filename = await run_in_threadpool(
                    download_and_merge, url, format_id, temp_dir, check_cancelled
                )
                
                # Schedule file cleanup after response completes
                background_tasks.add_task(cleanup_temp_file, temp_filepath)
                
                # Safe ASCII filename header encoding to avoid HTTP Header syntax issues
                safe_filename = urllib.parse.quote(filename)
                headers = {
                    "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}"
                }
                
                response = FileResponse(
                    path=temp_filepath,
                    media_type="video/mp4",
                    headers=headers
                )
                response.set_cookie("download_started", "true", max_age=60, path="/", samesite="lax")
                return response
            
            # Otherwise, stream directly from source CDN (for progressive video or pure audio)
            else:
                stream_url, filename = get_format_download_url(url, format_id)
                if not stream_url:
                    raise HTTPException(status_code=404, detail="Direct download URL not found")
                
                # Generator that streams video/audio bytes in 64KB chunks
                async def file_sender():
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                    }
                    async with httpx.AsyncClient() as client:
                        async with client.stream("GET", stream_url, headers=headers, follow_redirects=True) as r:
                            r.raise_for_status()
                            async for chunk in r.aiter_bytes(chunk_size=1024*64):
                                if check_cancelled():
                                    print(f"Streaming cancelled for download {download_id}")
                                    break
                                yield chunk

                # Fetch metadata headers (Content-Type) from target source
                headers = {}
                try:
                    async with httpx.AsyncClient() as client:
                        head_headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                        }
                        head_resp = await client.head(stream_url, headers=head_headers, follow_redirects=True)
                        content_type = head_resp.headers.get("content-type")
                        if content_type:
                            headers["Content-Type"] = content_type
                except Exception:
                    pass # Keep going if HEAD fails

                # Safe ASCII filename header encoding to avoid HTTP Header syntax issues
                safe_filename = urllib.parse.quote(filename)
                headers["Content-Disposition"] = f"attachment; filename*=UTF-8''{safe_filename}"

                response = StreamingResponse(
                    file_sender(),
                    media_type=headers.get("Content-Type", "application/octet-stream"),
                    headers=headers
                )
                response.set_cookie("download_started", "true", max_age=60, path="/", samesite="lax")
                return response
        finally:
            disconnect_watcher.cancel()
            if download_id in active_downloads:
                del active_downloads[download_id]

    except Exception as e:
        err_msg = str(e)
        if "CANCELLED" in err_msg:
            # Return 204 No Content so browser stays on page (frontend cancels UI naturally)
            return Response(status_code=204)
            
        # Return 204 No Content and pass the error message via a cookie to keep browser on-page
        response = Response(status_code=204)
        safe_err_msg = urllib.parse.quote(err_msg)
        response.set_cookie("download_error", safe_err_msg, max_age=60, path="/", samesite="lax")
        return response

# Mount static files at root
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
