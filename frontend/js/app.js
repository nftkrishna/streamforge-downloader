// Frontend Logic for StreamForge

// State
let videoData = null;
let currentTab = 'video'; // 'video' or 'audio'

// DOM Elements
const fetchForm = document.getElementById('fetch-form');
const videoUrlInput = document.getElementById('video-url');
const loader = document.getElementById('loader');
const resultsCard = document.getElementById('results-card');
const toast = document.getElementById('toast');
const toastMessage = document.getElementById('toast-message');

// Results elements
const videoThumbnail = document.getElementById('video-thumbnail');
const videoDuration = document.getElementById('video-duration');
const videoPlatform = document.getElementById('video-platform');
const videoTitle = document.getElementById('video-title');
const videoUploader = document.getElementById('video-uploader');
const formatsBody = document.getElementById('formats-body');
const tabVideo = document.getElementById('tab-video');
const tabAudio = document.getElementById('tab-audio');

// Event Listeners
fetchForm.addEventListener('submit', handleFetch);

// Form Submit Handler
async function handleFetch(e) {
    e.preventDefault();
    const url = videoUrlInput.value.trim();
    if (!url) return;

    // Show loader and hide previous results
    loader.classList.remove('hidden');
    resultsCard.classList.add('hidden');
    resultsCard.classList.remove('opacity-100', 'scale-100');
    resultsCard.classList.add('opacity-0', 'scale-95');

    try {
        // Fetch metadata from backend FastAPI endpoint
        const response = await fetch('/api/fetch', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ url: url })
        });

        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || 'Failed to extract video details.');
        }

        const data = await response.json();
        
        // Render Results
        videoData = data;
        renderResults();

        // Hide loader and show results card with animation
        loader.classList.add('hidden');
        resultsCard.classList.remove('hidden');
        
        // Trigger reflow for animation
        setTimeout(() => {
            resultsCard.classList.remove('opacity-0', 'scale-95');
            resultsCard.classList.add('opacity-100', 'scale-100');
        }, 50);

    } catch (error) {
        loader.classList.add('hidden');
        showToast(error.message || 'An unexpected error occurred. Please verify your URL.');
    }
}

// Render Results to UI
function renderResults() {
    if (!videoData) return;

    // Basic Info
    videoThumbnail.src = videoData.thumbnail || 'https://images.unsplash.com/photo-1618477388954-7852f32655ec?auto=format&fit=crop&w=600&q=80';
    videoDuration.textContent = videoData.duration;
    videoPlatform.textContent = videoData.platform;
    videoTitle.textContent = videoData.title;
    videoUploader.innerHTML = `<i class="fa-solid fa-circle-user mr-1.5 text-gray-500"></i> ${videoData.uploader}`;

    // Adjust badge colors depending on platform
    const platformLower = videoData.platform.toLowerCase();
    if (platformLower.includes('youtube')) {
        videoPlatform.className = "text-[10px] font-bold uppercase tracking-widest text-red-400 bg-red-500/10 px-2.5 py-1 rounded-md";
    } else if (platformLower.includes('vimeo')) {
        videoPlatform.className = "text-[10px] font-bold uppercase tracking-widest text-blue-400 bg-blue-500/10 px-2.5 py-1 rounded-md";
    } else if (platformLower.includes('tiktok')) {
        videoPlatform.className = "text-[10px] font-bold uppercase tracking-widest text-pink-400 bg-pink-500/10 px-2.5 py-1 rounded-md";
    } else {
        videoPlatform.className = "text-[10px] font-bold uppercase tracking-widest text-indigo-400 bg-indigo-500/10 px-2.5 py-1 rounded-md";
    }

    // Update Quality Badge dynamically based on highest video resolution
    const qualityBadge = document.getElementById('video-quality-badge');
    if (qualityBadge) {
        const videoFormats = videoData.formats.filter(f => f.type === 'video');
        if (videoFormats.length > 0) {
            const getResHeight = res => parseInt(res.replace('p', '')) || 0;
            videoFormats.sort((a, b) => getResHeight(b.resolution) - getResHeight(a.resolution));
            const highestRes = videoFormats[0].resolution;
            
            let label = `${highestRes} Quality Available`;
            if (highestRes === '2160p') label = '4K Ultra HD Available';
            else if (highestRes === '1440p') label = '2K Quad HD Available';
            else if (highestRes === '1080p') label = '1080p Full HD Available';
            else if (highestRes === '720p') label = '720p HD Available';
            
            qualityBadge.textContent = label;
            qualityBadge.className = "text-[10px] font-bold uppercase tracking-widest text-green-400 bg-green-500/10 px-2.5 py-1 rounded-md";
        } else {
            qualityBadge.textContent = 'Audio Only Available';
            qualityBadge.className = "text-[10px] font-bold uppercase tracking-widest text-purple-400 bg-purple-500/10 px-2.5 py-1 rounded-md";
        }
    }

    // Default to video tab first
    currentTab = 'video';
    
    // Check if video formats exist, if not fall back to audio tab
    const hasVideo = videoData.formats.some(f => f.type === 'video');
    if (!hasVideo) {
        currentTab = 'audio';
    }
    
    updateTabUI();
    renderFormats();
}

