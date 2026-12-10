#!/usr/bin/env python3
"""Feature - code - test traceability harness (standard library only).

    python3 tools/harness.py validate [--strict]     check IDs, mapping and references
    python3 tools/harness.py impact  [--base REF]    changed files -> features -> tests
    python3 tools/harness.py run     [--base REF]    run only the affected tests (or all, when unsure)
    python3 tools/harness.py gate                    full regression before a merge
    python3 tools/harness.py show F-NAV-001          one feature: code, tests
    python3 tools/harness.py where PATH              features that a source file belongs to
    python3 tools/harness.py matrix                  feature x test coverage summary
    python3 tools/harness.py install-hooks           use tools/hooks as the git hooks directory

The single source of truth is docs/traceability/registry.json. Rules and the
reasoning behind them are in docs/TEST_STANDARDS.md and docs/traceability/README.md.
"""
import argparse
import ast
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, 'docs', 'traceability', 'registry.json')
GLOSSARY = os.path.join(ROOT, 'docs', 'traceability', 'glossary.json')
CHECKLIST = os.path.join(ROOT, 'docs', 'FEATURE_CHECKLIST.md')
TEMPLATES = 'bakerydemo/templates/'
TEST_DIR = 'bakerydemo/tests/'


# ---------------------------------------------------------------- loading

def _no_duplicate_keys(pairs):
    seen, out = set(), {}
    for k, v in pairs:
        if k in seen:
            raise ValueError('duplicate key in JSON: %s' % k)
        seen.add(k)
        out[k] = v
    return out


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f, object_pairs_hook=_no_duplicate_keys)


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def git(*args, check=True):
    r = subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git %s failed: %s' % (' '.join(args), r.stderr.strip()))
    return r.stdout


def matches(path, patterns):
    return any(fnmatch.fnmatch(path, p) for p in patterns)


def split_entry(entry):
    path, _, sym = entry.partition('::')
    return path, (sym or None)


# ---------------------------------------------------------------- source scanning

def py_symbols(path):
    """Top-level names defined in a Python file -> (first_line, last_line). None if unparsable."""
    try:
        tree = ast.parse(read(path))
    except (SyntaxError, FileNotFoundError):
        return None
    out = {}
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            out[node.name] = (start, node.end_lineno)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = (node.lineno, node.end_lineno)
    return out


