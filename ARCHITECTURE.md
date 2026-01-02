# Nritya Video Analysis - System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ Web Browser  │  │ Mobile App   │  │ Python Script│         │
│  │  (cURL/JS)   │  │ (iOS/Android)│  │   (Requests) │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                  │                  │                  │
└─────────┼──────────────────┼──────────────────┼─────────────────┘
          │                  │                  │
          └──────────────────┴──────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                       REST API LAYER                             │
│                         (Flask)                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    app.py                                 │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐        │  │
│  │  │  /upload   │  │ /process   │  │ /download  │        │  │
│  │  │  endpoint  │  │  endpoint  │  │  endpoint  │        │  │
│  │  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘        │  │
│  │        │                │                │                │  │
│  │        └────────────────┴────────────────┘                │  │
│  │                         │                                  │  │
│  └─────────────────────────┼──────────────────────────────────┘  │
│                            │                                     │
└────────────────────────────┼─────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   PROCESSING LAYER                               │
│                  (video_processor.py)                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  VideoProcessor                                           │  │
│  │  ┌───────────────┐  ┌───────────────┐  ┌─────────────┐ │  │
│  │  │ Validation    │→ │ Frame-by-Frame│→ │ Caption     │ │  │
│  │  │ & Setup       │  │ Processing    │  │ Overlay     │ │  │
│  │  └───────────────┘  └───────┬───────┘  └─────────────┘ │  │
│  │                              │                           │  │
│  └──────────────────────────────┼───────────────────────────────┘  │
│                                 │                                │
└─────────────────────────────────┼────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DETECTION LAYER                                │
│                  (mudra_detector.py)                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  NrityaAnalyzer                                           │  │
│  │  ┌──────────────┐     ┌──────────────┐                  │  │
│  │  │ Hand Landmark│     │   Mudra      │                  │  │
│  │  │  Extraction  │────>│ Classifier   │                  │  │
│  │  │  (MediaPipe) │     │ (Geometric)  │                  │  │
│  │  └──────────────┘     └──────────────┘                  │  │
│  │                                                           │  │
│  │  MudraClassifier                                         │  │
│  │  ┌──────────────────────────────────────────────────┐   │  │
│  │  │ • Pataka      • Tripataka    • Kartarimukha     │   │  │
│  │  │ • Mayura      • Mushti       • Shikhara         │   │  │
│  │  │ • Kapittha    • Ardhapataka  • 12+ more...      │   │  │
│  │  └──────────────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                  │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐      │
│  │   uploads/    │  │   outputs/    │  │  Metadata     │      │
│  │  (Input MP4)  │  │ (Output MP4)  │  │  (JSON)       │      │
│  └───────────────┘  └───────────────┘  └───────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
┌─────────────┐
│ Input Video │
│  (15 sec)   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│ Video Validation│
│ • Check format  │
│ • Check duration│
│ • Check size    │
└──────┬──────────┘
       │
       ▼
┌──────────────────┐
│ Frame Extraction │
│ • Read frame     │
│ • Convert to RGB │
└──────┬───────────┘
       │
       ▼
