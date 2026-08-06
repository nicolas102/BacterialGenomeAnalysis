<div align="center">
  <img src="https://github.com/user-attachments/assets/65e7356b-d81b-40fa-b8a5-94cf5ae68603" height="250" width="250"><br/>
</div>

---

# 🧬 BGA – Bacterial Genome Analysis

**BGA (Bacterial Genome Analysis)** is an automated and modular pipeline for comprehensive bacterial genome analysis from raw sequencing reads (Illumina, Nanopore, PacBio) or assembled genomes.

It integrates quality control, genome assembly, genome quality assessment, functional annotation, resistome profiling, virulence factor detection, plasmid analysis, and taxonomic assignment into a reproducible workflow compatible with HPC environments.

---

# ⚠️ System Compatibility

> 🖥️ **BGA is currently supported only on Linux systems (Ubuntu recommended).**
>
> ❌ Stable support for MacOS (especially ARM / Apple Silicon architecture) is not yet available.
>
> The pipeline has been developed and validated on:
>
> - Ubuntu 20.04+
> - Conda/Mamba environments
> - HPC clusters with SLURM

---

# 🚀 Main Features

- 🔍 Read quality control (Trimmomatic)
- 🧩 Genome assembly  
  - SPAdes (short reads)  
  - Flye (long reads)  
  - Hybrid assembly  
- 📊 Genome quality assessment (CheckM2)
- 🧬 Taxonomic assignment (FastANI)
- 🧾 Functional annotation (Bakta)
- 💊 Resistome analysis  
  - Kleborate (Klebsiella)  
  - AMRFinderPlus (Pseudomonas / generic)  
- 🦠 Virulence factor detection (VFDB)
- 🧬 Plasmid analysis (MOB-suite)
- 📑 Final reports:
  - `.tsv` structured summary
  - `.html` interactive report (light/dark mode)

---

# 🧱 Pipeline Architecture

Modular structure:

```bash
bga/
├── assembly/
├── metrics/
├── taxonomy/
├── annotation/
├── resistome/
├── virulence/
├── plasmid/
└── html_report/
```

Each module runs conditionally depending on user-supplied parameters.

---

# ⚡ Quick Installation

## 1️⃣ Requeriments:
Requirements:
Conda or Mambaforge installed

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis
python install.py
```

# 🧩 Installation 

## 1️⃣ Clone the repository

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis
```

## 2️⃣ Create main environment

```bash
mamba env create -f environment.yml
conda activate BGA
```

## 3️⃣ Create main environment

```bash
mamba/conda create -n bakta_env -c conda-forge -c bioconda bakta=1.12.0 pyhmmer=0.12.0
mamba/conda create -n mlst_env -c conda-forge -c bioconda mlst
mamba/conda create -n mob_suite_env -c conda-forge -c bioconda mob_suite=3.1.9
```

🗂️ Database Installation
Before running the first analysis:

```bash
bga --install_db
```

This will automatically download:
VFDB
Bakta database
FastANI reference database
Databases are stored in:

```bash
data/db/
```
External databases are downloaded once and cached locally due to occasional instability in remote connections (e.g., Zenodo).

Configuration
The pipeline reads `config.yaml` by default. A custom configuration file can be supplied with:

```bash
bga --config /path/to/config.yaml ...
```

The configuration file defines the database root, resource settings, and the Conda environments used by tools that require isolated dependencies:

```yaml
resources:
  trimmomatic_threads: 4
  bakta_threads: 6
  fastani_threads: 8
  amrfinder_threads: 8
  checkm2_threads: 8
  flye_threads: 12
  spades_threads: 8
  spades_memory_gb: 64

environments:
  bakta: "bakta_env"
  mlst: "mlst_env"
  mob_suite: "mob_suite_env"

databases:
  root: "data/db"

assembly:
  min_contig_length: 1000
```

Multiple Conda environments are intentional: several bioinformatics tools have incompatible dependency constraints, so BGA keeps those tools isolated while making the environment names configurable.

🔬 Pipeline Usage
📖 Help menu

```bash
bga --help
```

  🔹 Multiple samples

Create a tab-delimited text file (for example, `samples.tsv`) with this exact
header. Empty fields can be left blank (or written as `NA`), and the input
paths may be relative to the location of this file.

