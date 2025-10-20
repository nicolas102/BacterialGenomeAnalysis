# modules/virulence.py

import os
import subprocess

def run_virulence(args):
    """
    Ejecuta el análisis de virulencia dependiendo del género tomado desde --species:
    - Klebsiella: Kleborate
    - Pseudomonas / otros: BLAST contra base de datos local
    Si se usa el flag --klebsiella, este módulo no se ejecuta.
    """

    # --- Comprobación del flag ---
    if getattr(args, "klebsiella", False):
        print(f"[Virulence] Flag --klebsiella activo. Este módulo no se ejecutará para {args.sample}.")
        return None

    # --- Directorios de salida ---
    virulome_dir = os.path.join(args.outdir, "virulome")
    os.makedirs(virulome_dir, exist_ok=True)

    # --- Archivo ensamblado ---
    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Virulence] No se encontró el ensamblado: {assembly_fasta}")

    log_file = os.path.join(virulome_dir, "virulome.log")

    # --- Determinar el género ---
    genus = args.species.split()[0].lower() if args.species else "unknown"

    # --- Ejecución condicional ---
    if genus == "klebsiella":
        print(f"[Virulence] Ejecutando Kleborate (virulencia) para {args.sample}...")
        kleborate_out = os.path.join(virulome_dir, f"{args.sample}_kleborate_virulence.txt")

        kleborate_cmd = [
            "kleborate",
            "-a", assembly_fasta,
            "--output", kleborate_out,
            "--virulence"
        ]

        with open(log_file, "a") as log:
            subprocess.run(kleborate_cmd, check=True, stdout=log, stderr=log)

        print(f"[Virulence] Kleborate (virulencia) finalizado. Resultados en: {kleborate_out}")
        return kleborate_out

    else:
        print(f"[Virulence] Ejecutando BLAST (DB local de virulencia) para {args.sample}...")
        blast_out = os.path.join(virulome_dir, f"{args.sample}_virulence_blast.tsv")

        # Ruta absoluta al DB de virulencia (resuelve la ruta del proyecto)
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        virulence_db = os.path.join(project_root, "data", "db", "virulence_db")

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
