#!/usr/bin/env python3
import argparse,csv,json,urllib.request,datetime,hashlib,os,tempfile,gzip
from pathlib import Path
from annotation_lookup import PREFIX,key,decode,load,valid
p=argparse.ArgumentParser(); p.add_argument('--out',required=True,type=Path); p.add_argument('--lookup',type=Path); p.add_argument('--fetch',action='store_true'); p.add_argument('--cache',type=Path); p.add_argument('--reference',action='append',default=[],type=Path,help='Additional CSV Shortform,Annotation (category qualified)'); a=p.parse_args()
d=a.out/'profiles'; cache=a.cache or a.out/'annotation_cache'; cache.mkdir(parents=True,exist_ok=True)
with (d/'features.tsv').open() as f: features=list(csv.DictReader(f,delimiter='\t'))
original=load(a.lookup); resolved={k:(v,'original_lookup',str(a.lookup),'','') for k,v in original.items()}; errors={}
for path in a.reference:
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    for k,v in load(path).items(): resolved.setdefault(k,(v,'local_reference',str(path),'',digest))
needed={key(r['category'],r['original_id']) for r in features}
sources={**{c:('https://rest.kegg.jp/list/'+n,'kegg_'+n+'.tsv','kegg') for c,n in [('KEGG_ko','ko'),('KEGG_Module','module'),('KEGG_Reaction','reaction'),('EC','enzyme')]},'eggNOG_OGs':('https://ftp.ncbi.nlm.nih.gov/pub/COG/COG2020/data/cog-20.def.tab','cog.tsv','cog'),'PFAMs':('https://ftp.ebi.ac.uk/pub/databases/Pfam/current_release/Pfam-A.clans.tsv.gz','pfam.tsv.gz','pfam'),'BiGG_Reaction':('https://bigg.ucsd.edu/static/namespace/bigg_models_reactions.txt','bigg.tsv','bigg')}
def records(cat,path,kind):
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'rt',encoding='utf-8-sig',errors='strict') as f:
        for line in f:
            q=line.rstrip('\r\n').split('\t')
            if kind=='pfam' and len(q)>=5 and q[0].startswith('PF'):
                yield q[0],q[4]; yield q[3],q[4]
            elif kind=='cog' and len(q)>=3 and q[0].startswith('COG'): yield q[0],q[2]
            elif kind=='bigg' and len(q)>=3 and q[0]!='bigg_id': yield q[0],q[2]
            elif kind=='kegg' and len(q)>=2: yield q[0],q[1]
for cat,(url,name,kind) in sources.items():
    if not any(k[0]==cat and k not in resolved for k in needed): continue
    path=cache/name; meta=cache/(name+'.json')
    try:
        if not path.exists() and a.fetch:
            tmp=path.with_name('partial.'+name)
            try:
                with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'HROM-functional-profiles/1.0'}),timeout=45) as response, tmp.open('wb') as out:
                    import shutil; shutil.copyfileobj(response,out)
                if not any(True for _ in records(cat,tmp,kind)): raise ValueError('No reference rows')
                os.replace(tmp,path); meta.write_text(json.dumps({'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'url':url}))
            finally:
                if tmp.exists(): tmp.unlink()
        if not path.exists(): continue
        data={}; conflicts=set()
        for i,v in records(cat,path,kind):
            k=key(cat,i)
            if valid(v):
                if k in data and data[k]!=v: conflicts.add(k)
                data[k]=v
        if not data: raise ValueError('No reference rows parsed')
        digest=hashlib.sha256(path.read_bytes()).hexdigest(); date=json.loads(meta.read_text()).get('retrieved_utc','') if meta.exists() else ''
        for k in needed:
            if k[0]==cat and k in data and k not in conflicts: resolved.setdefault(k,(data[k],'database_reference',url,date,digest))
    except Exception as e: errors[cat]=str(e); print(f'WARNING {cat}: {e}',flush=True)
# Preserve all valid original qualified entries, and provide exact pipeline IDs for every observed feature.
def write(path,header,rows,delimiter='\t'):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,delimiter=delimiter); w.writerow(header); w.writerows(rows)
rows=[]
for r in features:
    k=key(r['category'],r['original_id']); val=resolved.get(k,('','unresolved','','','')); rows.append((r['feature_id'],r['category'],r['original_id'],*val))
write(d/'annotation_sources.tsv',['feature_id','category','original_id','Annotation','status','source','retrieved_utc','sha256'],rows)
write(d/'missing_annotations.tsv',['feature_id','category','original_id','reason'],((r[0],r[1],r[2],errors.get(r[1],'No exact reference match or reference unavailable')) for r in rows if not r[3]))
merged={PREFIX[c]+'__'+i:v[0] for (c,i),v in resolved.items()}; merged.update({r[0]:r[3] for r in rows})
write(d/'combined_annotation_updated.csv',['Shortform','Annotation'],sorted(merged.items()),',')
print(f'Annotation coverage: {sum(bool(r[3]) for r in rows)}/{len(rows)}; unresolved {sum(not r[3] for r in rows)}')
