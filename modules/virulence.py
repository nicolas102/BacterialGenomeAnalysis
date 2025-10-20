# modules/virulence.py

import os
import subprocess

def run_virulence(args):
    """
    Ejecuta el análisis de virulencia dependiendo del género tomado desde --species:
    - Klebsiella: Kleborate
    - Pseudomonas / Others: BLAST contra DB local de virulencia
    """
    virulome_dir = os.path.join(args.outdir, args.sample, "virulome")
    os.makedirs(virulome_dir, exist_ok=True)

    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")

    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Virulence] No se encontró el archivo ensamblado: {assembly_fasta}")

    log_file = os.path.join(virulome_dir, "virulome.log")

    # Extraer género desde --species
    genus = args.species.split()[0].lower() if args.species else "unknown"

    # --- Lógica condicional ---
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

        blast_cmd = [
            "blastn",
            "-query", assembly_fasta,
            "-db", "data/db/virulence_db",   # Ruta a la DB local de genes de virulencia
            "-out", blast_out,
            "-evalue", "1e-5",
            "-outfmt", "6 qseqid sseqid pident length evalue bitscore"
        ]

        with open(log_file, "a") as log:
            subprocess.run(blast_cmd, check=True, stdout=log, stderr=log)

        print(f"[Virulence] BLAST virulencia finalizado. Resultados en: {blast_out}")
        return blast_out
