"""Small independent syntax/finite-semantics/ND-subset lab, NOT a general FOL prover."""
import re,itertools
def parse(text):
    tokens=re.findall(r'forall|exists|->|[A-Za-z_][A-Za-z_0-9]*|[~&|().,=]',text)
    if ''.join(tokens)!=re.sub(r'\s+','',text):raise ValueError('unrecognized character')
    i=0
    def take(t=None):
        nonlocal i
        if i>=len(tokens)or(t is not None and tokens[i]!=t):raise ValueError('expected '+str(t))
        x=tokens[i];i+=1;return x
    def term():
        name=take()
        if not re.fullmatch('[a-z][A-Za-z_0-9]*',name):raise ValueError('term symbol')
        if i<len(tokens)and tokens[i]=='(':
            take('(');args=[term()]
            while i<len(tokens)and tokens[i]==',':take(',');args.append(term())
            take(')');return('fun',name,tuple(args))
        return ('var' if re.fullmatch('[xyzuvw][0-9]*',name)else 'const',name)
    def unary():
        if i>=len(tokens):raise ValueError('missing formula')
        if tokens[i]=='~':take();return('not',unary())
        if tokens[i]in ['forall','exists']:
            q=take();v=take()
            if not re.fullmatch('[xyzuvw][0-9]*',v):raise ValueError('quantifier variable')
            take('.');return(q,v,imp())
        if tokens[i]=='(':take();a=imp();take(')');return a
        if tokens[i]=='bot':take();return('bot',)
        if tokens[i][0].isupper():
            name=take();args=[]
            if i<len(tokens)and tokens[i]=='(':
                take();args=[term()]
                while i<len(tokens)and tokens[i]==',':take();args.append(term())
                take(')')
            return('pred',name,tuple(args))
        a=term();take('=');return('eq',a,term())
    def conjunction():
        a=unary()
        while i<len(tokens)and tokens[i]=='&':take();a=('and',a,unary())
        return a
    def disjunction():
        a=conjunction()
        while i<len(tokens)and tokens[i]=='|':take();a=('or',a,conjunction())
        return a
    def imp():
        a=disjunction()
        if i<len(tokens)and tokens[i]=='->':take();return('imp',a,imp())
        return a
    result=imp()
    if i!=len(tokens):raise ValueError('trailing tokens')
    return result
def variables(a):
    if a[0]=='var':return{a[1]}
    if a[0]in ['const','bot']:return set()
    if a[0]=='fun'or a[0]=='pred':return set().union(*(variables(t)for t in a[2]))
    if a[0]in ['forall','exists']:return{a[1]}|variables(a[2])
    return set().union(*(variables(t)for t in a[1:]))
def fv(a):
    if a[0]in ['forall','exists']:return fv(a[2])-{a[1]}
    if a[0]=='var':return{a[1]}
    if a[0]in ['const','bot']:return set()
    if a[0]in ['fun','pred']:return set().union(*(fv(t)for t in a[2]))
    return set().union(*(fv(t)for t in a[1:]))
def bound(a):
    if a[0]in ['forall','exists']:return {a[1]}|bound(a[2])
    if a[0]in ['var','const','bot','pred','fun','eq']:return set()
    return set().union(*(bound(t)for t in a[1:]))
def well_formed(a,signature):
    op=a[0]
    if op in ['var','bot']:return True
    if op=='const':return a[1]in signature.get('constants',[])
    if op in ['fun','pred']:
        table=signature.get('functions'if op=='fun'else'relations',{})
        return table.get(a[1])==len(a[2])and all(well_formed(t,signature)for t in a[2])
    if op in ['forall','exists']:return well_formed(a[2],signature)
    return all(well_formed(t,signature)for t in a[1:])
def constants(a):
    if a[0]=='const':return{a[1]}
    if a[0]in ['var','bot']:return set()
    if a[0]in ['fun','pred']:return set().union(*(constants(t)for t in a[2]))
    if a[0]in ['forall','exists']:return constants(a[2])
    return set().union(*(constants(t)for t in a[1:]))
def substitute(a,x,t):
    op=a[0]
    if op=='var':return t if a[1]==x else a
    if op in ['const','bot']:return a
    if op in ['fun','pred']:return(op,a[1],tuple(substitute(v,x,t)for v in a[2]))
    if op in ['forall','exists']:
        y,b=a[1:]
        if y==x or x not in fv(b):return a
        if y in fv(t):
            used=variables(b)|variables(t)|{x};k=0
            while 'x'+str(k)in used:k+=1
            z='x'+str(k);b=substitute(b,y,('var',z));y=z
        return(op,y,substitute(b,x,t))
    return(op,*(substitute(v,x,t)for v in a[1:]))
def alpha(a,env=()):
    if a[0]=='var':return('bound',env[::-1].index(a[1]))if a[1]in env else a
    if a[0]in ['const','bot']:return a
    if a[0]in ['pred','fun']:return(a[0],a[1],tuple(alpha(t,env)for t in a[2]))
    if a[0]in ['forall','exists']:return(a[0],alpha(a[2],env+(a[1],)))
    return(a[0],*(alpha(t,env)for t in a[1:]))
