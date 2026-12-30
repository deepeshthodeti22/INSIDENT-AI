"""Verify requested imports and record reproducible dependency/license metadata."""
import importlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys

IMPORTS = {'PySide6': 'pyside6-essentials', 'pydantic_ai': 'pydantic-ai-slim', 'pydantic': 'pydantic', 'sklearn': 'scikit-learn',
           'networkx': 'networkx', 'git': 'gitpython', 'pytest': 'pytest', 'PyInstaller': 'pyinstaller', 'dotenv': 'python-dotenv', 'sqlite3': None}


def main():
    root = Path(__file__).resolve().parent
    versions = {'python': sys.version}
    for module, distribution in IMPORTS.items():
        importlib.import_module(module)
        versions[module] = importlib.metadata.version(distribution) if distribution else 'stdlib'
        print(f'OK {module}: {versions[module]}')
    frozen = subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True)
    (root / 'requirements.txt').write_text(frozen, encoding='utf-8')
    (root / 'docs' / 'verified_environment.json').write_text(json.dumps(versions, indent=2), encoding='utf-8')
    notice_dir = root / 'third_party_licenses'
    notice_dir.mkdir(exist_ok=True)
    lines = ['# Third-party dependency notices', '', 'Generated from installed distribution metadata. Original license files are preserved in `third_party_licenses/`. Metadata labels may be incomplete; original license terms govern. The application is distributed as a directory with dynamically linked Qt libraries.', '', '| Distribution | Version | License metadata |', '| --- | --- | --- |']
    for distribution in sorted(importlib.metadata.distributions(), key=lambda item: item.metadata.get('Name', '').lower()):
        name = distribution.metadata.get('Name', 'unknown')
        license_text = distribution.metadata.get('License-Expression') or distribution.metadata.get('License', '')
        if not license_text:
            license_text = '; '.join(value for value in distribution.metadata.get_all('Classifier', []) if value.startswith('License ::')) or 'See original notices'
        license_text = license_text.splitlines()[0][:160].replace('|', '/')
        lines.append(f'| {name} | {distribution.version} | {license_text} |')
        for item in distribution.files or []:
            if any(word in item.name.lower() for word in ('license', 'copying', 'notice')) and item.suffix.lower() in ('', '.txt', '.md', '.rst'):
                source = Path(distribution.locate_file(item))
                if source.is_file() and source.stat().st_size < 2_000_000:
                    destination = notice_dir / name / Path(str(item).replace('..', '_'))
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, destination)
    (root / 'THIRD_PARTY_LICENSES.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
