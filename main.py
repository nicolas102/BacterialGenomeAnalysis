#!/usr/bin/env python3
import argparse
import os
import sys
import shutil  # 👈 para copiar el genoma ensamblado

# Importar los módulos reales
from modules.qc import QualityControl
from modules.assembly import Assembly
from modules.metrics import Metrics
from modules.taxonomy import Taxonomy
from modules.annotation import run_annotation
from modules.resistome import run_resistome
from modules.virulence import run_virulence
from modules.externalDB import ExternalDB
from modules.report import Report  # 👈 nuevo módulo agregado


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

    os.makedirs(args.outdir, exist_ok=True)
    log_file_path = os.path.join(args.outdir, f"{args.sample}_pipeline.log")

    # ----------------------------
    # Selección de modo de ejecución
    # ----------------------------
    if args.genome:
        # Caso 4: genoma ensamblado → crear carpeta assembly y copiar archivo
        assembly_dir = os.path.join(args.outdir, "assembly")
        os.makedirs(assembly_dir, exist_ok=True)

        target_fasta = os.path.join(assembly_dir, f"{args.sample}.fasta")
        shutil.copy(args.genome, target_fasta)
        assembly_fasta = target_fasta
        print(f"[INFO] Using pre-assembled genome. Copied to: {assembly_fasta}")

    elif args.forward and args.reverse and not args.long_reads:
        qc_runner = QualityControl(args)
        qc_forward, qc_reverse = qc_runner.run(log_file_path)
        assembly_runner = Assembly(args, qc_forward, qc_reverse)
        assembly_fasta = assembly_runner.run(log_file_path)

    elif args.forward and args.reverse and args.long_reads:
        qc_runner = QualityControl(args)
        qc_forward, qc_reverse = qc_runner.run(log_file_path)
        assembly_runner = Assembly(args, qc_forward, qc_reverse)
        assembly_fasta = assembly_runner.run(log_file_path)

    elif args.long_reads and not args.forward and not args.reverse:
        qc_runner = QualityControl(args)
        qc_runner.run(log_file_path)
        assembly_runner = Assembly(args)
        assembly_fasta = assembly_runner.run(log_file_path)

    else:
        print("Error: combinación de entradas inválida.\n"
              "Use uno de:\n"
              "  --forward R1 --reverse R2               (short reads)\n"
              "  --long_reads LONG                       (long reads)\n"
              "  --forward R1 --reverse R2 --long_reads L (hybrid)\n"
              "  --genome FASTA                          (assembled genome)")
        sys.exit(1)

    # ----------------------------
    # Ejecución de los módulos principales
    # ----------------------------
    metrics_runner = Metrics(args, assembly_fasta)
    metrics_runner.run(log_file_path)

    taxonomy_runner = Taxonomy()
    taxonomy_runner.run_fastani(args, log_file_path)

    run_annotation(args)
    run_resistome(args)
    run_virulence(args)

    # ----------------------------
    # Reporte final (nuevo módulo)
    # ----------------------------
    report_runner = Report(args)
    report_runner.run()

    print(f"\n[Pipeline completed] Results available in: {args.outdir}")


if __name__ == "__main__":
    main()

