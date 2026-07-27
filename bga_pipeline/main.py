#!/usr/bin/env python3
import argparse
import copy
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import shutil
import sys
from pathlib import Path

from .annotation import run_annotation
from .assembly import Assembly
from .config import load_config
from .externalDB import ExternalDB
from .html_report import generate_batch_dashboard, generate_html_reports, get_input_type
from .metrics import Metrics
from .plasmid import run_plasmid_analysis
from .qc import QualityControl
from .report import generate_report
from .resistome import run_resistome
from .taxonomy import Taxonomy
from .virulence import run_virulence


SAMPLE_COLUMNS = ("sample", "species", "r1", "r2", "ont", "pacbio", "assembly")
SPECIES_CHOICES = ("klebsiella", "pseudomonas", "generic")
EMPTY_VALUES = {"", "-", "na", "n/a", "none", "null"}


def _empty_to_none(value):
    value = (value or "").strip()
    return None if value.lower() in EMPTY_VALUES else value


def _sample_output_name(sample):
    """Reject names that could escape the batch output directory."""
    if (
        not sample
        or sample in {".", ".."}
        or Path(sample).name != sample
        or ":" in sample
    ):
        raise ValueError("sample must be a simple directory name (without path separators)")
    return sample


def read_samples_file(samples_file):
    """Read and validate the TSV/CSV manifest used by --samples-file.

    Input paths are made absolute relative to the manifest, so batch jobs do not
    depend on the directory from which ``bga`` is invoked.
    """
    manifest = Path(samples_file).expanduser().resolve()
    if not manifest.is_file():
        raise ValueError(f"samples file does not exist or is not a file: {manifest}")

    with manifest.open(newline="", encoding="utf-8-sig") as handle:
        first_line = handle.readline()
        if not first_line:
            raise ValueError("samples file is empty")
        delimiter = "\t" if "\t" in first_line else "," if "," in first_line else None
        if delimiter is None:
            raise ValueError("samples file must be tab- or comma-delimited")
        handle.seek(0)
        reader = csv.DictReader(handle, delimiter=delimiter)
        headers = {header.strip().lower() for header in (reader.fieldnames or [])}
        missing = set(SAMPLE_COLUMNS) - headers
        if missing:
            raise ValueError("missing required column(s): " + ", ".join(sorted(missing)))

        records = []
        sample_names = set()
        for line_number, row in enumerate(reader, start=2):
            if not row or not any(_empty_to_none(value) for value in row.values()):
                continue
            normalized = {
                key.strip().lower(): _empty_to_none(value)
                for key, value in row.items() if key is not None
            }
            try:
                sample = _sample_output_name(normalized.get("sample"))
            except ValueError as error:
                raise ValueError(f"line {line_number}: {error}") from error
            if sample in sample_names:
                raise ValueError(f"line {line_number}: duplicate sample name '{sample}'")
            sample_names.add(sample)

            species = normalized.get("species")
            if species not in SPECIES_CHOICES:
                allowed = ", ".join(SPECIES_CHOICES)
                raise ValueError(f"line {line_number}: species must be one of: {allowed}")

            record = {
                "sample": sample,
                "species": species,
                "forward": normalized.get("r1"),
                "reverse": normalized.get("r2"),
                "nanopore": normalized.get("ont"),
                "pacbio": normalized.get("pacbio"),
                "genome": normalized.get("assembly"),
            }
            if bool(record["forward"]) != bool(record["reverse"]):
                raise ValueError(f"line {line_number}: r1 and r2 must be provided together")
            if record["nanopore"] and record["pacbio"]:
                raise ValueError(f"line {line_number}: ONT and PacBio are mutually exclusive")
            if record["genome"] and any(record[key] for key in ("forward", "reverse", "nanopore", "pacbio")):
                raise ValueError(f"line {line_number}: assembly cannot be combined with read inputs")
            if not record["genome"] and not record["forward"] and not record["nanopore"] and not record["pacbio"]:
                raise ValueError(f"line {line_number}: provide reads or an assembly")

            for key in ("forward", "reverse", "nanopore", "pacbio", "genome"):
                if record[key] and not Path(record[key]).is_absolute():
                    record[key] = str(manifest.parent / record[key])
            records.append(record)

    if not records:
        raise ValueError("samples file has no sample rows")
    return records


