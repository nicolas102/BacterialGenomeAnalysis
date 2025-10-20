# modules/resistome.py

import os
import subprocess

def run_resistome(args):
    """
    Ejecuta el análisis resistoma dependiendo del género tomado desde --species:
    - Klebsiella: Kleborate
    - Pseudomonas / Others: AMRFinderPlus
    """
    resistome_dir = os.path.join(args.outdir, args.sample, "resistome")
    os.makedirs(resistome_dir, exist_ok=True)

    assembly_fasta = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")

    if not os.path.exists(assembly_fasta):
        raise FileNotFoundError(f"[Resistome] No se encontró el archivo ensamblado: {assembly_fasta}")

    log_file = os.path.join(resistome_dir, "resistome.log")

    # Extraer el género del flag --species
    genus = args.species.split()[0].lower() if args.species else "generic"

    # --- Lógica condicional ---
    if genus == "klebsiella":
        print(f"[Resistome] Ejecutando Kleborate para {args.sample}...")
        kleborate_out = os.path.join(resistome_dir, f"{args.sample}_kleborate.txt")

        kleborate_cmd = [
            "kleborate",
            "-a", assembly_fasta,
            "--output", kleborate_out
        ]

        with open(log_file, "a") as log:
            subprocess.run(kleborate_cmd, check=True, stdout=log, stderr=log)

        print(f"[Resistome] Kleborate finalizado. Resultados en: {kleborate_out}")
        return kleborate_out

    else:
        print(f"[Resistome] Ejecutando AMRFinderPlus para {args.sample}...")
        amrfinder_out = os.path.join(resistome_dir, f"{args.sample}_amrfinder.txt")

        amrfinder_cmd = [
            "amrfinder",
            "-n", assembly_fasta,
            "-o", amrfinder_out,
            "--threads", "12"
        ]

        with open(log_file, "a") as log:
            subprocess.run(amrfinder_cmd, check=True, stdout=log, stderr=log)

        print(f"[Resistome] AMRFinderPlus finalizado. Resultados en: {amrfinder_out}")
        return amrfinder_out
