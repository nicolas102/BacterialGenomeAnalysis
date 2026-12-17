<div align="center">
  <img src="docs/logo.png" width="190" alt="BGA logo">

# BGA · Bacterial Genome Analysis

[![Pages](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/workflows/pages.yml/badge.svg)](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-496818)](LICENSE)
[![Platform: Linux](https://img.shields.io/badge/platform-Linux-333f45)](https://nicolas102.github.io/BacterialGenomeAnalysis/#platforms)
[![Development version 0.1.0](https://img.shields.io/badge/development-0.1.0-37596c)](CHANGELOG.md)
[![Software DOI reserved](https://img.shields.io/badge/Zenodo-DOI%20reserved-53687a)](#how-to-cite-bga)
[![Documentation checks](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/workflows/documentation.yml/badge.svg)](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/workflows/documentation.yml)

[Project website][bga-site] · [Individual report](#individual-html-report) · [Dashboard](#multi-sample-dashboard) · [How to cite BGA](#how-to-cite-bga) · [References](#references)

</div>

[bga-site]: https://nicolas102.github.io/BacterialGenomeAnalysis/

**0.1.0 in development** · [Draft release notes](RELEASE_NOTES.md) · [Changelog](CHANGELOG.md) · [Validation and limitations](VALIDATION.md) · [Citation metadata](CITATION.cff)

The first release is under review. See the [benchmark sources](VALIDATION.md#public-benchmark-records) for the public records behind the historical study.

BGA is a modular Python project for bacterial genome analysis. It accepts sequencing reads or assembled genomes and presents results in interactive HTML reports and structured TSV summaries.

## Project overview

| Area | Scope |
| --- | --- |
| Input | Illumina, Nanopore, PacBio and assembled genomes |
| Genome quality | Read quality control, assembly and genome quality assessment |
| Genome profiles | Taxonomy, functional annotation, resistance, virulence factors and plasmids |
| Reports | Interactive HTML with light and dark themes, tab-separated summaries |
| Platform | Linux, Ubuntu 20.04+ recommended. The project also documents SLURM environments. |

## Individual HTML report

Open `<sample>_report.html` in a browser. Each report is a standalone file with light and dark themes, a collapsible mobile menu and offline charts and tables.

![Individual report for fictional Sample A with assembly metrics, quality indicators and module status](docs/individual-demo.png)

*Illustrative data only.* **Overview** shows genome size, contig count and N50. Separate bars show completeness and contamination. The ring counts module outcomes, including skipped or unavailable modules. Select a module card to open its details.

- **Tables:** Search, sort, adjust row spacing and choose columns. TSV downloads include matching rows across all pages and only the visible columns.
- **Figures:** Save the quality and status graphics as SVG or PNG.
- **PDF:** In **Export**, choose the overview or full report and select **Save as PDF** in the print dialog. The full report includes every row and column regardless of table filters.

[Read the individual report guide](https://nicolas102.github.io/BacterialGenomeAnalysis/guide.html#individual)

## Multi-sample dashboard

Open `bga_multi_sample_dashboard.html` in a browser. Its charts, fonts and controls work offline. The sidebar groups 13 views under General, Genome analysis, Reports and Documentation.

![BGA dashboard with three fictional samples, two completed and one with a warning](docs/dashboard-demo.png)

*Illustrative data only.* The top cards show sample outcomes. The matrix below shows each module separately. A dash means the status was not recorded.

| Task | Where to look |
| --- | --- |
| Review a batch | **Overview** separates execution status from completeness, contamination and mean N50. |
| Inspect a sample | Select its name in **Module status** or open **Individual reports**. Keep the linked reports in their original relative locations. |
| Compare records | **All samples** offers search, group filters, sorting, pagination, a column chooser and compact rows. |
| Save a figure | Use **SVG** or **PNG** beside a chart. **Export → Overview · PDF** opens the browser print dialog. |
| Save a table | **Export → Table · TSV** saves filtered rows across pages and visible columns. The group download in **All samples** retains the original compiled fields. |

[Read the dashboard guide](https://nicolas102.github.io/BacterialGenomeAnalysis/guide.html#dashboard)

## Repository map

| Location | Contents |
| --- | --- |
| [bga_pipeline/](bga_pipeline/) | Python package and reporting modules |
| [docs/](docs/) | Public website, guide, styles and logo |
| [.github/workflows/](.github/workflows/) | GitHub Pages deployment |
| [LICENSE](LICENSE) | MIT license |

## Quick installation

### Requirements
Requirements:
Conda or Mambaforge installed

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis
python install.py
```

## Installation

### Clone the repository

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis
```

### Create main environment

```bash
mamba env create -f environment.yml
conda activate BGA
```



```bash
mamba create -n bakta_env -c conda-forge -c bioconda bakta=1.12.0 pyhmmer=0.12.0
mamba create -n mlst_env -c conda-forge -c bioconda mlst
mamba create -n mob_suite_env -c conda-forge -c bioconda mob_suite=3.1.9
mamba create -n checkm2_env -c conda-forge -c bioconda --strict-channel-priority checkm2=1.1.0
mamba create -n kleborate_env -c conda-forge -c bioconda --strict-channel-priority kleborate=3.1.3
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
CheckM2 reference database (v1.1.0 compatible)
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
  checkm2: "checkm2_env"
  kleborate: "kleborate_env"
  bakta: "bakta_env"
  mlst: "mlst_env"
  mob_suite: "mob_suite_env"

databases:
  root: "data/db"

assembly:
  min_contig_length: 1000
```

For existing installations, create checkm2_env and kleborate_env using the commands above and reinstall BGA in editable mode with `python -m pip install -e . --no-deps`. The main environment no longer needs to supply either executable. BGA locates the downloaded CheckM2 DIAMOND database under `data/db/checkm2_db`; use a fresh analysis output directory when validating the update.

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
resistome and virulence, plus a full-table search and a group filter. Both
individual and multi-sample reports offer light and dark themes.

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
└── <sample>_report.html
```
See the [individual HTML report](#individual-html-report) for navigation and export options.

🧹 Environment Removal
```bash
conda remove --name BGA --all
conda remove --name bakta_env --all
conda remove --name mlst_env --all
conda remove --name mob_suite_env --all
conda remove --name checkm2_env --all
conda remove --name kleborate_env --all
```

### Module execution status

| Status | Meaning |
| --- | --- |
| 🟢 Completed | Module executed successfully (including valid zero-hit results). |
| 🔴 Failed | Module execution or required output validation failed. |
| 🟡 Warning | Execution finished with partial results or warnings. |
| ⚪ Skipped | Module intentionally omitted. |
| ⚫ Not available | Results unavailable, e.g. because an upstream module failed. |

The single-sample report and multi-sample dashboard reflect execution status. A failed optional module does not prevent the other modules from running. The final TSV stores machine-readable `Status: <module>` columns. If Kleborate fails, virulence results are not available; no absence of virulence factors is inferred. Check the sample pipeline log for CheckM2 and the resistome-specific log for Kleborate.

## How to cite BGA

**Nicolás Forero Pineda** · Universidad El Bosque, Grupo de investigación RAEH · [ORCID 0000-0003-2421-5674](https://orcid.org/0000-0003-2421-5674)

Use the revision you actually evaluated. This example cites the public code baseline for **0.1.0**. The [release decision](RELEASE_CHECKLIST.md#release-decision) records its scope and limitations.

**Software DOI (reserved on Zenodo)** `10.5281/zenodo.25308095`. The record is unpublished. Cite the source revision until the DOI is active.

> Forero Pineda, N. (2026). *BGA: Bacterial Genome Analysis* (Version 0.1.0, in development, commit de8022e0042e) [Computer software]. GitHub. [Source snapshot](https://github.com/nicolas102/BacterialGenomeAnalysis/tree/de8022e0042e8a8413cc325cf2fa06fd628ccf5d)

[Copy APA, BibTeX, Vancouver or RIS](https://nicolas102.github.io/BacterialGenomeAnalysis/guide.html#citation) or open [CITATION.cff](CITATION.cff). The same citation panel is available offline under **Cite & references** in both HTML reports.

### External databases

If you used the August 2026 dataset, cite it separately from the software:

> Forero Pineda, N. (2026). *Bacterial Genome Analyzer (BGA - Pipeline) - External Databases* [Data set]. Zenodo. [https://doi.org/10.5281/zenodo.21781105](https://doi.org/10.5281/zenodo.21781105)

The [Zenodo dataset record](https://zenodo.org/records/21781105) identifies one edition of the external databases. Cite the edition you used and the relevant original publications below. This DOI does not identify BGA software.

## References

**Bakta – Genome annotation**<br>
Schwengers O, Jelonek L, Dieckmann MA, Beyvers S, Blom J, Goesmann A. Bakta: rapid and standardized annotation of bacterial genomes via alignment-free sequence identification. Microb Genom. 2021;7(11):000685. [DOI](https://doi.org/10.1099/mgen.0.000685)

**SPAdes – Genome assembly (short reads)**<br>
Prjibelski A, Antipov D, Meleshko D, Lapidus A, Korobeynikov A. Using SPAdes De Novo Assembler. Curr Protoc Bioinformatics. 2020;70(1):e102. [DOI](https://doi.org/10.1002/cpbi.102)

**Flye – Long-read assembly**<br>
Freire B, Ladra S, Parama JR. Memory-Efficient Assembly Using Flye. IEEE/ACM Trans Comput Biol Bioinform. 2022;19(6):3564–3577. [DOI](https://doi.org/10.1109/TCBB.2021.3108843)

**Trimmomatic – Read trimming**<br>
Bolger AM, Lohse M, Usadel B. Trimmomatic: a flexible trimmer for Illumina sequence data. Bioinformatics. 2014;30(15):2114-2120. [DOI](https://doi.org/10.1093/bioinformatics/btu170)

**CheckM2 – Genome quality assessment**<br>
Chklovski A, Parks DH, Woodcroft BJ, Tyson GW. CheckM2: a rapid, scalable and accurate tool for assessing microbial genome quality using machine learning. Nat Methods. 2023;20(8):1203-1212. [DOI](https://doi.org/10.1038/s41592-023-01940-w)

**FastANI – Taxonomic assignment**<br>
Jain C, Rodriguez-R LM, Phillippy AM, Konstantinidis KT, Aluru S. High throughput ANI analysis of 90K prokaryotic genomes reveals clear species boundaries. Nat Commun. 2018;9:5114. [DOI](https://doi.org/10.1038/s41467-018-07641-9)

**Kleborate – Klebsiella genotyping and AMR detection**<br>
Lam MMC, Wick RR, Watts SC, Cerdeira LT, Wyres KL, Holt KE. A genomic surveillance framework and genotyping tool for Klebsiella pneumoniae and its related species complex. Nat Commun. 2021;12:4188. [DOI](https://doi.org/10.1038/s41467-021-24448-3)

**AMRFinderPlus – Antimicrobial resistance detection**<br>
Feldgarden M, Brover V, Gonzalez-Escalona N, Frye JG, Haendiges J, Haft DH, Hoffmann M, Pettengill JB, Prasad AB, Tillman GE, Tyson GH, Klimke W. AMRFinderPlus and the Reference Gene Catalog facilitate examination of the genomic links among antimicrobial resistance, stress response, and virulence. Sci Rep. 2021;11:12728. [DOI](https://doi.org/10.1038/s41598-021-91456-0)

**MOB-suite – Plasmid reconstruction and typing**<br>
Robertson J, Nash JHE. MOB-suite: software tools for clustering, reconstruction and typing of plasmids from draft assemblies. Microb Genom. 2018;4(8):e000206. [DOI](https://doi.org/10.1099/mgen.0.000206)

**VFDB – Virulence factor database**<br>
Liu B, Zheng D, Zhou S, Chen L, Yang J. VFDB 2022: a general classification scheme for bacterial virulence factors. Nucleic Acids Res. 2022;50(D1):D912-D917. [DOI](https://doi.org/10.1093/nar/gkab1107)

## Contributing

[Open an issue](https://github.com/nicolas102/BacterialGenomeAnalysis/issues/new/choose) for a public question or improvement. Use fictional examples. For sensitive reports, follow the [security policy](SECURITY.md).

Read the [contribution guide](CONTRIBUTING.md) and [code of conduct](CODE_OF_CONDUCT.md) before submitting a change.

## Author and license

Developed by [Nicolás Forero Pineda](https://orcid.org/0000-0003-2421-5674), Universidad El Bosque, Grupo de investigación RAEH. Distributed under the [MIT License](LICENSE).
