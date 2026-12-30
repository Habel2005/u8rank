"""Generate self-contained pages from the codec or check them without writing."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
alphabet = (root/'js/alphabet.mjs').read_text().split('export default ', 1)[1]
code = (root/'js/index.mjs').read_text().replace("import chars from './alphabet.mjs'",
                                              "const chars = " + alphabet).replace('export ', '')
licenses = (root/'alphabets/UNICODE-LICENSE.txt').read_text() + '\n' + (root/'LICENSE').read_text()
assert '</script' not in code

def bundle(name):
    template = (root/'scripts'/name).read_text()
    return template.replace('/* CODEC */', code).replace('/* LICENSES */', '/*\n'+licenses+'*/')

page = bundle('demo.template')
pages = {
    'demo.html': page,
    'index.html': page.replace('<!-- LAB -->','<a href="./images.html">Image experiment ↗</a>'),
    'images.html': bundle('images.template')
}
for name, contents in pages.items():
    target = root/'docs'/name
    if args.check:
        if contents != target.read_text():
            raise SystemExit(f'{name} needs regeneration via scripts/demo.py')
    else:
        target.write_text(contents)
