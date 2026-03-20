document.addEventListener('DOMContentLoaded', () => {
    const timeSlider = document.getElementById('time_limit');
    const timeVal = document.getElementById('time-val');
    const bgVideoSelect = document.getElementById('bg_video');
    const form = document.getElementById('generator-form');
    const fileInput = document.getElementById('center_image');
    const fileLabel = document.querySelector('.file-custom');
    
    const panel = document.getElementById('status-panel');
    const progressFill = document.querySelector('.progress-fill');
    
    // --- Progress Polling ---
    setInterval(() => {
        fetch('/api/progress')
            .then(res => res.json())
            .then(data => {
                if (data.progress > 0 && data.progress < 100) {
                    panel.classList.remove('hidden');
                    document.getElementById('status-title').textContent = data.step;
                    document.getElementById('status-desc').textContent = data.message;
                    progressFill.style.width = data.progress + '%';
                } else if (data.progress === 100) {
                    if(!panel.classList.contains('hidden') && document.getElementById('status-title').textContent !== 'Video Completed!') {
                        document.getElementById('status-title').textContent = 'Completed!';
                        document.getElementById('status-desc').textContent = 'Video output is ready in the Library tab.';
                        progressFill.style.width = '100%';
                        setTimeout(() => panel.classList.add('hidden'), 5000); 
                    }
                }
            })
            .catch(err => console.error("Error polling progress", err));
    }, 2000);

    // Update slider visually
    timeSlider.addEventListener('input', (e) => {
        timeVal.textContent = e.target.value;
    });

    // Handle file upload visual
    fileInput.addEventListener('change', (e) => {
        if(e.target.files.length > 0) {
            fileLabel.textContent = e.target.files[0].name;
            fileLabel.style.color = '#fff';
        } else {
            fileLabel.textContent = 'Choose a file or drag it here...';
            fileLabel.style.color = 'var(--text-secondary)';
        }
    });

    // Populate BG videos via API
    fetch('/api/bg_videos')
        .then(res => res.json())
        .then(data => {
            bgVideoSelect.innerHTML = '';
            if (data.videos.length === 0) {
                bgVideoSelect.innerHTML = '<option value="">No videos found in assets/bg_video</option>';
            } else {
                data.videos.forEach(vid => {
                    const opt = document.createElement('option');
                    opt.value = vid;
                    opt.textContent = vid;
                    bgVideoSelect.appendChild(opt);
                });
            }
        }).catch(err => {
            bgVideoSelect.innerHTML = '<option value="">Error loading videos.</option>';
        });

    // Handle submission (Mocked payload for now)
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // Show progress
        panel.classList.remove('hidden');
        progressFill.style.width = '10%';
        
        const formData = new FormData(form);
        
        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                body: formData
            });
            const result = await response.json();
            
            if(result.status === 'success' || result.status === 'queued') {
                document.getElementById('status-title').textContent = 'Starting Engine...';
                document.getElementById('status-desc').textContent = 'Initializing the generation pipeline...';
            } else {
                throw new Error(result.message);
            }
        } catch(err) {
            progressFill.style.background = '#ff416c';
            progressFill.style.width = '100%';
            document.getElementById('status-title').textContent = 'Generation Failed';
            document.getElementById('status-desc').textContent = err.message;
        }
    });

    // --- Tabs Logic & Library ---
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            // Unset active
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            // Set active
            btn.classList.add('active');
            document.getElementById(btn.dataset.tab + '-tab').classList.add('active');
            
            // Trigger load if library
            if(btn.dataset.tab === 'library') {
                loadLibrary();
            }
        });
    });

    function loadLibrary() {
        const gallery = document.getElementById('video-gallery');
        gallery.innerHTML = '<p style="grid-column: 1/-1; text-align: center;">Loading library...</p>';
        
        fetch('/api/outputs')
            .then(res => res.json())
            .then(data => {
                if(!data.videos || data.videos.length === 0) {
                    gallery.innerHTML = '<p style="grid-column: 1/-1; text-align: center;">No videos generated yet. Check the studio to make one!</p>';
                    return;
                }
                
                gallery.innerHTML = '';
                data.videos.forEach(vid => {
                    const card = document.createElement('div');
                    card.className = 'video-card';
                    card.innerHTML = `
                        <video src="${vid.url}" controls preload="metadata"></video>
                        <div class="video-info">
                            <h4>${vid.name}</h4>
                            <a href="${vid.url}" download>Download MP4</a>
                        </div>
                    `;
                    gallery.appendChild(card);
                });
            })
            .catch(err => {
                gallery.innerHTML = '<p style="grid-column: 1/-1; text-align: center; color: #ff416c">Failed to load library data.</p>';
            });
    }
});
