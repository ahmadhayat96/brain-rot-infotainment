import os
import random
import torchaudio
import torch
import re
import json
import whisper
from moviepy import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip, vfx
from chatterbox import ChatterboxTTS

def set_progress(step_name, msg, pct):
    try:
        with open("progress.json", "w") as f:
            json.dump({"step": step_name, "message": msg, "progress": pct}, f)
    except:
        pass

def generate_voice():
    print("1. Generating Voice (Chunked)...")
    set_progress("Audio Generation", "Waking up TTS Model...", 5)
    with open("src/script.txt", "r") as f:
        text = f.read()

    prompt_path = "assets/peter_griffin.wav"
    if not os.path.exists(prompt_path):
        print("Creating dummy prompt for voice cloning...")
        os.system(f"ffmpeg -f lavfi -i sine=f=440:d=3 -ac 1 -ar 16000 {prompt_path} -y -loglevel quiet")

    tts = ChatterboxTTS.from_pretrained(device="mps") # Use mps for Mac
    
    # Split by punctuation to avoid 1000-token limit and improve coherence
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    wav_tensors = []
    
    for i, chunk in enumerate(sentences):
        pct = 5 + int((i / len(sentences)) * 40)
        set_progress("Audio Generation", f"Synthesizing sentence {i+1} of {len(sentences)}", pct)
        print(f"Generating chunk {i+1}/{len(sentences)}: {chunk[:30]}...")
        wav_tensor = tts.generate(chunk, audio_prompt_path=prompt_path)
        wav_tensors.append(wav_tensor)
        
    set_progress("Audio Generation", "Stitching audio chunks...", 45)
    final_wav = torch.cat(wav_tensors, dim=-1)
    torchaudio.save("audio.wav", final_wav, tts.sr)

def generate_subtitles():
    set_progress("Transcription", "Running Whisper ASR Model...", 50)
    print("2. Transcribing with Whisper...")
    model = whisper.load_model("base")
    # Using word_timestamps=True to get exact word timings
    result = model.transcribe("audio.wav", word_timestamps=True)
    return result

def composite_video(whisper_result):
    set_progress("Compositing", "Layering Video and Audio...", 65)
    print("3. Compositing Video...")
    bg_dir = "assets/bg_video"
    videos = [v for v in os.listdir(bg_dir) if v.endswith(".mp4")]
    if not videos:
        raise Exception(f"No videos found in {bg_dir}")
        
    bg_path = os.path.join(bg_dir, random.choice(videos))
    bg_clip = VideoFileClip(bg_path)
    audio_clip = AudioFileClip("audio.wav")

    # Trim or loop background video to match audio length
    if bg_clip.duration < audio_clip.duration:
        bg_clip = bg_clip.with_effects([vfx.Loop(duration=audio_clip.duration)])
    else:
        bg_clip = bg_clip.subclipped(0, audio_clip.duration)

    bg_clip = bg_clip.with_audio(audio_clip)

    print("4. Adding Subtitles...")
    subs = []
    
    # Handle both new and old whisper returned dict structures safely
    segments = whisper_result.get("segments", [])
    for segment in segments:
        for word in segment.get("words", []):
            txt = word["word"].strip()
            start = word["start"]
            end = word["end"]
            
            # Create TextClip using MoviePy 2.x API (Without caption to fix cropping)
            try:
                txt_clip = TextClip(font="Arial-Bold", text=txt, font_size=90, color='yellow', stroke_color='black', stroke_width=3)
            except Exception:
                # Fallback if Arial-Bold is not found
                txt_clip = TextClip(text=txt, font_size=90, color='yellow', stroke_color='black', stroke_width=3)
                
            txt_clip = txt_clip.with_position(('center', 'center')).with_start(start).with_end(end)
            subs.append(txt_clip)

    final = CompositeVideoClip([bg_clip] + subs)

    print("5. Saving Output...")
    set_progress("Rendering", "Exporting Final .MP4 File...", 80)
    os.makedirs("output", exist_ok=True)
    
    import datetime
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_filename = f"video_{timestamp}.mp4"
    final.write_videofile(f"output/{out_filename}", fps=24, codec="libx264", audio_codec="aac")
    
    set_progress("Completed", "Video generation finished successfully!", 100)
    return out_filename

if __name__ == "__main__":
    generate_voice()
    result = generate_subtitles()
    out_file = composite_video(result)
    print(f"Done! Video saved to /output/{out_file}")
