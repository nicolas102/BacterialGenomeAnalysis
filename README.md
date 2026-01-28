<div align="center">
  <img src="https://github.com/user-attachments/assets/65e7356b-d81b-40fa-b8a5-94cf5ae68603" height="250" width="250"><br/>
</div>


***
# 🧬 BGA - Bacterial Genome Analysis

**BGA - Bacterial Genome Analysis** es un *pipeline automatizado para el análisis de genomas bacterianos*, que integra control de calidad, ensamblaje, anotación, análisis de resistoma y factores de virulencia, así como la asignación taxonómica mediante **FastANI**.


***
## 🚀 Características principales

- **Control de calidad** de lecturas (Illumina, ONT o híbrido)
- **Ensambles** con *SPAdes*, o *Flye* (según tipo de lectura)
- **Evaluación de calidad genómica** con *CheckM2*
- **Asignación taxonómica** mediante *FastANI*
- **Anotación funcional** con *Bakta*
- **Resistoma** (genes de resistencia a antibióticos) con *Kleborate* o *AMRFinder Plus*
- **Factores de virulencia** (VFDB)
- **Reportes integrados**:
  - `.tsv` resumen tabular
  - `.html` interactivo con modo claro/oscuro


## 🧩 Instalación manual

Primero, clona el repositorio y crea el entorno con **mamba** o **conda**:

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis

mamba env create -f environment.yml
conda activate BGA_pipeline
mamba create -n bakta_env -c conda-forge -c bioconda bakta=1.11.4 pyhmmer=0.11.4
mamba create -n mlst_env -c conda-forge -c bioconda mlst
mamba create -n mob_suite_env -c conda-forge -c bioconda mob_suite=3.1.9

```

### Instalación rápida

Requisitos:
- Conda o Mambaforge instalado

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis
python install.py
```

```bash
git clone https://github.com/nicolas102/BacterialGenomeAnalysis.git
cd BacterialGenomeAnalysis

python install.py
conda activate BGA
pip install -e .

bga --help
```

## 🗂️ Instalación de bases de datos

Antes del primer análisis, instala las bases de datos necesarias:

```bash
python main.py --install_db
```

Esto descargará e instalará automáticamente:

VFDB (virulencia)

Bakta (anotación)

FastANI (taxonomía)

Nota: Automaticamente quedaran guardados en la ruta ``` data/db ```, en el path del pipeline

Nota 2: “External databases were downloaded once and cached locally due to instability of remote Zenodo connections during automated pipeline execution.”

## 🔬 Ejecución del pipeline
🔹 Lecturas cortas (Illumina)
```bash
python main.py \
  --sample EFM_01 \
  --species klebsiella \
  --forward reads_R1.fastq.gz \
  --reverse reads_R2.fastq.gz \
  --outdir /resultados/EFM_01
```
🔹 Lecturas largas (ONT/PacBio)
```bash
python main.py \
  --sample EFM_02 \
  --species pseudomonas \
  --long_reads ont_reads.fastq.gz \
  --outdir /resultados/EFM_02
```
🔹 Ensamble híbrido (Illumina + ONT)
```bash
python main.py \
  --sample EFM_03 \
  --species generic \
  --forward reads_R1.fastq.gz \
  --reverse reads_R2.fastq.gz \
  --long_reads ont_reads.fastq.gz \
  --outdir /resultados/EFM_03
```
🔹 Genoma ensamblado (sin lecturas)
```bash
python main.py \
  --sample EFM_04 \
  --species klebsiella \
  --genome genome.fasta \
  --outdir /resultados/EFM_04
```

## 📊 Salidas generadas

Cada análisis produce una carpeta con la siguiente estructura:
```bash
outdir/
├── assembly/
├── metrics/
├── taxonomy/
├── annotation/
├── resistome/
├── virulence/
├── <sample>_final_report.tsv
└── <sample>_final_report.html
```

El archivo HTML incluye un panel de navegación lateral con:

Información general del análisis

Resultados de cada módulo

Reportes interactivos en modo claro u oscuro 🌗

## 🧹 Desinstalación del entorno

Si deseas eliminar completamente el entorno:
```bash
conda remove --name BGA_pipeline --all
conda remove --name bakta_env --all
conda remove --name mlst_env --all
conda remove --name mob_suite_env --all
```

### 👨‍💻 Créditos

Desarrollado por N. Forero P.
Proyecto BGA Pipeline · 2025
💡 Diseño modular compatible con sistemas HPC (SLURM y Conda).

### 📜 Licencia

Distribuido bajo la licencia MIT.
Consulta el archivo LICENSE
 para más detalles.
