from common import *
from annotation_lookup import load,decode
p=stage_args(); p.add_argument('--lookup',type=Path); a=p.parse_args(); d=a.out/'profiles'; lookup=load(a.lookup)
rows=read(d/'groups.tsv')
def annot(row):
    ids=row['Feature_ids'].split(';'); vals=[lookup.get(decode(v),'') for v in ids]; return (';'.join(dict.fromkeys(v for v in vals if v)),sum(bool(v) for v in vals),';'.join(i for i,v in zip(ids,vals) if not v))
output=[(r['Group'],r['Total_features'],r['Feature_ids'],*annot(r)) for r in rows]
tsv(d/'groups_annotation.tsv',['Group','Total_features','Feature_ids','Annotations','Annotated_features','Missing_feature_ids'],output)
log('Annotated groups: '+str(len(output)))