def test_functions():
    """All test functions under the test directory with the markers found in the source (AST only)."""
    found = {}
    base = os.path.join(ROOT, TEST_DIR)
    for name in sorted(os.listdir(base)):
        if not name.startswith('test_') or not name.endswith('.py'):
            continue
        rel = TEST_DIR + name
        module = rel[:-3].replace('/', '.')
        tree = ast.parse(read(rel))
        for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
            for fn in [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]:
                ids, feats = [], []
                for dec in fn.decorator_list:
                    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
                        vals = [a.value for a in dec.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                        if dec.func.id == 'test_id':
                            ids += vals
                        elif dec.func.id == 'covers':
                            feats += vals
                loc = '%s.%s.%s' % (module, cls.name, fn.name)
                found[loc] = {'file': rel, 'ids': ids, 'covers': feats, 'line': fn.lineno}
    return found


def checklist_ids():
    text = read('docs/FEATURE_CHECKLIST.md')
    feats = dict((m.group(1), m.group(2).strip())
                 for m in re.finditer(r'^#### (F-[A-Z]+-\d+) (.+)$', text, re.M))
    tests = set(re.findall(r'\| (T-[A-Z]+-\d+-[A-Z]+-\d+) \|', text))
    return feats, tests


# ---------------------------------------------------------------- validation

def validate(strict=False, quiet=False):
    errors, warns = [], []
    try:
        reg = load_json(REGISTRY)
        gl = load_json(GLOSSARY)
    except (ValueError, OSError) as e:
        return ['cannot read registry/glossary: %s' % e], []
    ffmt, tfmt = re.compile(gl['id_formats']['feature']), re.compile(gl['id_formats']['test'])
    domains, types, statuses = set(gl['domains']), set(gl['test_types']), set(gl['feature_status'])
    features, tests = reg.get('features', {}), reg.get('tests', {})

    # --- features
    for fid, f in features.items():
        m = ffmt.match(fid)
        if not m:
            errors.append('feature id format: %s' % fid)
            continue
        if m.group(1) not in domains:
            errors.append('feature domain not in glossary: %s' % fid)
        if f.get('status') not in statuses:
            errors.append('feature status: %s -> %r' % (fid, f.get('status')))
        if not f.get('name'):
            errors.append('feature without name: %s' % fid)
        if f.get('status') == 'active' and not f.get('code'):
            errors.append('active feature without code mapping: %s' % fid)
        for entry in f.get('code', []):
            path, sym = split_entry(entry)
            if '*' in path:
                if not any(fnmatch.fnmatch(x, path) for x in all_repo_files()):
                    errors.append('%s: code pattern matches no file: %s' % (fid, path))
            elif not os.path.exists(os.path.join(ROOT, path)):
                errors.append('%s: code path does not exist: %s' % (fid, path))
            elif sym:
                syms = py_symbols(path)
                if syms is None or sym not in syms:
                    errors.append('%s: symbol not found: %s' % (fid, entry))
    # --- tests
    code_tests = test_functions()
    locator_to_ids = defaultdict(set)
    for tid, t in tests.items():
        m = tfmt.match(tid)
        if not m:
            errors.append('test id format: %s' % tid)
            continue
        d, n, ty, _ = m.groups()
        if d not in domains:
            errors.append('test domain not in glossary: %s' % tid)
        if ty not in types:
            errors.append('test type not in glossary: %s' % tid)
        if t.get('status') not in statuses:
            errors.append('test status: %s -> %r' % (tid, t.get('status')))
        if 'F-%s-%s' % (d, n) not in features:
            errors.append('%s embeds a feature that does not exist: F-%s-%s' % (tid, d, n))
        if not t.get('features'):
            errors.append('test without feature: %s' % tid)
        for fid in t.get('features', []):
            if fid not in features:
                errors.append('%s -> unknown feature %s' % (tid, fid))
            elif t.get('status') == 'active' and features[fid].get('status') == 'retired':
                warns.append('%s verifies retired feature %s' % (tid, fid))
        loc = t.get('locator')
        if t.get('status') == 'active':
            if loc not in code_tests:
                errors.append('%s: locator not found in code: %s' % (tid, loc))
            else:
                locator_to_ids[loc].add(tid)
    # --- code <-> registry agreement
    for loc, c in code_tests.items():
        reg_ids = locator_to_ids.get(loc, set())
        if not c['ids']:
            errors.append('%s:%d test has no @test_id' % (c['file'], c['line']))
        if not c['covers']:
            errors.append('%s:%d test has no @covers' % (c['file'], c['line']))
        for tid in c['ids']:
            if tid not in tests:
                errors.append('%s: @test_id %s is not in the registry' % (loc, tid))
        if set(c['ids']) != reg_ids and all(i in tests for i in c['ids']):
            errors.append('%s: @test_id %s differs from registry %s' % (loc, sorted(c['ids']), sorted(reg_ids)))
        want = set()
        for tid in c['ids']:
            want |= set(tests.get(tid, {}).get('features', []))
        if want and set(c['covers']) != want:
            errors.append('%s: @covers %s differs from registry features %s' % (loc, sorted(c['covers']), sorted(want)))
    # --- sync with the checklist document
    cl_feats, cl_tests = checklist_ids()
    for fid in sorted(set(cl_feats) - set(features)):
        errors.append('feature in checklist but not in registry: %s' % fid)
    for fid in sorted(set(features) - set(cl_feats)):
        errors.append('feature in registry but not in checklist: %s' % fid)
    for fid in sorted(set(cl_feats) & set(features)):
        if cl_feats[fid] != features[fid].get('name'):
            warns.append('feature name differs between checklist and registry: %s' % fid)
    for tid in sorted(set(tests) - cl_tests):
        errors.append('test id not reserved in checklist: %s' % tid)
    # --- never delete or reuse an ID: every ID that ever existed must still be in the registry
    try:
        commits = git('log', '--format=%H', '--', 'docs/traceability/registry.json').split()
    except RuntimeError:
        commits = []
    ever_f, ever_t = set(), set()
    for h in commits:
        r = subprocess.run(['git', '-C', ROOT, 'show', '%s:docs/traceability/registry.json' % h], capture_output=True, text=True)
        if r.returncode == 0:
            try:
                old = json.loads(r.stdout)
            except ValueError:
                continue
            ever_f |= set(old.get('features', {}))
            ever_t |= set(old.get('tests', {}))
    for fid in sorted(ever_f - set(features)):
        errors.append('feature %s existed before and was deleted (mark it retired instead; ids are never reused)' % fid)
    for tid in sorted(ever_t - set(tests)):
        errors.append('test %s existed before and was deleted (mark it retired instead; ids are never reused)' % tid)
    # --- every source file belongs to a feature, or is explicitly ignored / global
    rules = reg.get('rules', {})
    for path in repo_source_files():
        if path.startswith(TEST_DIR) or matches(path, rules.get('ignore', [])) or matches(path, rules.get('global', [])):
            continue
        if not feature_entries_for_file(reg, path):
            warns.append('source file is not mapped to any feature: %s' % path)
    # --- coverage gaps
    gaps = sorted(f for f, v in features.items() if v.get('status') == 'active'
                  and not any(t.get('status') == 'active' and f in t.get('features', []) for t in tests.values()))
    if gaps:
        (errors if strict else warns).append('active features without any test (%d): %s' % (len(gaps), ', '.join(gaps)))
    if strict:
        errors += ['(strict) ' + w for w in warns if w.startswith('source file is not mapped')]
    if not quiet:
        print('registry: %d features, %d tests, %d test functions in code' % (len(features), len(tests), len(code_tests)))
        for w in warns:
            print('WARN  ' + w)
        for e in errors:
            print('ERROR ' + e)
        print('validate: %d error(s), %d warning(s)' % (len(errors), len(warns)))
    return errors, warns


def all_repo_files():
    """Every file in the repository that is not generated (walk, so untracked new files count too)."""
    out = []
    skip = {'.git', '__pycache__', '.venv', '.venv-312', 'node_modules', 'collect_static', 'media'}
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in skip and not d.startswith('.venv')]
        for f in fn:
            out.append(os.path.relpath(os.path.join(dp, f), ROOT))
    return out


