import os
import cv2
import numpy as np
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
import tempfile
import uuid

from core.crypto import encrypt_text, decrypt_text
from core.stego import extract_data, embed_data
from core.ga import StegoGA
from core.experiment import run_experiment

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max

def get_image_from_request(request_file):
    filename = secure_filename(request_file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{filename}")
    request_file.save(filepath)
    # Read image using cv2
    img = cv2.imread(filepath)
    if img is None:
        raise ValueError("Invalid image file.")
    return img, filepath

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/decrypt')
def decrypt_page():
    return render_template('decrypt.html')

@app.route('/experiment')
def experiment_page():
    return render_template('experiment.html')

@app.route('/api/embed', methods=['POST'])
def api_embed():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
            
        text = request.form.get('text', '')
        password = request.form.get('password', '')
        use_ga = request.form.get('use_ga', 'true').lower() == 'true'
        pop_size = int(request.form.get('population', 20))
        generations = int(request.form.get('generations', 10))
        
        if not text:
            return jsonify({'error': 'Secret text is required'}), 400
            
        img, filepath = get_image_from_request(request.files['image'])
        
        # 1. Encrypt Payload
        payload = encrypt_text(text, password)
        
        # 2. Embed
        stego_img = None
        metrics = None
        
        if use_ga:
            ga = StegoGA(img, payload, population_size=pop_size, generations=generations)
            result = ga.run()
            stego_img = result['stego_image']
            
            # evaluate
            from core.metrics import evaluate_image_quality
            metrics = evaluate_image_quality(img, stego_img)
            metrics['psnr'] = round(metrics['psnr'], 2)
            metrics['mse'] = round(metrics['mse'], 4)
            metrics['ssim'] = round(metrics['ssim'], 4)
        else:
            stego_img = embed_data(img, payload, start_pos=46, stride=1, channel_order_idx=0)
            from core.metrics import evaluate_image_quality
            metrics = evaluate_image_quality(img, stego_img)
            metrics['psnr'] = round(metrics['psnr'], 2)
            metrics['mse'] = round(metrics['mse'], 4)
            metrics['ssim'] = round(metrics['ssim'], 4)
            
        # 3. Save resulting image to send back
        out_filename = f"stego_{uuid.uuid4()}.png" # Always save stego as PNG to avoid lossy compression breaking LSB
        out_filepath = os.path.join(app.config['UPLOAD_FOLDER'], out_filename)
        cv2.imwrite(out_filepath, stego_img)
        
        # We can't easily return both file and JSON in a single simple response.
        # Instead, we return JSON with metrics and a download URL.
        return jsonify({
            'success': True,
            'metrics': metrics,
            'download_url': f'/api/download/{out_filename}'
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/extract', methods=['POST'])
def api_extract():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
            
        password = request.form.get('password', '')
        
        img, filepath = get_image_from_request(request.files['image'])
        
        # 1. Extract data
        extracted_data = extract_data(img)
        
        # 2. Decrypt
        plaintext = decrypt_text(extracted_data, password)
        
        return jsonify({
            'success': True,
            'text': plaintext
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/run_experiment', methods=['POST'])
def api_run_experiment():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
            
        text = request.form.get('text', 'Test payload for experimental analysis.')
        password = request.form.get('password', '')
        
        img, filepath = get_image_from_request(request.files['image'])
        
        result = run_experiment(img, text, password)
        
        return jsonify({
            'success': True,
            'result': result
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/download/<filename>')
def download_file(filename):
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True, download_name="stego_image.png", mimetype='image/png')
    return "File not found", 404

if __name__ == '__main__':
    app.run(debug=True, port=5000)