function updateTabUI() {
    if (currentTab === 'video') {
        tabVideo.className = "px-4 py-2 text-xs md:text-sm font-semibold border-b-2 border-indigo-500 text-indigo-400 focus:outline-none transition";
        tabAudio.className = "px-4 py-2 text-xs md:text-sm font-semibold border-b-2 border-transparent text-gray-400 hover:text-white focus:outline-none transition";
    } else {
        tabVideo.className = "px-4 py-2 text-xs md:text-sm font-semibold border-b-2 border-transparent text-gray-400 hover:text-white focus:outline-none transition";
        tabAudio.className = "px-4 py-2 text-xs md:text-sm font-semibold border-b-2 border-indigo-500 text-indigo-400 focus:outline-none transition";
    }
}

// Render Formats Table rows based on current active tab
function renderFormats() {
    formatsBody.innerHTML = '';
    const filteredFormats = videoData.formats.filter(f => f.type === currentTab);

    if (filteredFormats.length === 0) {
        formatsBody.innerHTML = `
            <tr>
                <td colspan="4" class="text-center py-8 text-gray-500">
                    No ${currentTab} formats available for this video.
                </td>
            </tr>
        `;
        return;
    }

    filteredFormats.forEach(format => {
        const tr = document.createElement('tr');
        tr.className = "border-b border-white/5 hover:bg-white/5 transition";
        
        // Choose icon and styling depending on whether it's video or audio
        let rowIcon = '';
        let badgeColor = '';
        if (currentTab === 'video') {
            rowIcon = 'fa-solid fa-circle-play text-indigo-400';
            const isHD = format.resolution.includes('2160p') || format.resolution.includes('1440p') || format.resolution.includes('1080p') || format.resolution.includes('720p');
            badgeColor = isHD ? 'text-indigo-300 font-semibold' : 'text-gray-400';
        } else {
            rowIcon = 'fa-solid fa-music text-purple-400';
            badgeColor = 'text-purple-300 font-semibold';
        }

        // Choose badge depending on download method
        let speedBadge = '';
        if (format.method === 'merge') {
            speedBadge = `<span class="ml-2 text-[9px] font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20 px-1.5 py-0.5 rounded"><i class="fa-solid fa-server mr-1"></i>Server Merge</span>`;
        } else {
            speedBadge = `<span class="ml-2 text-[9px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-1.5 py-0.5 rounded"><i class="fa-solid fa-bolt mr-1"></i>Instant</span>`;
        }

        tr.innerHTML = `
            <td class="py-3.5 font-medium text-white flex items-center flex-wrap gap-1">
                <i class="${rowIcon} mr-2.5 text-xs"></i>
                <span class="${badgeColor}">${format.resolution}</span>
                ${speedBadge}
            </td>
            <td class="py-3.5 font-mono text-gray-400 uppercase">${format.ext}</td>
            <td class="py-3.5 text-gray-400">${format.size}</td>
            <td class="py-3.5 text-right">
                <button onclick="downloadFormat('${format.id}')" class="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg font-semibold text-xs transition inline-flex items-center space-x-1 cursor-pointer">
                    <i class="fa-solid fa-download"></i>
                    <span>Download</span>
                </button>
            </td>
        `;
        formatsBody.appendChild(tr);
    });
}

