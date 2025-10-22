# modules/annotation.py

import os
import subprocess

def run_annotation(args):
    """
    Ejecuta Bakta para la anotación del genoma ensamblado.
    """
    # 🔧 Ruta corregida (ya no duplica la carpeta del sample)
    annotation_dir = os.path.join(args.outdir, "annotation")
    os.makedirs(annotation_dir, exist_ok=True)

    # Ensamblado estandarizado (sin sufijo _scaffolds)
    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    log_file = os.path.join(annotation_dir, "bakta.log")

    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Annotation] No se encontró el archivo ensamblado: {assembly_fasta}")

    bakta_cmd = [
        "bakta",
        "--db", "data/db/bakta/db-light",
        "--threads", "6",
        "--output", annotation_dir,
        "--prefix", args.sample,
        "--skip-crispr", "--skip-plot",
        "--skip-cds",
        "--skip-sorf",
        "--force", assembly_fasta
    ]

    print(f"[Annotation] Running Bakta for {args.sample}...")
    with open(log_file, "a") as log:
        subprocess.run(bakta_cmd, check=True, stdout=log, stderr=log)

    print(f"[Annotation] Bakta finalizó. Resultados en: {annotation_dir}")
    return annotation_dir