def repo_source_files():
    out = []
    for top in ('bakerydemo',):
        for dp, dn, fn in os.walk(os.path.join(ROOT, top)):
            dn[:] = [d for d in dn if d not in ('__pycache__', 'media', 'collect_static', '.venv', 'node_modules')]
            for f in fn:
                if f.endswith(('.py', '.html', '.css', '.js', '.json', '.txt')):
                    out.append(os.path.relpath(os.path.join(dp, f), ROOT))
    return sorted(out)


def feature_entries_for_file(reg, path):
    hits = []
    for fid, f in reg.get('features', {}).items():
        for entry in f.get('code', []):
            p, sym = split_entry(entry)
            if fnmatch.fnmatch(path, p):
                hits.append((fid, sym))
    return hits


# ---------------------------------------------------------------- dependency graph

TAG_RE = re.compile(r'\{%\s*(\w+)')
FILTER_RE = re.compile(r'\|\s*(\w+)')


def build_graph():
    """dependents[(path, symbol|None)] -> set of nodes that depend on it."""
    files = repo_source_files()
    pyfiles = {p for p in files if p.endswith('.py')}
    modules = {}
    for p in pyfiles:
        mod = p[:-3].replace('/', '.')
        if mod.endswith('.__init__'):
            mod = mod[:-9]
        modules[mod] = p
    dependents = defaultdict(set)

    def add(dep, on):
        dependents[on].add(dep)

    # python -> python
    for p in pyfiles:
        try:
            tree = ast.parse(read(p))
        except SyntaxError:
            continue
        pkg = p[:-3].replace('/', '.').rsplit('.', 1)[0] if '/' in p else ''
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name in modules:
                        add((p, None), (modules[a.name], None))
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ''
                if node.level:
                    parts = pkg.split('.')
                    parts = parts[:len(parts) - (node.level - 1)] if node.level > 1 else parts
                    base = '.'.join(parts + ([node.module] if node.module else []))
                if base in modules:
                    target = modules[base]
                    syms = py_symbols(target) or {}
                    for a in node.names:
                        if a.name != '*' and a.name in syms:
                            add((p, None), (target, a.name))
                        else:
                            add((p, None), (target, None))
                for a in node.names:
                    sub = base + '.' + a.name
                    if sub in modules:
                        add((p, None), (modules[sub], None))
    # templates: extends / include / static / custom tags
    taglibs = {}
    for p in pyfiles:
        if '/templatetags/' in p:
            syms = {}
            try:
                tree = ast.parse(read(p))
            except SyntaxError:
                continue
            for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
                name = fn.name
                for dec in fn.decorator_list:
                    if isinstance(dec, ast.Call):
                        for kw in dec.keywords:
                            if kw.arg == 'name' and isinstance(kw.value, ast.Constant):
                                name = kw.value.value
                if fn.decorator_list:
                    syms[name] = fn.name
            taglibs[os.path.basename(p)[:-3]] = (p, syms)
    all_files = set(files)
    for t in [f for f in files if f.startswith(TEMPLATES) and f.endswith('.html')]:
        text = read(t)
        for m in re.finditer(r'\{%\s*(?:extends|include)\s+["\']([^"\']+)["\']', text):
            target = TEMPLATES + m.group(1)
            if target in all_files:
                add((t, None), (target, None))
        for m in re.finditer(r'\{%\s*static\s+["\']([^"\']+)["\']', text):
            target = 'bakerydemo/static/' + m.group(1)
            if target in all_files:
                add((t, None), (target, None))
        loaded = []
        for m in re.finditer(r'\{%\s*load\s+([^%]+?)\s*%\}', text):
            loaded += [x for x in m.group(1).split() if x != 'from']
        used = set(TAG_RE.findall(text)) | set(FILTER_RE.findall(text))
        for lib in loaded:
            if lib in taglibs:
                path, syms = taglibs[lib]
                for tag, func in syms.items():
                    if tag in used:
                        add((t, None), (path, func))
    return dependents


