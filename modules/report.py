# modules/report.py

import os
import csv
import re
import statistics
import gzip
from collections import defaultdict


def open_text_auto(path, mode="rt"):
    """Abre un archivo de texto (soporta gzip automáticamente)."""
    if path.endswith(".gz"):
        return gzip.open(path, mode, encoding="utf-8", errors="replace")
    else:
        return open(path, mode, encoding="utf-8", errors="replace")


def get_read_stats(fastq_path, sample_reads=10000):
    """
    Calcula el número total de líneas y estima la longitud promedio de lectura.
    Cada lectura ocupa 4 líneas en el FASTQ.
    Retorna: (num_reads, avg_read_length)
    """
    try:
        total_lines = 0
        read_lengths = []
        with open_text_auto(fastq_path) as f:
            for i, line in enumerate(f):
                total_lines += 1
                # Solo las líneas 2 de cada bloque (secuencia)
                if i % 4 == 1 and len(read_lengths) < sample_reads:
                    read_lengths.append(len(line.strip()))

        num_reads = total_lines // 4
        avg_len = int(statistics.mean(read_lengths)) if read_lengths else 150
        return num_reads, avg_len
    except Exception as e:
        print(f"[Report WARNING] No se pudo analizar {fastq_path}: {e}")
        return 0, 150