```tsv
sample	species	r1	r2	ONT	PacBio	assembly
SAMPLE_01	klebsiella	reads/SAMPLE_01_R1.fastq.gz	reads/SAMPLE_01_R2.fastq.gz	NA	NA	NA
SAMPLE_02	pseudomonas	NA	NA	reads/SAMPLE_02_ONT.fastq.gz	NA	NA
SAMPLE_03	generic	NA	NA	NA	NA	assemblies/SAMPLE_03.fasta
```

Run all rows with one command. `--outdir` is the parent directory; every
sample is written to its own subdirectory (`/results/SAMPLE_01`, etc.). The
pipeline runs up to three samples in parallel, then starts the next batch of up
to three when the previous batch finishes. `--skip_annotation` and
`--skip_plasmid`, if used, apply to every row.

```bash
bga --sample-file samples.tsv --outdir /results
```

`--samples-file` remains available as an equivalent alias. At the end, the
parent output directory includes `bga_multi_sample_dashboard.html`, with a
comparison table and links to all individual HTML reports.

  🔹 Create a dashboard from existing individual reports

To compare reports generated in separate runs, create a tab-delimited manifest
with `sample` and `report_tsv` columns. TSV paths may be relative to the
manifest location.

```tsv
sample	report_tsv
KPN_assembly	/mnt/d/Proyectos/genomes/Benchmarking/TestBenchmarking/TSV/KPN_assembly_final_report.tsv
Pae_assembly	/mnt/d/Proyectos/genomes/Benchmarking/TestBenchmarking/TSV/Pae_assembly_final_report.tsv
```

Then create the consolidated dashboard without rerunning the analyses:

```bash
bga --generate-multi-dashboard existing_reports.tsv --outdir /results/dashboard
```

The dashboard includes species-specific comparisons for Assembly/QC, taxonomy,
resistome and virulence, plus filters by sample name and species mode. Both the
individual and multi-sample reports share the same light/dark theme.

In **All Samples**, choose a species mode and use **Download selected species
TSV** to export a compiled TSV. The export preserves the union of all headers
present in the original `*_final_report.tsv` files for that species. The file
is created only when the button is clicked and is named
`bga_<species>_compiled_final_reports.tsv`, making it suitable for downstream
statistical analysis or visualization. The download includes Excel's `sep=TAB`
directive so it opens in columns even when the system list separator is not a
tab; command-line parsers should skip that first directive line if necessary.

If the individual HTML report is stored outside the TSV directory, add an
optional `report_html` column with its path. Otherwise, the dashboard shows
`Not available` instead of a broken report link.

For `--sample-file`, the default `--execution-profile laptop` runs one sample
at a time to avoid RAM contention. Use the HPC profile to process batches of up
to three samples, or select an explicit limit after validating the resources:

```bash
# Conservative laptop execution (default)
bga --sample-file samples.tsv --outdir /results --execution-profile laptop

# HPC batches of up to three samples
bga --sample-file samples.tsv --outdir /results --execution-profile hpc

# For a laptop that has been validated for two concurrent samples
bga --sample-file samples.tsv --outdir /results --max-parallel-samples 2
```

For each row, provide either a complete `r1`/`r2` pair, `ONT`, `PacBio`, a
paired-read hybrid with exactly one long-read column, or `assembly`. `ONT` and
`PacBio` cannot be used together, and `assembly` cannot be combined with reads.

🔹 Illumina short reads
```bash
bga \
  --sample SAMPLE_01 \
  --species klebsiella \
  --forward reads_R1.fastq.gz \
  --reverse reads_R2.fastq.gz \
  --outdir /results/SAMPLE_01
```

  🔹 Nanopore reads
```bash
bga \
  --sample SAMPLE_02 \
  --species pseudomonas \
  --nanopore reads.fastq.gz \
  --outdir /results/SAMPLE_02
```

  🔹 PacBio reads
```bash
bga \
  --sample SAMPLE_03 \
  --species generic \
  --pacbio reads.fastq.gz \
  --outdir /results/SAMPLE_03
```

  🔹 Hybrid assembly (ONT or PacBio)
```bash
bga \
  --sample SAMPLE_04 \
  --species klebsiella \
  --forward reads_R1.fastq.gz \
  --reverse reads_R2.fastq.gz \
  #--nanopore reads.fastq.gz \
  #--pacbio reads.fastq.gz \
  --outdir /results/SAMPLE_04
```

  🔹 Assembled genome