// Switch between Video and Audio formats
window.switchTab = function(tab) {
    currentTab = tab;
    updateTabUI();
    renderFormats();
};

let downloadTimer = null;
let activeDownloadId = null; // Track current running download for cancellation

// Helper to check cookies in JavaScript
function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
    return null;
}

// Helper to erase cookies in JavaScript
function eraseCookie(name) {
    document.cookie = name + '=; Max-Age=-99999999; path=/;';
}

// Handle Format Download click
window.downloadFormat = function(formatId) {
    if (!videoData) return;
    const url = videoUrlInput.value.trim();
    
    // Clear any previous running countdown timers
    if (downloadTimer) {
        clearInterval(downloadTimer);
    }
    
    // Clear cookie from previous downloads
    eraseCookie("download_started");

    // Generate a unique download ID for connection tracking and cancellation
    activeDownloadId = 'dl_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);

    // Find the format info to show correct warning toast
    const format = videoData.formats.find(f => f.id === formatId);
    
    if (format && format.method === 'merge') {
        // Calculate estimated download time (approx 12MB/s download + merge speed, min 10s, max 120s)
        let sizeMB = 100;
        const sizeMatch = format.size.match(/([\d.]+)\s*MB/);
        if (sizeMatch) {
            sizeMB = parseFloat(sizeMatch[1]);
        } else if (format.size.includes('GB')) {
            const gbMatch = format.size.match(/([\d.]+)\s*GB/);
            if (gbMatch) sizeMB = parseFloat(gbMatch[1]) * 1024;
        }
        
        let secondsLeft = Math.ceil(sizeMB / 12) + 5;
        secondsLeft = Math.max(10, Math.min(120, secondsLeft));
        
        showToast(`Assembling HD video on server. Estimated time: ${secondsLeft}s...`, 'info');
        
        // Start countdown and check for cookie
        downloadTimer = setInterval(() => {
            // 1. Check for backend errors
            const downloadError = getCookie("download_error");
            if (downloadError) {
                clearInterval(downloadTimer);
                eraseCookie("download_error");
                showToast(decodeURIComponent(downloadError), 'error');
                activeDownloadId = null;
                return;
            }

            if (secondsLeft > 1) {
                secondsLeft--;
                const toastMsgEl = document.getElementById('toast-message');
                if (toastMsgEl) {
                    toastMsgEl.textContent = `Assembling HD video on server. Estimated time: ${secondsLeft}s...`;
                }
            } else {
                const toastMsgEl = document.getElementById('toast-message');
                if (toastMsgEl) {
                    toastMsgEl.textContent = `Finishing assembly... almost ready!`;
                }
            }
            
            // Check if backend finished merging and set the cookie
            if (getCookie("download_started") === "true") {
                clearInterval(downloadTimer);
                eraseCookie("download_started");
                showToast('Success! Your file download has started.', 'success');
                activeDownloadId = null;
            }
        }, 1000);
        
    } else {
        showToast('Starting instant download. Your file is streaming...', 'success');
        
        // Even for instant, listen to when the backend starts writing the stream or fails
        downloadTimer = setInterval(() => {
            // Check for backend errors
            const downloadError = getCookie("download_error");
            if (downloadError) {
                clearInterval(downloadTimer);
                eraseCookie("download_error");
                showToast(decodeURIComponent(downloadError), 'error');
                activeDownloadId = null;
                return;
            }

            if (getCookie("download_started") === "true") {
                clearInterval(downloadTimer);
                eraseCookie("download_started");
                showToast('Success! Your file download has started.', 'success');
                activeDownloadId = null;
            }
        }, 500);
    }

    // Create download URL hitting our FastAPI endpoint with download_id
    const downloadUrl = `/api/download?url=${encodeURIComponent(url)}&format_id=${encodeURIComponent(formatId)}&download_id=${encodeURIComponent(activeDownloadId)}`;
    
    // Trigger download using hidden anchor tag
    const a = document.createElement('a');
    a.href = downloadUrl;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
};

