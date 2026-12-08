from common import *
p=stage_args(); p.add_argument('--parse-jobs',type=int,default=1); a=p.parse_args()
rows=read(a.out/'manifest.tsv'); ids=[r['Genome_ID'] for r in rows]; paths=[Path(r['annotation']) for r in rows]
d=a.out/'categories'; d.mkdir(exist_ok=True)
features={c:{} for c in CATS}; ix={c:array('q') for c in CATS}; val={c:array('q') for c in CATS}; ptr={c:array('q',[0]) for c in CATS}; qc=[]
with ProcessPoolExecutor(max_workers=a.parse_jobs) as pool:
    for start in range(0,len(paths),max(32,a.parse_jobs*4)):
        for counts,n in pool.map(parse_annotation,paths[start:start+max(32,a.parse_jobs*4)]):
            for (c,v),count in counts.items():
                ix[c].append(features[c].setdefault(v,len(features[c]))); val[c].append(count)
            for c in CATS: ptr[c].append(len(ix[c]))
            qc.append(n)
        log(f'Parsed {len(qc)}/{len(ids)}')
for c in CATS:
    f=features[c]; order=sorted(f); X=sparse.csr_matrix((np.asarray(val[c]),np.asarray(ix[c]),np.asarray(ptr[c])),shape=(len(ids),len(f)),dtype=np.int64)[:,[f[v] for v in order]].tocsr()
    save_matrix(d/c,X,ids,[c+'::'+v for v in order],a.dense)
    tsv(d/(c+'.features.tsv'),['feature_id','category','original_id'],((c+'::'+v,c,v) for v in order))
tsv(d/'genomes.tsv',['Genome_ID','species','annotated_rows'],zip(ids,[r['species'] for r in rows],qc))
