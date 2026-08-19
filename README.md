# StreamForge — Universal Video Downloader

StreamForge is a fast, lightweight, and modern Universal Video Downloader. It features a stunning glassmorphic web interface linked to a powerful Python backend that extracts and downloads video and audio streams from multiple platforms, including **YouTube, Instagram Reels, TikTok, Vimeo, SoundCloud**, and 1000+ other sites.

👉 **Live Demo:** [http://52.23.231.154](http://52.23.231.154)

---

## 🌟 Key Features

- 🛸 **Glassmorphic UI:** Modern dark-theme aesthetic featuring glowing buttons, interactive tables, tabbed media filtering (Video vs. Audio MP3), and custom notifications.
- ⚡ **Zero-Disk-Bloat Streaming:** The FastAPI backend proxies media bytes chunk-by-chunk directly to the user's browser, eliminating server disk usage and speeding up downloads.
- 📐 **Aspect-Ratio Agnostic Detection:** Intelligent resolution bucketing for vertical media (e.g., Instagram Reels, TikToks, and YouTube Shorts) to prevent "Audio-Only" default fallbacks.
- 🔐 **Signature Decryption Support:** Integrates a secure **Deno JS runtime** inside the container to solve YouTube's complex `n-sig` signature decryption challenges on cloud hosting.
- 🍪 **Self-Healing Cookie fallbacks:** Automatically detects and fallbacks through Netscape cookies for platforms requiring authentication (bypassing cloud IP bot blocks).
- 🧹 **Orphaned File Cleaner:** System startup routine that clears partial or failed files, keeping temp directories light.

---

## 🛠️ Technology Stack

- **Frontend:** HTML5, CSS3, Tailwind CSS, FontAwesome Icons, Vanilla JavaScript.
- **Backend:** Python 3.11, FastAPI (Fast HTTP Framework), Uvicorn (ASGI Web Server).
- **Core Downloader Engine:** `yt-dlp` & `yt-dlp-ejs` (JS decryption plugin).
- **JS Runtime:** Deno (YouTube signature resolver).
- **DevOps & Containerization:** Docker, Docker Compose, AWS EC2 (Ubuntu 24.04 LTS).

---

## ⚙️ Local Development

### Prerequisites
Make sure you have [Docker](https://www.docker.com/) and [Docker Compose](https://docs.docker.com/compose/) installed on your computer.

### Step-by-step Setup
1. Clone your repository:
   ```bash
   git clone https://github.com/Nftkrishna/streamforge-downloader.git
   cd streamforge-downloader
   ```
2. Build and start the container:
   ```bash
   docker compose up --build -d
   ```
3. Open your browser and navigate to:
   [http://localhost](http://localhost)

---

## 🚀 Production Deployment (AWS EC2)

1. Launch an EC2 instance (`t2.micro` or higher) running **Ubuntu 24.04 LTS**.
2. Install Docker and Docker Compose on the host.
3. Upload the project folder to the server (excluding `.venv/` and local credentials).
4. Run the docker-compose command:
   ```bash
   sudo docker compose up --build -d
   ```
5. Serve the web application directly on standard HTTP Port 80.

---

## 📄 License & Copyright

Copyright © 2026 **Krishna (NFTKrishna)**. All rights reserved.

Licensed under the [MIT License](LICENSE).
