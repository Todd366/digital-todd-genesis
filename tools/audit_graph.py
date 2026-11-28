"""tools/audit_graph.py -- import graph, reachability from entry points, unresolved imports,
possibly-undefined names. Read-only. Run from repo root: python3 tools/audit_graph.py ."""
import ast, os, sys, builtins, json, collections
ROOT=sys.argv[1] if len(sys.argv)>1 else "."
SKIP=("archive/","patch_","audit_","phase_2","/.git/","__pycache__","web/node_modules")
def pyfiles():
    for d,ds,fs in os.walk(ROOT):
        rel=os.path.relpath(d,ROOT)
        if rel.startswith((".git","archive","logs","data/library")) or "__pycache__" in rel: ds[:]=[]; continue
        for f in fs:
            if f.endswith(".py"):
                p=os.path.join(rel,f) if rel!="." else f
                if p.startswith(("patch_0","audit_","phase_2")): continue
                yield p
files=sorted(pyfiles())
def modname(p):
    m=p[:-3].replace("/",".")
    return m[:-9] if m.endswith(".__init__") else m
mods={modname(p):p for p in files}
def resolve(name):
    parts=name.split(".")
    while parts:
        c=".".join(parts)
        if c in mods: return c
        parts.pop()
    return None
imports=collections.defaultdict(set); unresolved=collections.defaultdict(set); undefined={}; swallow={}; sizes={}
FIRST={m.split(".")[0] for m in mods}
for p in files:
    src=open(os.path.join(ROOT,p),encoding="utf-8",errors="replace").read()
    try: tree=ast.parse(src)
    except SyntaxError as e: unresolved[p].add(f"SYNTAXERROR {e}"); continue
    sizes[p]=src.count("\n")
    defined=set(dir(builtins))|{"__file__","__name__","__doc__"}
    for n in ast.walk(tree):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)): defined.add(n.name)
        if isinstance(n,ast.arg): defined.add(n.arg)
        if isinstance(n,ast.Name) and isinstance(n.ctx,(ast.Store,ast.Del)): defined.add(n.id)
        if isinstance(n,ast.ExceptHandler) and n.name: defined.add(n.name)
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            for a in n.names: defined.add((a.asname or a.name).split(".")[0])
        if isinstance(n,(ast.Global,ast.Nonlocal)): defined.update(n.names)
        if isinstance(n,ast.alias): pass
        if isinstance(n,ast.MatchAs) and n.name: defined.add(n.name)
    und=set()
    for n in ast.walk(tree):
        if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id not in defined: und.add((n.id,n.lineno))
    if und: undefined[p]=sorted(und)[:8]
    sw=0
    for n in ast.walk(tree):
        if isinstance(n,ast.ExceptHandler):
            body=n.body
            if len(body)==1 and isinstance(body[0],(ast.Pass,ast.Continue)): sw+=1
    swallow[p]=sw
    for n in ast.walk(tree):
        names=[]
        if isinstance(n,ast.Import): names=[a.name for a in n.names]
        elif isinstance(n,ast.ImportFrom) and n.module and n.level==0:
            names=[n.module]+[n.module+"."+a.name for a in n.names]
        for nm in names:
            if nm.split(".")[0] in FIRST:
                r=resolve(nm)
                if r: imports[modname(p)].add(r)
                else: unresolved[p].add(nm)
entries=["interfaces.cli.digital_todd","interfaces.web.server","run_digital_todd"]
entries=[e for e in entries if e in mods]
def reach(starts):
    seen=set(); st=list(starts)
    while st:
        m=st.pop()
        if m in seen or m not in mods: continue
        seen.add(m)
        # importing a package/submodule also loads parents
        parts=m.split(".")
        for i in range(1,len(parts)):
            par=".".join(parts[:i])
            if par in mods: st.append(par)
        st.extend(imports.get(m,()))
    return seen
live=reach(entries)
tests={modname(p) for p in files if p.startswith("tests/")}
testreach=reach(tests)-live
orph=[m for m in mods if m not in live and m not in tests and m not in testreach]
out=dict(n_files=len(files),entries=entries,live=len(live),test_only=sorted(testreach),orphans=sorted(orph),
 unresolved={k:sorted(v) for k,v in unresolved.items()},undefined=undefined,
 swallow={k:v for k,v in swallow.items() if v},sizes=dict(sorted(sizes.items(),key=lambda x:-x[1])[:12]))
os.makedirs(os.path.join(ROOT,"logs"),exist_ok=True)
json.dump(out,open(os.path.join(ROOT,"logs","audit_graph.json"),"w"),indent=1)
print("files",len(files),"| live-from-entrypoints",len(live),"| test-only",len(testreach),"| orphans",len(orph))
print("entries",entries)
print("unresolved first-party imports:",{k:v for k,v in out["unresolved"].items()} or "none")
print("possibly-undefined names:",{k:v[:3] for k,v in out["undefined"].items()} or "none")
print("details: logs/audit_graph.json")
