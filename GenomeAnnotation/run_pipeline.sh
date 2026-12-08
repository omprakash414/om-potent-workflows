#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
out=; parse_jobs=1; dense=(); lookup=(); group=0; chunk=500; ann=(); fetch=(); refs=(); cache=()
while (($#)); do
 case "$1" in
 --out) out=$2; ann+=("$1" "$2"); shift 2;;
 --parse-jobs) parse_jobs=$2; ann+=("$1" "$2"); shift 2;;
 --dense) dense=(--dense); shift;;
 --group) group=1; shift;;
 --fetch-annotations) fetch=(--fetch); shift;;
 --annotation-reference) refs+=(--reference "$2"); shift 2;;
 --annotation-cache) cache=(--cache "$2"); shift 2;;
 --lookup) lookup=(--lookup "$2"); shift 2;;
 --chunk-size) chunk=$2; shift 2;;
 --genomes|--mapping|--db|--jobs|--threads|--emapper|--annotations) ann+=("$1" "$2"); shift 2;;
 -h|--help) echo 'Usage: bash run_pipeline.sh --genomes DIR --mapping TSV --out DIR [--db DIR --jobs N --threads N --parse-jobs N --dense --group --chunk-size N --lookup CSV --fetch-annotations --annotation-reference CSV --annotation-cache DIR --annotations DIR]'; exit 0;;
 *) echo "Unknown argument: $1" >&2; exit 2;; esac
done
: "${out:?--out required}"
mkdir -p "$out"; exec 9>"$out/.wrapper.lock"; flock -n 9
for s in 01_annotate; do python3 "$here/$s.py" "${ann[@]}"; done
python3 "$here/02_genome_profiles.py" --out "$out" --parse-jobs "$parse_jobs" "${dense[@]}"
for s in 03_combine 04_species_profiles; do python3 "$here/$s.py" --out "$out" "${dense[@]}"; done
python3 "$here/08_update_functional_annotations.py" --out "$out" "${lookup[@]}" "${fetch[@]}" "${refs[@]}" "${cache[@]}"
if ((group)); then
 python3 "$here/05_distances.py" --out "$out" --chunk-size "$chunk" "${dense[@]}"
 python3 "$here/06_greedy.py" --out "$out" "${dense[@]}"
 python3 "$here/07_group_annotations.py" --out "$out" --lookup "$out/profiles/combined_annotation_updated.csv"
fi
echo "Complete: $out/profiles"
