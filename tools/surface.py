#!/usr/bin/env python3
"""The module surface of MySQL Connector/C++, derived from its public headers.

The headers are read as compat.mysql-connector-cpp installs them (the package
directory, found under the mcpp homes or given as MWRAP_CONNECTOR_DIR), by clang
(MWRAP_CLANG, default clang++ on PATH). The four module units under src/ are
written from what it finds; `--check` writes nothing and fails if they differ.

  devapi  every class, template, enumeration, alias, variable, using-declaration
          and function directly in namespace mysqlx, not those of its
          implementation namespaces `internal` and `common`
  xapi    every `mysqlx_*` function, type and enumeration of <mysqlx/xapi.h>,
          with the enumerators
  jdbc    the same as devapi for sql and sql::mysql (not sql::mysql::NativeAPI,
          the connector's binding of libmysqlclient). Functions the headers
          declare `inline static` have internal linkage, which a module cannot
          export: they are declared again, with the same name and signature, in
          mcpplibs::mwrap::mysql_connector_cpp
  macros  the constants the X DevAPI headers define as object-like macros, as
          inline constexpr under their names in ...::macros. What is not a
          constant expression stays a macro (<mwrap/mysql_connector_cpp/macros.hpp>)
"""
import argparse
import glob
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = tomllib.loads((ROOT / 'mcpp.toml').read_text(encoding='utf-8'))
VERSION = MANIFEST['package']['metadata']['mwrap']['upstream-version']
ID = 'mcpplibs.mwrap.mysql_connector_cpp'
NS = 'mcpplibs::mwrap::mysql_connector_cpp'
INCLUDES = ['config', 'gen/pb', 'include/mysqlx', 'cdk/include', 'cdk/parser', 'include', 'include/jdbc',
            'include/jdbc/cppconn']
KEEP = {'CXXRecordDecl', 'ClassTemplateDecl', 'EnumDecl', 'TypedefDecl', 'TypeAliasDecl', 'TypeAliasTemplateDecl',
        'FunctionDecl', 'FunctionTemplateDecl', 'VarDecl', 'UsingDecl'}
HIDDEN = {'internal', 'common', 'NativeAPI'}
NODE = re.compile(r'^([ |]*[|`]-)(\w+Decl) (0x[0-9a-f]+)(.*)$')
QUOTED = re.compile(r"'[^']*'(:'[^']*')?")


def package_dir():
    explicit = os.environ.get('MWRAP_CONNECTOR_DIR')
    if explicit:
        return Path(explicit)
    for home in (os.environ.get('MCPP_HOME'), '~/.mcpp', '~/.xlings'):
        if not home:
            continue
        pattern = f'{os.path.expanduser(home)}/**/compat-x-mysql-connector-cpp/{VERSION}/*/include/mysqlx/xdevapi.h'
        found = sorted(glob.glob(pattern, recursive=True))
        if found:
            return Path(found[0]).parents[2]
    sys.exit('error: compat.mysql-connector-cpp is not installed; build the package first or set MWRAP_CONNECTOR_DIR')


def clang(package, source, *extra):
    command = [os.environ.get('MWRAP_CLANG') or shutil.which('clang++'), '-std=c++23', '-w', '-DSTATIC_CONCPP',
               *[f'-I{package / d}' for d in INCLUDES], *extra]
    with tempfile.TemporaryDirectory() as tmp:
        unit = Path(tmp) / 'probe.cpp'
        unit.write_text(source, encoding='utf-8')
        out = Path(tmp) / 'out.txt'
        with out.open('wb') as stdout:
            result = subprocess.run([*command, str(unit)], stdout=stdout, stderr=subprocess.PIPE)
        return result.returncode, out.read_text(errors='replace'), result.stderr.decode(errors='replace')


def declarations(dump):
    """(namespace path, kind, text of the node, enumerators) of every declaration that
    is a direct member of a namespace or of the translation unit."""
    stack, found, enum = [], [], None
    lines = dump.splitlines()
    # The contexts whose members are namespace members.
    outer = {l.split()[1] for l in lines[:1] if l.startswith('TranslationUnitDecl ')}
    for line in lines:
        m = NODE.match(line)
        if not m:
            continue
        depth, kind, node, rest = len(m.group(1)) // 2, m.group(2), m.group(3), m.group(4)
        if kind in ('NamespaceDecl', 'LinkageSpecDecl'):
            outer.add(node)
        # clang 23 ends a line with the linkage, where the name otherwise is.
        rest = re.sub(r'( [a-z-]+-linkage)+$', '', rest)
        if enum and depth == enum[0] + 1 and kind == 'EnumConstantDecl':
            enum[1].append(QUOTED.sub('', rest).split()[-1])
            continue
        enum = None
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if depth != (stack[-1][0] if stack else 0) + 1:
            continue
        path = tuple(n for _, n in stack if n)
        if kind == 'NamespaceDecl':
            words = [w for w in rest.split() if w not in ('inline', 'nested')]
            stack.append((depth, words[-1]))
        elif kind == 'LinkageSpecDecl':
            stack.append((depth, None))
        elif kind in KEEP:
            # `parent` is printed where a declaration belongs elsewhere than it is
            # written. A class member defined at namespace level is not a member
            # of the namespace; a type first named in a class or a linkage block is.
            parent = re.match(r' parent (0x[0-9a-f]+)', rest)
            if parent and parent.group(1) not in outer:
                continue
            constants = []
            found.append((path, kind, rest, constants))
            if kind == 'EnumDecl':
                enum = (depth, constants)
    return found


