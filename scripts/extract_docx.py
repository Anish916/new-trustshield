import zipfile
import xml.etree.ElementTree as ET
import json
from pathlib import Path

def extract_docx(file_path):
    try:
        with zipfile.ZipFile(file_path) as docx:
            xml_content = docx.read('word/document.xml')
            tree = ET.XML(xml_content)
            namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            paragraphs = []
            for paragraph in tree.findall('.//w:p', namespace):
                texts = [node.text for node in paragraph.findall('.//w:t', namespace) if node.text]
                if texts:
                    paragraphs.append(''.join(texts))
            return '\n'.join(paragraphs)
    except Exception as e:
        return str(e)

BASE_DIR = Path(__file__).parent.parent
DOCS_DIR = BASE_DIR / "docs"
OUTPUT_FILE = Path(__file__).parent / "extracted_docs.json"

docs = {
    'disclaimer': extract_docx(DOCS_DIR / "disclaimer.docx"),
    'faq': extract_docx(DOCS_DIR / "FAQ.docx"),
    'privacy': extract_docx(DOCS_DIR / "Privacy Policy.docx")
}

with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(docs, f, indent=2)
print(f"Extracted successfully to {OUTPUT_FILE}")
