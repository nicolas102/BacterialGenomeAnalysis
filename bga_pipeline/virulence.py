# modules/virulence.py

import os
import subprocess
import csv
import re
from .config import get_database_path


def load_vfdb_metadata(metadata_file):
    """
    Load vfdb_metadata.tsv into a dictionary indexed by VFG_ID.
    """
    vfdb = {}
    with open(metadata_file) as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            vfdb[row["ID"]] = row
    return vfdb


def extract_vfg_id(sseqid):
    """
    Extract the VFGxxxxx identifier from a VFDB sequence header.
    """
    m = re.match(r"(VFG\d+)", sseqid)
    return m.group(1) if m else None


def run_virulence(args):
    """
    Virulence analysis:
    - Klebsiella: skipped because Kleborate already covers virulence
    - Pseudomonas / Generic: BLAST against VFDB followed by metadata annotation
    """

    # Kleborate already covers virulence for Klebsiella.
    if args.species and args.species.lower() == "klebsiella":
        print(f"[Virulence] Skipped: Kleborate already includes virulence for {args.sample}.")
        return None

    print(f"[Virulence] Starting virulence analysis for {args.sample}...")

    # Output directories.
    virulence_dir = os.path.join(args.outdir, "virulence")
    os.makedirs(virulence_dir, exist_ok=True)

    # Assembly input.
    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Virulence] Assembly not found: {assembly_fasta}")

    # Database paths.
    db_dir = get_database_path(args, "virulence_db")

    vfdb_fasta = os.path.join(str(db_dir), "vfdb_core")
    vfdb_metadata = os.path.join(str(db_dir), "vfdb_metadata.tsv")

    if not os.path.exists(vfdb_metadata):
        raise FileNotFoundError("[Virulence] vfdb_metadata.tsv not found")

    # Output paths.
    blast_out = os.path.join(virulence_dir, f"{args.sample}_virulence_blast.tsv")
    annotated_out = os.path.join(virulence_dir, f"{args.sample}_virulence_annotated.tsv")
    log_file = os.path.join(virulence_dir, "virulence.log")

    # Run BLAST.
    print("[Virulence] Running BLASTn against VFDB...")
    blast_cmd = [
        "blastn",
        "-query", assembly_fasta,
        "-db", vfdb_fasta,
        "-evalue", "1e-10",
        "-perc_identity", "90",
        "-outfmt",
        "6 qseqid sseqid pident length qlen slen evalue bitscore",
        "-out", blast_out
    ]

    with open(log_file, "a") as log:
        subprocess.run(blast_cmd, check=True, stdout=log, stderr=log)

    print("[Virulence] BLAST completed. Processing results...")

    # Load VFDB metadata.
    vfdb_meta = load_vfdb_metadata(vfdb_metadata)

    # Parse and annotate BLAST hits.
    hits = []

    with open(blast_out) as f:
        for line in f:
            qseqid, sseqid, pident, length, qlen, slen, evalue, bitscore = line.strip().split("\t")

            vfg_id = extract_vfg_id(sseqid)
            if not vfg_id or vfg_id not in vfdb_meta:
                continue

            coverage = (int(length) / int(slen)) * 100

            # Conservative quality filters.
            if float(pident) < 90 or coverage < 60:
                continue

            meta = vfdb_meta[vfg_id]

            hits.append({
                "Contig": qseqid,
                "VFG_ID": vfg_id,
                "VFID": meta["VFID"],
                "VF_Name": meta["VF_Name"],
                "VFCID": meta["VFCID"],
                "Vfcategory": meta["Vfcategory"],
                "Related_gene": meta["Related_gene"],
                "Percent_identity": round(float(pident), 2),
                "Coverage": round(coverage, 2)
            })

    # Write the annotated output.
    if hits:
        with open(annotated_out, "w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=hits[0].keys(), delimiter="\t")
            writer.writeheader()
            writer.writerows(hits)

        print(f"[Virulence] Annotated virulence output generated: {annotated_out}")
    else:
        with open(annotated_out, "w") as out:
            out.write("Contig\tVFG_ID\tVFID\tVF_Name\tVFCID\tVfcategory\tRelated_gene\tPercent_identity\tCoverage\n")
        print("[Virulence] No significant virulence factors were detected.")

    return annotated_out
