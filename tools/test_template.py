#!/usr/bin/env python3
"""`mcpp new` from this checkout's default template, then build and run the project.

The checkout stands for the installed package, inside a complete candidate index (its
dependencies may not be published yet)."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path, help='an mcpp-index checkout')
    parser.add_argument('--home', type=Path, help='MCPP_HOME to use; default: a temporary one')
    parser.add_argument('--toolchain', required=True)
    args = parser.parse_args()
    package_table = tomllib.loads((ROOT / 'mcpp.toml').read_text(encoding='utf-8'))['package']
    namespace, name, version = (package_table[k] for k in ('namespace', 'name', 'version'))
    identity = f'{namespace}.{name}'
    with tempfile.TemporaryDirectory(prefix='mwrap-template-') as directory:
        work = Path(directory)
        home = (args.home or work / 'home').resolve()
        subprocess.run([sys.executable, str(args.candidate / 'tools/ci/prepare_builtin_index.py'),
                        '--home', str(home), '--source', str(args.candidate)], check=True)
        package = home / 'registry/data/xpkgs' / f'{namespace}-x-{name}' / version / f'{name}-{version}'
        if package.exists():
            shutil.rmtree(package)
        shutil.copytree(ROOT, package, ignore=shutil.ignore_patterns(
            '.git', 'target', '.mcpp', '.xlings', '__pycache__', 'mcpp.lock', 'compile_commands.json'))
        rows = ','.join(f'{os_}={{["{version}"]={{url="https://example.invalid/candidate.tar.gz",sha256="fixture"}}}}'
                        for os_ in ('linux', 'macosx', 'windows'))
        (home / 'indices/mcpplibs/pkgs/mwrap' / f'{name}.lua').write_text(
            f'package={{spec="1",namespace="{namespace}",name="{name}",description="Template fixture",'
            f'type="package",xpm={{{rows}}}}}\n', encoding='utf-8')
        env = dict(os.environ, MCPP_HOME=str(home))
        project = work / 'quickstart'

        def run(command, cwd):
            print('+', ' '.join(command), flush=True)
            subprocess.run(command, cwd=cwd, env=env, check=True)

        run(['mcpp', 'new', 'quickstart', '--template', f'{identity}@{version}'], work)
        manifest = project / 'mcpp.toml'
        text = manifest.read_text(encoding='utf-8')
        line = f'{identity} = "{version}"'
        assert line in text, 'the template names the package and version it came from'
        manifest.write_text(text.replace(line, f'{identity} = {{ path = "{package.as_posix()}" }}'), encoding='utf-8')
        run(['mcpp', 'build', '--toolchain', args.toolchain, '--strict'], project)
        run(['mcpp', 'run', '--toolchain', args.toolchain], project)


if __name__ == '__main__':
    main()
