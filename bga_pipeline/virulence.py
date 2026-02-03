# modules/virulence.py

import os
import subprocess
import csv
import re


def load_vfdb_metadata(metadata_file):
    """
    Carga vfdb_metadata.tsv en un diccionario indexado por VFG_ID
    """
    vfdb = {}
    with open(metadata_file) as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            vfdb[row["ID"]] = row
    return vfdb


def extract_vfg_id(sseqid):
    """
    Extrae el ID VFGxxxxx desde el header de VFDB
    """
    m = re.match(r"(VFG\d+)", sseqid)
    return m.group(1) if m else None


def run_virulence(args):
    """
    Análisis de virulencia:
    - Klebsiella → omitido (Kleborate ya cubre virulencia)
    - Pseudomonas / Generic → BLAST contra VFDB + anotación por metadata
    """

    # --- No ejecutar para Klebsiella ---
    if args.species and args.species.lower() == "klebsiella":
        print(f"[Virulence] Omitido: Kleborate ya incluye virulencia para {args.sample}.")
        return None

    print(f"[Virulence] Iniciando análisis de virulencia para {args.sample}...")

    # --- Directorios ---
    virulome_dir = os.path.join(args.outdir, "virulome")
    os.makedirs(virulome_dir, exist_ok=True)

    # --- Ensamblado ---
    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Virulence] Ensamblado no encontrado: {assembly_fasta}")

    # --- Paths DB ---
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_dir = os.path.join(project_root, "data", "db", "virulence_db")

    vfdb_fasta = os.path.join(db_dir, "vfdb_core")
    vfdb_metadata = os.path.join(db_dir, "vfdb_metadata.tsv")

    if not os.path.exists(vfdb_metadata):
        raise FileNotFoundError("[Virulence] vfdb_metadata.tsv no encontrado")

    # --- Output ---
    blast_out = os.path.join(virulome_dir, f"{args.sample}_virulence_blast.tsv")
    annotated_out = os.path.join(virulome_dir, f"{args.sample}_virulence_annotated.tsv")
    log_file = os.path.join(virulome_dir, "virulome.log")

    # --- Ejecutar BLAST ---
    print("[Virulence] Ejecutando BLASTn contra VFDB...")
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

    print("[Virulence] BLAST finalizado. Procesando resultados...")

    # --- Cargar metadata VFDB ---
    vfdb_meta = load_vfdb_metadata(vfdb_metadata)

    # --- Parsear BLAST + anotar ---
    hits = []

    with open(blast_out) as f:
        for line in f:
            qseqid, sseqid, pident, length, qlen, slen, evalue, bitscore = line.strip().split("\t")

            vfg_id = extract_vfg_id(sseqid)
            if not vfg_id or vfg_id not in vfdb_meta:
                continue

            coverage = (int(length) / int(slen)) * 100

            # Filtros conservadores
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

    # --- Escribir salida anotada ---
    if hits:
        with open(annotated_out, "w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=hits[0].keys(), delimiter="\t")
            writer.writeheader()
            writer.writerows(hits)

        print(f"[Virulence] Viruloma anotado generado: {annotated_out}")
    else:
        print("[Virulence] No se detectaron factores de virulencia significativos.")

    return annotated_out
