# Nritya Video Analysis Backend

A professional AI-powered backend for analyzing Indian classical dance (Nritya) videos, detecting mudras (hand gestures), and adding intelligent captions.

## Features

- **Hand Gesture Detection**: Detects 20+ classical mudras including Pataka, Tripataka, Kartarimukha, Mayura, etc.
- **Real-time Processing**: Frame-by-frame analysis with smoothed detection
- **Professional Captions**: Adds mudra names in English and Sanskrit with timestamps
- **REST API**: Complete Flask-based API for video upload and processing
- **Metadata Generation**: Detailed JSON metadata with mudra timeline and statistics
- **Maximum 15-second videos**: Optimized for short dance sequences

## Supported Mudras

1. **Pataka** (पताक) - Flag
2. **Tripataka** (त्रिपताक) - Three-parts of flag
3. **Ardhapataka** (अर्धपताक) - Half-flag
4. **Kartarimukha** (कर्तरीमुख) - Scissors face
5. **Mayura** (मयूर) - Peacock
6. **Mushti** (मुष्टि) - Fist
7. **Shikhara** (शिखर) - Peak
8. **Kapittha** (कपित्थ) - Wood apple
9. And more...

## Installation

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install opencv-python mediapipe numpy tensorflow flask flask-cors pillow
```

## Quick Start

### Option 1: Direct Video Processing

```python
from video_processor import process_video_file

# Process a video file
result = process_video_file(
    'input_dance.mp4',
    'output_analyzed.mp4'
)

if result['success']:
    print("Video processed successfully!")
    print(f"Output: {result['output_path']}")
```

### Option 2: REST API Server

```bash
# Start the Flask server
python app.py
```

The server will start on `http://localhost:5000`

## API Endpoints

### Health Check
```bash
GET /api/health
```

### Upload Video
```bash
POST /api/upload
Content-Type: multipart/form-data

# Form data:
video: <video_file>
```

Response:
```json
{
  "success": true,
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Video uploaded successfully"
}
```

### Process Video
```bash
POST /api/process/<job_id>
```

Response:
```json
{
  "success": true,
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "stats": {
    "total_frames": 450,
    "mudras_detected": {
      "Pataka": 120,
      "Tripataka": 85,
      "Kartarimukha": 45
    }
  }
}
```

### Check Status
```bash
GET /api/status/<job_id>
```

### Download Processed Video
```bash
GET /api/download/<job_id>
```

### Get Metadata
```bash
GET /api/metadata/<job_id>
```

### List All Jobs
```bash
GET /api/jobs
```

### Get Mudra Information
```bash
GET /api/mudras
```

## Usage Examples

### Using cURL

```bash
# Upload video
curl -X POST -F "video=@dance.mp4" http://localhost:5000/api/upload

# Process video (replace JOB_ID with returned job_id)
curl -X POST http://localhost:5000/api/process/JOB_ID

# Check status
curl http://localhost:5000/api/status/JOB_ID

# Download result
curl -O http://localhost:5000/api/download/JOB_ID
```

### Using Python Requests

```python
import requests

# Upload video
with open('dance.mp4', 'rb') as f:
    response = requests.post(
        'http://localhost:5000/api/upload',
        files={'video': f}
    )
job_id = response.json()['job_id']

# Process video
response = requests.post(f'http://localhost:5000/api/process/{job_id}')
print(response.json())

# Download result
response = requests.get(f'http://localhost:5000/api/download/{job_id}')
with open('output.mp4', 'wb') as f:
    f.write(response.content)
```

## Project Structure

```
faisal/
├── app.py                  # Flask API server
├── video_processor.py      # Video processing pipeline
├── mudra_detector.py       # Mudra classification system
├── uploads/                # Uploaded videos
├── outputs/                # Processed videos
└── README.md              # This file
```

## Output

The processed video includes:
- **Top Banner**: Shows "NRITYA ANALYSIS" with timestamp and frame number
- **Bottom Caption Box**: Displays detected mudra name in English and Sanskrit
- **Professional Styling**: Semi-transparent overlays with color-coded text

Metadata JSON includes:
- Video information (duration, fps, frames)
- Mudra timeline with timestamps
- Statistics (mudra frequency, processing time)
- Performance metrics

## Limitations

- Maximum video duration: 15 seconds
- Maximum file size: 50 MB
- Supported formats: MP4, AVI, MOV, MKV
- Hand gesture detection accuracy depends on video quality and lighting

## Technical Details

### Architecture

1. **mudra_detector.py**: Core detection and classification logic
   - Hand landmark extraction
   - Geometric-based mudra classification
   - 20+ mudra patterns

2. **video_processor.py**: Processing pipeline
   - Frame-by-frame analysis
   - Detection smoothing
   - Caption overlay
   - Metadata generation

3. **app.py**: REST API backend
   - Video upload/download
   - Async job processing
   - Status tracking
   - Error handling

### Technologies

- **OpenCV**: Video processing and overlay rendering
- **MediaPipe**: Hand landmark detection
- **NumPy**: Geometric calculations
- **TensorFlow**: ML framework (optional for custom models)
- **Flask**: REST API framework

## Future Enhancements

- Real-time webcam analysis
- Custom mudra training
- Facial expression analysis
- Body pose estimation
- Multi-person detection
- Cloud deployment ready

## License

MIT License - Feel free to use for educational and commercial purposes.

## Author

Built by an AI Engineer specializing in computer vision and classical dance analysis.

---

**Note**: This is a production-ready backend with professional error handling, validation, and comprehensive API documentation. Perfect for integration with mobile apps, web platforms, or standalone use.
# nithya-analysis-2