def read_dashboard_manifest(manifest_file):
    """Read a TSV/CSV manifest containing ``sample`` and ``report_tsv`` columns."""
    manifest = Path(manifest_file).expanduser().resolve()
    if not manifest.is_file():
        raise ValueError(f"dashboard manifest does not exist or is not a file: {manifest}")

    with manifest.open(newline="", encoding="utf-8-sig") as handle:
        first_line = handle.readline()
        if not first_line:
            raise ValueError("dashboard manifest is empty")
        delimiter = "\t" if "\t" in first_line else "," if "," in first_line else None
        if delimiter is None:
            raise ValueError("dashboard manifest must be tab- or comma-delimited")
        handle.seek(0)
        reader = csv.DictReader(handle, delimiter=delimiter)
        headers = {header.strip().lower() for header in (reader.fieldnames or [])}
        missing = {"sample", "report_tsv"} - headers
        if missing:
            raise ValueError("missing required column(s): " + ", ".join(sorted(missing)))

        records = []
        names = set()
        for line_number, row in enumerate(reader, start=2):
            normalized = {
                key.strip().lower(): _empty_to_none(value)
                for key, value in row.items() if key is not None
            }
            if not any(normalized.values()):
                continue
            try:
                sample = _sample_output_name(normalized.get("sample"))
            except ValueError as error:
                raise ValueError(f"line {line_number}: {error}") from error
            if sample in names:
                raise ValueError(f"line {line_number}: duplicate sample name '{sample}'")
            report_tsv = normalized.get("report_tsv")
            if not report_tsv:
                raise ValueError(f"line {line_number}: report_tsv is required")
            report_path = Path(report_tsv)
            if not report_path.is_absolute():
                report_path = manifest.parent / report_path
            report_html = normalized.get("report_html")
            if report_html:
                html_path = Path(report_html)
                if not html_path.is_absolute():
                    html_path = manifest.parent / html_path
                report_html = str(html_path)
            names.add(sample)
            records.append({
                "sample": sample,
                "report_tsv": str(report_path),
                "report_html": report_html,
            })

    if not records:
        raise ValueError("dashboard manifest has no sample rows")
    return records


def build_dashboard_results(manifest_records):
    """Convert existing report paths into the structure used by the dashboard."""
    results = []
    for record in manifest_records:
        report_path = Path(record["report_tsv"])
        report_html = Path(record["report_html"]) if record.get("report_html") else report_path.with_name(
            f"{record['sample']}_report.html"
        )
        results.append({
            "sample": record["sample"],
            "outdir": str(report_path.parent),
            "report_tsv": str(report_path),
            "report_link": report_html.resolve().as_uri() if report_html.is_file() else "",
            "status": "completed" if report_path.is_file() else "failed",
            "error": "" if report_path.is_file() else f"TSV report not found: {report_path}",
            "input_type": "Existing individual report",
        })
    return results


def validate_sample_args(args):
    if not args.sample or not args.outdir or not args.species:
        raise ValueError("--sample, --outdir and --species are required in analysis mode")
    _sample_output_name(args.sample)
    if args.nanopore and args.pacbio:
        raise ValueError("--nanopore and --pacbio are mutually exclusive")
    if bool(args.forward) != bool(args.reverse):
        raise ValueError("--forward and --reverse must be provided together")
    if args.genome and any((args.forward, args.reverse, args.nanopore, args.pacbio)):
        raise ValueError("--genome cannot be combined with read inputs")


def run_sample(args):
    """Run every analysis module for one fully validated sample."""
    validate_sample_args(args)
    os.makedirs(args.outdir, exist_ok=True)
    log_file_path = os.path.join(args.outdir, f"{args.sample}_pipeline.log")
    long_reads = args.nanopore or args.pacbio
    long_reads_type = "nanopore" if args.nanopore else "pacbio" if args.pacbio else None
    args.long_reads = long_reads
    args.long_reads_type = long_reads_type

    if args.genome:
        assembly_dir = os.path.join(args.outdir, "assembly")
        os.makedirs(assembly_dir, exist_ok=True)
        assembly_fasta = os.path.join(assembly_dir, f"{args.sample}.fasta")
        shutil.copy(args.genome, assembly_fasta)
        print(f"[INFO] Using pre-assembled genome. Copied to: {assembly_fasta}")
    elif args.forward and args.reverse:
        qc_forward, qc_reverse = QualityControl(args).run(log_file_path)
        assembly_fasta = Assembly(args, qc_forward, qc_reverse, long_reads_type=long_reads_type).run(log_file_path)
    elif long_reads:
        QualityControl(args).run(log_file_path)
        assembly_fasta = Assembly(args, long_reads_type=long_reads_type).run(log_file_path)
    else:
        raise ValueError("provide paired Illumina reads, ONT, PacBio, hybrid reads, or an assembly")

    Metrics(args, assembly_fasta).run(log_file_path)
    Taxonomy().run_fastani(args, log_file_path)
    if not args.skip_annotation:
        run_annotation(args)
    else:
        print("[Annotation] Module skipped by user (--skip_annotation)")
    run_resistome(args)
    run_virulence(args)

    plasmid_results = None
    if not args.skip_plasmid:
        plasmid_results = run_plasmid_analysis(args, assembly_fasta, log_file_path)
    else:
        print("[Plasmid] Analysis skipped by user (--skip_plasmid)")
    generate_reports(args, plasmid_results)