def name_of(kind, rest):
    """The declared name, or None for an unnamed declaration."""
    if kind == 'UsingDecl':
        return rest.split()[-1].split('::')[-1]
    if kind == 'FunctionDecl' or kind == 'FunctionTemplateDecl':
        m = re.search(r'\b(operator\s*(\(\)|\[\]|[^\s\w\']+|""\w+))', rest.split(" '")[0])
        if m:
            return m.group(1).replace(' ', '')
    if kind in ('VarDecl', 'FunctionDecl', 'TypedefDecl', 'TypeAliasDecl'):
        words = rest.split(" '")[0].split()
    else:
        words = QUOTED.sub('', rest).split()
        while words and words[-1] == 'definition':
            words.pop()
    last = words[-1] if words else ''
    return last if re.fullmatch(r'[A-Za-z_]\w*', last) and last not in ('class', 'struct', 'union') else None


def is_static(rest):
    return re.search(r"'(\s|:'[^']*')*.*\bstatic\b", rest) is not None


def public(found, top):
    """Names to export per namespace below `top`, the implicit inline ABI namespaces folded."""
    names = {}
    for path, kind, rest, constants in found:
        if not path or path[0] != top or HIDDEN & set(path):
            continue
        visible = '::'.join(p for p in path if not re.fullmatch(r'abi\d+|r\d+', p))
        if kind in ('FunctionDecl', 'VarDecl') and is_static(rest):
            continue  # internal linkage: redeclared()
        name = name_of(kind, rest)
        # A leading underscore marks what a header declares for its own inline functions.
        if name and not name.startswith('_'):
            names.setdefault(visible, set()).add(name)
        if kind == 'EnumDecl' and ' class ' not in f' {rest} ':
            names.setdefault(visible, set()).update(constants)
    return names


def redeclared(found, top):
    """The entities below `top` with internal linkage, declared again for ...::mysql_connector_cpp.
    The functions are not `inline`: an inline function of a module interface may not name a
    function that is local to a translation unit."""
    lines = {}
    for path, kind, rest, _ in found:
        if not path or path[0] != top or HIDDEN & set(path) or kind not in ('FunctionDecl', 'VarDecl') or not is_static(rest):
            continue
        name, namespace = name_of(kind, rest), '::'.join(p for p in path if not re.fullmatch(r'abi\d+|r\d+', p))
        if kind == 'VarDecl':
            if "'const Value'" not in rest:
                sys.exit(f'error: an internal variable this tool cannot declare again: {namespace}::{name}')
            lines[name] = f'inline const ::{namespace}::Value {name}{{}};'
            continue
        m = re.search(r"'([^'(]+?) ?\((.*?)\)'", rest)
        result = m.group(1).strip().replace('MySQL_Driver', f'::{namespace}::MySQL_Driver')
        types = [t.strip() for t in m.group(2).split(',') if t.strip() and t.strip() != 'void']
        declared = ', '.join(f'{t} a{i}' for i, t in enumerate(types))
        passed = ', '.join(f'a{i}' for i in range(len(types)))
        lines[name] = f'{result} {name}({declared}) {{ return ::{namespace}::{name}({passed}); }}'
    if not lines:
        return []
    return ['// Internal linkage in the headers: declared again, forwarding.',
            f'export namespace {NS} {{', *[lines[n] for n in sorted(lines)], '}']


def c_api(found):
    names = set()
    for path, kind, rest, constants in found:
        if path:
            continue
        name = name_of(kind, rest)
        if name and name.startswith('mysqlx_'):
            names.add(name)
        if kind == 'EnumDecl' and any(c.startswith('MYSQLX_') for c in constants):
            names.update(constants)
    return names


