import yt_dlp
import re
import os
import uuid
import sys
from typing import Dict, Any, List

def format_size(bytes_size: int) -> str:
    if not bytes_size:
        return "Unknown"
    bytes_size = float(bytes_size)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} TB"

def format_duration(seconds: int) -> str:
    if not seconds:
        return "00:00"
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"

def sanitize_filename(name: str) -> str:
    # Remove characters that are illegal in file names
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_")

def extract_info_with_cookie_fallbacks(url: str, base_opts: dict, download: bool = False) -> dict:
    # Options we will try in order:
    # 1. cookies.txt if exists in backend/app or backend/
    # 2. chrome cookies (if on Windows/mac)
    # 3. edge cookies (if on Windows/mac)
    # 4. firefox cookies (if on Windows/mac)
    # 5. brave cookies (if on Windows/mac)
    # 6. No cookies (original default)
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(base_dir)
    cookies_txt_path = None
    for p in [os.path.join(base_dir, "cookies.txt"), os.path.join(backend_dir, "cookies.txt")]:
        if os.path.exists(p):
            cookies_txt_path = p
            break
            
    cookie_options = []
    if cookies_txt_path:
        cookie_options.append({"cookiefile": cookies_txt_path})
        
    if os.name == 'nt' or sys.platform == 'darwin':
        cookie_options.extend([
            {"cookiesfrombrowser": ("chrome",)},
            {"cookiesfrombrowser": ("edge",)},
            {"cookiesfrombrowser": ("firefox",)},
            {"cookiesfrombrowser": ("brave",)}
        ])
        
    cookie_options.append({}) # Empty dict = no cookies
    
    last_error = None
    
    import contextlib
    import io

    for opts in cookie_options:
        ydl_opts = base_opts.copy()
        ydl_opts.update(opts)
        
        # Silence database copy and DPAPI decryption warnings if using browser cookies
        use_redirect = "cookiesfrombrowser" in opts
        
        try:
            if use_redirect:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        return ydl.extract_info(url, download=download)
            else:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    return ydl.extract_info(url, download=download)
        except Exception as e:
            err_str = str(e)
            last_error = e
            
            # If it is a user cancellation, we propagate it immediately!
            if "CANCELLED" in err_str:
                raise e
                
            # Silence noisy logs for cookiesfrombrowser options to keep server console clean
            if not use_redirect:
                print(f"Cookie fallback option {opts} failed: {err_str}")
            continue
            
    if last_error:
        raise last_error
    raise Exception("Extraction failed with all cookie fallbacks.")

def is_video_format(f: dict) -> bool:
    vcodec = f.get('vcodec', 'none') or 'none'
    if vcodec != 'none':
        return True
    if f.get('height') or f.get('width'):
        return True
    return False

def is_audio_format(f: dict) -> bool:
    acodec = f.get('acodec', 'none') or 'none'
    vcodec = f.get('vcodec', 'none') or 'none'
    if vcodec == 'none' and acodec != 'none':
        return True
    return False

