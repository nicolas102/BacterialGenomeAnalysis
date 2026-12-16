# modules/report.py

import os
import csv
import re
import statistics
import gzip
from collections import defaultdict


def open_text_auto(path, mode="rt"):
    """Open a text file, automatically handling gzip-compressed files."""
    if path.endswith(".gz"):
        return gzip.open(path, mode, encoding="utf-8", errors="replace")
    else:
        return open(path, mode, encoding="utf-8", errors="replace")


def get_read_stats(fastq_path, sample_reads=10000):
    """
    Estimate the read count and mean read length.
    Each FASTQ read occupies four lines.
    Returns: (num_reads, avg_read_length)
    """
    try:
        total_lines = 0
        read_lengths = []
        with open_text_auto(fastq_path) as f:
            for i, line in enumerate(f):
                total_lines += 1
                # Only sequence lines (the second line of each FASTQ record).
                if i % 4 == 1 and len(read_lengths) < sample_reads:
                    read_lengths.append(len(line.strip()))

        num_reads = total_lines // 4
        avg_len = int(statistics.mean(read_lengths)) if read_lengths else 150
        return num_reads, avg_len
    except Exception as e:
        print(f"[Report WARNING] Could not analyze {fastq_path}: {e}")
        return 0, 150


def generate_report(args):
    """
    Generate a master report from all modules, including metrics, taxonomy,
    annotation, resistome, and virulence results.
    """
    states = getattr(args, "module_status", {})
    def available(module):
        return states.get(module, "completed") in ("completed", "warning")

    run_annotation = not args.skip_annotation and available("Genome Annotation")
    run_plasmid = not args.skip_plasmid and available("Plasmid Analysis")

    sample = args.sample
    module = args.species
    outdir = args.outdir

    print(f"[Report] Generating integrated report for {sample}...")

    # ==== 1. Input files ====
    assembly_fasta = os.path.join(outdir, "assembly", f"{sample}.fasta")
    metrics_file = os.path.join(outdir, "metrics", "checkm2_output", "quality_report.tsv")
    fastani_file = os.path.join(outdir, "taxonomy", "fastani_summary.tsv")
    mlst_file = os.path.join(outdir, "taxonomy", "mlst_full.tsv")
    kleborate_file = os.path.join(outdir, "resistome", "klebsiella_pneumo_complex_output.txt")
    bakta_txt = os.path.join(outdir, "annotation", f"{sample}.txt")
    amr_file = os.path.join(outdir, "resistome", f"{sample}_amrfinder.txt")
    vir_file = os.path.join(outdir, "virulence", f"{sample}_virulence_annotated.tsv")
    plasmid_report = os.path.join(outdir, "plasmids", "mob_recon", "contig_report.txt")

    # Prevent parsing stale files after a failed invocation.
    if not available("Genome Quality (CheckM2)"):
        metrics_file = os.devnull
    if not available("Taxonomic Assignment"):
        fastani_file = mlst_file = os.devnull
    if not available("Resistome Analysis"):
        kleborate_file = amr_file = os.devnull
    if not available("Virulence Factors"):
        vir_file = os.devnull

    # ==== 2. Assembly metrics ====
    genome_size = num_contigs = mean_len = longest = shortest = n50 = coverage = "FAIL"

    try:
        # Read the assembly (.fasta or .fasta.gz).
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

        # Calculate N50.
        sorted_lens = sorted(contig_lengths, reverse=True)
        csum = 0
        half = genome_size / 2
        for l in sorted_lens:
            csum += l
            if csum >= half:
                n50 = l
                break

        # Calculate average coverage.
        total_bases = 0
        if args.forward and os.path.exists(args.forward):
            fwd_reads, fwd_len = get_read_stats(args.forward)
            total_bases += fwd_reads * fwd_len

        if args.reverse and os.path.exists(args.reverse):
            rev_reads, rev_len = get_read_stats(args.reverse)
            total_bases += rev_reads * rev_len

        coverage = round(total_bases / genome_size, 1) if total_bases > 0 and genome_size > 0 else "NA"

    except Exception as e:
        print(f"[Report WARNING] Could not calculate assembly metrics: {e}")

    # ==== 3. Completeness and contamination ====
    completeness = contamination = "FAIL"
    try:
        with open(metrics_file) as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                sample_id = row.get("Name") or row.get("Bin Id")
                if sample_id in (sample, f"{sample}.fasta"):
                    completeness = row.get("Completeness", "FAIL")
                    contamination = row.get("Contamination", "FAIL")
                    break
    except FileNotFoundError:
        print(f"[Report WARNING] File not found: {metrics_file}")

    # ==== 4. Taxonomy (FastANI) ====
    tax_class = ani_estimate = "FAIL"
    try:
        with open(fastani_file) as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                tax_class = row.get("Best_Hit", "FAIL")
                ani_estimate = row.get("ANI_Best", "FAIL")
                break
    except Exception as e:
        print(f"[Report WARNING] Error reading FastANI output: {e}")

    # ==== 5. MLST / Kleborate ====
    st = "FAIL"
    genes = ["FAIL"] * 7
    mlst_profile = "FAIL"

    try:
        if module.lower() in ["pseudomonas", "generic"]:
            if os.path.exists(mlst_file):
                with open(mlst_file) as f:
                    reader = csv.DictReader(f, delimiter="\t")
                    row = next(reader, None)
                    if row:
                        st = row.get("ST", "FAIL")
                        allele_field = row.get("ALLELES", "").strip()
                        if allele_field:
                            raw_genes = allele_field.split(";")
                            clean_genes = []
                            allele_numbers = []
                            for entry in raw_genes:
                                entry = entry.strip()
                                match = re.match(r"(.+?)\((\d+)\)", entry)
                                if match:
                                    gene_name = match.group(1)
                                    allele = match.group(2)
                                    clean_genes.append(f"{gene_name}({allele})")
                                    allele_numbers.append(allele)
                                else:
                                    clean_genes.append("FAIL")
                                    allele_numbers.append("FAIL")
                            while len(clean_genes) < 7:
                                clean_genes.append("FAIL")
                                allele_numbers.append("FAIL")
                            genes = clean_genes[:7]
                            mlst_profile = "-".join(allele_numbers[:7])

        elif module.lower() == "klebsiella":
            with open(kleborate_file) as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    st = row.get("ST", "FAIL")
                    genes = [
                        row.get(g, "FAIL")
                        for g in ["gapA", "infB", "mdh", "pgi", "phoE", "rpoB", "tonB"]
                    ]
                    break

    except Exception as e:
        print(f"[Report WARNING] MLST/Kleborate error: {e}")

    # ==== 6. Annotation (Bakta .txt) ====

    annotation_fields = []
    annotation_values = []

    if run_annotation:
        cds = pseudogenes = hypotheticals = "FAIL"
        rrna = trna = tmrna = ncrna = repeat_region = "FAIL"
        crispr = sorfs = gaps = oric = oriv = orit = "FAIL"

        try:
            with open(bakta_txt) as f:
                for line in f:
                    key, _, value = line.partition(":")
                    value = value.strip()

                    if key == "CDSs":
                        cds = value
                    elif key == "pseudogenes":
                        pseudogenes = value
                    elif key == "hypotheticals":
                        hypotheticals = value
                    elif key == "tRNAs":
                        trna = value
                    elif key == "tmRNAs":
                        tmrna = value
                    elif key == "rRNAs":
                        rrna = value
                    elif key == "ncRNAs":
                        ncrna = value
                    elif key == "ncRNA regions":
                        repeat_region = value
                    elif key == "CRISPR arrays":
                        crispr = value
                    elif key == "sORFs":
                        sorfs = value
                    elif key == "gaps":
                        gaps = value
                    elif key == "oriCs":
                        oric = value
                    elif key == "oriVs":
                        oriv = value
                    elif key == "oriTs":
                        orit = value

        except FileNotFoundError:
            print(f"[Report WARNING] Bakta output not found")

        annotation_fields = [
            "CDSs", "pseudogenes", "hypotheticals",
            "rRNAs", "tRNAs", "tmRNAs", "ncRNAs", "repeat_Region",
            "CRISPR", "sORFs", "gaps", "oriCs", "oriVs", "oriTs"
        ]

        annotation_values = [
            cds, pseudogenes, hypotheticals,
            rrna, trna, tmrna, ncrna, repeat_region,
            crispr, sorfs, gaps, oric, oriv, orit
        ]

    # ==== 6.5. Plasmids (MOB-suite) ====

    plasmid_fields = []
    plasmid_values = []

    if run_plasmid:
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

                if not plasmids:
                    plasmid_count = plasmid_total_size = 0
                if plasmids:
                    plasmid_ids = {
                        p["primary_cluster_id"]
                        for p in plasmids
                        if p.get("primary_cluster_id") not in ["", "-"]
                    }

                    plasmid_count = len(plasmid_ids)
                    sizes = [int(p["size"]) for p in plasmids if p["size"].isdigit()]
                    plasmid_total_size = sum(sizes) if sizes else "NA"

                    def collect(field):
                        s = set()
                        for p in plasmids:
                            v = p.get(field)
                            if v and v != "-":
                                s.update(x.strip() for x in v.split(","))
                        return ";".join(sorted(s)) if s else "NA"

                    plasmid_mobility = collect("predicted_mobility")
                    plasmid_rep_types = collect("rep_type(s)")
                    plasmid_relaxases = collect("relaxase_type(s)")
                    plasmid_mpf_types = collect("mpf_type")

                    plasmid_circular = "NA"

        except Exception as e:
            print(f"[Report WARNING] MOB-suite error: {e}")

        plasmid_fields = [
            "Plasmid count", "Plasmid total size (bp)", "Plasmid mobility",
            "Plasmid replicons", "Plasmid relaxases",
            "Plasmid MPF types", "Any circular plasmid"
        ]

        plasmid_values = [
            plasmid_count, plasmid_total_size, plasmid_mobility,
            plasmid_rep_types, plasmid_relaxases,
            plasmid_mpf_types, plasmid_circular
        ]

    # ==== 7. Resistome ====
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
            print(f"[Report WARNING] Error reading Klebsiella resistome output: {e}")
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
            print(f"[Report WARNING] Error reading AMRFinder output: {e}")

    # ==== 8. Virulence ====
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
            print(f"[Report WARNING] Error reading Klebsiella virulence output: {e}")

    elif module.lower() in ["pseudomonas", "generic"]:
        try:
            if os.path.exists(vir_file):
                categories = defaultdict(set)

                with open(vir_file) as f:
                    reader = csv.DictReader(f, delimiter="\t")
                    for row in reader:
                        cat = row.get("Vfcategory", "UNKNOWN")
                        gene = row.get("Related_gene", "NA")
                        if gene != "NA":
                            categories[cat].add(gene)

                # Store categories as comparable columns.
                for cat, gene in categories.items():
                    virulence_data[f"Virulence_{cat}"] = ";".join(sorted(gene))
                    virulence_data[f"Virulence_{cat}_count"] = len(gene)

        except Exception as e:
            print(f"[Report WARNING] Error reading annotated virulence output: {e}")

    # ==== 9. Write report ====
    report_file = os.path.join(outdir, f"{sample}_final_report.tsv")

    if module.lower() == "klebsiella":
        gene_headers = ["gapA", "infB", "mdh", "pgi", "phoE", "rpoB", "tonB"]
    else:
        gene_headers = ["Gene1", "Gene2", "Gene3", "Gene4", "Gene5", "Gene6", "Gene7"]

    headers = [
        "Sample", "File", "Module", "Genome Size", "Contigs", "Mean length",
        "Longest", "Shortest", "N50", "Coverage", "Completeness", "Contamination",
        "Taxonomy", "ANI", "ST",
        *gene_headers
    ]

    # Add the MLST profile only for Pseudomonas or generic mode.
    if module.lower() in ["pseudomonas", "generic"]:
        headers.append("MLST profile")

    headers.extend(annotation_fields)
    headers.extend(plasmid_fields)
    headers.extend(sorted(resistome_data.keys()))
    headers.extend(sorted(virulence_data.keys()))

    # Keep only the input filename without its path or extension.
    file_used = (args.forward or getattr(args, "nanopore", None)
            or getattr(args, "pacbio", None)
            or args.genome
            or "UNKNOWN"
    )
    file_used = os.path.splitext(os.path.basename(file_used))[0] if file_used != "UNKNOWN" else "UNKNOWN"

    row = [
        sample, file_used, module, genome_size, num_contigs, mean_len,
        longest, shortest, n50, coverage, completeness, contamination,
        tax_class, ani_estimate, st,
        *genes
    ]

    if module.lower() in ["pseudomonas", "generic"]:
        row.append(mlst_profile)

    row.extend(annotation_values)
    row.extend(plasmid_values)

    for k in sorted(resistome_data.keys()):
        row.append(resistome_data[k])

    for k in sorted(virulence_data.keys()):
        row.append(virulence_data[k])

    for name, state in states.items():
        headers.append(f"Status: {name}")
        row.append(state)

    with open(report_file, "w") as out:
        writer = csv.writer(out, delimiter="\t")
        writer.writerow(headers)
        writer.writerow(row)

    print(f"[Report] Master report generated: {report_file}")

    return report_file
