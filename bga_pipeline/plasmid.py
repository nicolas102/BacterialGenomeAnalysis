# modules/plasmid.py

import os
import subprocess


def run(cmd, log_file=None):
    print(f"[Plasmid] {cmd}")
    with open(log_file, "a") if log_file else open(os.devnull, "w") as log:
        subprocess.run(
            cmd,
            shell=True,
            stdout=log,
            stderr=log,
            check=True
        )


def run_plasmid_analysis(args, assembly_fasta, log_file):
    """
    Identificación y reconstrucción de plásmidos usando MOB-suite (mob_recon)
    """

    outdir = os.path.join(args.outdir, "plasmids")
    recon_dir = os.path.join(outdir, "mob_recon")
    os.makedirs(recon_dir, exist_ok=True)

    print("[Plasmid] Running MOB-recon...")

    mob_recon_cmd = (
        f"conda run -n mob_suite_env "
        f"mob_recon "
        f"--infile {assembly_fasta} "
        f"--outdir {recon_dir} "
        f"--force"
    )

    try:
        run(mob_recon_cmd, log_file)
    except subprocess.CalledProcessError:
        print("[Plasmid WARNING] MOB-recon failed")
        return None

    # Resultados esperados
    plasmid_fasta = os.path.join(recon_dir, "plasmids.fasta")
    mobtyper_results = os.path.join(recon_dir, "mobtyper_results.tsv")

    if not os.path.exists(plasmid_fasta):
        print("[Plasmid] No plasmids reconstructed.")
        return None

    print("[Plasmid] Plasmid reconstruction completed.")

    return {
        "plasmid_fasta": plasmid_fasta,
        "mobtyper_results": mobtyper_results
    }
