import os
import tempfile
from datetime import datetime
from typing import Dict
import re
import subprocess


def extract_latex_code(response_text: str) -> str:
    latex_pattern = r'```latex\n(.*?)\n```'
    matches = re.findall(latex_pattern, response_text, re.DOTALL)
    
    if matches:
        latex_code = matches[0]
    else:
        code_pattern = r'```\n(.*?)\n```'
        matches = re.findall(code_pattern, response_text, re.DOTALL)
        
        if matches:
            latex_code = matches[0]
        elif '\\documentclass' in response_text or '\\begin{document}' in response_text:
            latex_code = response_text
        else:
            raise Exception("Aucun code LaTeX valide trouvé")
    
    latex_code = latex_code.replace('[utf8]{inputenc}', '[utf8]{inputenc}')
    latex_code = latex_code.replace('\\documentclass', '\\documentclass[12pt]')
    
    if '\\usepackage[T1]{fontenc}' not in latex_code:
        latex_code = re.sub(
            r'(\\documentclass.*?\n)',
            r'\1\\usepackage[T1]{fontenc}\n',
            latex_code,
            count=1
        )
    
    return latex_code


def generate_structured_pdf(extracted_content: Dict, original_filename: str) -> str:
    raw_content = extracted_content.get('raw_content', '')
    
    if not raw_content:
        raise Exception("Aucun contenu extrait de l'image")
    
    try:
        latex_code = extract_latex_code(raw_content)
        # Créer un fichier temporaire pour le LaTeX
        temp_dir = tempfile.gettempdir()
        base_name = os.path.splitext(original_filename)[0]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        tex_filename = f"extracted_{base_name}_{timestamp}.tex"
        tex_path = os.path.join(temp_dir, tex_filename)
        
        pdf_filename = f"extracted_{base_name}_{timestamp}.pdf"
        pdf_path = os.path.join(temp_dir, pdf_filename)
        
        # Écrire le fichier LaTeX
        with open(tex_path, 'w', encoding='utf-8') as f:
            f.write(latex_code)
        
        # Compiler LaTeX en PDF avec pdflatex
        try:
            # Environnement pour MiKTeX: auto-install des packages sans popup GUI
            env = os.environ.copy()
            env['MIKTEX_ENABLEINSTALLER'] = '1'
            
            result = subprocess.run(
                ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory', temp_dir, tex_path],
                capture_output=True,
                timeout=120,
                text=True,
                env=env
            )
            
            if result.returncode != 0:
                # Afficher les 500 derniers caractères pour le diagnostic
                stdout_tail = result.stdout[-500:] if result.stdout else 'N/A'
                stderr_tail = result.stderr[-500:] if result.stderr else 'N/A'
                print(f"pdflatex error (stdout): {stdout_tail}")
                print(f"pdflatex error (stderr): {stderr_tail}")
                # Même si pdflatex échoue, le PDF peut avoir été généré
                if not os.path.exists(pdf_path):
                    raise Exception(f"pdflatex compilation failed")
            
            print(f"PDF compilé avec succès: {pdf_path}")
            
            # Nettoyer les fichiers temporaires LaTeX
            for ext in ['.tex', '.aux', '.log', '.out']:
                try:
                    os.remove(tex_path.replace('.tex', ext))
                except:
                    pass
            
            return pdf_path
            
        except subprocess.TimeoutExpired:
            raise Exception("pdflatex compilation timeout (>120s)")
        except FileNotFoundError:
            raise Exception("pdflatex not found - please install MiKTeX or TeX Live")
        
    except Exception as e:
        print(f"Erreur génération PDF: {str(e)}")
        return _generate_fallback_pdf(raw_content, original_filename)


def _generate_fallback_pdf(content: str, original_filename: str) -> str:
    temp_dir = tempfile.gettempdir()
    base_name = os.path.splitext(original_filename)[0]
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    tex_filename = f"extracted_{base_name}_{timestamp}_fallback.tex"
    tex_path = os.path.join(temp_dir, tex_filename)
    
    pdf_filename = f"extracted_{base_name}_{timestamp}_fallback.pdf"
    pdf_path = os.path.join(temp_dir, pdf_filename)
    
    try:
        text_content = _extract_text_from_latex(content)
        
        # Créer un LaTeX robuste avec encodage T1
        latex_code = f"""\\documentclass[12pt]{{article}}
\\usepackage[T1]{{fontenc}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[french]{{babel}}
\\usepackage{{geometry}}
\\usepackage{{array}}

\\geometry{{margin=1in}}

\\title{{Document Extrait}}
\\author{{}}
\\date{{}}

\\begin{{document}}

\\maketitle

\\section*{{Contenu}}

{text_content}

\\end{{document}}"""
        
        # Écrire le fichier LaTeX
        with open(tex_path, 'w', encoding='utf-8') as f:
            f.write(latex_code)
        
        # Compiler avec pdflatex
        env = os.environ.copy()
        env['MIKTEX_ENABLEINSTALLER'] = '1'
        
        result = subprocess.run(
            ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory', temp_dir, tex_path],
            capture_output=True,
            timeout=120,
            text=True,
            env=env
        )
        
        # Nettoyer les fichiers temporaires
        for ext in ['.tex', '.aux', '.log', '.out']:
            try:
                os.remove(tex_path.replace('.tex', ext))
            except:
                pass
        
        if os.path.exists(pdf_path):
            print(f"Fallback PDF compilé: {pdf_path}")
            return pdf_path
        else:
            print(f"Fallback compilation stdout: {result.stdout[-500:]}")
            print(f"Fallback compilation stderr: {result.stderr[-500:]}")
            raise Exception("Fallback PDF generation failed")
            
    except Exception as e:
        raise Exception(f"Erreur lors de la génération du PDF fallback: {str(e)}")


def _escape_latex(text: str) -> str:
    """Échappe les caractères spéciaux LaTeX pour éviter les plantages lors de la compilation."""
    conv = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
    }
    regex = re.compile('|'.join(re.escape(str(key)) for key in sorted(conv.keys(), key=lambda item: -len(item))))
    return regex.sub(lambda match: conv[match.group()], text)


def _extract_text_from_latex(content: str) -> str:
    """Extrait le texte d'un contenu LaTeX ou autre"""
    
    # Supprimer les balises LaTeX communes
    text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', content)
    text = re.sub(r'\\[a-zA-Z]+', '', text)
    text = re.sub(r'[{}]', '', text)
    
    # Nettoyer les espaces multiples
    text = re.sub(r'\n\s*\n', '\n\n', text)
    text = re.sub(r' +', ' ', text)
    
    # Échapper les caractères spéciaux restants pour sécuriser pdflatex
    text = _escape_latex(text.strip()[:2000])
    return text
