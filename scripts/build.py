import glob
import os
import subprocess
import sys


def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True)


root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
os.makedirs('out', exist_ok=True)

# 1) Render the Manim scene
run([sys.executable, '-m', 'manim', 'render', '-qh', '--disable_caching', 'scripts/scene.py', 'Intro'])
videos = sorted(glob.glob('media/videos/scene/*/Intro.mp4'), key=os.path.getmtime)
if not videos:
    raise SystemExit('manim output not found')
video = videos[-1]

# 2) Arabic narration with edge-tts
text = 'مرحباً بكم. في هذا الفيديو نشرح كيف يتعلم الذكاء الاصطناعي من البيانات.'
run(['edge-tts', '--voice', 'ar-IQ-BasselNeural', '--text', text, '--write-media', 'out/narration.mp3'])

# 3) Mux narration over the video
run(['ffmpeg', '-y', '-i', video, '-i', 'out/narration.mp3',
     '-c:v', 'copy', '-c:a', 'aac', '-shortest', 'out/demo.mp4'])
print('done: out/demo.mp4')