def get_video_details(url: str) -> Dict[str, Any]:
    # Set standard options for extraction
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        info = extract_info_with_cookie_fallbacks(url, ydl_opts, download=False)
    except Exception as e:
        raise Exception(f"Failed to fetch video details: {str(e)}")
            
    title = info.get('title', 'Video Title')
    uploader = info.get('uploader', 'Unknown Creator')
    duration = format_duration(info.get('duration', 0))
    
    # Extract thumbnail
    thumbnail = info.get('thumbnail', '')
    if not thumbnail and info.get('thumbnails'):
        thumbnail = info.get('thumbnails')[-1].get('url', '')
        
    platform = info.get('extractor_key', 'Platform')
    
    raw_formats = info.get('formats', [])
    
    # 1. Identify the best audio format and its size to calculate combined filesizes
    best_audio_size = 0
    best_audio_id = None
    for f in raw_formats:
        if is_audio_format(f):
            size = f.get('filesize') or f.get('filesize_approx') or 0
            if size > best_audio_size:
                best_audio_size = size
                best_audio_id = f.get('format_id')

    # 2. Process video formats
    video_formats_map = {} # Maps resolution_label -> best format
    
    for f in raw_formats:
        if not is_video_format(f):
            continue
            
        # Get dimensions
        w = f.get('width')
        h = f.get('height')
        
        if w and h:
            min_dim = min(w, h)
        elif h:
            min_dim = h
        elif w:
            min_dim = w
        else:
            min_dim = None
            
        # Determine label
        if min_dim:
            # Map close resolutions to standard labels to avoid duplicate rows
            standard_resolutions = {
                2160: "2160p (4K)",
                1440: "1440p (2K)",
                1080: "1080p (FHD)",
                720: "720p (HD)",
                480: "480p",
                360: "360p",
                240: "240p",
                144: "144p"
            }
            label = None
            for res_val, res_label in standard_resolutions.items():
                if abs(min_dim - res_val) <= 40:
                    label = res_label
                    break
            if not label:
                label = f"{min_dim}p"
        else:
            note = f.get('format_note', '').lower()
            if 'hd' in note or '1080' in note:
                label = "1080p (FHD)"
            elif '720' in note:
                label = "720p (HD)"
            else:
                label = "HD Video" if f.get('format_note') == 'hd' else "Video"

        # Check if progressive
        acodec = f.get('acodec', 'none') or 'none'
        is_progressive = acodec != 'none'

        existing = video_formats_map.get(label)
        if not existing:
            video_formats_map[label] = f
        else:
            # Compare and pick the better format
            # Prefer progressive streams for resolutions <= 720p to avoid merging overhead
            res_height = int(label.split('p')[0]) if 'p' in label and label.split('p')[0].isdigit() else 0
            
            if res_height > 0 and res_height <= 720:
                exist_prog = (existing.get('acodec', 'none') or 'none') != 'none'
                if is_progressive and not exist_prog:
                    video_formats_map[label] = f
                    continue
                elif not is_progressive and exist_prog:
                    continue
            
            # Compare file size/bitrate
            f_size = f.get('filesize') or f.get('filesize_approx') or 0
            exist_size = existing.get('filesize') or existing.get('filesize_approx') or 0
            if f_size > exist_size:
                video_formats_map[label] = f

    video_formats = []
    for label, f in video_formats_map.items():
        f_id = f.get('format_id')
        vsize = f.get('filesize') or f.get('filesize_approx') or 0
        total_size = vsize
        
        acodec = f.get('acodec', 'none') or 'none'
        is_progressive = acodec != 'none'
        
        if is_progressive:
            format_query = f_id
            method = 'instant'
        else:
            format_query = f"{f_id}+bestaudio/best"
            method = 'merge'
            total_size += best_audio_size

        video_formats.append({
            'id': format_query,
            'resolution': label,
            'ext': 'mp4', # Force MP4 merged container
            'size': format_size(total_size),
            'type': 'video',
            'method': method
        })

    # 3. Extract audio-only options
    audio_formats = []
    seen_bitrates = set()
    for f in raw_formats:
        if is_audio_format(f):
            abr = f.get('abr', 0)
            res_name = f"{int(abr)}kbps" if abr else "Audio"
            ext = f.get('ext', 'mp3')
            
            if res_name in seen_bitrates:
                continue
            seen_bitrates.add(res_name)

            size_bytes = f.get('filesize') or f.get('filesize_approx') or 0
            
            audio_formats.append({
                'id': f.get('format_id'),
                'resolution': res_name,
                'ext': ext,
                'size': format_size(size_bytes),
                'type': 'audio',
                'method': 'instant'
            })

    # Combine, sorting video desc, audio desc
    def get_res_height(lbl):
        val = "".join([c for c in lbl.split('p')[0] if c.isdigit()])
        return int(val) if val else 0
        
    video_formats.sort(key=lambda x: get_res_height(x['resolution']), reverse=True)
    audio_formats.sort(key=lambda x: int(x['resolution'].replace('kbps', '').replace('Audio', '0')), reverse=True)

    final_formats = video_formats + audio_formats
    
    return {
        'title': title,
        'uploader': uploader,
        'duration': duration,
        'thumbnail': thumbnail,
        'platform': platform,
        'formats': final_formats
    }

def get_format_download_url(url: str, format_id: str) -> tuple:
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': format_id,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    try:
        info = extract_info_with_cookie_fallbacks(url, ydl_opts, download=False)
        stream_url = info.get('url')
        ext = info.get('ext', 'mp4')
        title = info.get('title', 'video')
        filename = f"{sanitize_filename(title)}.{ext}"
        return stream_url, filename
    except Exception as e:
        raise Exception(f"Failed to get download URL: {str(e)}")

def download_and_merge(url: str, format_id: str, temp_dir: str, check_cancelled=None) -> tuple:
    unique_id = str(uuid.uuid4())
    # Save as temp_dir / unique_id.%(ext)s
    out_template = os.path.join(temp_dir, f"{unique_id}.%(ext)s")
    
    # Progress hook called by yt-dlp to abort download if cancellation condition is met
    def ytdl_progress_hook(d):
        if check_cancelled and check_cancelled():
            raise Exception("CANCELLED")
    
    ydl_opts = {
        'format': format_id,
        'outtmpl': out_template,
        'quiet': True,
        'no_warnings': True,
        'merge_output_format': 'mp4',
        'progress_hooks': [ytdl_progress_hook],
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        info = extract_info_with_cookie_fallbacks(url, ydl_opts, download=True)
        title = info.get('title', 'video')
        filename = f"{sanitize_filename(title)}.mp4"
        
        # Check if merged mp4 output file exists
        expected_path = os.path.join(temp_dir, f"{unique_id}.mp4")
        if os.path.exists(expected_path):
            return expected_path, filename

        # Otherwise, find the actual generated file
        for f in os.listdir(temp_dir):
            if f.startswith(unique_id):
                actual_path = os.path.join(temp_dir, f)
                _, actual_ext = os.path.splitext(f)
                filename = f"{sanitize_filename(title)}{actual_ext}"
                return actual_path, filename
                
        raise Exception("Downloaded file could not be found.")
    except Exception as e:
            # Immediately delete any partial segments or temp files created by this run
            for f in os.listdir(temp_dir):
                if f.startswith(unique_id):
                    try:
                        os.remove(os.path.join(temp_dir, f))
                    except:
                        pass
            if str(e) == "CANCELLED":
                raise Exception("CANCELLED")
            raise Exception(f"Merging failed: {str(e)}. Please check if ffmpeg is installed.")