def generate_reports(args, plasmid_results):
    """Generate the existing TSV/HTML reports and their module-status summary."""
    print("[INFO] Generating summary reports (TSV and HTML)...")
    outdir, sample = args.outdir, args.sample
    module_status = {}
    assembly_dir = os.path.join(outdir, "assembly")
    module_status["Assembly"] = "ok" if os.path.exists(os.path.join(assembly_dir, f"{sample}.fasta")) else "failed" if os.path.exists(assembly_dir) else "skipped"
    checkm_path = os.path.join(outdir, "metrics", "checkm2_output", "quality_report.tsv")
    module_status["Genome Quality (CheckM2)"] = "ok" if os.path.exists(checkm_path) else "failed" if os.path.exists(os.path.join(outdir, "metrics")) else "skipped"
    fastani = os.path.join(outdir, "taxonomy", "fastani_summary.tsv")
    module_status["Taxonomic Assignment"] = "ok" if os.path.exists(fastani) else "failed" if os.path.exists(os.path.join(outdir, "taxonomy")) else "skipped"
    bakta_dir = os.path.join(outdir, "annotation")
    module_status["Genome Annotation"] = "ok" if (os.path.exists(os.path.join(bakta_dir, f"{sample}.gbff")) or os.path.exists(os.path.join(bakta_dir, "bakta_results.tsv"))) else "failed" if os.path.exists(bakta_dir) else "skipped"
    resistome = os.path.join(outdir, "resistome", "resistome_summary.tsv")
    module_status["Resistome Analysis"] = "ok" if os.path.exists(resistome) else "failed" if os.path.exists(os.path.join(outdir, "resistome")) else "skipped"
    virulence_dir = os.path.join(outdir, "virulence")
    virulence_files = (os.path.join(virulence_dir, f"{sample}_virulence_annotated.tsv"), os.path.join(virulence_dir, f"{sample}_virulence_blast.tsv"))
    module_status["Virulence Factors"] = "not_applicable" if args.species == "klebsiella" else "ok" if any(os.path.exists(path) for path in virulence_files) else "failed" if os.path.exists(virulence_dir) else "skipped"
    plasmid_dir = os.path.join(outdir, "plasmids")
    module_status["Plasmid Analysis"] = "skipped" if args.skip_plasmid else "ok" if plasmid_results else "failed" if os.path.exists(plasmid_dir) else "skipped"
    module_status["Sample Overview"] = "ok"

    try:
        generate_report(args)
        tsv_report_path = os.path.join(outdir, f"{sample}_final_report.tsv")
        if os.path.isfile(tsv_report_path):
            generate_html_reports(args, tsv_report_path, module_status)
        else:
            print(f"[Report WARNING] TSV report not found: {tsv_report_path}")
    except Exception as error:
        print(f"[Report WARNING] Could not generate report: {error}")


def run_batch_sample(base_args, record, parent_outdir):
    """Execute one manifest row and return a dashboard-ready result."""
    sample_args = copy.copy(base_args)
    for key, value in record.items():
        setattr(sample_args, key, value)
    sample_args.outdir = str(parent_outdir / record["sample"])
    print(f"[INFO] Starting sample '{sample_args.sample}' in {sample_args.outdir}")
    try:
        run_sample(sample_args)
        return {
            "sample": sample_args.sample,
            "outdir": sample_args.outdir,
            "status": "completed",
            "error": "",
            "input_type": get_input_type(sample_args),
        }
    except Exception as error:
        print(f"[ERROR] Sample '{sample_args.sample}' failed: {error}", file=sys.stderr)
        return {
            "sample": sample_args.sample,
            "outdir": sample_args.outdir,
            "status": "failed",
            "error": str(error),
            "input_type": get_input_type(sample_args),
        }