def generate_report(args):
    """
    Genera un reporte maestro con los resultados de todos los módulos,
    integrando métricas, taxonomía, anotación, resistoma y viruloma.
    """

    sample = args.sample
    module = args.species
    outdir = args.outdir

    print(f"[Report] Generando reporte integrado para {sample}...")

    # ==== 1️⃣ ARCHIVOS BASE ====
    assembly_fasta = os.path.join(outdir, "assembly", f"{sample}.fasta")
    metrics_file = os.path.join(outdir, "metrics", "checkm2_output", "quality_report.tsv")
    fastani_file = os.path.join(outdir, "taxonomy", "fastani_summary.tsv")
    mlst_file = os.path.join(outdir, "taxonomy", "mlst_summary.tsv")
    kleborate_file = os.path.join(outdir, "resistome", "klebsiella_pneumo_complex_output.txt")
    bakta_txt = os.path.join(outdir, "annotation", f"{sample}.txt")
    amr_file = os.path.join(outdir, "resistome", f"{sample}_amrfinder.txt")
    vir_file = os.path.join(outdir, "virulome", f"{sample}_virulence_blast.tsv")
    plasmid_report = os.path.join(outdir, "plasmids", "mob_recon", "contig_report.txt")

    # ==== 2️⃣ MÉTRICAS ENSAMBLADO ====
    genome_size = num_contigs = mean_len = longest = shortest = n50 = coverage = "FAIL"

    try:
        # --- Leer el ensamblado (.fasta o .fasta.gz) ---
        contig_lengths = []
        with open_text_auto(assembly_fasta) as f:
            seq = ""
            for line in f:
                if line.startswith(">"):
                    if seq:
                        contig_lengths.append(len(seq))
                    seq = ""
                else:
                    seq += line.strip()
            if seq:
                contig_lengths.append(len(seq))

        num_contigs = len(contig_lengths)
        genome_size = sum(contig_lengths)
        mean_len = int(statistics.mean(contig_lengths))
        longest = max(contig_lengths)
        shortest = min(contig_lengths)

        # Calcular N50
        sorted_lens = sorted(contig_lengths, reverse=True)
        csum = 0
        half = genome_size / 2
        for l in sorted_lens:
            csum += l
            if csum >= half:
                n50 = l
                break

        # --- Calcular cobertura promedio ---
        total_bases = 0
        if args.forward and os.path.exists(args.forward):
            fwd_reads, fwd_len = get_read_stats(args.forward)
            total_bases += fwd_reads * fwd_len

        if args.reverse and os.path.exists(args.reverse):
            rev_reads, rev_len = get_read_stats(args.reverse)
            total_bases += rev_reads * rev_len

        coverage = round(total_bases / genome_size, 1) if genome_size > 0 else "NA"

    except Exception as e:
        print(f"[Report WARNING] No se pudo calcular métricas de ensamblado: {e}")

    # ==== 3️⃣ COMPLETENESS / CONTAMINATION ====
    completeness = contamination = "FAIL"
    try:
        with open(metrics_file) as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                sample_id = row.get("Name") or row.get("Bin Id")
                if  sample_id == sample:
                    completeness = row.get("Completeness", "FAIL")
                    contamination = row.get("Contamination", "FAIL")
                    break
    except FileNotFoundError:
        print(f"[Report WARNING] No se encontró: {metrics_file}")

    # ==== 4️⃣ TAXONOMÍA (FastANI) ====
    tax_class = ani_estimate = "FAIL"
    try:
        with open(fastani_file) as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                tax_class = row.get("Best_Hit", "FAIL")
                ani_estimate = row.get("ANI_Best", "FAIL")
                break
    except Exception as e:
        print(f"[Report WARNING] Error leyendo FastANI: {e}")

    # ==== 5️⃣ MLST / KLEBORATE ====
    st = "FAIL"
    genes = ["FAIL"] * 7
    try:
        if module.lower() in ["pseudomonas", "generic"]:
            with open(mlst_file) as f:
                first_line = f.readline().strip()
                headers = re.split(r"\s+", first_line)
                reader = csv.DictReader(f, fieldnames=headers, delimiter="\t")
                for row in reader:
                    st = row.get("ST", "FAIL")
                    gene_concat = row.get("Genes", "")
                    if gene_concat:
                        gene_list = re.split(r"[;,\s]+", gene_concat.strip())
                        genes = gene_list[:7] + ["FAIL"] * (7 - len(gene_list))
                    break
        elif module.lower() == "klebsiella":
            with open(kleborate_file) as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    st = row.get("ST", "FAIL")
                    genes = [row.get(g, "FAIL") for g in ["gapA", "infB", "mdh", "pgi", "phoE", "rpoB", "tonB"]]
                    break
    except Exception as e:
        print(f"[Report WARNING] MLST/Kleborate error: {e}")

    # ==== 6️⃣ ANOTACIÓN (bakta .txt) ====
    cds = pseudogenes = hypotheticals = "FAIL"
    rrna = trna = tmrna = ncrna = repeat_region = "FAIL"
    crispr = sorfs = gaps = oric = oriv = orit = "FAIL"

    try:
        with open(bakta_txt) as f:
            for line in f:
                if line.startswith("CDSs:"):
                    cds = line.strip().split(":", 1)[1].strip()
                elif line.startswith("pseudogenes:"):
                    pseudogenes = line.strip().split(":", 1)[1].strip()
                elif line.startswith("hypotheticals:"):
                    hypotheticals = line.strip().split(":", 1)[1].strip()
                elif line.startswith("tRNAs:"):
                    trna = line.strip().split(":", 1)[1].strip()
                elif line.startswith("tmRNAs:"):
                    tmrna = line.strip().split(":", 1)[1].strip()
                elif line.startswith("rRNAs:"):
                    rrna = line.strip().split(":", 1)[1].strip()
                elif line.startswith("ncRNAs:"):
                    ncrna = line.strip().split(":", 1)[1].strip()
                elif line.startswith("ncRNA regions:"):
                    repeat_region = line.strip().split(":", 1)[1].strip()
                elif line.startswith("CRISPR arrays:"):
                    crispr = line.strip().split(":", 1)[1].strip()
                elif line.startswith("sORFs:"):
                    sorfs = line.strip().split(":", 1)[1].strip()
                elif line.startswith("gaps:"):
                    gaps = line.strip().split(":", 1)[1].strip()
                elif line.startswith("oriCs:"):
                    oric = line.strip().split(":", 1)[1].strip()
                elif line.startswith("oriVs:"):
                    oriv = line.strip().split(":", 1)[1].strip()
                elif line.startswith("oriTs:"):
                    orit = line.strip().split(":", 1)[1].strip()

    except FileNotFoundError:
        print(f"[Report WARNING] No se encontró archivo bakta: {bakta_txt}")

    # ==== 6️⃣.5️⃣ PLÁSMIDOS (MOB-suite) ====
    plasmid_count = "FAIL"
    plasmid_total_size = "FAIL"
    plasmid_mobility = "FAIL"
    plasmid_rep_types = "FAIL"
    plasmid_relaxases = "FAIL"
    plasmid_mpf_types = "FAIL"
    plasmid_circular = "FAIL"

    try:
        if os.path.exists(plasmid_report):
            plasmids = []
            with open(plasmid_report) as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    if row.get("molecule_type", "").lower() == "plasmid":
                        plasmids.append(row)

            if plasmids:
                plasmid_count = len(plasmids)

                sizes = [
                    int(p["size"]) for p in plasmids
                    if p.get("size", "").isdigit()
                ]
                plasmid_total_size = sum(sizes) if sizes else "NA"

                def collect(field):
                    values = set()
                    for p in plasmids:
                        v = p.get(field, "").strip()
                        if v and v != "-":
                            for x in v.split(","):
                                values.add(x.strip())
                    return ";".join(sorted(values)) if values else "NA"

                plasmid_mobility = collect("predicted_mobility")
                plasmid_rep_types = collect("rep_type(s)")
                plasmid_relaxases = collect("relaxase_type(s)")
                plasmid_mpf_types = collect("mpf_type")

                circular = {
                    p.get("circularity_status", "").lower()
                    for p in plasmids
                }
                plasmid_circular = (
                    "yes" if "circular" in circular else "no"
                )
            else:
                plasmid_count = 0
                plasmid_total_size = 0
                plasmid_mobility = "NA"
                plasmid_rep_types = "NA"
                plasmid_relaxases = "NA"
                plasmid_mpf_types = "NA"
                plasmid_circular = "no"

    except Exception as e:
        print(f"[Report WARNING] Error leyendo MOB-suite: {e}")

    # ==== 7️⃣ RESISTOMA ====
    resistome_data = defaultdict(str)
    if module.lower() == "klebsiella":
        try:
            with open(kleborate_file) as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    for col in [
                        "AGly_acquired", "Col_acquired", "Fcyn_acquired", "Flq_acquired",
                        "Gly_acquired", "MLS_acquired", "Phe_acquired", "Rif_acquired",
                        "Sul_acquired", "Tet_acquired", "Tgc_acquired", "Tmt_acquired",
                        "Bla_acquired", "Bla_inhR_acquired", "Bla_ESBL_acquired",
                        "Bla_ESBL_inhR_acquired", "Bla_Carb_acquired", "Bla_chr",
                        "SHV_mutations", "Omp_mutations", "Col_mutations", "Flq_mutations",
                        "resistance_score"
                    ]:
                        resistome_data[col] = row.get(col, "FAIL")
                    break
        except Exception as e:
            print(f"[Report WARNING] Error leyendo resistoma Klebsiella: {e}")
    elif module.lower() in ["pseudomonas", "generic"]:
        try:
            if os.path.exists(amr_file):
                with open(amr_file) as f:
                    reader = csv.DictReader(f, delimiter="\t")
                    class_genes = defaultdict(list)
                    for row in reader:
                        drug_class = row.get("Class", "UNKNOWN")
                        gene = row.get("Element symbol", "")
                        if gene:
                            class_genes[drug_class].append(gene)
                    for c, genes_list in class_genes.items():
                        resistome_data[c] = ";".join(sorted(set(genes_list)))
        except Exception as e:
            print(f"[Report WARNING] Error leyendo AMRFinder: {e}")

    # ==== 8️⃣ VIRULOMA ====
    virulence_data = defaultdict(str)
    if module.lower() == "klebsiella":
        try:
            with open(kleborate_file) as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    for col in [
                        "CbST", "Colibactin", "clbA", "clbB", "clbC", "clbD", "clbE", "clbF",
                        "clbG", "clbH", "clbI", "clbL", "clbM", "clbN", "clbO", "clbP", "clbQ",
                        "AbST", "Aerobactin", "iucA", "iucB", "iucC", "iucD", "iutA",
                        "SmST", "Salmochelin", "iroB", "iroC", "iroD", "iroN",
                        "RmST", "RmpADC", "rmpA", "rmpA2", "rmpD", "rmpC", "virulence_score"
                    ]:
                        virulence_data[col] = row.get(col, "FAIL")
                    break
        except Exception as e:
            print(f"[Report WARNING] Error leyendo viruloma Klebsiella: {e}")
    elif module.lower() in ["pseudomonas", "generic"]:
        try:
            if os.path.exists(vir_file):
                with open(vir_file) as f:
                    for line in f:
                        parts = line.strip().split("\t")
                        if len(parts) >= 4:
                            perc_identity = float(parts[2])
                            gene_id = parts[1].split("~~~")[1]
                            if perc_identity >= 98:
                                virulence_data[gene_id] = perc_identity
        except Exception as e:
            print(f"[Report WARNING] Error leyendo viruloma BLAST: {e}")

    # ==== 9️⃣ CREAR REPORTE ====
    report_file = os.path.join(outdir, f"{sample}_final_report.tsv")

    if module.lower() == "klebsiella":
        gene_headers = ["gapA", "infB", "mdh", "pgi", "phoE", "rpoB", "tonB"]
    else:
        gene_headers = ["Gene1", "Gene2", "Gene3", "Gene4", "Gene5", "Gene6", "Gene7"]

    headers = [
        "Sample", "File", "Module", "Genome Size", "Contigs", "Mean length",
        "Longest", "Shortest", "N50", "Coverage", "Completeness", "Contamination",
        "Taxonomy", "ANI", "ST",
        *gene_headers,
        "CDSs", "pseudogenes", "hypotheticals",
        "rRNAs", "tRNAs", "tmRNAs", "ncRNAs", "repeat_Region",
        "CRISPR", "sORFs", "gaps",
        "oriCs", "oriVs", "oriTs", "Plasmid count", "Plasmid total size (bp)",
         "Plasmid mobility", "Plasmid replicons", "Plasmid relaxases", "Plasmid MPF types",
         "Any circular plasmid"
    ]

    headers.extend(sorted(resistome_data.keys()))
    headers.extend(sorted(virulence_data.keys()))

    # Solo nombre del archivo sin ruta ni extensión
    file_used = args.forward or args.long_reads or args.genome or "UNKNOWN"
    file_used = os.path.splitext(os.path.basename(file_used))[0] if file_used != "UNKNOWN" else "UNKNOWN"

    row = [
        sample, file_used, module, genome_size, num_contigs, mean_len, longest, shortest,
        n50, coverage, completeness, contamination, tax_class, ani_estimate, st,
        *genes, cds, pseudogenes, hypotheticals,
        rrna, trna, tmrna, ncrna, repeat_region,
        crispr, sorfs, gaps,
        oric, oriv, orit, plasmid_count, plasmid_total_size, plasmid_mobility,
        plasmid_rep_types, plasmid_relaxases, plasmid_mpf_types, plasmid_circular
    ]

    for k in sorted(resistome_data.keys()):
        row.append(resistome_data[k])
    for k in sorted(virulence_data.keys()):
        row.append(virulence_data[k])

    with open(report_file, "w") as out:
        writer = csv.writer(out, delimiter="\t")
        writer.writerow(headers)
        writer.writerow(row)

    print(f"[Report] Reporte maestro generado: {report_file}")

    # ==== 🔟 GENERAR HTML DESDE EL TSV ====
    try:
        from modules.html_report import generate_html_reports
        generate_html_reports(report_file, sample, module)
    except Exception as e:
        print(f"[Report WARNING] No se pudo generar el HTML: {e}")

    return report_file