┌─────────────────────┐
│ Hand Detection      │
│ • MediaPipe process │
│ • Extract landmarks │
│ • Get coordinates   │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Mudra Classification│
│ • Calculate metrics │
│ • Apply rules       │
│ • Return mudra name │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Temporal Smoothing  │
│ • Buffer last N     │
│ • Average confidence│
│ • Reduce jitter     │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Caption Overlay     │
│ • Draw banner       │
│ • Add mudra text    │
│ • Add timestamp     │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Write Output        │
│ • Save video frame  │
│ • Generate metadata │
│ • Create timeline   │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Output Video + JSON │
│ • Captioned video   │
│ • Mudra timeline    │
│ • Statistics        │
└─────────────────────┘
```

## Component Responsibilities

### 1. app.py (REST API Server)
```
Responsibilities:
├── Request handling (upload, process, download)
├── File management (uploads, outputs)
├── Job tracking and status
├── Error handling and validation
├── CORS configuration
└── Response formatting
```

### 2. video_processor.py (Processing Pipeline)
```
Responsibilities:
├── Video validation
├── Frame-by-frame iteration
├── Orchestrate detection
├── Caption rendering
├── Metadata generation
├── Performance tracking
└── Output video writing
```

### 3. mudra_detector.py (AI/ML Core)
```
Responsibilities:
├── Hand landmark extraction
├── Geometric feature calculation
├── Mudra classification rules
├── Confidence scoring
├── Temporal smoothing
└── Detection history management
```

## Technology Stack

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend/Client                       │
│  • cURL         • JavaScript      • Python Requests     │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                     Backend API                          │
│  • Flask 3.1     • Flask-CORS     • Werkzeug            │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                  Video Processing                        │
│  • OpenCV 4.12   • NumPy 2.2     • Pillow 11.1         │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                   AI/ML Detection                        │
│  • MediaPipe 0.10 • TensorFlow 2.19 (optional)          │
└─────────────────────────────────────────────────────────┘
```

## Mudra Classification Algorithm

```
Input: Hand Landmarks (21 points x 2 coords = 42 values)
       │
       ▼
┌─────────────────────────┐
│ Calculate Key Distances │
│ • Thumb-Index           │
│ • Thumb-Middle          │
│ • Index-Middle          │
│ • Ring-Pinky            │
│ • Palm height           │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ Detect Finger States    │
│ • Thumb extended?       │
│ • Index extended?       │
│ • Middle extended?      │
│ • Ring extended?        │
│ • Pinky extended?       │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ Apply Classification    │
│ Rules (Geometric Logic) │
│                         │
│ IF all fingers extended │
│   AND close together    │
│   THEN Pataka          │
│                         │
│ IF index + middle only  │
│   AND separated        │
│   THEN Kartarimukha    │
│                         │
│ ... (20+ rules)        │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ Return Classification   │
│ (Mudra Name, Confidence)│
└─────────────────────────┘
```

## Deployment Architecture

```
┌────────────────────────────────────────────────────────┐
│                    Development                          │
│  • Local machine                                       │
│  • python app.py                                       │
│  • Port 5000                                           │
└────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│                     Production                          │
│  ┌──────────────────────────────────────────────────┐ │
│  │ Docker Container                                 │ │
│  │ • Python 3.13                                    │ │
│  │ • All dependencies                               │ │
│  │ • Gunicorn WSGI server                          │ │
│  └──────────────────────────────────────────────────┘ │
│                            │                            │
│  ┌────────────────────────▼──────────────────────────┐ │
│  │ Cloud Platform (AWS/Azure/GCP)                   │ │
│  │ • Load Balancer                                  │ │
│  │ • Auto-scaling                                   │ │
│  │ • Object Storage (S3/Blob)                       │ │
│  └──────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────┘
```

## Performance Characteristics

```
Processing Speed:
├── Video reading: ~200 fps
├── Hand detection: ~30-60 fps (depends on MediaPipe)
├── Classification: ~1000 fps (pure Python)
├── Caption overlay: ~200 fps
└── Overall: ~30-60 fps (detection is bottleneck)

Memory Usage:
├── Base API: ~100 MB
├── Per video: ~50-200 MB (depends on resolution)
├── MediaPipe models: ~20 MB
└── TensorFlow: ~500 MB (if custom model used)

Latency:
├── Upload: < 1s (for 50MB)
├── Processing: ~1-2s per second of video
├── Download: < 1s (for 50MB)
└── Total: ~15-30s for 15-second video
```

## Security Considerations

```
Input Validation:
├── File type checking
├── File size limits
├── Duration limits
└── Virus scanning (recommended for production)

API Security:
├── CORS configuration
├── Rate limiting (add for production)
├── Authentication (add for production)
└── HTTPS (required for production)

File Management:
├── Unique job IDs (UUID)
├── Secure filenames
├── Automatic cleanup (add for production)
└── Storage quotas
```

---
**Architecture Design**: Production-ready, scalable, maintainable
