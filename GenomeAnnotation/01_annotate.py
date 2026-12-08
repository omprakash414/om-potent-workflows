from common import parse_annotation
import argparse, csv, os, sys, json, shutil, subprocess, tempfile, hashlib, fcntl, re
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from array import array
import numpy as np
from scipy import sparse

CATS=('CAZy','KEGG_Module','KEGG_Reaction','KEGG_ko','EC','eggNOG_OGs','PFAMs','BiGG_Reaction')
p=argparse.ArgumentParser(description='Genome to species functional profiles; no R required.')
p.add_argument('--genomes',required=True,type=Path)
p.add_argument('--out',required=True,type=Path)
p.add_argument('--mapping',type=Path,help='TSV with Genome_ID and species; otherwise filename must be ID__species.fasta')
p.add_argument('--db',type=Path,default=Path(os.environ.get('EGGNOG_DATA_DIR',str(Path.home()/'.local/lib/python3.10/site-packages/data'))))
p.add_argument('--jobs',type=int,default=1)
p.add_argument('--threads',type=int,default=4)
p.add_argument('--parse-jobs',type=int,default=1)
p.add_argument('--emapper',default='emapper.py')
p.add_argument('--annotations',type=Path,help='Use existing ID.annotations.tsv or ID.emapper.annotations files instead of annotating')
p.add_argument('--group',action='store_true',help='Filter >90%% in at least one species and group identical mean profiles')
p.add_argument('--lookup',type=Path,help='Optional CSV with Shortform and Annotation columns')
p.add_argument('--dense',action='store_true',help='Also write potentially very large dense TSV files')
a=p.parse_args()
if min(a.jobs,a.threads,a.parse_jobs)<1: p.error('Worker counts must be positive')
cpus=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count()
if a.jobs*a.threads>cpus or a.parse_jobs>cpus: p.error(f'Worker settings exceed {cpus} available CPUs')
if not a.genomes.is_dir(): p.error('Genome directory not found')
if a.annotations is None and (a.db is None or not a.db.is_dir()): p.error('--db must point to the eggNOG database directory')
if a.annotations is not None and not a.annotations.is_dir(): p.error('Annotation directory not found')
a.out.mkdir(parents=True,exist_ok=True); a.out=a.out.resolve()
lock=open(a.out/'.lock','w'); fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def fail(s): raise RuntimeError(s)
def log(s): print(s,flush=True)
def tsv(path,header,rows):
    with open(path,'w',newline='') as f:
        w=csv.writer(f,delimiter='\t'); w.writerow(header); w.writerows(rows)
def atomic_json(path,obj):
    temp=path.with_suffix('.tmp'); temp.write_text(json.dumps(obj,sort_keys=True,indent=2)); os.replace(temp,path)
def statkey(path):
    st=path.stat(); return [str(path.resolve()),st.st_size,st.st_mtime_ns]
files=sorted(x.resolve() for x in a.genomes.iterdir() if x.is_file() and x.suffix.lower() in ('.fa','.fna','.fasta','.fas'))
if not files: fail('No uncompressed FASTA files found')
ids=[x.stem for x in files]
if len(set(ids))!=len(ids): fail('Duplicate genome IDs (filename stems)')
if any(not re.fullmatch(r'[A-Za-z0-9_.-]+',i) for i in ids): fail('Genome filename stems must use only letters, digits, dot, underscore and hyphen')
if a.mapping:
    with a.mapping.open(newline='') as f:
        r=csv.DictReader(f,delimiter='\t'); mapping={}
        if not {'Genome_ID','species'}<=set(r.fieldnames or []): fail('Mapping needs Genome_ID and species columns')
        for row in r:
            k=row['Genome_ID'].strip(); v=row['species'].strip()
            if not k or not v or k in mapping: fail('Empty or duplicate mapping entry: '+k)
            mapping[k]=v
    missing=set(ids)-mapping.keys()
    if missing: fail('Missing species mappings: '+str(sorted(missing)[:10]))
else:
    if any('__' not in i or not i.rsplit('__',1)[1] for i in ids): fail('Supply --mapping or use ID__species FASTA filenames')
    mapping={i:i.rsplit('__',1)[1].replace('_',' ') for i in ids}
records=list(zip(ids,files)); species=sorted({mapping[i] for i in ids}); spidx={s:i for i,s in enumerate(species)}
annroot=a.out/'annotations'; annroot.mkdir(exist_ok=True)
if a.annotations is None:
    exe=shutil.which(a.emapper)
    if not exe: fail('eggNOG-mapper executable not found')
    version=subprocess.check_output([exe,'--version'],stderr=subprocess.STDOUT,text=True).strip()
    db=a.db.resolve(); dbfiles=[statkey(x) for x in sorted(db.rglob('*')) if x.is_file()]
    if not dbfiles: fail('Database directory is empty')
    config={'version':version,'executable':statkey(Path(exe)), 'database':dbfiles,'flags':['-m','diamond','--itype','genome','--genepred','prodigal']}
    configfile=a.out/'annotation_config.json'
    if configfile.exists() and json.loads(configfile.read_text())!=config: fail('Annotation configuration changed: use a new output directory')
    atomic_json(configfile,config)
    log(version)

def annotate(rec):
    gid,genome=rec; target=annroot/gid; marker=target/'done.json'
    key=statkey(genome); name='result.emapper.annotations'
    if marker.exists() and (target/name).is_file():
        meta=json.loads(marker.read_text())
        if meta.get('input')==key and meta.get('annotation')==statkey(target/name)[1:]: return target/name
    if target.exists(): target.rename(Path(tempfile.mkdtemp(prefix=gid+'.old.',dir=annroot))/'previous')
    tmp=Path(tempfile.mkdtemp(prefix=gid+'.',dir=annroot))
    try:
        with (tmp/'run.log').open('w') as out:
            subprocess.run([exe,'--cpu',str(a.threads),'-m','diamond','--itype','genome','--genepred','prodigal','-i',str(genome),'-o','result','--output_dir',str(tmp),'--data_dir',str(db)],stdout=out,stderr=subprocess.STDOUT,check=True)
        parse_annotation(tmp/name)
        atomic_json(tmp/'done.json',{'input':key,'annotation':statkey(tmp/name)[1:]})
        tmp.rename(target); return target/name
    except BaseException:
        log(f'FAILED {gid}; logs retained in {tmp}'); raise

def existing(gid):
    candidates=[a.annotations/(gid+s) for s in ('.annotations.tsv','.emapper.annotations','.annotations')]
    found=[x for x in candidates if x.is_file()]
    if len(found)!=1: fail(f'Expected exactly one annotation file for {gid}; found {found}')
    return found[0]

log(f'{len(ids)} genomes; {len(species)} species')
if a.annotations:
    paths=[existing(i) for i in ids]
else:
    paths=[]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for j,path in enumerate(pool.map(annotate,records),1):
            paths.append(path)
            if j%100==0 or j==len(ids): log(f'Annotated or resumed {j}/{len(ids)}')


tsv(a.out/"manifest.tsv",["Genome_ID","species","annotation"],((i,mapping[i],str(path.resolve())) for i,path in zip(ids,paths)))
