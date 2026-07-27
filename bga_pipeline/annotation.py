# modules/annotation.py

import os
import subprocess
from .config import get_database_path, get_env, get_resource

def run_annotation(args):
    """
    Ejecuta Bakta para la anotación del genoma ensamblado.
    """

    # Use the sample output directory directly.
    annotation_dir = os.path.join(args.outdir, "annotation")
    os.makedirs(annotation_dir, exist_ok=True)

    # Reuse an existing annotation when available.
    expected_fna = os.path.join(annotation_dir, f"{args.sample}.fna")
    if os.path.exists(expected_fna):
        print(f"[Annotation] Existing annotation found for {args.sample}, skipping Bakta execution.")
        return annotation_dir

    # Standardized assembly path (without a scaffolds suffix).
    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    log_file = os.path.join(annotation_dir, "bakta.log")

    bakta_db = str(get_database_path(args, "bakta", "db-light"))
    bakta_env = get_env(args, "bakta")
    bakta_threads = str(get_resource(args, "bakta_threads", default=6))

    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Annotation] No se encontró el archivo ensamblado: {assembly_fasta}")

    bakta_cmd = ["conda", "run", "-n", bakta_env,
        "bakta",
        "--db", bakta_db,
        "--threads", bakta_threads,
        "--output", annotation_dir,
        "--prefix", args.sample,
        "--force", assembly_fasta
    ]

    print(f"[Annotation] Running Bakta for {args.sample}...")
    with open(log_file, "a") as log:
        subprocess.run(bakta_cmd, check=True, stdout=log, stderr=log)

    print(f"[Annotation] Bakta finalizó. Resultados en: {annotation_dir}")
    return annotation_dir