def closure(changed_nodes, dependents):
    """All nodes that (transitively) depend on the changed nodes, including the changed ones."""
    seen = set(changed_nodes)
    todo = list(changed_nodes)
    while todo:
        path, sym = todo.pop()
        keys = [(path, sym), (path, None)] if sym else [(path, s) for (p, s) in list(dependents) if p == path]
        for k in keys:
            for dep in dependents.get(k, ()):
                if dep not in seen:
                    seen.add(dep)
                    todo.append(dep)
    return seen


# ---------------------------------------------------------------- change detection

def changed_files(base=None, files=None):
    """-> {path: set(line ranges) | None}.  None = the whole file changed (added, deleted, unparsable)."""
    if files:
        return {f: None for f in files}
    ref = base or 'HEAD'
    result = {}
    names = git('diff', '--name-status', ref).splitlines()
    if not base:
        names += ['A\t' + f for f in git('ls-files', '--others', '--exclude-standard').splitlines()]
    for line in names:
        parts = line.split('\t')
        status, path = parts[0], parts[-1]
        if status.startswith('A') or status.startswith('D') or status.startswith('R'):
            result[path] = None
            if status.startswith('R'):
                result[parts[1]] = None
            continue
        diff = git('diff', '-U0', ref, '--', path)
        ranges = set()
        for m in re.finditer(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', diff, re.M):
            start, count = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            ranges.add((start, start + max(count, 1) - 1))
        result[path] = ranges or None
    return result


def changed_nodes_for(path, ranges):
    """Python files get symbol granularity; everything else is a whole-file node."""
    if not path.endswith('.py') or ranges is None:
        return {(path, None)}
    syms = py_symbols(path)
    if syms is None:
        return {(path, None)}
    nodes, covered = set(), set()
    for name, (a, b) in syms.items():
        for (x, y) in ranges:
            if not (y < a or x > b):
                nodes.add((path, name))
                covered.add((x, y))
    if any((x, y) not in covered for (x, y) in ranges):
        nodes.add((path, None))          # module-level change (imports, constants): the whole file
    return nodes or {(path, None)}


def node_hits_entry(node, entry):
    npath, nsym = node
    epath, esym = split_entry(entry)
    return fnmatch.fnmatch(npath, epath) and (esym is None or nsym is None or esym == nsym)


def impact(base=None, files=None):
    reg = load_json(REGISTRY)
    rules = reg.get('rules', {})
    dependents = build_graph()
    changes = changed_files(base, files)
    plan = {'files': {}, 'features': set(), 'tests': set(), 'full': False, 'reasons': [], 'own_test_files': set(), 'harness': False}
    for path, ranges in sorted(changes.items()):
        info = {'decision': None, 'features': []}
        plan['files'][path] = info
        if matches(path, rules.get('harness', [])):
            plan['harness'] = True
            info['decision'] = 'harness file -> harness self-tests'
            continue
        if matches(path, rules.get('ignore', [])):
            info['decision'] = 'ignored (no code behaviour)'
            continue
        if matches(path, rules.get('global', [])):
            info['decision'] = 'global -> full regression'
            plan['full'] = True
            plan['reasons'].append('%s is a global file (settings, URLs, migrations, fixtures, requirements, test base)' % path)
            continue
        if path.startswith(TEST_DIR) and path.endswith('.py'):
            info['decision'] = 'test file -> its own tests'
            plan['own_test_files'].add(path)
            continue
        nodes = closure(changed_nodes_for(path, ranges), dependents)
        feats = sorted({fid for fid, f in reg['features'].items() if f.get('status') == 'active'
                        for entry in f.get('code', []) for n in nodes if node_hits_entry(n, entry)})
        if not feats:
            info['decision'] = 'unresolved -> full regression'
            plan['full'] = True
            plan['reasons'].append('%s is not connected to any feature, so its effect cannot be determined' % path)
            continue
        info['decision'] = 'mapped'
        info['features'] = feats
        plan['features'] |= set(feats)
    code_tests = test_functions()
    for tid, t in reg['tests'].items():
        if t.get('status') == 'active' and set(t.get('features', [])) & plan['features']:
            plan['tests'].add(t['locator'])
    for loc, c in code_tests.items():
        if c['file'] in plan['own_test_files']:
            plan['tests'].add(loc)
    plan['all_tests'] = sorted(code_tests)
    tested = {f for t in reg['tests'].values() if t.get('status') == 'active' for f in t.get('features', [])}
    plan['untested_features'] = sorted(plan['features'] - tested)
    return plan


def print_plan(plan):
    print('changed files: %d' % len(plan['files']))
    for path, info in plan['files'].items():
        feats = (' -> ' + ', '.join(info['features'])) if info['features'] else ''
        print('  %-60s %s%s' % (path, info['decision'], feats))
    for r in plan['reasons']:
        print('  reason: ' + r)
    if plan['untested_features']:
        print('WARNING: affected features without any test (check by hand): ' + ', '.join(plan['untested_features']))
    if plan['harness']:
        print('harness files changed: registry validation and the harness self-tests will run too')
    if plan['full']:
        print('selection: FULL regression (%d tests)' % len(plan['all_tests']))
    elif not plan['tests'] and not plan['files']:
        print('selection: nothing changed')
    else:
        print('selection: %d of %d tests, features: %s' % (len(plan['tests']), len(plan['all_tests']),
                                                           ', '.join(sorted(plan['features'])) or '-'))


# ---------------------------------------------------------------- running

def python_exe():
    for cand in ('.venv-312/bin/python', '.venv/bin/python'):
        p = os.path.join(ROOT, cand)
        if os.path.exists(p):
            return p
    return sys.executable


def run_tests(labels, extra=()):
    cmd = [python_exe(), 'manage.py', 'test'] + list(extra) + (labels or ['bakerydemo.tests'])
    print('$ ' + ' '.join(os.path.relpath(c, ROOT) if c.startswith(ROOT) else c for c in cmd))
    return subprocess.run(cmd, cwd=ROOT).returncode


def cmd_run(args):
    errors, _ = validate(quiet=True)
    if errors:
        print('registry is inconsistent, running the full suite instead:')
        for e in errors[:10]:
            print('  ERROR ' + e)
        return run_tests([])
    plan = impact(args.base, args.files)
    print_plan(plan)
    code = 0
    if plan['harness']:
        r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tools/tests', '-t', '.'], cwd=ROOT).returncode
        code = code or r
    if args.full or plan['full']:
        return code or run_tests([])
    if not plan['tests']:
        print('no Django test is connected to this change: nothing to run.')
        return code
    return code or run_tests(sorted(plan['tests']))


def cmd_gate(args):
    """Final integration: registry valid, full regression, system checks, no pending migrations."""
    steps = []
    errors, _ = validate()
    steps.append(('registry validation', not errors))
    py = python_exe()
    for name, cmd in [
        ('django check', [py, 'manage.py', 'check']),
        ('makemigrations --check', [py, 'manage.py', 'makemigrations', '--check', '--dry-run']),
        ('full regression (deprecations as errors)', [py, '-W', 'error::DeprecationWarning', '-W', 'error::PendingDeprecationWarning',
                                                       'manage.py', 'test', 'bakerydemo.tests']),
        ('harness self-tests', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tools/tests', '-t', '.']),
    ]:
        print('\n== ' + name)
        steps.append((name, subprocess.run(cmd, cwd=ROOT).returncode == 0))
    print('\ngate summary')
    for name, ok in steps:
        print('  %-48s %s' % (name, 'PASS' if ok else 'FAIL'))
    return 0 if all(ok for _, ok in steps) else 1


# ---------------------------------------------------------------- queries

def cmd_show(args):
    reg = load_json(REGISTRY)
    f = reg['features'].get(args.id)
    if not f:
        print('unknown feature: ' + args.id)
        return 1
    print('%s  %s  [%s]' % (args.id, f['name'], f['status']))
    print('code:')
    for c in f['code']:
        print('  ' + c)
    print('tests:')
    for tid, t in sorted(reg['tests'].items()):
        if args.id in t['features']:
            print('  %s  %s  (also: %s)' % (tid, t['locator'].split('.', 2)[-1], ', '.join(x for x in t['features'] if x != args.id) or '-'))
    return 0


def cmd_where(args):
    reg = load_json(REGISTRY)
    path = os.path.relpath(os.path.abspath(args.path), ROOT)
    hits = feature_entries_for_file(reg, path)
    if not hits:
        print('%s is not mapped to any feature' % path)
        return 1
    for fid, sym in sorted(set(hits)):
        print('%s%s  %s' % (fid, ('::' + sym) if sym else '', reg['features'][fid]['name']))
    return 0


def cmd_matrix(args):
    reg = load_json(REGISTRY)
    per = defaultdict(list)
    for tid, t in reg['tests'].items():
        for f in t['features']:
            per[f].append(tid)
    print('%-14s %-8s %-6s %s' % ('feature', 'status', 'tests', 'name'))
    gaps = 0
    for fid, f in sorted(reg['features'].items()):
        n = len(per[fid])
        gaps += (n == 0 and f['status'] == 'active')
        print('%-14s %-8s %-6d %s' % (fid, f['status'], n, f['name']))
    print('\n%d features, %d without tests' % (len(reg['features']), gaps))
    return 0


def cmd_install_hooks(args):
    git('config', 'core.hooksPath', 'tools/hooks')
    for h in os.listdir(os.path.join(ROOT, 'tools', 'hooks')):
        os.chmod(os.path.join(ROOT, 'tools', 'hooks', h), 0o755)
    print('git hooks now come from tools/hooks (pre-push and pre-merge-commit run `harness.py gate`)')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('validate'); p.add_argument('--strict', action='store_true')
    for name in ('impact', 'run'):
        p = sub.add_parser(name)
        p.add_argument('--base', help='compare with this git ref (default: working tree vs HEAD, untracked files included)')
        p.add_argument('--files', nargs='*', help='treat these files as changed instead of reading git')
        p.add_argument('--full', action='store_true', help='run everything regardless of the impact')
    sub.add_parser('gate')
    p = sub.add_parser('show'); p.add_argument('id')
    p = sub.add_parser('where'); p.add_argument('path')
    sub.add_parser('matrix')
    sub.add_parser('install-hooks')
    args = ap.parse_args(argv)
    if args.cmd == 'validate':
        errors, _ = validate(strict=args.strict)
        return 1 if errors else 0
    if args.cmd == 'impact':
        print_plan(impact(args.base, args.files))
        return 0
    return {'run': cmd_run, 'gate': cmd_gate, 'show': cmd_show, 'where': cmd_where,
            'matrix': cmd_matrix, 'install-hooks': cmd_install_hooks}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
