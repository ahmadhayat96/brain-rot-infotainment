import os
import json
import uvicorn
from fastapi import FastAPI, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Doodle2 Video Generator API")

# Setup static files and output directory
os.makedirs("src/static", exist_ok=True)
os.makedirs("output", exist_ok=True)
app.mount("/static", StaticFiles(directory="src/static"), name="static")
app.mount("/output", StaticFiles(directory="output"), name="output")

@app.get("/", response_class=HTMLResponse)
async def index():
    with open("src/static/index.html", "r") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)

@app.get("/api/bg_videos")
async def get_bg_videos():
    try:
        videos = [v for v in os.listdir("assets/bg_video") if v.endswith((".mp4", ".mov", ".mkv"))]
        return JSONResponse(content={"videos": videos})
    except Exception as e:
        return JSONResponse(content={"error": str(e), "videos": []})

@app.get("/api/progress")
async def get_progress():
    try:
        if os.path.exists("progress.json"):
            with open("progress.json", "r") as f:
                data = json.load(f)
            return JSONResponse(content=data)
    except:
        pass
    return JSONResponse(content={"step": "Idle", "message": "Ready for input", "progress": 0})

@app.get("/api/outputs")
async def get_outputs():
    try:
        videos = []
        for v in os.listdir("output"):
            if v.endswith((".mp4", ".mov", ".mkv")):
                stats = os.stat(f"output/{v}")
                videos.append({
                    "name": v,
                    "url": f"/output/{v}",
                    "size": getattr(stats, 'st_size', 0)
                })
        # Sort by latest
        videos = sorted(videos, key=lambda x: x['name'], reverse=True)
        return JSONResponse(content={"videos": videos})
    except Exception as e:
        return JSONResponse(content={"error": str(e), "videos": []})

@app.post("/api/generate")
async def generate_video(
    notebook: str = Form(...),
    voice: str = Form(...),
    bg_video: str = Form(...),
    time_limit: int = Form(...),
    subtitle_style: str = Form(...),
    center_image: UploadFile = File(None)
):
    print(f"--- UI GENERATION REQUEST ---")
    print(f"Notebook ID: {notebook}")
    print(f"Voice Model: {voice}")
    print(f"Background: {bg_video}")
    print(f"Time Limit: {time_limit}s")
    print(f"Subtitle Style: {subtitle_style}")
    
    # Save image if provided
    img_path = None
    if center_image and center_image.filename:
        os.makedirs("assets/images", exist_ok=True)
        img_path = f"assets/images/{center_image.filename}"
        with open(img_path, "wb") as buffer:
            buffer.write(await center_image.read())
        print(f"Saved center image to {img_path}")

    import subprocess
    import sys
    
    # Reset progress file
    try:
        with open("progress.json", "w") as f:
            json.dump({"step": "Initializing", "message": "Waking up components...", "progress": 1}, f)
    except:
        pass

    # Spawn the maker.py engine asynchronously without blocking the UI
    subprocess.Popen([sys.executable, "src/maker.py"])
    
    return JSONResponse(content={
        "status": "queued",
        "message": "Video generation started successfully."
    })

if __name__ == "__main__":
    print("Starting Doodle2 Server...")
    print("Access the UI at: http://127.0.0.1:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
