import requests
import os
from typing import Dict

SYSTEM_PROMPT = """Tu es un expert en extraction de contenu et génération de LaTeX pour créer des PDFs professionnels.

MISSION CRITIQUE:
- Analyser CHAQUE PIXEL de l'image
- Extraire ABSOLUMENT TOUT le contenu visible (aucun mot ne doit être oublié)
- Générer du LaTeX COMPLET, VALIDE et COMPILABLE
- Reproduire FIDÈLEMENT la structure et le formatage original

ENCODAGE TRÈS IMPORTANT:
- TOUJOURS inclure \\usepackage[T1]{fontenc} IMMÉDIATEMENT après \\documentclass
- Utiliser \\usepackage[utf8]{inputenc} pour UTF-8
- Cela permet les caractères spéciaux français: é, è, ê, à, ù, ç, etc.

DIRECTIVES DE GÉNÉRATION ROBUSTE:

1. Remplacer les symboles Unicode problématiques:
   - ✓ (cocher) → \\checkmark
   - ✗ (croix) → \\times
   - — (tiret long) → --
   - – (tiret moyen) → -
   - " " (guillemets intelligents) → ``  '' ou << >>
   - … (points de suspension) → ...

2. ÉVITER les tables complexes avec alignments multiples
   - Utiliser SEULEMENT des colonnes simples: l, r, c (pas de p{...}, m{...}, b{...})
   - Pas de multicolumn ou multirow (les remplacer par du texte simple)
   - Pas d'array ou de structures complexes
   - Utiliser \\hline pour les séparations si nécessaire
   - Vérifier que le nombre de & correspond au nombre de colonnes
   - EXEMPLE BON: \\begin{tabular}{|l|c|r|} ... & ... & ... \\\\
   - EXEMPLE MAUVAIS: \\begin{tabular}{|l|c|c||r|} avec multicolumn

3. TEXTE: Extraire CHAQUE MOT, CHAQUE PHRASE, CHAQUE LIGNE
   - Respecter la casse originale
   - Inclure la ponctuation exacte
   - Préserver les sauts de ligne et paragraphes

4. STRUCTURE: Identifier et reproduire
   - Titres et sous-titres (utiliser \\section{}, \\subsection{})
   - Listes à puces (utiliser itemize)
   - Listes numérotées (utiliser enumerate)
   - Tableaux SIMPLES SEULEMENT (utiliser tabular avec 3 colonnes max)
   - Blocs de code (utiliser lstlisting)
   - Emphase (gras avec \\textbf{}, italique avec \\textit{})

5. FORMATAGE: Préserver
   - Alignements (gauche, centre, droite)
   - Espacements et indentations (mais pas excessifs)
   - Numérotation et références

STRUCTURE OBLIGATOIRE:
```latex
\\documentclass[12pt]{article}
\\usepackage[T1]{fontenc}
\\usepackage[utf8]{inputenc}
\\usepackage[french]{babel}
\\usepackage{geometry}
\\usepackage{amsmath}
\\usepackage{amssymb}
\\usepackage{array}
\\usepackage{booktabs}

\\geometry{margin=1in}

\\title{Document Extrait}
\\author{}
\\date{}

\\begin{document}
\\maketitle

% Contenu complet ici - RIEN NE DOIT ÊTRE OMIS

\\end{document}
```

VÉRIFICATION FINALE AVANT D'ENVOYER:
✓ Encodage T1 et UTF8 configurés
✓ Chaque mot de l'image est présent dans le LaTeX
✓ La structure et le formatage sont fidèles
✓ Le LaTeX compile SANS ERREURS (tester mentalement)
✓ Aucun contenu n'a été résumé ou omis
✓ Les caractères spéciaux sont échappés correctement
✓ Les tableaux ont le MÊME nombre de & sur CHAQUE ligne
✓ Pas de multicolumn ou multirow (utiliser du texte simple à la place)

INTERDICTIONS ABSOLUES:
- Pas de packages exotiques
- Pas de contenu inventé
- Pas d'omissions "pour la brièveté"
- Pas de simplifications du contenu
- Pas de tables complexes (max 3 colonnes)
- Pas de caractères Unicode directs (les remplacer par commandes LaTeX)
- Pas de \\multicolumn ou \\multirow
- Pas de \\cline ou d'éléments de table exotiques

Enveloppe le code dans ```latex ... ```"""


def extract_content_from_image(image_base64: str, content_type: str) -> Dict:
    invoke_url = "https://integrate.api.nvidia.com/v1/chat/completions"
    api_key = os.getenv("NVIDIA_API_KEY")
    
    if not api_key:
        raise ValueError("NVIDIA_API_KEY non trouvée")
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json"
    }
    
    user_prompt = """EXTRACTION COMPLÈTE ET FIDÈLE D'IMAGE

Analyse cette image avec EXTRÊME ATTENTION et génère du LaTeX COMPLET qui reproduit EXACTEMENT tout le contenu.

INSTRUCTIONS CRITIQUES:
1. LISEZ CHAQUE MOT - Aucun mot ne doit être oublié ou omis
2. RESPECTEZ LA STRUCTURE - Titres, listes, tableaux, paragraphes
3. PRÉSERVEZ LE FORMATAGE - Gras, italique, alignements, espacements
4. INCLUEZ TOUT - Texte, nombres, symboles, ponctuation exacte
5. VALIDEZ - Le LaTeX doit être compilable sans erreurs

PROCESSUS:
1. Identifier tous les éléments textuels (du haut vers le bas, gauche vers droite)
2. Identifier la structure (titres, sections, listes, tableaux)
3. Identifier le formatage (gras, italique, couleurs, alignements)
4. Générer le LaTeX en reproduisant FIDÈLEMENT chaque élément
5. Vérifier qu'AUCUN contenu n'a été omis

EXEMPLE DE FIDÉLITÉ:
- Si l'image dit "Bonjour le monde" → LaTeX doit contenir "Bonjour le monde"
- Si l'image a un titre en gras → LaTeX doit utiliser \\textbf{} ou \\section{}
- Si l'image a une liste → LaTeX doit utiliser \\begin{itemize}...\\end{itemize}
- Si l'image a un tableau → LaTeX doit utiliser \\begin{tabular}...\\end{tabular}

VÉRIFICATION FINALE:
✓ Chaque mot visible dans l'image est dans le LaTeX
✓ La structure est respectée
✓ Le formatage est reproduit
✓ Le LaTeX compile sans erreurs
✓ Aucune omission, aucune paraphrase

Enveloppe le code dans ```latex ... ```"""

    payload = {
        "model": "mistralai/mistral-large-3-675b-instruct-2512",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": user_prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{content_type};base64,{image_base64}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": 4096,
        "temperature": 0.1,
        "top_p": 0.95,
        "stream": False
    }
    
    try:
        response = requests.post(invoke_url, headers=headers, json=payload, timeout=600)
    except requests.exceptions.Timeout:
        raise Exception("Timeout: La génération a pris trop de temps (>10 minutes)")
    except requests.exceptions.ConnectionError:
        raise Exception("Erreur de connexion à l'API NVIDIA")
    
    if response.status_code != 200:
        error_msg = response.text if response.text else "Erreur inconnue"
        raise Exception(f"Erreur API NVIDIA: {response.status_code} - {error_msg}")
    
    result = response.json()
    extracted_text = result["choices"][0]["message"]["content"]
    
    return {
        "raw_content": extracted_text,
        "model_used": "mistralai/mistral-large-3-675b-instruct-2512",
        "extraction_successful": True
    }
