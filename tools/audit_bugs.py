"""tools/audit_bugs.py -- unreachable code, shadowed defs, bare excepts, cwd-relative paths,
print() use. Read-only. Run from repo root: python3 tools/audit_bugs.py"""
import ast, os, re, sys, collections
def live():
    for d,ds,fs in os.walk("."):
        if d.startswith(("./archive","./.git","./data","./logs","./resources","./tests","./scripts","./benchmarks")): ds[:]=[]; continue
        for f in fs:
            if f.endswith(".py") and not f.startswith(("patch_0","audit_","phase_2")): yield os.path.join(d,f)[2:]
unreach=[];dups=[];mutdef=[];bare=[];netto=[];relpath=collections.Counter();prints=collections.Counter()
for p in live():
    s=open(p,encoding="utf-8",errors="replace").read()
    try: t=ast.parse(s)
    except: continue
    for n in ast.walk(t):
        body=getattr(n,"body",None)
        if isinstance(body,list):
            for i,st in enumerate(body[:-1]):
                if isinstance(st,(ast.Return,ast.Raise,ast.Continue,ast.Break)):
                    nxt=body[i+1]; unreach.append((p,nxt.lineno,len(body)-i-1))
                    break
        if isinstance(n,(ast.ClassDef,ast.Module)):
            seen={}
            for st in n.body:
                if isinstance(st,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    if st.name in seen and not any(isinstance(d,ast.Attribute) or (isinstance(d,ast.Name) and d.id in("property","overload")) for d in st.decorator_list): dups.append((p,st.name,seen[st.name],st.lineno))
                    seen[st.name]=st.lineno
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            for dflt in n.args.defaults+n.args.kw_defaults:
                if isinstance(dflt,(ast.List,ast.Dict,ast.Set)): mutdef.append((p,n.name,n.lineno))
        if isinstance(n,ast.ExceptHandler) and n.type is None: bare.append((p,n.lineno))
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in("urlopen","get","post","download","Ticker","history") :
            if not any(k.arg=="timeout" for k in n.keywords) and n.func.attr in("urlopen",): netto.append((p,n.lineno,n.func.attr))
        if isinstance(n,ast.Constant) and isinstance(n.value,str) and re.match(r"^(data|logs|resources|knowledge|config)/",n.value): relpath[p]+=1
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="print": prints[p]+=1
print("UNREACHABLE statements after return/raise:",len(unreach)); [print("  ",x) for x in unreach[:15]]
print("SHADOWED duplicate defs:",len(dups)); [print("  ",x) for x in dups[:10]]
print("MUTABLE default args:",len(mutdef)); [print("  ",x) for x in mutdef[:8]]
print("BARE except:",len(bare)); [print("  ",x) for x in bare[:8]]
print("urlopen without timeout:",netto)
print("CWD-RELATIVE path literals (data/ logs/ resources/ ...):",sum(relpath.values()),"in",len(relpath),"files; top:",relpath.most_common(6))
print("print() calls in live modules (non-interface):",sum(v for k,v in prints.items() if not k.startswith("interfaces")),"top:",[x for x in prints.most_common(6)])
