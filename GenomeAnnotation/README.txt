Activate emapper (Python 3, NumPy, SciPy, eggNOG-mapper 2.1.13, DB 5.0.2, Prodigal 2.6.3, DIAMOND 2.0.15).
Run:
bash run_pipeline.sh --genomes "$HOME/functional_trial" --mapping "$HOME/functional_trial/genome_species.tsv" --out "$HOME/functional_trial/results_modular" --jobs 5 --threads 4 --parse-jobs 5 --group --dense
Default DB: EGGNOG_DATA_DIR if set, otherwise ~/.local/lib/python3.10/site-packages/data. Override --db.
--group runs stages 5-7. --lookup combined_annotation.csv provides Shortform and Annotation columns. --dense exports TSVs; omit on large runs. --chunk-size defaults to 500.
Each stage is independently callable with --help; stages 2-7 use --out and read prior outputs. Use the same --out for stages. Stage 1 can resume validated individual annotation files. Downstream stages recompute; use a fresh output directory for changed settings or input data. Existing external annotations can be used via --annotations DIR (flat ID.annotations.tsv or ID.emapper.annotations or ID.annotations).
Categories/ holds eight sparse count matrices and feature manifests, with shared genomes.tsv. Profiles/ holds combined genome counts, species means, conservation, retained and grouped profiles. Distances/ stores upper triangular 500-feature blocks for both mean and conservation profiles. Greedy uses mean distances only, selects first unassigned feature, groups zero-distance features, and calculates median per group. Feature IDs are category-qualified. No inferred normalization beyond raw counts; original missing intermediate script not available. Group labels depend on column order. Mapping labels must represent intended species-level groups. Singletons can pass conservation threshold. Annotation descriptions blank if no lookup. Real annotation not tested in this modular version; synthetic existing-annotation test passed. Distance stage is quadratic and disk intensive; benchmark before full dataset. No automatic downstream checkpointing; use fresh output for changed inputs. Do not run simultaneous standalone stages in same directory.

ANNOTATION UPDATE (new)
Supply --lookup /path/to/combined_annotation.csv --fetch-annotations to the wrapper.
Stage 08 runs after species profiling, then stage 07 uses its updated lookup after greedy grouping. Without --fetch-annotations the update is offline and uses original lookup, local references and any cached tables. Use --annotation-cache DIR to share reference downloads across runs. Repeat --annotation-reference CSV for additional curated mappings (Shortform,Annotation; category-qualified identifiers). Original valid descriptions take precedence. Blank/No data found/NA placeholders are not accepted as descriptions. Exact identifier matching only; KEGG namespace prefixes are normalized, and Pfam names/accessions are supported via the Pfam reference. No speculative gene-to-reaction mapping. CAZy, arCOG and model-specific BiGG identifiers without exact matches may require local curated references. Reference download failures are nonfatal and reported; current reference releases may differ from eggNOG 5.0.2. Cache files are not refreshed automatically; use a different cache directory for a new snapshot. KEGG access is subject to its academic-use terms.

To update existing results without rerunning annotation, distances or grouping:
python3 08_update_functional_annotations.py --out "$HOME/functional_trial/results_modular" --lookup /path/to/combined_annotation.csv --fetch
python3 07_group_annotations.py --out "$HOME/functional_trial/results_modular" --lookup "$HOME/functional_trial/results_modular/profiles/combined_annotation_updated.csv"

Outputs in profiles/: combined_annotation_updated.csv (valid original qualified entries plus observed IDs), annotation_sources.tsv (per-feature source, retrieval timestamp and reference file SHA256 where available), missing_annotations.tsv (unresolved observed IDs), groups_annotation.tsv (group descriptions, annotated feature counts, missing IDs). groups.tsv remains the original grouping table. Online retrieval not integration-tested; local matching tested. No changes to stages 01–06 or the greedy grouping algorithm.





# creating environment and installing the emapper. and running the script for annotation

conda create -n emapper

pip install eggnog-mapper

getent hosts eggnog5.embl.de

cp "$(which download_eggnog_data.py)" "$(which download_eggnog_data.py).bak"
   
sed -i 's/eggnogdb\.embl\.de/eggnog5.embl.de/g' "$(which download_eggnog_data.py)"

download_eggnog_data.py -y --data_dir .



conda install -c conda-forge -c bioconda prodigal=2.6.3 diamond=2.0.15 numpy scipy -y

emapper-2.1.13
eggNOG database	5.0.2
Prodigal	2.6.3
DIAMOND	2.2.9


bash run_pipeline.sh \
    --genomes "/home/omprakash/functional_trial" \
    --mapping "/home/omprakash/functional_trial/genome_species.tsv" \
    --out "/home/omprakash/functional_trial/results" \
    --jobs 5 \
    --threads 4 \
    --parse-jobs 5 \
    --chunk-size 500 \
    --lookup "/home/omprakash/functional_trial/scripts/combined_annotation.csv" \
    --fetch-annotations \
    --group \
    --dense
	


### If functional profiles are already done then and you just want to re-write the annotation then us this
python3 08_update_functional_annotations.py \
    --out "/home/omprakash/functional_trial/results" \
    --lookup "/home/omprakash/functional_trial/scripts/combined_annotation.csv" \
    --fetch

python3 07_group_annotations.py \
    --out "/home/omprakash/functional_trial/results_modular" \
    --lookup "/home/omprakash/functional_trial/results/profiles/combined_annotation_updated.csv"


