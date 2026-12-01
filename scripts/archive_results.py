"""Archive research JSON with source/environment provenance without overwriting files."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from engine.checkpoints import provenance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('inputs', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if len({p.name for p in args.inputs}) != len(args.inputs) or any(p.name == 'manifest.json' for p in args.inputs):
        parser.error('Input filenames must be unique and must not be manifest.json')
    contents = {}
    for path in args.inputs:
        content = path.read_bytes()
        json.loads(content)
        contents[path.name] = content
    root = Path(__file__).resolve().parents[1]
    manifest = {'kind': 'computed_simulation_archive', 'python': platform.python_version(),
                'platform': platform.platform(), 'environment_at_archive_time': provenance(),
                'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
                'git_status': subprocess.check_output(['git', 'status', '--porcelain'], cwd=root, text=True),
                'files': {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation preserves prior archives; JSON is validated before opening the output.
    with ZipFile(args.output, mode='x', compression=ZIP_DEFLATED) as archive:
        for name, data in contents.items():
            archive.writestr(name, data)
        archive.writestr('manifest.json', json.dumps(manifest, indent=2) + '\n')
    print(args.output)


if __name__ == '__main__':
    main()
