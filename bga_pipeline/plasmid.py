# modules/plasmid.py

import os
import subprocess
from .config import get_env

def run(cmd, log_file=None):
    print(f"[Plasmid] {' '.join(cmd)}")
    with open(log_file, "a") if log_file else open(os.devnull, "w") as log:
        subprocess.run(
            cmd,
            stdout=log,
            stderr=log,
            check=True
        )

def run_plasmid_analysis(args, assembly_fasta, log_file):
    """
    Identify and reconstruct plasmids with MOB-suite (mob_recon).
    """
    print("[Plasmid] Plasmid analysis enabled.")

    outdir = os.path.join(args.outdir, "plasmids")
    recon_dir = os.path.join(outdir, "mob_recon")
    os.makedirs(recon_dir, exist_ok=True)

    print("[Plasmid] Running MOB-recon...")
    mob_suite_env = get_env(args, "mob_suite")

    mob_recon_cmd = [
        "conda", "run", "-n", mob_suite_env,
        "mob_recon",
        "--infile", assembly_fasta,
        "--outdir", recon_dir,
        "--force"
    ]

    try:
        run(mob_recon_cmd, log_file)
    except subprocess.CalledProcessError:
        print("[Plasmid WARNING] MOB-recon failed")
        return None

    # Expected outputs.
    if not os.path.isfile(os.path.join(recon_dir, "contig_report.txt")):
        return None
    plasmid_fastas = sorted([
        os.path.join(recon_dir, f)
        for f in os.listdir(recon_dir)
        if f.startswith("plasmid_") and f.endswith(".fasta")
    ])

    if not plasmid_fastas:
        print("[Plasmid] No plasmids reconstructed (none detected).")
        return {}

    print(f"[Plasmid] {len(plasmid_fastas)} plasmid(s) reconstructed.")

    return {
        "plasmid_fastas": plasmid_fastas,
        "contig_report": os.path.join(recon_dir, "contig_report.txt"),
        "mobtyper_results": os.path.join(recon_dir, "mobtyper_results.txt"),
        "chromosome_fasta": os.path.join(recon_dir, "chromosome.fasta")
    }
