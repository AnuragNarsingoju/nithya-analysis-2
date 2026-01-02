"""
Flask Backend API for Nritya Video Analysis
Provides REST endpoints for video upload and processing
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime
import json
from video_processor import VideoProcessor

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_VIDEO_DURATION = 15  # seconds

# Create necessary directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Store for tracking jobs
processing_jobs = {}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Nritya Video Analysis API',
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/upload', methods=['POST'])
def upload_video():
    """
    Upload video file for processing.
    
    Returns:
        job_id for tracking processing status
    """
    # Check if file is present
    if 'video' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No video file provided'
        }), 400
    
    file = request.files['video']
    
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': f'Invalid file type. Allowed types: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400
    
    try:
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        file_ext = filename.rsplit('.', 1)[1].lower()
        input_filename = f"{job_id}_input.{file_ext}"
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], input_filename)
        
        file.save(input_path)
        
        # Create job record
        processing_jobs[job_id] = {
            'job_id': job_id,
            'status': 'uploaded',
            'input_file': input_filename,
            'output_file': None,
            'upload_time': datetime.now().isoformat(),
            'processing_start': None,
            'processing_end': None,
            'error': None
        }
        
        return jsonify({
            'success': True,
            'job_id': job_id,
            'message': 'Video uploaded successfully',
            'next_step': f'POST /api/process/{job_id} to start processing'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/process/<job_id>', methods=['POST'])
def process_video(job_id):
    """
    Process uploaded video to detect and caption mudras.
    
    Args:
        job_id: Job ID from upload endpoint
    """
    if job_id not in processing_jobs:
        return jsonify({
            'success': False,
            'error': 'Invalid job ID'
        }), 404
    
    job = processing_jobs[job_id]
    
    if job['status'] != 'uploaded':
        return jsonify({
            'success': False,
            'error': f'Job already {job["status"]}'
        }), 400
    
    try:
        # Update job status
        job['status'] = 'processing'
        job['processing_start'] = datetime.now().isoformat()
        
        # Setup paths
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], job['input_file'])
        output_filename = f"{job_id}_output.mp4"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        # Process video
        processor = VideoProcessor(max_duration=MAX_VIDEO_DURATION)
        result = processor.process_video(input_path, output_path, generate_metadata=True)
        
        if result['success']:
            job['status'] = 'completed'
            job['output_file'] = output_filename
            job['processing_end'] = datetime.now().isoformat()
            job['stats'] = result['stats']
            job['metadata'] = result['metadata']
            
            return jsonify({
                'success': True,
                'job_id': job_id,
                'status': 'completed',
                'message': 'Video processed successfully',
                'stats': result['stats'],
                'download_url': f'/api/download/{job_id}',
                'metadata_url': f'/api/metadata/{job_id}'
            }), 200
        else:
            job['status'] = 'failed'
            job['error'] = result.get('error', 'Unknown error')
            job['processing_end'] = datetime.now().isoformat()
            
            return jsonify({
                'success': False,
                'error': job['error']
            }), 500
            
    except Exception as e:
        job['status'] = 'failed'
        job['error'] = str(e)
        job['processing_end'] = datetime.now().isoformat()
        
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/status/<job_id>', methods=['GET'])
def get_status(job_id):
    """
    Get processing status for a job.
    
    Args:
        job_id: Job ID to check
    """
    if job_id not in processing_jobs:
        return jsonify({
            'success': False,
            'error': 'Invalid job ID'
        }), 404
    
    job = processing_jobs[job_id]
    
    return jsonify({
        'success': True,
        'job': {
            'job_id': job['job_id'],
            'status': job['status'],
            'upload_time': job['upload_time'],
            'processing_start': job['processing_start'],
            'processing_end': job['processing_end'],
            'error': job['error']
        }
    }), 200


@app.route('/api/download/<job_id>', methods=['GET'])
def download_video(job_id):
    """
    Download processed video.
    
    Args:
        job_id: Job ID
    """
    if job_id not in processing_jobs:
        return jsonify({
            'success': False,
            'error': 'Invalid job ID'
        }), 404
    
    job = processing_jobs[job_id]
    
    if job['status'] != 'completed':
        return jsonify({
            'success': False,
            'error': f'Job is {job["status"]}, not completed'
        }), 400
    
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], job['output_file'])
    
    if not os.path.exists(output_path):
        return jsonify({
            'success': False,
            'error': 'Output file not found'
        }), 404
    
    return send_file(
        output_path,
        as_attachment=True,
        download_name=f"nritya_analyzed_{job_id}.mp4",
        mimetype='video/mp4'
    )


@app.route('/api/metadata/<job_id>', methods=['GET'])
def get_metadata(job_id):
    """
    Get processing metadata and mudra timeline.
    
    Args:
        job_id: Job ID
    """
    if job_id not in processing_jobs:
        return jsonify({
            'success': False,
            'error': 'Invalid job ID'
        }), 404
    
    job = processing_jobs[job_id]
    
    if job['status'] != 'completed':
        return jsonify({
            'success': False,
            'error': f'Job is {job["status"]}, not completed'
        }), 400
    
    return jsonify({
        'success': True,
        'metadata': job.get('metadata', {}),
        'stats': job.get('stats', {})
    }), 200


@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    """List all processing jobs"""
    jobs_list = [
        {
            'job_id': job['job_id'],
            'status': job['status'],
            'upload_time': job['upload_time']
        }
        for job in processing_jobs.values()
    ]
    
    return jsonify({
        'success': True,
        'jobs': jobs_list,
        'total': len(jobs_list)
    }), 200


@app.route('/api/mudras', methods=['GET'])
def get_mudra_info():
    """Get information about supported mudras"""
    mudras = {
        'Pataka': {
            'name': 'Pataka',
            'sanskrit': 'पताक',
            'meaning': 'Flag',
            'description': 'All fingers extended and joined together, palm flat'
        },
        'Tripataka': {
            'name': 'Tripataka',
            'sanskrit': 'त्रिपताक',
            'meaning': 'Three parts of a flag',
            'description': 'Ring finger bent, other fingers extended'
        },
        'Ardhapataka': {
            'name': 'Ardhapataka',
            'sanskrit': 'अर्धपताक',
            'meaning': 'Half flag',
            'description': 'Little finger bent, other fingers extended'
        },
        'Kartarimukha': {
            'name': 'Kartarimukha',
            'sanskrit': 'कर्तरीमुख',
            'meaning': 'Scissors face',
            'description': 'Index and middle finger extended in V shape'
        },
        'Mayura': {
            'name': 'Mayura',
            'sanskrit': 'मयूर',
            'meaning': 'Peacock',
            'description': 'Thumb touches ring finger, others spread'
        },
        'Mushti': {
            'name': 'Mushti',
            'sanskrit': 'मुष्टि',
            'meaning': 'Fist',
            'description': 'All fingers closed to form a fist'
        },
        'Shikhara': {
            'name': 'Shikhara',
            'sanskrit': 'शिखर',
            'meaning': 'Peak',
            'description': 'Thumb and index touching, others extended'
        },
        'Kapittha': {
            'name': 'Kapittha',
            'sanskrit': 'कपित्थ',
            'meaning': 'Wood apple',
            'description': 'Index extended, thumb on index'
        }
    }
    
    return jsonify({
        'success': True,
        'mudras': mudras,
        'total_supported': len(mudras)
    }), 200


@app.errorhandler(413)
def file_too_large(e):
    """Handle file size limit exceeded"""
    return jsonify({
        'success': False,
        'error': f'File too large. Maximum size: {MAX_FILE_SIZE / (1024*1024):.0f}MB'
    }), 413


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("NRITYA VIDEO ANALYSIS API")
    print("=" * 60)
    print("Starting Flask server...")
    print(f"Upload folder: {UPLOAD_FOLDER}")
    print(f"Output folder: {OUTPUT_FOLDER}")
    print(f"Max video duration: {MAX_VIDEO_DURATION}s")
    print(f"Max file size: {MAX_FILE_SIZE / (1024*1024):.0f}MB")
    print("=" * 60)
    print("\nAPI Endpoints:")
    print("  GET  /api/health          - Health check")
    print("  POST /api/upload          - Upload video")
    print("  POST /api/process/<id>    - Process video")
    print("  GET  /api/status/<id>     - Check status")
    print("  GET  /api/download/<id>   - Download result")
    print("  GET  /api/metadata/<id>   - Get metadata")
    print("  GET  /api/jobs            - List all jobs")
    print("  GET  /api/mudras          - Get mudra info")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
