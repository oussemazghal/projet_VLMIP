from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse
import base64
import os
from dotenv import load_dotenv
from services.nvidia_service import extract_content_from_image
from services.pdf_generator import generate_structured_pdf
import tempfile
from typing import List
import PyPDF2
import fitz

load_dotenv()

app = FastAPI(
    title="Image to PDF Extraction API",
    description="Convertir des images et PDFs en PDFs structurés",
    version="1.0.0"
)

@app.get("/")
async def root():
    return {
        "message": "API Image to PDF",
        "endpoints": {
            "POST /extract-image-to-pdf": "Extraire une image/PDF et générer un PDF",
            "POST /extract-multiple": "Extraire plusieurs images/PDFs et générer UN PDF fusionné",
            "GET /health": "Vérifier l'état de l'API"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

async def convert_pdf_to_images_pymupdf(pdf_content: bytes) -> List[bytes]:
    try:
        pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
        image_bytes_list = []
        
        print(f"PDF contient {len(pdf_document)} pages")
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_data = pix.tobytes("png")
            image_bytes_list.append(img_data)
        
        pdf_document.close()
        return image_bytes_list
    except Exception as e:
        raise Exception(f"Erreur conversion PDF: {str(e)}")

@app.post("/extract-image-to-pdf")
async def extract_image_to_pdf(file: UploadFile = File(...)):
    allowed_image_types = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
    allowed_pdf_types = ["application/pdf"]
    
    if file.content_type not in allowed_image_types and file.content_type not in allowed_pdf_types:
        raise HTTPException(status_code=400, detail="Type de fichier non supporté (JPG, PNG, WebP, PDF)")
    
    try:
        file_content = await file.read()
        pdf_paths = []
        
        if file.content_type in allowed_pdf_types:
            print(f"Conversion du PDF en images...")
            images = await convert_pdf_to_images_pymupdf(file_content)
            
            if not images:
                raise HTTPException(status_code=400, detail="Le PDF ne contient pas d'images")
            
            print(f"PDF avec {len(images)} pages détecté")
            
            for page_num, image_bytes in enumerate(images, 1):
                image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                print(f"Analyse de la page {page_num}/{len(images)}...")
                
                extracted_content = extract_content_from_image(image_base64, "image/png")
                
                print(f"Génération du PDF pour page {page_num}...")
                pdf_path = generate_structured_pdf(extracted_content, f"{os.path.splitext(file.filename)[0]}_page{page_num}")
                pdf_paths.append(pdf_path)
        else:
            image_base64 = base64.b64encode(file_content).decode('utf-8')
            print(f"Analyse de l'image avec Mistral Large...")
            
            extracted_content = extract_content_from_image(image_base64, file.content_type)
            
            print("Génération du PDF...")
            pdf_path = generate_structured_pdf(extracted_content, file.filename)
            pdf_paths.append(pdf_path)
        
        if len(pdf_paths) > 1:
            print(f"Fusion de {len(pdf_paths)} PDFs...")
            merged_path = _merge_pdfs(pdf_paths)
            
            for pdf_path in pdf_paths:
                try:
                    os.remove(pdf_path)
                except:
                    pass
            
            return FileResponse(
                path=merged_path,
                media_type="application/pdf",
                filename=f"extracted_{os.path.splitext(file.filename)[0]}.pdf"
            )
        else:
            return FileResponse(
                path=pdf_paths[0],
                media_type="application/pdf",
                filename=f"extracted_{os.path.splitext(file.filename)[0]}.pdf"
            )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

@app.post("/extract-multiple")
async def extract_multiple(files: List[UploadFile] = File(...)):
    if not files or len(files) > 20:
        raise HTTPException(status_code=400, detail="Fichiers invalides")
    
    allowed_image_types = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
    allowed_pdf_types = ["application/pdf"]
    pdf_paths = []
    
    try:
        for idx, file in enumerate(files, 1):
            print(f"Traitement du fichier {idx}/{len(files)}: {file.filename}")
            
            if file.content_type not in allowed_image_types and file.content_type not in allowed_pdf_types:
                print(f"  Type non supporté, ignoré")
                continue
            
            try:
                file_content = await file.read()
                
                if file.content_type in allowed_pdf_types:
                    print(f"  Conversion du PDF en images...")
                    images = await convert_pdf_to_images_pymupdf(file_content)
                    
                    if not images:
                        print(f"  Le PDF ne contient pas d'images")
                        continue
                    
                    for page_num, image_bytes in enumerate(images, 1):
                        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                        print(f"  Analyse de la page {page_num}/{len(images)}...")
                        
                        extracted_content = extract_content_from_image(image_base64, "image/png")
                        
                        print(f"  Génération du PDF...")
                        pdf_path = generate_structured_pdf(extracted_content, f"{os.path.splitext(file.filename)[0]}_page{page_num}")
                        pdf_paths.append(pdf_path)
                else:
                    image_base64 = base64.b64encode(file_content).decode('utf-8')
                    
                    print(f"  Analyse...")
                    extracted_content = extract_content_from_image(image_base64, file.content_type)
                    
                    print(f"  Génération du PDF...")
                    pdf_path = generate_structured_pdf(extracted_content, file.filename)
                    pdf_paths.append(pdf_path)
                
            except Exception as e:
                print(f"  Erreur: {str(e)}")
                continue
        
        if not pdf_paths:
            raise HTTPException(status_code=500, detail="Aucun PDF généré")
        
        print(f"Fusion de {len(pdf_paths)} PDFs...")
        merged_path = _merge_pdfs(pdf_paths)
        
        for pdf_path in pdf_paths:
            try:
                os.remove(pdf_path)
            except:
                pass
        
        return FileResponse(
            path=merged_path,
            media_type="application/pdf",
            filename="extracted_all.pdf"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

def _merge_pdfs(pdf_paths: List[str]) -> str:
    temp_dir = tempfile.gettempdir()
    merged_path = os.path.join(temp_dir, "extracted_all.pdf")
    
    try:
        pdf_merger = PyPDF2.PdfMerger()
        
        for pdf_path in pdf_paths:
            if os.path.exists(pdf_path):
                pdf_merger.append(pdf_path)
        
        pdf_merger.write(merged_path)
        pdf_merger.close()
        
        return merged_path
        
    except Exception as e:
        raise Exception(f"Erreur fusion: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
