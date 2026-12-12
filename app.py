import os
import subprocess
from flask import Flask, request, render_template, send_from_directory, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def transform_video(input_path, output_path):
    cmd = [
        'ffmpeg', '-y', '-i', input_path,
        '-vf', 'hflip,crop=iw*0.95:ih*0.95,scale=iw:ih,setpts=1.05*PTS',
        '-af', 'asetrate=44100*1.05,atempo=1/1.05',
        '-map_metadata', '-1',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23',
        '-c:a', 'aac', '-b:a', '128k',
        output_path
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error: {e.stderr}")
        return False

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'video' not in request.files:
            return 'No file uploaded', 400
        file = request.files['video']
        if file.filename == '':
            return 'No file selected', 400
        if file:
            filename = secure_filename(file.filename)
            input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(input_path)
            
            output_filename = 'transformed_' + filename
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            
            success = transform_video(input_path, output_path)
            os.remove(input_path) 
            
            if success:
                return url_for('download_file', filename=output_filename)
            else:
                return 'Video processing failed.', 500
    return render_template('index.html')

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
