from pathlib import Path
import json
BASE=Path(__file__).resolve().parent
# Parent adapter may load by importlib with a unique module name. HTML supports
# body dataset endpoints and local app uses relative defaults.
CATALOG={r['slug']:r for r in json.loads((BASE/'inventory.json').read_text())}
def render_page(slug, asset_prefix='/assets', app_prefix='/apps', sample_prefix='/sample', api_prefix='/api'):
    if slug not in CATALOG: raise KeyError(slug)
    s=(BASE/slug/'index.html').read_text()
    return s.replace('<body>',f'<body data-api="{api_prefix}/{slug}" data-sample="{sample_prefix}/{slug}">').replace('href="style.css"',f'href="{asset_prefix}/{slug}/style.css"').replace('src="app.js"',f'src="{asset_prefix}/{slug}/app.js"')
def sample(slug):
    if slug not in CATALOG: raise KeyError(slug)
    return json.loads((BASE/slug/'sample.json').read_text())
def asset(slug,name):
    if slug not in CATALOG or name not in ('app.js','style.css'): raise KeyError((slug,name))
    return (BASE/slug/name).read_bytes()
