import json
import os

from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
EXTRACTED_DOCS_FILE = Path(__file__).parent / "extracted_docs.json"
OUT_DIR = BASE_DIR / "templates" / "pages"

with open(EXTRACTED_DOCS_FILE, 'r', encoding='utf-8') as f:
    docs = json.load(f)

template = """<!DOCTYPE html><html lang="en">
<head>
<meta charset="utf-8">
<meta content="width=device-width, initial-scale=1.0" name="viewport">
<title>{title} | CRMpro</title>
<script src="https://cdn.tailwindcss.com?plugins=forms,typography"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght@400&display=swap" rel="stylesheet">
<script>
    tailwind.config = {{
        theme: {{
            extend: {{
                colors: {{
                    primary: '#ff3131',
                }}
            }}
        }}
    }};
</script>
<style>
    body {{ font-family: 'Inter', sans-serif; }}
    .content-box p {{ margin-bottom: 1rem; color: #4b5563; line-height: 1.6; }}
    .content-box h1, .content-box h2, .content-box h3 {{ color: #111; font-weight: 700; margin-top: 2rem; margin-bottom: 1rem; }}
    .content-box h1 {{ font-size: 2.25rem; color: #ff3131; margin-top: 0; }}
    .content-box h2 {{ font-size: 1.5rem; color: #1a1a1a; }}
</style>
</head>
<body class="bg-red-50/20 text-stone-900 min-h-screen flex flex-col">
<header class="bg-white/95 backdrop-blur-md border-b border-red-100 sticky top-0 z-50">
    <div class="h-20 max-w-[1280px] mx-auto px-6 md:px-10 flex items-center justify-between">
        <a href="/">
            <img alt="CRMpro Logo" class="h-14 w-auto object-contain" src="/static/images/crmlogo.jpeg">
        </a>
    </div>
</header>
<main class="flex-1 max-w-4xl mx-auto w-full px-6 py-12">
    <div class="bg-white border border-red-100 rounded-3xl p-8 md:p-12 shadow-[0_24px_60px_-15px_rgba(239,68,68,0.1)] content-box">
        <h1>{title}</h1>
        {content}
    </div>
</main>
<footer class="mt-12 py-8 border-t border-red-100 bg-white">
    <div class="max-w-7xl mx-auto px-6 text-center text-sm text-stone-500">
        © 2026 CRMpro. All rights reserved.
    </div>
</footer>
</body></html>
"""

def text_to_html(text):
    lines = text.split('\n')
    html_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if len(line) < 80 and not line.endswith(('.', ':', '?', '!')) and line[0].isupper():
            html_lines.append(f"<h2>{line}</h2>")
        else:
            html_lines.append(f"<p>{line}</p>")
    return '\n'.join(html_lines)

os.makedirs(OUT_DIR, exist_ok=True)

for key, title in [('disclaimer', 'Disclaimer'), ('faq', 'FAQ'), ('privacy', 'Privacy Policy')]:
    content = text_to_html(docs[key])
    html = template.format(title=title, content=content)
    with open(OUT_DIR / f"{key}.html", 'w', encoding='utf-8') as f:
        f.write(html)

print(f"Generated HTML files in {OUT_DIR}")