def satisfies(a,model,assignment=None):
    D=model['domain']
    if not D or len(set(D))!=len(D):raise ValueError('nonempty unique domain required')
    s=assignment or{}
    def term(t):
        if t[0]=='var':v=s[t[1]]
        elif t[0]=='const':v=model['constants'][t[1]]
        else:v=model['functions'][t[1]][tuple(term(x)for x in t[2])]
        if v not in D:raise ValueError('term value outside domain')
        return v
    op=a[0]
    if op=='bot':return False
    if op=='pred':return tuple(term(t)for t in a[2])in model['relations'][a[1]]
    if op=='eq':return term(a[1])==term(a[2])
    if op=='not':return not satisfies(a[1],model,s)
    if op=='and':return satisfies(a[1],model,s)and satisfies(a[2],model,s)
    if op=='or':return satisfies(a[1],model,s)or satisfies(a[2],model,s)
    if op=='imp':return not satisfies(a[1],model,s)or satisfies(a[2],model,s)
    if op in ['forall','exists']:
        vals=(satisfies(a[2],model,{**s,a[1]:v})for v in D)
        return all(vals)if op=='forall'else any(vals)
    raise ValueError('unsupported AST')
def truth_table(a):
    names=set()
    def walk(t):
        if t[0]=='pred'and not t[2]:names.add(t[1]);return
        if t[0]=='bot':return
        if t[0]not in ['not','and','or','imp']:raise ValueError('not a propositional formula')
        for v in t[1:]:walk(v)
    walk(a);names=sorted(names)
    if len(names)>12:raise ValueError('truth-table lab limit12 variables')
    rows=[]
    for bits in itertools.product([False,True],repeat=len(names)):
        v=dict(zip(names,bits));m=dict(domain=[0],relations={n:{()}if val else set()for n,val in v.items()});rows.append((v,satisfies(a,m)))
    return dict(rows=rows,tautology=all(v for _,v in rows),satisfiable=any(v for _,v in rows))
def check_proof(tree,premises=()):
    """Tree subset: no orE/eqE, no proof search; explicit parameter conditions."""
    eq=lambda a,b:alpha(a)==alpha(b)
    def merge(*contexts):
        out={}
        for c in contexts:
            for k,v in c.items():
                if k in out and not eq(v,out[k]):raise ValueError('label formula conflict')
                out[k]=v
        return out
    def go(n,depth=0):
        if depth>80:raise ValueError('proof depth limit')
        a=parse(n['formula']);rule=n['rule'];ps=[go(p,depth+1)for p in n.get('premises',[])];fs=[x[0]for x in ps];ctx=merge(*(x[1]for x in ps))
        def need(condition):
            if not condition:raise ValueError('invalid '+rule)
        if rule=='assume':need(not ps);ctx={n['label']:a}
        elif rule=='andI':need(len(fs)==2 and a[0]=='and'and eq(a[1],fs[0])and eq(a[2],fs[1]))
        elif rule=='andE':need(len(fs)==1 and fs[0][0]=='and'and any(eq(a,v)for v in fs[0][1:]))
        elif rule=='impE':need(len(fs)==2 and fs[0][0]=='imp'and eq(fs[0][1],fs[1])and eq(fs[0][2],a))
        elif rule in ['impI','notI','RAA']:
            need(len(fs)==1);hyp=parse(n['assumption']);label=n['discharge'];need(label not in ctx or eq(ctx[label],hyp));ctx.pop(label,None)
            if rule=='impI':need(a[0]=='imp'and eq(a[1],hyp)and eq(a[2],fs[0]))
            elif rule=='notI':need(a[0]=='not'and eq(a[1],hyp)and fs[0]==('bot',))
            else:need(hyp[0]=='not'and eq(hyp[1],a)and fs[0]==('bot',))
        elif rule=='notE':need(len(fs)==2 and a==('bot',)and fs[1][0]=='not'and eq(fs[0],fs[1][1]))
        elif rule=='botE':need(fs==[('bot',)])
        elif rule=='orI':need(len(fs)==1 and a[0]=='or'and any(eq(fs[0],v)for v in a[1:]))
        elif rule=='forallE':
            need(len(fs)==1 and fs[0][0]=='forall');t=parse(n['term']+'='+n['term'])[1];need(eq(a,substitute(fs[0][2],fs[0][1],t)))
        elif rule=='existsI':
            need(len(fs)==1 and a[0]=='exists');t=parse(n['term']+'='+n['term'])[1];need(eq(fs[0],substitute(a[2],a[1],t)))
        elif rule=='forallI':
            c=n['parameter'];need(len(fs)==1 and a[0]=='forall'and c not in constants(a)and all(c not in constants(h)for h in ctx.values()));need(eq(fs[0],substitute(a[2],a[1],('const',c))))
        elif rule=='existsE':
            c=n['parameter'];label=n['discharge'];need(len(fs)==2 and fs[0][0]=='exists');right=ps[1][1].copy();need(label in right and eq(right[label],substitute(fs[0][2],fs[0][1],('const',c))));right.pop(label);ctx=merge(ps[0][1],right);need(c not in constants(a)and c not in constants(fs[0])and all(c not in constants(h)for h in ctx.values()));need(eq(fs[1],a))
        elif rule=='eqI':need(not fs and a[0]=='eq'and a[1]==a[2])
        else:raise ValueError('unsupported rule '+rule)
        return a,ctx
    try:
        conclusion,ctx=go(tree);allowed=[parse(x)for x in premises]
        if any(not any(eq(v,p)for p in allowed)for v in ctx.values()):raise ValueError('undischarged hypothesis not in premises')
        return dict(valid=True,open_labels=list(ctx),scope='ND subset tree syntax only; not all rules or a trusted proof assistant')
    except (KeyError,ValueError,IndexError,TypeError)as e:return dict(valid=False,error=str(e),scope='ND subset only')