def macros(package):
    """The object-like macros of the X DevAPI headers that are constant expressions."""
    source = '#include <mysqlx/xdevapi.h>\n#include <mysqlx/xapi.h>\n'
    code, out, err = clang(package, source, '-E', '-dD')
    if code:
        sys.exit('error: preprocessing failed\n' + err[-3000:])
    public_dir = os.path.realpath(package / 'include' / 'mysqlx')
    current, names = '', []
    for line in out.splitlines():
        marker = re.match(r'^# \d+ "(.*)"', line)
        if marker:
            current = os.path.realpath(marker.group(1))
            continue
        m = re.match(r'^#define ([A-Z][A-Z0-9_]*) (.+)$', line)
        if m and current.startswith(public_dir) and not m.group(2).startswith(('{', '__')):
            names.append(m.group(1))
    names = sorted(set(names))
    # The compiler decides: drop what it cannot make a constant of.
    while names:
        test = source + ''.join(f'constexpr auto mwrap_value_{n} = {n};\n' for n in names)
        code, _, err = clang(package, test, '-fsyntax-only', '-ferror-limit=0')
        if not code:
            break
        lines = test.splitlines()
        bad = {re.match(r'constexpr auto mwrap_value_(\w+)', lines[int(n) - 1]).group(1)
               for n in re.findall(r'probe\.cpp:(\d+):\d+: error', err) if lines[int(n) - 1].startswith('constexpr')}
        if not bad:
            sys.exit('error: the macro probe fails outside its own lines\n' + err[-3000:])
        names = [n for n in names if n not in bad]
    return names


def block(namespace, names, qualifier):
    lines = [f'export namespace {namespace} {{']
    lines += [f'using {qualifier}::{n};' for n in sorted(names)]
    return lines + ['}', '']


HEADER = '// Generated by tools/surface.py from the headers of compat.mysql-connector-cpp ' + VERSION + '.'


def unit(module, includes, body):
    return '\n'.join([HEADER, 'module;', '#ifndef STATIC_CONCPP', '#define STATIC_CONCPP', '#endif',
                      *[f'#include <{h}>' for h in includes], '', f'export module {ID}.{module};', '', *body]).rstrip() + '\n'


def render(package):
    units = {}
    code, dump, err = clang(package, '#include <mysqlx/xdevapi.h>\n', '-fsyntax-only', '-Xclang', '-ast-dump')
    if code:
        sys.exit('error: the X DevAPI headers do not compile\n' + err[-3000:])
    found = declarations(dump)
    body = []
    for namespace, names in sorted(public(found, 'mysqlx').items()):
        body += block(namespace, names, '::' + namespace)
    units['devapi'] = unit('devapi', ['mysqlx/xdevapi.h'], body + redeclared(found, 'mysqlx'))

    code, dump, err = clang(package, '#include <mysqlx/xapi.h>\n', '-fsyntax-only', '-Xclang', '-ast-dump')
    if code:
        sys.exit('error: xapi.h does not compile\n' + err[-3000:])
    names = c_api(declarations(dump))
    units['xapi'] = unit('xapi', ['mysqlx/xapi.h'],
                         ['export {'] + [f'using ::{n};' for n in sorted(names)] + ['}'])

    code, dump, err = clang(package, '#include <mysql/jdbc.h>\n', '-fsyntax-only', '-Xclang', '-ast-dump')
    if code:
        sys.exit('error: the JDBC headers do not compile\n' + err[-3000:])
    found = declarations(dump)
    body = []
    for namespace, names in sorted(public(found, 'sql').items()):
        body += block(namespace, names, '::' + namespace)
    units['jdbc'] = unit('jdbc', ['mysql/jdbc.h'], body + redeclared(found, 'sql'))

    names = macros(package)
    body = []
    for n in names:
        body += [f'constexpr auto mwrap_value_{n} = {n};', f'#undef {n}']
    body = body + [f'export namespace {NS}::macros {{'] + [f'inline constexpr auto {n} = mwrap_value_{n};' for n in names] + ['}']
    units['macros'] = '\n'.join([HEADER, 'module;', '#ifndef STATIC_CONCPP', '#define STATIC_CONCPP', '#endif',
                                 '#include <mysqlx/xdevapi.h>', '#include <mysqlx/xapi.h>', '',
                                 f'export module {ID}.macros;', '', *body]) + '\n'
    return units


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='fail if src/ differs from what the headers give')
    args = parser.parse_args()
    stale = []
    for name, text in render(package_dir()).items():
        path = ROOT / 'src' / f'{name}.cppm'
        if args.check:
            if not path.is_file() or path.read_text(encoding='utf-8') != text:
                stale.append(path.name)
        else:
            path.write_text(text, encoding='utf-8', newline='\n')
        print(f'{name}: {sum(1 for l in text.splitlines() if l.startswith(("using ", "inline ")) or " { return " in l)} exports')
    if stale:
        sys.exit('error: out of date, run tools/surface.py: ' + ', '.join(stale))


if __name__ == '__main__':
    main()
