# modules/virulence.py

import os
import subprocess

def run_virulence(args):
    """
    Ejecuta el análisis de virulencia dependiendo del género tomado desde --species:
    - Si --species klebsiella → este módulo NO se ejecuta (Kleborate ya cubre virulencia en resistome.py).
    - Si --species pseudomonas o generic → ejecuta BLAST contra la base de datos local de virulencia.
    """

    # --- No ejecutar para Klebsiella ---
    if args.species and args.species.lower() == "klebsiella":
        print(f"[Virulence] Análisis omitido: Kleborate ya incluye virulencia para {args.sample}.")
        return None

    # --- Directorio de salida ---
    virulome_dir = os.path.join(args.outdir, "virulome")
    os.makedirs(virulome_dir, exist_ok=True)

    # --- Archivo ensamblado ---
    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Virulence] No se encontró el ensamblado: {assembly_fasta}")

    log_file = os.path.join(virulome_dir, "virulome.log")

    # --- Ruta absoluta a la base de datos de virulencia ---
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    virulence_db = os.path.join(project_root, "data", "db", "virulence_db", "vfdb_core")

    # --- Ejecución de BLAST ---
    print(f"[Virulence] Ejecutando BLAST (DB local de virulencia) para {args.sample}...")
    blast_out = os.path.join(virulome_dir, f"{args.sample}_virulence_blast.tsv")

    blast_cmd = [
        "blastn",
        "-query", assembly_fasta,
        "-db", virulence_db,
        "-out", blast_out,
        "-evalue", "1e-5",
        "-outfmt", "6 qseqid sseqid pident length evalue bitscore"
    ]

    with open(log_file, "a") as log:
        subprocess.run(blast_cmd, check=True, stdout=log, stderr=log)

    print(f"[Virulence] BLAST virulencia finalizado. Resultados en: {blast_out}")
    return blast_out
