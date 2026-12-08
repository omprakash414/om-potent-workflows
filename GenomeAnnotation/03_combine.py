from common import *
a=stage_args().parse_args(); d=a.out/'categories'; out=a.out/'profiles'; out.mkdir(exist_ok=True)
rows=read(d/'genomes.tsv'); ids=[r['Genome_ID'] for r in rows]; features=[]; matrices=[]
for c in CATS:
    f=read(d/(c+'.features.tsv')); X=sparse.load_npz(d/(c+'.npz')); assert X.shape==(len(ids),len(f)); features.extend(f); matrices.append(X)
X=sparse.hstack(matrices,format='csr'); assert X.shape[1]>0
save_matrix(out/'genome_counts',X,ids,[f['feature_id'] for f in features],a.dense)
tsv(out/'features.tsv',['feature_id','category','original_id'],((f['feature_id'],f['category'],f['original_id']) for f in features)); shutil.copyfile(d/'genomes.tsv',out/'genomes.tsv')
