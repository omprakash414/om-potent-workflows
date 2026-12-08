import csv, re
from collections import defaultdict
PREFIX={'CAZy':'cazy','KEGG_Module':'kegg_module','KEGG_Reaction':'kegg_reaction','KEGG_ko':'kegg_ko','EC':'ec','eggNOG_OGs':'cog','PFAMs':'pfam','BiGG_Reaction':'bigg'}
ALIASES={k.lower():k for k in PREFIX}; ALIASES.update({v:k for k,v in PREFIX.items()})
def valid(v):
    return bool(v and v.strip().lower() not in {'','-','na','n/a','nan','none','null','no data found','not available','not found','unknown','no annotation','no annotation found'})
def key(cat,v):
    cat=ALIASES.get(cat.lower(),cat); v=v.strip()
    prefixes={'KEGG_ko':('ko:',),'KEGG_Module':('md:','module:'),'KEGG_Reaction':('rn:',),'EC':('ec:',)}
    for p in prefixes.get(cat,()):
        if v.lower().startswith(p): v=v[len(p):]; break
    return cat,v

def decode(v):
    for sep in ('::','__'):
        if sep in v:
            c,i=v.split(sep,1)
            if c.lower() in ALIASES: return key(c,i)
    return None

def load(path):
    result=defaultdict(set)
    if path:
        with open(path,encoding='utf-8-sig',newline='') as f:
            r=csv.DictReader(f)
            if not {'Shortform','Annotation'}<=set(r.fieldnames or []): raise ValueError('Lookup requires Shortform, Annotation')
            for row in r:
                k=decode(row['Shortform'])
                if k and valid(row['Annotation']): result[k].add(row['Annotation'].strip())
    return {k:'; '.join(sorted(v)) for k,v in result.items()}
