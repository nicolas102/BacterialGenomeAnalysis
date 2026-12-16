# modules/resistome.py

import os
import subprocess
import csv
import tempfile
import shutil
from pathlib import Path
from .config import get_database_path, get_resource, get_env

def get_latest_amrfinder_db(base_path):
    """
    Return the path to the most recent AMRFinderPlus database whose name starts
    with '20'.
    """
    if not os.path.exists(base_path):
        raise FileNotFoundError(
            f"[Resistome] AMRFinder database directory not found: {base_path}"
        )

    candidates = [
        d for d in os.listdir(base_path)
        if d.startswith("20") and os.path.isdir(os.path.join(base_path, d))
    ]

    if not candidates:
        raise FileNotFoundError(
            f"[Resistome] No valid AMRFinder databases found in: {base_path}"
        )

    # Lexicographic ordering works because the format is YYYY-MM-DD.X.
    latest_db = sorted(candidates)[-1]

    return os.path.join(base_path, latest_db)

def run_resistome(args):
    """
    Run resistome analysis according to the --species mode:
    - Klebsiella: Kleborate
    - Pseudomonas: AMRFinderPlus using nucleotide input and -O Pseudomonas_aeruginosa
    - Generic: AMRFinderPlus using nucleotide input without -O
    """

    # Define paths.
    assembly_file = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")

    annotation_fna = os.path.join(args.outdir, "annotation", f"{args.sample}.fna")
    use_annotation = os.path.exists(annotation_fna)

    resistome_dir = os.path.join(args.outdir, "resistome")
    os.makedirs(resistome_dir, exist_ok=True)

    log_file_path = os.path.join(resistome_dir, f"{args.sample}_resistome.log")
    summary_file = os.path.join(resistome_dir, "resistome_summary.tsv")

    # Verify that the assembly and optional annotation exist.
    if not os.path.exists(assembly_file):
        raise FileNotFoundError(f"[Resistome] Assembly file not found: {assembly_file}")

    # Determine the species mode.
    genus = args.species.split()[0].lower() if args.species else "generic"

    # Kleborate does not use AMRFinderPlus. Looking up this database for a
    # Klebsiella run made an otherwise valid Kleborate-only installation fail.
    amr_db_path = None
    amrfinder_threads = None
    if genus != "klebsiella":
        amr_db_root = str(get_database_path(args, "bakta", "amrfinderplus-db"))
        amr_db_path = get_latest_amrfinder_db(amr_db_root)
        amrfinder_threads = str(get_resource(args, "amrfinder_threads", default=8))

    # Initialize execution metadata.
    tool_used = ""
    output_file = ""
    result_status = "Failed"

    # Select the tool according to the species mode.
    with open(log_file_path, "w") as log:
        if genus == "klebsiella":
            print(f"[Resistome] Running Kleborate for {args.sample}...")
            output_file = os.path.join(resistome_dir, "klebsiella_pneumo_complex_output.txt")
            tool_used = "Kleborate"

            cmd = [
                "conda", "run", "-n", get_env(args, "kleborate"), "kleborate",
                "-a", assembly_file,
                "-o", resistome_dir,
                "-p", "kpsc",
                "--trim_headers"
            ]

        elif genus == "pseudomonas":
            print(f"[Resistome] Running AMRFinderPlus (Pseudomonas mode) for {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_amrfinder.txt")
            tool_used = "AMRFinderPlus"

            cmd = [
                "amrfinder",
                "-n", assembly_file,
                "-O", "Pseudomonas_aeruginosa",
                "-o", output_file,
                "--threads", amrfinder_threads,
                "-d", amr_db_path
            ]

            if use_annotation:
                cmd.extend(["-a", "bakta"])

        else:
            print(f"[Resistome] Running AMRFinderPlus (generic mode) for {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_amrfinder.txt")
            tool_used = "AMRFinderPlus"

            cmd = [
                "amrfinder",
                "-n", assembly_file,
                "-o", output_file,
                "--threads", amrfinder_threads,
                "-d", amr_db_path
            ]

            if use_annotation:
                cmd.extend(["-a", "bakta"])

        # Run in a fresh directory for Kleborate; do not read stale results.
        Path(output_file).unlink(missing_ok=True)
        try:
            if genus == "klebsiella":
                with tempfile.TemporaryDirectory(prefix="kleborate_", dir=resistome_dir) as tmp:
                    tool_out = Path(tmp) / "output"
                    cmd[cmd.index("-o") + 1] = str(tool_out)
                    log.write(f"[Resistome] Running command: {cmd!r}\n")
                    log.flush()
                    subprocess.run(cmd, stdout=log, stderr=log, check=True)
                    candidate = tool_out / Path(output_file).name
                    if not candidate.is_file():
                        raise FileNotFoundError(f"Kleborate did not produce {candidate.name}; check species assignment")
                    with candidate.open() as f:
                        reader = csv.DictReader(f, delimiter="\t")
                        row = next(reader, None)
                    if not row or not any(row.get(k) not in (None, "", "NA", "FAIL", "-") for k in ("ST", "resistance_score", "virulence_score")):
                        raise ValueError("Kleborate output lacks usable KpSC typing results")
                    shutil.copytree(tool_out, resistome_dir, dirs_exist_ok=True)
            else:
                log.write(f"[Resistome] Running command: {cmd!r}\n")
                log.flush()
                subprocess.run(cmd, stdout=log, stderr=log, check=True)
                if not Path(output_file).is_file() or not Path(output_file).stat().st_size:
                    raise FileNotFoundError(output_file)
            result_status = "completed"
        except (OSError, ValueError, subprocess.CalledProcessError) as e:
            log.write(f"[Resistome] Error: {e}\n")
            print(f"[Resistome] See {log_file_path} for {tool_used} diagnostics.")
            result_status = "failed"

    with open(summary_file, "w") as summary:
        summary.write("Sample\tTool\tStatus\tResult_File\n")
        summary.write(f"{args.sample}\t{tool_used}\t{result_status}\t{os.path.basename(output_file) if result_status == 'completed' else 'NA'}\n")
    if result_status == "completed":
        return output_file, summary_file
    return None, summary_file
