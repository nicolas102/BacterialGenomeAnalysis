import os
import subprocess
from pathlib import Path
from .config import get_database_path, get_env, get_resource

def generate_fastani_id_file(args):
    fastani_dir = get_database_path(args, "fastani_db", "DB_to_fastANI")
    id_file = Path(args.outdir) / "taxonomy" / "DB.id.txt"

    fasta_files = sorted(f for f in fastani_dir.glob("*.fasta") if f.is_file() and not f.name.startswith("."))

    if not fasta_files:
        raise FileNotFoundError(
            f"No FASTA files found in {fastani_dir}"
        )

    with open(id_file, "w") as f:
        for fasta in fasta_files:
            f.write(str(fasta.resolve()) + "\n")

    return str(id_file)

class Taxonomy:
    def __init__(self):
        pass

    def run_fastani(self, args, log_file_path):
        """
        Run FastANI for taxonomic assignment against a local database.
        Save the results and generate a summary with the best hit and mean ANI.
        Run MLST as well when --species is pseudomonas or generic.
        """

        # Define paths.
        assembly_file = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
        taxonomy_dir = os.path.join(args.outdir, "taxonomy")
        os.makedirs(taxonomy_dir, exist_ok=True)

        # Define output files.
        ref_list = generate_fastani_id_file(args)
        fastani_output = os.path.join(taxonomy_dir, "fastani_results.txt")
        summary_output = os.path.join(taxonomy_dir, "fastani_summary.tsv")
        fastani_threads = str(get_resource(args, "fastani_threads", default=8))

        for stale in (fastani_output, summary_output, os.path.join(taxonomy_dir, "mlst_full.tsv"), os.path.join(taxonomy_dir, "mlst_summary.tsv")):
            Path(stale).unlink(missing_ok=True)

        # Build the FastANI command.
        cmd_fastani = [
            "fastANI",
            "-q", assembly_file,
            "--rl", ref_list,
            "-o", fastani_output,
            "-t", fastani_threads
        ]

        with open(log_file_path, "a") as log_file:
            log_file.write(f"\n[FastANI] Running command: {' '.join(cmd_fastani)}\n")
            try:
                subprocess.run(cmd_fastani, stdout=log_file, stderr=log_file, check=True)
            except subprocess.CalledProcessError as e:
                log_file.write(f"[FastANI] Error: {e}\n")
                print(f"[Error] FastANI failed. Check log file: {log_file_path}")
                return None, None, None

        # Process FastANI results.
        best_hit = None
        best_identity = -1.0
        total_identity = 0.0
        count = 0

        if not os.path.exists(fastani_output) or os.stat(fastani_output).st_size == 0:
            print("[Taxonomy] No FastANI results found. Skipping summary.")
            with open(summary_output, "w") as outfile:
                outfile.write("Best_Hit\tANI_Best\tANI_Average\tTotal_Hits\n")
                outfile.write("NA\t0.00\t0.00\t0\n")
        else:
            with open(fastani_output, "r") as infile:
                for line in infile:
                    parts = line.strip().split("\t")
                    if len(parts) >= 3:
                        ref_file = parts[1]
                        identity = float(parts[2])
                        total_identity += identity
                        count += 1
                        if identity > best_identity:
                            best_identity = identity
                            best_hit = os.path.basename(ref_file).replace(".fasta", "")

            avg_identity = total_identity / count if count > 0 else 0
            with open(summary_output, "w") as outfile:
                outfile.write("Best_Hit\tANI_Best\tANI_Average\tTotal_Hits\n")
                outfile.write(f"{best_hit}\t{best_identity:.2f}\t{avg_identity:.2f}\t{count}\n")

        print(f"[Taxonomy] FastANI summary saved as: {summary_output}")

        # Run MLST only for Pseudomonas or generic mode.
        mlst_summary = None

        if args.species.lower() in ["pseudomonas", "generic"]:

            mlst_summary = os.path.join(taxonomy_dir, "mlst_summary.tsv")
            mlst_raw_output = os.path.join(taxonomy_dir, "mlst_full.tsv")
            mlst_env = get_env(args, "mlst")

            cmd_mlst = [
                "conda", "run", "-n", mlst_env,
                "mlst",
                "--full",
                assembly_file,
                "--outfile",
                mlst_raw_output
            ]

            with open(log_file_path, "a") as log_file:
                log_file.write(f"\n[MLST] Running command: {' '.join(cmd_mlst)}\n")

                try:
                    subprocess.run(cmd_mlst, stdout=log_file, stderr=log_file, check=True)

                    # Process the mlst_full.tsv file.
                    if os.path.exists(mlst_raw_output):

                        with open(mlst_raw_output) as f:
                            header = f.readline().strip().split("\t")
                            values = f.readline().strip().split("\t")

                        data = dict(zip(header, values))

                        scheme = data.get("SCHEME", "NA")
                        st = data.get("ST", "NA")
                        alleles_raw = data.get("ALLELES", "")

                        # Convert semicolon-delimited alleles to a list.
                        genes = alleles_raw.split(";") if alleles_raw else []

                        # Write the simplified format consumed by report.py.
                        with open(mlst_summary, "w") as out:
                            out.write("Species\tST\tGenes\n")
                            out.write(f"{scheme}\t{st}\t{' '.join(genes)}\n")

                        print(f"[Taxonomy] MLST summary saved as: {mlst_summary}")

                    else:
                        mlst_summary = None
                        print("[Taxonomy] MLST output file not found.")

                except subprocess.CalledProcessError as e:
                    log_file.write(f"[MLST] Error: {e}\n")
                    mlst_summary = None
                    print(f"[Error] MLST failed. Check log file: {log_file_path}")


        return fastani_output, summary_output, mlst_summary
