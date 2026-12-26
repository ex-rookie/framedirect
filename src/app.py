#!/usr/bin/env python3
"""
FrameDirect - Samsung Frame TV Art Management System
Production Flask Application
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
from pathlib import Path
import io

# Import the working upload logic
from samsungframetv import SamsungTVWS
from PIL import Image, ImageOps

# Enable HEIC support
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

app = Flask(__name__, template_folder='templates')

# Production Configuration
CONFIG = {
    'TV_IP': os.getenv('TV_IP', '192.168.1.109'),
    'PHOTOS_DIR': Path(os.getenv('PHOTOS_DIR', '/photos')),
    'DEFAULT_START_DIR': os.getenv('DEFAULT_START_DIR', ''),
    'PORT': int(os.getenv('PORT', '8218')),
    'SUPPORTED_FORMATS': ['.jpg', '.jpeg', '.png', '.heic']
}

def get_tv_connection():
    """Get TV connection"""
    return SamsungTVWS(CONFIG['TV_IP'], timeout=300)

def get_tv_resolution(tv_ip):
    """Detect TV model and determine optimal resolution."""
    try:
        tv = SamsungTVWS(host=tv_ip, port=8002, timeout=5)
        info = tv.rest_device_info()
        model = info.get('device', {}).get('modelName', '')
        
        # Map model prefixes to resolutions
        if any(x in model for x in ['QN', 'UN']):
            if any(x in model for x in ['43', '50', '55', '65', '75', '85']):
                return (3840, 2160)  # 4K
        
        # Default to Full HD for Frame TVs
        return (1920, 1080)
    except:
        return (1920, 1080)  # Safe default

def process_image_for_frame_tv(image_path):
    """Process image for Frame TV with dynamic resolution detection"""
    with Image.open(image_path) as img:
        # Correct orientation
        img = ImageOps.exif_transpose(img)
        
        # Get TV resolution dynamically
        max_width, max_height = get_tv_resolution(CONFIG['TV_IP'])
        
        # Calculate size to fit within TV resolution while maintaining aspect ratio
        img_ratio = img.width / img.height
        
        if img_ratio > (max_width / max_height):
            new_width = max_width
            new_height = int(max_width / img_ratio)
        else:
            new_height = max_height
            new_width = int(max_height * img_ratio)
        
        # Resize image (no white matte - let TV handle matting)
        img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Convert to JPEG bytes
        img_bytes = io.BytesIO()
        img_resized.save(img_bytes, format='JPEG', quality=95)
        return img_bytes.getvalue()

def check_tv_connection_on_startup():
    """Check TV connection and Art Mode status on startup"""
    print("FrameDirect - Samsung Frame TV Art Management")
    print("=" * 50)
    print(f"TV IP: {CONFIG['TV_IP']}")
    print(f"Port: {CONFIG['PORT']}")
    print(f"Photos: {CONFIG['PHOTOS_DIR']}")
    print()
    
    try:
        print("Connecting to Frame TV...")
        tv = get_tv_connection()
        
        if tv.art().supported():
            print("Art Mode: Supported")
            
            try:
                artmode = tv.art().get_artmode()
                print(f"Art Mode Status: {artmode}")
                
                current = tv.art().get_current()
                if current:
                    print(f"Current Image: {current.get('content_id', 'Unknown')}")
                    matte = current.get('matte_id', 'None')
                    print(f"Current Matte: {matte}")
                else:
                    print("No current image")
                    
            except Exception as e:
                print(f"Art Mode details unavailable: {e}")
                
        else:
            print("Art Mode: Not supported")
            
    except Exception as e:
        print(f"TV Connection failed: {e}")
        print("App will start but TV features unavailable")
    
    print()
    print(f"Web interface: http://localhost:{CONFIG['PORT']}")
    print("=" * 50)

def upload_to_tv(image_path, upload_only=False):
    """Upload image to TV with same logic as simple_test.py"""
    try:
        print(f"Upload request: {image_path}, upload_only={upload_only}")
        tv = get_tv_connection()
        
        # Check Art Mode
        if not tv.art().supported():
            return {'success': False, 'error': 'Art Mode not supported'}
        
        print("Processing image...")
        # Process and upload image
        processed_data = process_image_for_frame_tv(image_path)
        print(f"Processed {len(processed_data)} bytes, uploading...")
        
        try:
            content_id = tv.art().upload(processed_data, file_type='JPEG')
            print(f"Upload complete: {content_id}")
        except Exception as upload_error:
            print(f"Upload failed: {upload_error}")
            return {'success': False, 'error': f'Upload failed: {upload_error}'}
        
        result = {
            'success': True,
            'content_id': content_id,
            'processed_size': len(processed_data)
        }
        
        if not upload_only:
            print("Switching to image...")
            # Switch to uploaded image
            tv.art().select_image(content_id, show=True)
            current = tv.art().get_current()
            result['switched'] = current.get('content_id') == content_id
            print(f"Switch complete: {result['switched']}")
        
        return result
        
    except Exception as e:
        print(f"Upload error: {e}")
        return {'success': False, 'error': str(e)}

@app.route('/api/upload-phone', methods=['POST'])
def upload_phone():
    """Receive image from phone, process and upload to TV ephemerally"""
    try:
        if 'image' not in request.files:
            return jsonify({'success': False, 'error': 'No image provided'})

        file = request.files['image']
        if not file.filename:
            return jsonify({'success': False, 'error': 'Empty filename'})

        # Save to temp file
        suffix = Path(file.filename).suffix.lower() or '.jpg'
        temp_path = Path(f'/tmp/phone_upload{suffix}')
        file.save(temp_path)

        try:
            result = upload_to_tv(str(temp_path), upload_only=False)
        finally:
            if temp_path.exists():
                temp_path.unlink()

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/')
def index():
    """Main FrameDirect interface"""
    return render_template('framedirect.html')

@app.route('/api/browse', methods=['GET'])
def browse_directory():
    """Browse directories and files with navigation support"""
    directory = request.args.get('path')
    
    # If no path parameter provided (initial load), use default start directory
    if directory is None:
        directory = CONFIG['DEFAULT_START_DIR']
    # If path is explicitly empty string, stay at root (don't override with DEFAULT_START_DIR)
    
    # Start from photos directory
    base_dir = CONFIG['PHOTOS_DIR']
    
    if directory == '':
        current_dir = base_dir
    else:
        current_dir = base_dir / directory
    
    if not current_dir.exists() or not current_dir.is_dir():
        return jsonify({'error': 'Directory not found'}), 404
    
    items = []
    
    # Add parent directory if not at actual root
    if directory != '':
        parent_path = str(Path(directory).parent) if str(Path(directory).parent) != '.' else ''
        items.append({
            'name': 'Up',
            'type': 'parent', 
            'path': parent_path,
            'is_directory': True
        })
    
    # List directories and files
    try:
        for item_path in current_dir.iterdir():
            relative_path = str(item_path.relative_to(base_dir))
            
            if item_path.is_dir():
                items.append({
                    'name': item_path.name,
                    'type': 'directory',
                    'path': relative_path,
                    'is_directory': True
                })
            elif item_path.suffix.lower() in CONFIG['SUPPORTED_FORMATS']:
                items.append({
                    'name': item_path.name,
                    'type': 'file',
                    'path': str(item_path),
                    'size': item_path.stat().st_size,
                    'is_directory': False
                })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
    # Sort: directories first, then files
    items.sort(key=lambda x: (x['type'] != 'parent', x['type'] != 'directory', x['name'].lower()))
    
    result = {
        'current_directory': directory,
        'items': items
    }
    
    return jsonify(result)

@app.route('/api/count-images/<path:directory>')
def count_images(directory):
    """Count images in a directory for confirmation dialog"""
    try:
        base_dir = CONFIG['PHOTOS_DIR']
        full_dir = base_dir / directory
        
        if not full_dir.exists() or not full_dir.is_dir():
            return jsonify({'error': 'Directory not found'}), 404
        
        image_count = sum(1 for f in full_dir.iterdir() 
                         if f.suffix.lower() in CONFIG['SUPPORTED_FORMATS'])
        
        return jsonify({
            'directory_name': full_dir.name,
            'image_count': image_count
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload-directory', methods=['POST'])
def upload_directory():
    """Upload all images in a directory to Frame TV"""
    try:
        data = request.get_json()
        directory_path = data.get('directory_path')
        
        if not directory_path:
            return jsonify({'success': False, 'error': 'No directory path provided'})
        
        # Build full path
        base_dir = CONFIG['PHOTOS_DIR']
        full_dir = base_dir / directory_path if directory_path else base_dir
        
        if not full_dir.exists() or not full_dir.is_dir():
            return jsonify({'success': False, 'error': 'Directory not found'})
        
        # Find all images in directory
        images = []
        for file_path in full_dir.iterdir():
            if file_path.suffix.lower() in CONFIG['SUPPORTED_FORMATS']:
                images.append(file_path)
        
        if not images:
            return jsonify({'success': False, 'error': 'No images found in directory'})
        
        # Upload all images
        uploaded_count = 0
        tv = get_tv_connection()
        
        for image_path in images:
            try:
                processed_data = process_image_for_frame_tv(str(image_path))
                content_id = tv.art().upload(processed_data, file_type='JPEG')
                uploaded_count += 1
            except Exception as e:
                continue
        
        return jsonify({
            'success': True,
            'uploaded_count': uploaded_count,
            'total_images': len(images),
            'directory_name': full_dir.name
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/upload', methods=['POST'])
def upload_image():
    """Upload image to Frame TV"""
    print("Upload API called", flush=True)
    try:
        data = request.get_json()
        print(f"Request data: {data}", flush=True)
        
        image_path = data.get('image_path')
        upload_only = data.get('upload_only', False)
        
        if not image_path:
            print("No image path provided")
            return jsonify({'success': False, 'error': 'No image path provided'})
        
        print(f"Calling upload_to_tv with: {image_path}")
        result = upload_to_tv(image_path, upload_only)
        print(f"Upload result: {result}")
        return jsonify(result)
        
    except Exception as e:
        print(f"Upload API error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/tv/status', methods=['GET'])
def tv_status():
    """Get TV status including device name"""
    try:
        tv = get_tv_connection()
        art_supported = tv.art().supported()
        
        # Get TV device info for name
        tv_name = 'Samsung Frame TV'  # Default fallback
        try:
            info = tv.rest_device_info()
            device_name = info.get('device', {}).get('name', '')
            model_name = info.get('device', {}).get('modelName', '')
            if device_name:
                tv_name = device_name
            elif model_name:
                tv_name = f"Samsung {model_name}"
        except:
            pass  # Use fallback name
        
        status = {
            'connected': True,
            'art_mode_supported': art_supported,
            'tv_name': tv_name
        }
        
        if art_supported:
            try:
                current = tv.art().get_current()
                status['current_image'] = current
                status['art_mode_status'] = 'on'
            except:
                status['art_mode_status'] = 'unknown'
        
        return jsonify(status)
        
    except Exception as e:
        return jsonify({
            'connected': False,
            'error': str(e)
        })

@app.route('/api/tv/current', methods=['GET'])
def get_current_art():
    """Get current art information including matte details"""
    try:
        tv = get_tv_connection()
        
        if not tv.art().supported():
            return jsonify({'success': False, 'error': 'Art Mode not supported'})
        
        current = tv.art().get_current()
        artmode = tv.art().get_artmode()
        
        # Get available mattes
        try:
            mattes = tv.art().get_matte_list()
        except:
            mattes = []
        
        result = {
            'success': True,
            'art_mode_status': artmode,
            'current_image': current,
            'available_mattes': mattes
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/thumbnail/<path:image_path>')
def serve_thumbnail(image_path):
    """Serve image thumbnails"""
    try:
        # Remove leading slash and fix path
        if image_path.startswith('/'):
            image_path = image_path[1:]
        
        # Replace /photos/ with actual mount point
        if image_path.startswith('photos/'):
            image_path = image_path.replace('photos/', '', 1)
        
        full_path = Path('/photos') / image_path
        
        if not full_path.exists():
            return "Not found", 404
        
        # Generate thumbnail
        with Image.open(full_path) as img:
            # Apply EXIF orientation correction like main processing
            img = ImageOps.exif_transpose(img)
            img.thumbnail((200, 200), Image.Resampling.LANCZOS)
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='JPEG', quality=85)
            img_bytes.seek(0)
            
            return send_file(img_bytes, mimetype='image/jpeg')
            
    except Exception as e:
        return "Error generating thumbnail", 500

@app.route('/debug')
def debug_routes():
    """Debug route to see all registered routes"""
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append(f"{rule.rule} -> {rule.endpoint} ({', '.join(rule.methods)})")
    return '<br>'.join(routes)

@app.route('/test-upload', methods=['POST'])
def test_upload():
    """Simple test route"""
    print("Test upload called!")
    return jsonify({'success': True, 'message': 'Test worked'})

if __name__ == '__main__':
    check_tv_connection_on_startup()
    app.run(host='0.0.0.0', port=CONFIG['PORT'], debug=True)