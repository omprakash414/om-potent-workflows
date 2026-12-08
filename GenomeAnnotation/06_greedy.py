from common import *
a=stage_args().parse_args(); d=a.out/'profiles'; out=a.out/'distances'; cfg=json.loads((out/'config.json').read_text()); f=[r['feature_id'] for r in read(d/'retained_features.tsv')]; assert f==cfg['features']; n=len(f); b=cfg['chunk_size']; nb=(n+b-1)//b
M=sparse.load_npz(d/'mean_fp_subset90.npz').tocsc(); species=[r['species'] for r in read(d/'species.tsv')]; assigned=np.zeros(n,dtype=bool); groups=[]
# First unassigned feature is the representative, scan its row/column in each chunk.
for k in range(n):
    if assigned[k]: continue
    i,r=divmod(k,b); members=[k]
    for j in range(nb):
        D=np.load(out/f'mean_{min(i,j):05d}_{max(i,j):05d}.npy',mmap_mode='r'); v=D[r,:] if i<=j else D[:,r]; members.extend((j*b+np.flatnonzero(v==0)).tolist())
    members=sorted(set(members)); assert not assigned[members].any(), 'Unexpected overlapping zero-distance groups'; assigned[members]=True; groups.append(members)
names=[f'Group{i+1}' for i in range(len(groups))]
# All members have zero Euclidean distance, so their median equals the representative.
# Calculate the median explicitly, as in the original R script.
cols=[sparse.csr_matrix(np.median(M[:,js].toarray(),axis=1).reshape(-1,1)) for js in groups]; G=sparse.hstack(cols,format='csr') if cols else sparse.csr_matrix((len(species),0))
save_matrix(d/'species_grouped_mean',G,species,names,a.dense); tsv(d/'groups.tsv',['Group','Total_features','Feature_ids'],((g,len(js),';'.join(f[j] for j in js)) for g,js in zip(names,groups))); log(f'{n} retained features; {len(groups)} greedy groups')
