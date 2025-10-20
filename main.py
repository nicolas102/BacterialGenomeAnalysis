#!/usr/bin/env python3
import argparse
import os
import sys

# Importar los módulos reales
from modules.qc import QualityControl
from modules.assembly import Assembly
from modules.metrics import Metrics
from modules.taxonomy import Taxonomy
from modules.annotation import run_annotation
from modules.resistome import run_resistome
from modules.virulence import run_virulence
from modules.externalDB import ExternalDB


def main():
    parser = argparse.ArgumentParser(description="Pipeline for bacterial genome analysis")

    # Flag de instalación de bases de datos
    parser.add_argument("--install_db", action="store_true",
                        help="Install external databases (VFDB, FastANI, Bakta) and exit")

    # Flags globales
    parser.add_argument("--sample", help="Sample name for the analysis")
    parser.add_argument("--outdir", help="Output directory for results (will be created if not exists)")
    parser.add_argument("--species", choices=["klebsiella", "pseudomonas", "generic"],
                        help="Species type: klebsiella, pseudomonas or generic")

    # Flags de entrada
    parser.add_argument("--forward", help="Illumina forward reads (R1)")
    parser.add_argument("--reverse", help="Illumina reverse reads (R2)")
    parser.add_argument("--long_reads", help="Long reads file (ONT or PacBio)")
    parser.add_argument("--genome", help="Assembled genome in FASTA format (skip QC and Assembly)")

    args = parser.parse_args()

    # ----------------------------
    # Caso especial: instalación de DBs
    # ----------------------------
    if args.install_db:
        base_dir = args.outdir if args.outdir else os.getcwd()
        ext_db = ExternalDB(base_dir)

        # Link Zenodo bundle (VFDB + FastANI + extras)
        bundle_url = "https://zenodo.org/api/records/17363474/files-archive"

        ext_db.install_all(bundle_url)
        print("[INFO] Database installation complete. Exiting.")
        return

    # ----------------------------
    # Validación de parámetros normales
    # ----------------------------
    if not args.sample or not args.outdir or not args.species:
        print("Error: --sample, --outdir y --species son obligatorios en modo análisis.\n"
              "Si quieres instalar las bases de datos, usa: bga_pipeline --install_db --outdir <carpeta>")
        sys.exit(1)

    # Crear carpeta base definida en --outdir
    os.makedirs(args.outdir, exist_ok=True)

    # Archivo de log global
    log_file_path = os.path.join(args.outdir, f"{args.sample}_pipeline.log")

    # Validación de modos de entrada
    if args.genome:
        # Caso 4: Genoma ensamblado → saltar QC y Assembly
        assembly_fasta = args.genome
    elif args.forward and args.reverse and not args.long_reads:
        # Caso 1: short reads
        qc_runner = QualityControl(args)
        qc_forward, qc_reverse = qc_runner.run(log_file_path)
        assembly_runner = Assembly(args, qc_forward, qc_reverse)
        assembly_fasta = assembly_runner.run(log_file_path)
    elif args.forward and args.reverse and args.long_reads:
        # Caso 3: híbrido
        qc_runner = QualityControl(args)
        qc_forward, qc_reverse = qc_runner.run(log_file_path)
        assembly_runner = Assembly(args, qc_forward, qc_reverse)
        assembly_fasta = assembly_runner.run(log_file_path)
    elif args.long_reads and not args.forward and not args.reverse:
        # Caso 2: long reads
        qc_runner = QualityControl(args)
        qc_runner.run(log_file_path)
        assembly_runner = Assembly(args)
        assembly_fasta = assembly_runner.run(log_file_path)
    else:
        print("Error: invalid combination of inputs.\n"
              "Use one of:\n"
              "  --forward R1 --reverse R2               (short reads)\n"
              "  --long_reads LONG                       (long reads)\n"
              "  --forward R1 --reverse R2 --long_reads L (hybrid)\n"
              "  --genome FASTA                          (assembled genome)")
        sys.exit(1)

    # Flujo después de ensamblaje o genoma ensamblado
    # Metrics
    metrics_runner = Metrics(args, assembly_fasta)
    metrics_runner.run(log_file_path)

    # Taxonomy
    taxonomy_runner = Taxonomy()
    taxonomy_runner.run_fastani(args, log_file_path)

    # Annotation
    run_annotation(args)

    # Resistome
    run_resistome(args)

    # Virulence
    run_virulence(args)

    print(f"\n[Pipeline completed] Results available in: {args.outdir}")


if __name__ == "__main__":
    main()

