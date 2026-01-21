import os
import json
import tempfile
import uuid
import time
import threading
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
import moviepy.editor as mp
from vosk import Model, KaldiRecognizer, SetLogLevel
import wave
import whisper

app = Flask(__name__)
app.config['SECRET_KEY'] = 'vosk-transcription-secret'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500 MB limit
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'avi', 'mov', 'mkv', 'wmv'}

# Initialize Socket.IO
socketio = SocketIO(app, cors_allowed_origins="*")

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Set Vosk logging level to reduce output
SetLogLevel(-1)

# Check if model exists
if not os.path.exists("model"):
    print("Please download a model from https://alphacephei.com/vosk/models and extract it to the 'model' folder.")

# Store active transcription tasks
active_tasks = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def extract_audio(video_path, audio_path, task_id):
    """Extract audio from video file"""
    try:
        # Update status
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': 'Extracting audio from video...',
            'progress': 10
        })
        
        video = mp.VideoFileClip(video_path)
        video.audio.write_audiofile(audio_path, codec='pcm_s16le', ffmpeg_params=["-ac", "1", "-ar", "16000"], verbose=False, logger=None)
        
        # Update status
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': 'Audio extraction complete. Starting transcription...',
            'progress': 30
        })
        
        return video.duration
    except Exception as e:
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': f'Error extracting audio: {str(e)}',
            'progress': 0,
            'error': str(e)
        })
        raise

def transcribe_audio(audio_path, total_duration, task_id):
    """Transcribe audio file using Vosk"""
    try:
        if not os.path.exists("model"):
            socketio.emit('status_update', {
                'task_id': task_id,
                'status': 'Model not found. Please download a model first.',
                'progress': 0,
                'error': 'Model not found'
            })
            return None
        
        model = Model("model")
        
        wf = wave.open(audio_path, "rb")
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getcomptype() != "NONE":
            socketio.emit('status_update', {
                'task_id': task_id,
                'status': 'Audio file must be WAV format mono PCM.',
                'progress': 0,
                'error': 'Invalid audio format'
            })
            return None
        
        rec = KaldiRecognizer(model, wf.getframerate())
        rec.SetWords(True)
        
        results = []
        frames_processed = 0
        total_frames = wf.getnframes()
        
        # Update status
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': 'Transcribing audio...',
            'progress': 40
        })
        
        last_update_time = time.time()
        update_interval = 1.0  # Update every second
        
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            
            frames_processed += 4000
            progress = min(90, int(30 + (frames_processed / total_frames * 60)))
            
            current_time = time.time()
            if current_time - last_update_time >= update_interval:
                # Update progress periodically
                socketio.emit('status_update', {
                    'task_id': task_id,
                    'status': 'Transcribing audio...',
                    'progress': progress
                })
                last_update_time = current_time
            
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                if result.get("text", ""):
                    results.append(result.get("text", ""))
        
        # Get final result
        final_result = json.loads(rec.FinalResult())
        if final_result.get("text", ""):
            results.append(final_result.get("text", ""))
        
        # Update status to complete
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': 'Transcription complete!',
            'progress': 100
        })
        
        return " ".join(results)
    except Exception as e:
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': f'Error during transcription: {str(e)}',
            'progress': 0,
            'error': str(e)
        })
        raise

def transcribe_audio_whisper(audio_path, task_id):
    try:
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': 'Transcribing audio with Whisper...',
            'progress': 40
        })
        model = whisper.load_model("large")  # İsterseniz "base", "small" da kullanabilirsiniz
        result = model.transcribe(audio_path, language="tr")
        transcription = result["text"]
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': 'Transcription complete!',
            'progress': 100
        })
        return transcription
    except Exception as e:
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': f'Error during transcription: {str(e)}',
            'progress': 0,
            'error': str(e)
        })
        raise

def process_video(video_path, task_id, engine):
    """Process video file in a separate thread"""
    try:
        # Create temporary WAV file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
            audio_path = temp_audio.name
        
        try:
            # Extract audio from video
            duration = extract_audio(video_path, audio_path, task_id)
            
            # Transcribe audio
            if engine == 'whisper':
                transcription = transcribe_audio_whisper(audio_path, task_id)
            else:
                transcription = transcribe_audio(audio_path, duration, task_id)
            
            # Update task result
            if transcription:
                active_tasks[task_id]['result'] = transcription
                socketio.emit('transcription_complete', {
                    'task_id': task_id,
                    'transcription': transcription
                })
            
        except Exception as e:
            socketio.emit('status_update', {
                'task_id': task_id,
                'status': f'Error: {str(e)}',
                'progress': 0,
                'error': str(e)
            })
        finally:
            # Clean up files
            if os.path.exists(video_path):
                os.unlink(video_path)
            if os.path.exists(audio_path):
                os.unlink(audio_path)
    except Exception as e:
        socketio.emit('status_update', {
            'task_id': task_id,
            'status': f'Error: {str(e)}',
            'progress': 0,
            'error': str(e)
        })

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    engine = request.form.get('engine', 'vosk')
    if file and allowed_file(file.filename):
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        
        # Generate unique filename
        filename = secure_filename(file.filename)
        base, ext = os.path.splitext(filename)
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{base}_{task_id}{ext}")
        
        # Save the uploaded file
        file.save(video_path)
        
        # Initialize task
        active_tasks[task_id] = {
            'status': 'Initializing',
            'progress': 0,
            'result': None
        }
        
        # Start processing in a separate thread
        thread = threading.Thread(target=process_video, args=(video_path, task_id, engine))
        thread.daemon = True
        thread.start()
        
        return jsonify({"task_id": task_id})
    
    return jsonify({"error": "File type not allowed"}), 400

@app.route('/status/<task_id>', methods=['GET'])
def task_status(task_id):
    if task_id in active_tasks:
        return jsonify(active_tasks[task_id])
    return jsonify({"error": "Task not found"}), 404

@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

if __name__ == '__main__':
    socketio.run(app, debug=True, allow_unsafe_werkzeug=True, host='0.0.0.0', port=8080) 