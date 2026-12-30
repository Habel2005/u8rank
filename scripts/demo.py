"""Bundle the actual ES module with its frozen data for offline file:// use."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
alphabet = (root/'js/alphabet.mjs').read_text().split('export default ', 1)[1]
code = (root/'js/index.mjs').read_text().replace("import chars from './alphabet.mjs'",
                                              "const chars = " + alphabet).replace('export ', '')
template = (root/'scripts/demo.template').read_text()
license_text = (root/'alphabets/UNICODE-LICENSE.txt').read_text() + '\n' + (root/'LICENSE').read_text()
assert '</script' not in code
page = template.replace('/* CODEC */', code).replace('/* LICENSES */', '/*\n'+license_text+'*/')
(root/'docs/demo.html').write_text(page)
