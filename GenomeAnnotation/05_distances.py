from common import *
from scipy.spatial.distance import cdist
p=stage_args(); p.add_argument('--chunk-size',type=int,default=500); a=p.parse_args(); assert a.chunk_size>0
d=a.out/'profiles'; out=a.out/'distances'; out.mkdir(exist_ok=True); f=[r['feature_id'] for r in read(d/'features.tsv')]; sr=read(d/'species.tsv'); species=[r['species'] for r in sr]; N=np.array([int(r['genome_count']) for r in sr]); present=sparse.load_npz(d/'species_present.npz').tocoo(); keep=np.unique(present.col[present.data*10>9*N[present.row]])
M=sparse.load_npz(d/'species_mean.npz')[:,keep].tocsc(); C=sparse.load_npz(d/'species_conservation.npz')[:,keep].tocsc(); names=[f[j] for j in keep]; tsv(d/'retained_features.tsv',['feature_id'],((v,) for v in names)); save_matrix(d/'mean_fp_subset90',M.tocsr(),species,names,a.dense); save_matrix(d/'conservation_fp_subset90',C.tocsr(),species,names,a.dense)
blocks=[slice(i,min(i+a.chunk_size,len(keep))) for i in range(0,len(keep),a.chunk_size)]; required=8*sum((x.stop-x.start)*(y.stop-y.start) for i,x in enumerate(blocks) for y in blocks[i:])*2
if shutil.disk_usage(out).free<required: fail(f'Insufficient space for distance blocks: need {required} bytes')
log(f'{len(keep)} retained features; distance storage approximately {required/1e9:.2f} GB')
for i,x in enumerate(blocks):
    for j in range(i,len(blocks)):
        y=blocks[j]
        for label,Z in [('mean',M),('conservation',C)]:
            D=cdist(Z[:,x].T.toarray(),Z[:,y].T.toarray(),metric='euclidean')
            if i==j: np.fill_diagonal(D,np.nan)
            np.save(out/f'{label}_{i:05d}_{j:05d}.npy',D)
    log(f'Distance block row {i+1}/{len(blocks)}')
(out/'config.json').write_text(json.dumps({'chunk_size':a.chunk_size,'features':names}))