```bash
bga \
  --sample SAMPLE_05 \
  --species klebsiella \
  --genome genome.fasta \
  --outdir /results/SAMPLE_04
```

  🔹 Skip annotation and plasmid analysis
```bash
bga \
  --sample SAMPLE_06 \
  --species klebsiella \
  --genome genome.fasta \
  --skip_annotation \
  --skip_plasmid \
  --outdir /results/SAMPLE_05
```

  📊 Output Structure
```bash
outdir/
├── assembly/
├── metrics/
├── taxonomy/
├── annotation/
├── plasmid/
├── resistome/
├── virulence/
├── <sample>_final_report.tsv
└── <sample>_final_report.html
```
The HTML report includes:
Side navigation panel
Module-specific results
Structured visualization
Light/Dark mode 🌗

🧹 Environment Removal
```bash
conda remove --name BGA --all
conda remove --name bakta_env --all
conda remove --name mlst_env --all
conda remove --name mob_suite_env --all
```
---
📚 References
---
Bakta – Genome annotation
Schwengers O, Jelonek L, Dieckmann MA, Beyvers S, Blom J, Goesmann A. Bakta: rapid and standardized annotation of bacterial genomes via alignment-free sequence identification. Microb Genom. 2021;7(11):000685. https://doi.org/10.1099/mgen.0.000685
---
SPAdes – Genome assembly (short reads) 
Prjibelski A, Antipov D, Meleshko D, Lapidus A, Korobeynikov A. Using SPAdes De Novo Assembler. Curr Protoc Bioinformatics. 2020;70(1):e102. https://doi.org/10.1002/cpbi.102 
---
Flye – Long-read assembly 
Freire B, Ladra S, Parama JR. Memory-Efficient Assembly Using Flye. IEEE/ACM Trans Comput Biol Bioinform. 2022;19(6):3564–3577. https://doi.org/10.1109/TCBB.2021.3108843
---
Trimmomatic – Read trimming
Bolger AM, Lohse M, Usadel B. Trimmomatic: a flexible trimmer for Illumina sequence data. Bioinformatics. 2014;30(15):2114-2120. https://doi.org/10.1093/bioinformatics/btu170
---
CheckM2 – Genome quality assessment
Chklovski A, Parks DH, Woodcroft BJ, Tyson GW. CheckM2: a rapid, scalable and accurate tool for assessing microbial genome quality using machine learning. Nat Methods. 2023;20(8):1203-1212. https://doi.org/10.1038/s41592-023-01940-w
---
FastANI – Taxonomic assignment
Jain C, Rodriguez-R LM, Phillippy AM, Konstantinidis KT, Aluru S. High throughput ANI analysis of 90K prokaryotic genomes reveals clear species boundaries. Nat Commun. 2018;9:5114. https://doi.org/10.1038/s41467-018-07641-9
---
Kleborate – Klebsiella genotyping and AMR detection
Lam MMC, Wick RR, Watts SC, Cerdeira LT, Wyres KL, Holt KE. A genomic surveillance framework and genotyping tool for Klebsiella pneumoniae and its related species complex. Nat Commun. 2021;12:4188. https://doi.org/10.1038/s41467-021-24448-3
---
AMRFinderPlus – Antimicrobial resistance detection
Feldgarden M, Brover V, Gonzalez-Escalona N, Frye JG, Haendiges J, Haft DH, Hoffmann M, Pettengill JB, Prasad AB, Tillman GE, Tyson GH, Klimke W. AMRFinderPlus and the Reference Gene Catalog facilitate examination of the genomic links among antimicrobial resistance, stress response, and virulence. Sci Rep. 2021;11:12728. https://doi.org/10.1038/s41598-021-91456-0
---
MOB-suite – Plasmid reconstruction and typing
Robertson J, Nash JHE. MOB-suite: software tools for clustering, reconstruction and typing of plasmids from draft assemblies. Microb Genom. 2018;4(8):e000206. https://doi.org/10.1099/mgen.0.000206
---
VFDB – Virulence factor database
Liu B, Zheng D, Zhou S, Chen L, Yang J. VFDB 2022: a general classification scheme for bacterial virulence factors. Nucleic Acids Res. 2022;50(D1):D912-D917. https://doi.org/10.1093/nar/gkab1107
---

👨‍💻 Author
Developed by Nicolás Forero P.
BGA Pipeline · 2025
Modular and reproducible bacterial genomics analysis framework.

## License

BGA is distributed under the MIT License. See the LICENSE file for details.