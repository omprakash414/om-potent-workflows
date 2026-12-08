import argparse, csv, os, sys, json, shutil, subprocess, tempfile, fcntl, re
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from array import array
import numpy as np
from scipy import sparse
CATS=('CAZy','KEGG_Module','KEGG_Reaction','KEGG_ko','EC','eggNOG_OGs','PFAMs','BiGG_Reaction')
def fail(s): raise RuntimeError(s)
def log(s): print(s,flush=True)
def tsv(path,header,rows):
    with open(path,'w',newline='') as f:
        w=csv.writer(f,delimiter='\t'); w.writerow(header); w.writerows(rows)
def read(path):
    with open(path,newline='') as f: return list(csv.DictReader(f,delimiter='\t'))
def stage_args():
    p=argparse.ArgumentParser(); p.add_argument('--out',required=True,type=Path); p.add_argument('--dense',action='store_true'); return p
def save_matrix(path,matrix,rows,cols,dense=False):
    sparse.save_npz(path.with_suffix('.npz'),matrix)
    if dense: tsv(path.with_suffix('.tsv'),['ID',*cols],([r,*matrix.getrow(i).toarray().ravel()] for i,r in enumerate(rows)))
def parse_annotation(path):
    counts=Counter(); header=None; n=0
    with open(path,encoding='utf-8') as f:
        for line in f:
            if line.startswith('##') or not line.strip(): continue
            fields=line.rstrip('\r\n').split('\t')
            if line.startswith('#') or (header is None and fields[0] in ('query','query_name')):
                names=[x.lstrip('#') for x in fields]
                if set(CATS)<=set(names): header={c:names.index(c) for c in CATS}; width=len(names)
                continue
            if header is None: fail(f'Missing expected eggNOG header in {path}')
            if len(fields)!=width: fail(f'Malformed annotation row in {path}')
            n+=1
            for cat,j in header.items():
                for value in fields[j].split(','):
                    value=value.strip()
                    if not value or value=='-': continue
                    if cat=='eggNOG_OGs':
                        if not re.search('COG|arCOG',value): continue
                        value=value.split('@',1)[0]
                    counts[(cat,value)]+=1
    if header is None: fail(f'No valid annotation header: {path}')
    return counts,n

