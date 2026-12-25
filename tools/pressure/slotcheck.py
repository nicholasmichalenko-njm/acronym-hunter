# methods connected bare to clicked/triggered whose first optional argument would receive the button's False
import ast,os,re,sys
R='/home/user/acronym-hunter'
defs={}
files=[os.path.join(R,'skqt',f) for f in os.listdir(R+'/skqt') if f.endswith('.py')]
for p in files:
    t=ast.parse(open(p).read())
    for c in ast.walk(t):
        if isinstance(c,ast.ClassDef):
            for m in c.body:
                if isinstance(m,ast.FunctionDef):
                    a=m.args; n=[x.arg for x in a.args][1:]
                    defs.setdefault((os.path.basename(p),m.name),[]).append((n,len(a.defaults),a.vararg is not None))
for p in files:
    b=os.path.basename(p); t=ast.parse(open(p).read())
    for c in ast.walk(t):
        if not isinstance(c,ast.Call): continue
        f=c.func; name=f.attr if isinstance(f,ast.Attribute) else getattr(f,'id','')
        if name=='connect' and isinstance(f.value,ast.Attribute) and f.value.attr in('clicked','triggered'): args=c.args
        elif name in('button','primary','tool','link_button','secondary'): args=c.args
        else: continue
        for x in args:
            if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=='self':
                for n,d,v in defs.get((b,x.attr),[]):
                    if n: print(b,c.lineno,name,x.attr,n,'defaults',d)
