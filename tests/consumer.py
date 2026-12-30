"""Exercise versioned module resolution and CLI installation without a remote."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

module = 'github.com/Habel2005/u8rank'
tag = 'v0.1.0'
root = Path(__file__).resolve().parents[1]
assert (root/'go.mod').read_text().splitlines()[0] == 'module ' + module

with tempfile.TemporaryDirectory() as work:
    base = Path(work).resolve()
    proxy = base/'proxy'
    path = proxy/'github.com/!habel2005/u8rank/@v'
    path.mkdir(parents=True)
    (path/'list').write_text(tag+'\n')
    (path/f'{tag}.info').write_text(json.dumps({'Version':tag, 'Time':'2026-12-30T00:00:00Z'}))
    (path/f'{tag}.mod').write_bytes((root/'go.mod').read_bytes())
    with zipfile.ZipFile(path/f'{tag}.zip', 'w') as z:
        for name in ['go.mod','book.go','u8rank.go','alphabets/v1.json','cmd/u8rank/main.go','LICENSE']:
            z.write(root/name, f'{module}@{tag}/{name}')

    # Isolate this synthetic module version from the developer's real Go cache.
    env = dict(os.environ, GOPROXY=proxy.as_uri(), GONOPROXY='none', GOWORK='off',
               GOSUMDB='off', GOMODCACHE=str(base/'modules'), GOBIN=str(base/'bin'),
               GOFLAGS='-modcacherw', GOTOOLCHAIN='local')

    def run(*args, data=None):
        return subprocess.check_output(args, input=data, cwd=base, env=env)

    run('go','mod','init','example.org/ur1check')
    example = (root/'docs/interoperability.md').read_text().split('```go\n')[1].split('```')[0]
    (base/'main.go').write_text(example)
    run('go','get',module+'@'+tag)
    assert 'replace' not in (base/'go.mod').read_text()
    assert run('go','run','.') == b'27 29\n'
    run('go','install',module+'/cmd/u8rank@'+tag)
    binary = base/'bin/u8rank'
    for vector in json.loads((root/'tests/vectors/v1.json').read_text()):
        data = bytes.fromhex(vector['hex'])
        frame = vector['text'].encode()
        assert run(binary,'encode','--profile',vector['profile'],data=data) == frame
        assert run(binary,'decode',data=frame) == data
    print('External Go example and versioned CLI passed all shared vectors via isolated file proxy.')
