# Turkish Video to Text Transcription Tool

This web application allows users to upload video files and extract the audio transcription using the Vosk speech recognition toolkit with a Turkish language model.

## Screenshot

![Turkish Video Transcription Tool UI](turkishvideotransaction.png)

## Features

- Upload video files through a modern, user-friendly interface
- Extract Turkish audio transcription from videos using Vosk
- Real-time progress updates during processing
- Display transcription in a copyable and editable format
- Edit transcriptions directly in the browser
- Save edited transcriptions as text files
- Support for multiple video formats

## Editable Transcription

The application allows users to:
- Edit the transcription directly in the browser after it's generated
- Make corrections to any recognition errors
- Format the text as needed
- Copy the edited text to clipboard with a single click
- Save the final version as a text file

## Setup

1. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

2. The application uses a Turkish Vosk model (vosk-model-small-tr-0.3). Make sure the model is extracted to a folder named `model` in the project directory.

3. Run the application:
   ```
   python3 app.py
   ```

4. Open your browser and navigate to `http://localhost:8080`

## Requirements

- Python 3.7+
- FFmpeg (must be installed on your system)
- Vosk Turkish speech recognition model

## Turkish Language Support

This application is specifically designed to work with Turkish language content:
- Uses the Vosk Turkish language model (vosk-model-small-tr-0.3)
- Optimized for Turkish speech patterns and phonetics
- Provides accurate transcription of Turkish audio content
- Includes Turkish language spell-checking in the editable text area

## Supported File Formats

- MP4
- AVI
- MOV
- MKV
- WMV

## How It Works

1. The user uploads a video file through the web interface by either:
   - Dragging and dropping a video file onto the upload area
   - Clicking the upload area to browse for a file

2. After selecting a file, the user clicks the "Extract Transcription" button to start the process.

3. The server processes the video in several steps:
   - Extracts the audio from the video using MoviePy
   - Processes the audio with the Vosk speech recognition engine using the Turkish model
   - Sends real-time progress updates to the client using Socket.IO

4. Once processing is complete:
   - The transcribed Turkish text is displayed in an editable text area
   - Users can edit the transcription directly to correct any errors
   - The "Copy" button allows users to copy the text to their clipboard
   - The "Save" button downloads the edited text as a .txt file

This workflow provides a seamless experience from video upload to obtaining an accurate, edited transcription.

## Troubleshooting

- **FFmpeg not found**: Make sure FFmpeg is installed on your system and available in your PATH
- **Model not found**: Make sure the Turkish model is extracted to the 'model' folder
- **Memory issues**: For large video files, you may need to increase your system's available memory

## License

This project is open source and available under the MIT License. 