def build_parser():
    parser = argparse.ArgumentParser(description="Pipeline for bacterial genome analysis")
    parser.add_argument("--install_db", action="store_true", help="Install external databases and exit")
    parser.add_argument("--config", help="Path to a custom config.yaml file")
    parser.add_argument(
        "--samples-file", "--sample-file", dest="samples_file",
        help="Tab- or comma-delimited manifest for multiple samples",
    )
    parser.add_argument(
        "--generate-multi-dashboard", "--generate_multi_dash", dest="dashboard_manifest",
        help="Build a multi-sample dashboard from a sample/report_tsv manifest",
    )
    parser.add_argument(
        "--execution-profile", choices=("laptop", "hpc"), default="laptop",
        help="Multi-sample execution profile: laptop runs one sample at a time; hpc runs up to three",
    )
    parser.add_argument(
        "--max-parallel-samples", type=int, choices=(1, 2, 3),
        help="Override the profile concurrency limit for --samples-file (1, 2, or 3)",
    )
    parser.add_argument("--sample", help="Sample name for a single-sample analysis")
    parser.add_argument("--outdir", help="Output directory (parent directory in --samples-file mode)")
    parser.add_argument("--species", choices=SPECIES_CHOICES, help="Species type")
    parser.add_argument("--forward", help="Illumina forward reads (R1)")
    parser.add_argument("--reverse", help="Illumina reverse reads (R2)")
    parser.add_argument("--nanopore", help="Nanopore long reads (ONT)")
    parser.add_argument("--pacbio", help="PacBio long reads")
    parser.add_argument("--genome", help="Assembled genome in FASTA format")
    parser.add_argument("--skip_annotation", action="store_true", help="Skip genome annotation output (Bakta)")
    parser.add_argument("--skip_plasmid", action="store_true", help="Skip plasmid analysis (MOB-suite)")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.config_data = load_config(args.config)
    if args.install_db:
        if args.samples_file or args.dashboard_manifest:
            parser.error("--install_db cannot be used with multi-sample dashboard options")
        ExternalDB(args.outdir if args.outdir else None, args.config_data).install_all({
            "VFDB.fas": "https://zenodo.org/records/18444077/files/VFDB.fas?download=1",
            "vfdb_metadata.tsv": "https://zenodo.org/records/18444077/files/vfdb_metadata.tsv?download=1",
            "fastani_ref.tar.gz": "https://zenodo.org/records/18444077/files/fastani_ref.tar.gz?download=1",
        })
        print("[INFO] Database installation complete. Exiting.")
        return

    if not args.outdir:
        parser.error("--outdir is required in analysis mode")
    if args.samples_file and args.dashboard_manifest:
        parser.error("--samples-file cannot be used with --generate-multi-dashboard")
    if args.dashboard_manifest:
        conflicting = ("sample", "species", "forward", "reverse", "nanopore", "pacbio", "genome")
        used = [f"--{name}" for name in conflicting if getattr(args, name) is not None]
        if used:
            parser.error("--generate-multi-dashboard cannot be combined with per-sample options: " + ", ".join(used))
        try:
            dashboard_records = read_dashboard_manifest(args.dashboard_manifest)
        except ValueError as error:
            parser.error(f"invalid dashboard manifest: {error}")
        dashboard_path = generate_batch_dashboard(Path(args.outdir), build_dashboard_results(dashboard_records))
        print(f"[INFO] Multi-sample dashboard generated: {dashboard_path}")
        return
    if not args.samples_file:
        try:
            run_sample(args)
        except ValueError as error:
            parser.error(str(error))
        return

    conflicting = ("sample", "species", "forward", "reverse", "nanopore", "pacbio", "genome")
    used = [f"--{name}" for name in conflicting if getattr(args, name) is not None]
    if used:
        parser.error("--samples-file cannot be combined with per-sample options: " + ", ".join(used))
    try:
        records = read_samples_file(args.samples_file)
    except ValueError as error:
        parser.error(f"invalid --samples-file: {error}")

    parent_outdir = Path(args.outdir)
    batch_results = []
    default_workers = 1 if args.execution_profile == "laptop" else 3
    batch_size = args.max_parallel_samples or default_workers
    print(
        f"[INFO] Multi-sample profile: {args.execution_profile}; "
        f"running up to {batch_size} sample(s) concurrently."
    )
    for start in range(0, len(records), batch_size):
        batch = records[start:start + batch_size]
        batch_number = start // batch_size + 1
        print(f"[INFO] Starting batch {batch_number} with {len(batch)} sample(s).")
        with ThreadPoolExecutor(max_workers=len(batch)) as executor:
            futures = [
                executor.submit(run_batch_sample, args, record, parent_outdir)
                for record in batch
            ]
            for future in as_completed(futures):
                batch_results.append(future.result())
        print(f"[INFO] Batch {batch_number} completed.")

    dashboard_path = generate_batch_dashboard(parent_outdir, batch_results)
    print(f"[INFO] Multi-sample dashboard generated: {dashboard_path}")
    failures = [result for result in batch_results if result["status"] == "failed"]

    if failures:
        details = "; ".join(f"{result['sample']}: {result['error']}" for result in failures)
        parser.exit(1, f"[ERROR] {len(failures)} of {len(records)} samples failed: {details}\n")
    print(f"[INFO] Completed {len(records)} samples successfully.")


if __name__ == "__main__":
    main()
