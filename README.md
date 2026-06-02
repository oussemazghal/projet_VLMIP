# Image to PDF Extraction API

A FastAPI-based application that extracts content from images and PDFs using Mistral Large 3 (675B) and generates structured PDFs with LaTeX.

## Overview

This project provides a complete solution for:
- Converting images (JPG, PNG, WebP) to structured PDFs
- Processing multi-page PDFs and converting them to images for analysis
- Merging multiple image/PDF extractions into a single output PDF
- Using advanced AI (Mistral Large 3) for accurate content extraction
- Generating LaTeX-based PDFs with proper Unicode support

## Architecture

```
Image/PDF Input
    |
    v
[FastAPI API] (Port 8000)
    |
    +-> Mistral Large 3 (Content Extraction)
    |
    +-> pdflatex (PDF Generation)
    |
    v
[Flask Web UI] (Port 5000)
    |
    v
PDF Output
```

## Features

- Single and multiple file processing
- Automatic PDF to image conversion (multi-page support)
- Complete content extraction with no omissions
- LaTeX-based PDF generation with UTF-8 support
- PDF merging for batch processing
- Web interface for easy file upload
- No file size limits (constrained by memory and timeout)
- 10-minute timeout for processing

## Project Structure

```
.
├── main.py                    # FastAPI application
├── test_app.py               # Flask web interface
├── requirements.txt          # Python dependencies
├── .env & .env.example       # Environment configuration
├── services/
│   ├── nvidia_service.py     # Mistral API integration
│   └── pdf_generator.py      # LaTeX to PDF compilation
└── templates/
    └── index.html            # Web UI
```

## Installation

### Prerequisites

- Python 3.8+
- MiKTeX or TeX Live (for pdflatex)
- NVIDIA API key (for Mistral Large 3)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/oussemazghal/projet_VLMIP.git
cd projet_VLMIP
```

2. Create and activate virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env and add your NVIDIA_API_KEY
```

## Usage

### Start the Services

Open two terminals:

**Terminal 1 - FastAPI Backend (Port 8000):**
```bash
python main.py
```

**Terminal 2 - Flask Web UI (Port 5000):**
```bash
python test_app.py
```

### Web Interface

Open your browser to: http://localhost:5000

1. Click or drag files into the upload area
2. Select JPG, PNG, WebP, or PDF files (max 20 files)
3. Click "Generate PDF(s)"
4. Wait for processing and download the output PDF

### API Endpoints

**Extract Single Image/PDF:**
```bash
POST /extract-image-to-pdf
Content-Type: multipart/form-data
Body: file (image or PDF)
```

**Extract Multiple Files:**
```bash
POST /extract-multiple
Content-Type: multipart/form-data
Body: files (up to 20 images/PDFs)
```

**Health Check:**
```bash
GET /health
```

## Configuration

### Environment Variables

```env
NVIDIA_API_KEY=your_api_key_here
```

### API Settings

- Model: mistralai/mistral-large-3-675b-instruct-2512
- Max Tokens: 4096 (content extraction), 800 (fallback)
- Temperature: 0.1 (deterministic)
- Timeout: 600 seconds (10 minutes)

### LaTeX Settings

- Encoding: UTF-8 with T1 fontenc
- Document Class: article
- Languages: English, French (babel)

## How It Works

### Image Processing Flow

1. File Upload -> API receives image/PDF
2. PDF Detection -> If PDF, convert to images (PyMuPDF)
3. Base64 Encoding -> Image converted to base64
4. Mistral Analysis -> Content extracted with Mistral Large 3
5. LaTeX Generation -> Mistral generates LaTeX code
6. PDF Compilation -> pdflatex compiles LaTeX to PDF
7. Fallback System -> If compilation fails, generate simple PDF
8. PDF Merging -> Multiple PDFs merged if batch processing
9. Download -> User downloads final PDF

### Content Extraction

The system uses a specialized prompt that instructs Mistral to:
- Extract EVERY word and element from the image
- Preserve formatting (bold, italic, lists, tables)
- Maintain document structure
- Escape special characters properly
- Generate valid, compilable LaTeX

## Error Handling

- Invalid file types are skipped
- LaTeX compilation errors trigger fallback PDF generation
- Timeout errors display user-friendly messages
- Connection errors show API status in web UI

## Dependencies

Core:
- FastAPI - Web framework
- Flask - Web UI framework
- requests - HTTP client
- python-dotenv - Environment configuration

Processing:
- PyPDF2 - PDF merging
- PyMuPDF (fitz) - PDF to image conversion
- Pillow - Image handling

## Performance

- Single Image: ~30-60 seconds
- Multiple Images: ~30-60 seconds per image
- PDF Processing: ~30-60 seconds per page
- Timeout: 10 minutes maximum

## Troubleshooting

**pdflatex not found:**
- Install MiKTeX (Windows) or TeX Live (Linux/Mac)

**NVIDIA_API_KEY error:**
- Check .env file is properly configured
- Verify API key is valid

**PDF compilation errors:**
- Check LaTeX log files in temp directory
- Fallback PDF generation will create alternate output

**Timeout errors:**
- Large or complex images may need more time
- Check API status on web UI

## Security

- File uploads validated for type and size
- LaTeX special characters escaped to prevent injection
- Environment variables kept in .env (not committed)
- API key not exposed in code

## License

MIT

## Author

Nour Mohamed Zghal

## Repository

https://github.com/oussemazghal/projet_VLMIP
