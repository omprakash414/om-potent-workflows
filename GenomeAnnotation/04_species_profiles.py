from common import *
a=stage_args().parse_args(); d=a.out/'profiles'; rows=read(d/'genomes.tsv'); f=[r['feature_id'] for r in read(d/'features.tsv')]; X=sparse.load_npz(d/'genome_counts.npz').tocsr(); species=sorted({r['species'] for r in rows}); spidx={s:i for i,s in enumerate(species)}
S=sparse.csr_matrix((np.ones(len(rows),dtype=np.int64),([spidx[r['species']] for r in rows],np.arange(len(rows)))),shape=(len(species),len(rows)))
N=np.asarray(S.sum(axis=1)).ravel(); sums=(S@X).tocsr(); binary=X.copy(); binary.data[:]=1; present=(S@binary).tocsr()
mean=sums.multiply(1.0/N[:,None]).tocsr(); cons=present.multiply(100.0/N[:,None]).tocsr()
save_matrix(d/'species_mean',mean,species,f,a.dense); save_matrix(d/'species_conservation',cons,species,f,a.dense); sparse.save_npz(d/'species_present.npz',present); tsv(d/'species.tsv',['species','genome_count'],zip(species,N))
