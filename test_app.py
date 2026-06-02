#!/usr/bin/env python3

from flask import Flask, render_template, request, send_file, jsonify
import requests
import os
import io

app = Flask(__name__)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp', 'pdf'}
API_URL = 'http://localhost:8000'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def api_status():
    try:
        response = requests.get(f'{API_URL}/', timeout=5)
        if response.status_code == 200:
            return jsonify({'status': 'connected'}), 200
        else:
            return jsonify({'status': 'error'}), 500
    except Exception as e:
        return jsonify({'status': 'disconnected', 'error': str(e)}), 503

@app.route('/extract', methods=['POST'])
def extract():
    
    if 'files' not in request.files:
        return jsonify({'error': 'Aucun fichier uploadé'}), 400
    
    files = request.files.getlist('files')
    
    if not files or len(files) == 0:
        return jsonify({'error': 'Aucun fichier sélectionné'}), 400
    
    file = files[0]  # Prendre le premier fichier
    
    if file.filename == '':
        return jsonify({'error': 'Aucun fichier sélectionné'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Type de fichier non autorisé'}), 400
    
    try:
        print(f"Envoi du fichier {file.filename} à l'API FastAPI...")
        
        files_to_send = {'file': (file.filename, file.stream, file.content_type)}
        response = requests.post(
            f'{API_URL}/extract-image-to-pdf',
            files=files_to_send,
            timeout=600
        )
        
        if response.status_code == 200:
            print(f"PDF généré avec succès ({len(response.content)} bytes)")
            
            return send_file(
                io.BytesIO(response.content),
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f'extracted_{os.path.splitext(file.filename)[0]}.pdf'
            )
        else:
            error_msg = response.json().get('detail', 'Erreur inconnue')
            return jsonify({'error': f'Erreur API: {error_msg}'}), response.status_code
            
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Timeout: La génération du PDF a pris trop de temps'}), 504
    except requests.exceptions.ConnectionError:
        return jsonify({'error': 'Erreur de connexion: L\'API FastAPI n\'est pas accessible'}), 503
    except Exception as e:
        print(f"Erreur: {str(e)}")
        return jsonify({'error': f'Erreur: {str(e)}'}), 500

@app.route('/extract-multiple', methods=['POST'])
def extract_multiple():
    if 'files' not in request.files:
        return jsonify({'error': 'Aucun fichier uploadé'}), 400
    
    files = request.files.getlist('files')
    
    if not files or len(files) == 0:
        return jsonify({'error': 'Aucun fichier sélectionné'}), 400
    
    if len(files) > 20:
        return jsonify({'error': 'Maximum 20 fichiers par requête'}), 400
    
    try:
        print(f"Envoi de {len(files)} fichiers à l'API FastAPI...")
        
        files_to_send = []
        for file in files:
            if allowed_file(file.filename):
                files_to_send.append(('files', (file.filename, file.stream, file.content_type)))
        
        if not files_to_send:
            return jsonify({'error': 'Aucun fichier valide'}), 400
        
        response = requests.post(
            f'{API_URL}/extract-multiple',
            files=files_to_send,
            timeout=600
        )
        
        if response.status_code == 200:
            print(f"PDF fusionné généré avec succès ({len(response.content)} bytes)")
            
            return send_file(
                io.BytesIO(response.content),
                mimetype='application/pdf',
                as_attachment=True,
                download_name='extracted_all.pdf'
            )
        else:
            error_msg = response.json().get('detail', 'Erreur inconnue')
            return jsonify({'error': f'Erreur API: {error_msg}'}), response.status_code
            
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Timeout: La génération des PDFs a pris trop de temps'}), 504
    except requests.exceptions.ConnectionError:
        return jsonify({'error': 'Erreur de connexion: L\'API FastAPI n\'est pas accessible'}), 503
    except Exception as e:
        print(f"Erreur: {str(e)}")
        return jsonify({'error': f'Erreur: {str(e)}'}), 500

if __name__ == '__main__':
    print("Application Flask lancée")
    print("Accédez à http://localhost:5000")
    print("API FastAPI (Image-to-PDF): http://localhost:8000")
    app.run(debug=True, port=5000)
