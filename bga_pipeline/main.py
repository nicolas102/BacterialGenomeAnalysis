#!/usr/bin/env python3
import argparse
import os
import sys
import shutil

# Importar los módulos reales
from .qc import QualityControl
from .assembly import Assembly
from .metrics import Metrics
from .taxonomy import Taxonomy
from .annotation import run_annotation
from .resistome import run_resistome
from .virulence import run_virulence
from .externalDB import ExternalDB
from .report import generate_report
from .html_report import generate_html_reports
from .plasmid import run_plasmid_analysis
from .config import load_config

def main():
    parser = argparse.ArgumentParser(description="Pipeline for bacterial genome analysis")

    # Flag de instalación de bases de datos
    parser.add_argument("--install_db", action="store_true",
                        help="Install external databases (VFDB, FastANI, Bakta) and exit")
    parser.add_argument("--config", help="Path to a custom config.yaml file")

    # Flags globales
    parser.add_argument("--sample", help="Sample name for the analysis")
    parser.add_argument("--outdir", help="Output directory for results (will be created if not exists)")
    parser.add_argument("--species", choices=["klebsiella", "pseudomonas", "generic"],
                        help="Species type: klebsiella, pseudomonas or generic")

    # Flags de entrada
    parser.add_argument("--forward", help="Illumina forward reads (R1)")
    parser.add_argument("--reverse", help="Illumina reverse reads (R2)")
    parser.add_argument("--nanopore", help="Nanopore long reads (ONT)")
    parser.add_argument("--pacbio", help="PacBio long reads")
    parser.add_argument("--genome", help="Assembled genome in FASTA format (skip QC and Assembly)")

    # Opcionales
    parser.add_argument("--skip_annotation", action="store_true",
                        help="Skip genome annotation output (Bakta)")

    parser.add_argument("--skip_plasmid", action="store_true",
                        help="Skip plasmid analysis (MOB-suite)")


    args = parser.parse_args()
    args.config_data = load_config(args.config)

    # ----------------------------
    # Caso especial: instalación de DBs
    # ----------------------------
    if args.install_db:
        base_dir = args.outdir if args.outdir else None
        ext_db = ExternalDB(base_dir, args.config_data)
        FILES = {
    "VFDB.fas":
        "https://zenodo.org/records/18444077/files/VFDB.fas?download=1",

    "vfdb_metadata.tsv":
        "https://zenodo.org/records/18444077/files/vfdb_metadata.tsv?download=1",

    "fastani_ref.tar.gz":
        "https://zenodo.org/records/18444077/files/fastani_ref.tar.gz?download=1",
}

        ext_db.install_all(FILES)
        print("[INFO] Database installation complete. Exiting.")
        return

    # ----------------------------
    # Validación de parámetros normales
    # ----------------------------
    if not args.sample or not args.outdir or not args.species:
        print("Error: --sample, --outdir y --species son obligatorios en modo análisis.\n"
              "Si quieres instalar las bases de datos, usa: bga_pipeline --install_db --outdir <carpeta>")
        sys.exit(1)

    if args.nanopore and args.pacbio:
        print("Error: --nanopore y --pacbio son mutuamente excluyentes.")
        sys.exit(1)

    os.makedirs(args.outdir, exist_ok=True)
    log_file_path = os.path.join(args.outdir, f"{args.sample}_pipeline.log")

    # ----------------------------
    # Selección de modo de ejecución
    # ----------------------------
    long_reads = args.nanopore or args.pacbio
    long_reads_type = "nanopore" if args.nanopore else "pacbio" if args.pacbio else None
    args.long_reads = long_reads
    args.long_reads_type = long_reads_type

    if args.genome:
        # Caso 4: genoma ensamblado → crear carpeta assembly y copiar archivo
        assembly_dir = os.path.join(args.outdir, "assembly")
        os.makedirs(assembly_dir, exist_ok=True)

        target_fasta = os.path.join(assembly_dir, f"{args.sample}.fasta")
        shutil.copy(args.genome, target_fasta)
        assembly_fasta = target_fasta
        print(f"[INFO] Using pre-assembled genome. Copied to: {assembly_fasta}")

    elif args.forward and args.reverse and not long_reads:
        qc_runner = QualityControl(args)
        qc_forward, qc_reverse = qc_runner.run(log_file_path)
        assembly_runner = Assembly(args, qc_forward, qc_reverse)
        assembly_fasta = assembly_runner.run(log_file_path)

    elif args.forward and args.reverse and long_reads:
        qc_runner = QualityControl(args)
        qc_forward, qc_reverse = qc_runner.run(log_file_path)
        assembly_runner = Assembly(
            args,
            qc_forward,
            qc_reverse,
            long_reads_type=long_reads_type
        )
        assembly_fasta = assembly_runner.run(log_file_path)

    elif long_reads and not args.forward and not args.reverse:
        qc_runner = QualityControl(args)
        qc_runner.run(log_file_path)
        assembly_runner = Assembly(
            args,
            long_reads_type=long_reads_type
        )
        assembly_fasta = assembly_runner.run(log_file_path)

    else:
        print(
            "Error: combinación de entradas inválida.\n"
            "Use uno de:\n"
            "  --forward R1 --reverse R2                    (short reads)\n"
            "  --nanopore ONT-file                       (Nanopore long reads)\n"
            "  --pacbio PacBio-file                          (PacBio long reads)\n"
            "  --forward R1 --reverse R2 --nanopore ONT-file    (hybrid ONT)\n"
            "  --forward R1 --reverse R2 --pacbio PacBio-file       (hybrid PacBio)\n"
            "  --genome FASTA                              (assembled genome)\n"
        )
        sys.exit(1)

    # ----------------------------
    # Ejecución de los módulos principales
    # ----------------------------
    metrics_runner = Metrics(args, assembly_fasta)
    metrics_runner.run(log_file_path)

    taxonomy_runner = Taxonomy()
    taxonomy_runner.run_fastani(args, log_file_path)

    annotation_dir = None
    if not args.skip_annotation:
        annotation_dir = run_annotation(args)
    else:
        print("[Annotation] Module skipped by user (--skip_annotation)")

    run_resistome(args)
    run_virulence(args)

    # ----------------------------
    # Plasmid analysis (MOB-suite)
    # ----------------------------
    plasmid_results = None
    if not args.skip_plasmid:
        plasmid_results = run_plasmid_analysis(args, assembly_fasta, log_file_path)
    else:
        print("[Plasmid] Analysis skipped by user (--skip_plasmid)")

    # ----------------------------
    # Reporte final (TSV + HTML)
    # ----------------------------
    print("[INFO] Generating summary reports (TSV and HTML)...")

    # Ruta del TSV final
    tsv_report_path = os.path.join(args.outdir, f"{args.sample}_final_report.tsv")

    # Detectar automáticamente el estado de cada módulo
    module_status = {}

    # 1. Assembly
    assembly_dir = os.path.join(args.outdir, "assembly")
    if os.path.exists(os.path.join(assembly_dir, f"{args.sample}.fasta")):
        module_status["Assembly"] = "ok"
    elif os.path.exists(assembly_dir):
        module_status["Assembly"] = "failed"
    else:
        module_status["Assembly"] = "skipped"

    # 2. Genome Quality (CheckM2)
    checkm_path = os.path.join(args.outdir, "metrics", "checkm2_output", "quality_report.tsv")
    if os.path.exists(checkm_path):
        module_status["Genome Quality (CheckM2)"] = "ok"
    elif os.path.exists(os.path.join(args.outdir, "metrics")):
        module_status["Genome Quality (CheckM2)"] = "failed"
    else:
        module_status["Genome Quality (CheckM2)"] = "skipped"

    # 3. Taxonomy (FastANI)
    fastani_summary = os.path.join(args.outdir, "taxonomy", "fastani_summary.tsv")
    if os.path.exists(fastani_summary):
        module_status["Taxonomic Assignment"] = "ok"
    elif os.path.exists(os.path.join(args.outdir, "taxonomy")):
        module_status["Taxonomic Assignment"] = "failed"
    else:
        module_status["Taxonomic Assignment"] = "skipped"

    # 4. Annotation (Bakta)
    bakta_dir = os.path.join(args.outdir, "annotation")
    if os.path.exists(os.path.join(bakta_dir, f"{args.sample}.gbff")) or \
       os.path.exists(os.path.join(bakta_dir, "bakta_results.tsv")):
        module_status["Genome Annotation"] = "ok"
    elif os.path.exists(bakta_dir):
        module_status["Genome Annotation"] = "failed"
    else:
        module_status["Genome Annotation"] = "skipped"

    # 5. Resistome
    resistome_summary = os.path.join(args.outdir, "resistome", "resistome_summary.tsv")
    if os.path.exists(resistome_summary):
        module_status["Resistome Analysis"] = "ok"
    elif os.path.exists(os.path.join(args.outdir, "resistome")):
        module_status["Resistome Analysis"] = "failed"
    else:
        module_status["Resistome Analysis"] = "skipped"

    # 6. Virulence
    virulence_dir = os.path.join(args.outdir, "virulence")
    virulence_annotated = os.path.join(virulence_dir, f"{args.sample}_virulence_annotated.tsv")
    virulence_blast = os.path.join(virulence_dir, f"{args.sample}_virulence_blast.tsv")
    if args.species == "klebsiella":
        module_status["Virulence Factors"] = "not_applicable"
    elif os.path.exists(virulence_annotated) or os.path.exists(virulence_blast):
        module_status["Virulence Factors"] = "ok"
    elif os.path.exists(virulence_dir):
        module_status["Virulence Factors"] = "failed"
    else:
        module_status["Virulence Factors"] = "skipped"

    # 7. Plasmid Analysis
    plasmid_dir = os.path.join(args.outdir, "plasmids")
    if args.skip_plasmid:
        module_status["Plasmid Analysis"] = "skipped"
    elif plasmid_results:
        module_status["Plasmid Analysis"] = "ok"
    elif os.path.exists(plasmid_dir):
        module_status["Plasmid Analysis"] = "failed"
    else:
        module_status["Plasmid Analysis"] = "skipped"

    # 8. Sample overview
    module_status["Sample Overview"] = "ok"

    # Generar el TSV
    try:
        generate_report(args)
    except Exception as e:
        print(f"[Report WARNING] No se pudo generar el TSV: {e}")

    # Generar el HTML
    try:
        if not os.path.isfile(tsv_report_path):
            print(f"[Report WARNING] No se encontró el TSV ({tsv_report_path}), se omitirá el reporte HTML.")
        else:
            generate_html_reports(args, tsv_report_path, module_status)
    except Exception as e:
        print(f"[Report WARNING] Error al generar el HTML: {e}")


if __name__ == "__main__":
    main()
