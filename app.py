import os
import io
from flask import Flask, render_template_string, Response, abort
from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config

app = Flask(__name__)

VOLUME_PATH = os.environ.get('VOLUME_URI', '/Volumes/datalab/edp/demo')


def get_client():
    return WorkspaceClient()


INDEX_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HTML File Viewer</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               background: #f0f2f5; color: #1a1a2e; padding: 40px 20px; }
        .container { max-width: 800px; margin: 0 auto; }
        h1 { font-size: 28px; margin-bottom: 8px; }
        .subtitle { color: #666; margin-bottom: 32px; font-size: 14px; }
        .file-card {
            background: white; border-radius: 12px; padding: 20px 24px;
            margin-bottom: 12px; display: flex; align-items: center;
            justify-content: space-between; box-shadow: 0 1px 3px rgba(0,0,0,0.08);
            transition: box-shadow 0.2s, transform 0.2s; text-decoration: none; color: inherit;
        }
        .file-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.15); transform: translateY(-1px); }
        .file-name { font-size: 16px; font-weight: 500; }
        .file-size { font-size: 13px; color: #888; margin-top: 4px; }
        .arrow { font-size: 20px; color: #aaa; }
        .empty { text-align: center; padding: 60px; color: #999; }
        .error { background: #fee; color: #c00; padding: 20px; border-radius: 8px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>HTML File Viewer</h1>
        <p class="subtitle">Serving files from <code>{{ volume_path }}</code></p>
        {% if error %}
            <div class="error">{{ error }}</div>
        {% elif files %}
            {% for f in files %}
            <a class="file-card" href="/view/{{ f.name }}">
                <div>
                    <div class="file-name">{{ f.name }}</div>
                    {% if f.size %}<div class="file-size">{{ f.size }}</div>{% endif %}
                </div>
                <div class="arrow">&#8594;</div>
            </a>
            {% endfor %}
        {% else %}
            <div class="empty">No HTML files found in the volume.</div>
        {% endif %}
    </div>
</body>
</html>
"""


def _format_size(size_bytes):
    if size_bytes is None:
        return ""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


@app.route('/')
def index():
    html_files = []
    error = None
    try:
        w = get_client()
        for item in w.files.list_directory_contents(VOLUME_PATH):
            name = item.path.split('/')[-1] if item.path else ''
            if name.lower().endswith('.html'):
                size_str = _format_size(item.file_size) if item.file_size else ''
                html_files.append({'name': name, 'size': size_str})
        html_files.sort(key=lambda x: x['name'])
    except Exception as e:
        error = str(e)
    return render_template_string(INDEX_TEMPLATE, files=html_files, volume_path=VOLUME_PATH, error=error)


@app.route('/view/<path:filename>')
def view_file(filename):
    if not filename.lower().endswith('.html'):
        abort(400, description="Only HTML files can be viewed.")
    file_path = f"{VOLUME_PATH}/{filename}"
    try:
        w = get_client()
        resp = w.files.download(file_path)
        content = resp.contents.read()
        return Response(content, mimetype='text/html')
    except Exception as e:
        abort(404, description=f"Could not read file: {e}")


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)