// Toast Notifications
function showToast(message, type = 'error') {
    toastMessage.textContent = message;
    const toastTitle = document.getElementById('toast-title');
    const cancelBtn = document.getElementById('toast-cancel-btn');
    
    const toastBg = toast.querySelector('.w-8');
    if (type === 'success') {
        if (toastTitle) toastTitle.textContent = 'Success';
        toastBg.className = "w-8 h-8 rounded-lg bg-green-500/10 flex items-center justify-center text-green-400 mr-3";
        toastBg.innerHTML = '<i class="fa-solid fa-circle-check"></i>';
        toast.className = "fixed top-4 right-4 z-50 transform translate-y-0 opacity-100 transition-all duration-300 flex items-center p-4 rounded-xl glass-panel shadow-2xl border border-green-500/20 max-w-sm";
    } else if (type === 'info') {
        if (toastTitle) toastTitle.textContent = 'Processing';
        toastBg.className = "w-8 h-8 rounded-lg bg-amber-500/10 flex items-center justify-center text-amber-400 mr-3";
        toastBg.innerHTML = '<i class="fa-solid fa-circle-notch animate-spin text-xs"></i>';
        toast.className = "fixed top-4 right-4 z-50 transform translate-y-0 opacity-100 transition-all duration-300 flex items-center p-4 rounded-xl glass-panel shadow-2xl border border-amber-500/20 max-w-sm";
    } else {
        if (toastTitle) toastTitle.textContent = 'Error';
        toastBg.className = "w-8 h-8 rounded-lg bg-red-500/10 flex items-center justify-center text-red-400 mr-3";
        toastBg.innerHTML = '<i class="fa-solid fa-circle-exclamation"></i>';
        toast.className = "fixed top-4 right-4 z-50 transform translate-y-0 opacity-100 transition-all duration-300 flex items-center p-4 rounded-xl glass-panel shadow-2xl border border-red-500/20 max-w-sm";
    }
    
    // Show/hide cancel button depending on processing state
    if (cancelBtn) {
        if (type === 'info') {
            cancelBtn.classList.remove('hidden');
            cancelBtn.onclick = function() {
                if (activeDownloadId) {
                    // Send cancellation API request to backend
                    fetch(`/api/cancel?download_id=${encodeURIComponent(activeDownloadId)}`, { method: 'POST' });
                    activeDownloadId = null;
                }
                if (downloadTimer) {
                    clearInterval(downloadTimer);
                }
                showToast('Download cancelled by user.', 'error');
            };
        } else {
            cancelBtn.classList.add('hidden');
            cancelBtn.onclick = null;
        }
    }
    
    // Auto hide after 8 seconds if info, otherwise 4 seconds
    const delay = type === 'info' ? 8000 : 4000;
    setTimeout(hideToast, delay);
}

window.hideToast = function() {
    toast.className = "fixed top-4 right-4 z-50 transform translate-y-[-100px] opacity-0 transition-all duration-300 flex items-center p-4 rounded-xl glass-panel shadow-2xl border border-red-500/20 max-w-sm";
    const cancelBtn = document.getElementById('toast-cancel-btn');
    if (cancelBtn) {
        cancelBtn.classList.add('hidden');
        cancelBtn.onclick = null;
    }
};
