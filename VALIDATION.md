# Validation and limitations

**BGA 0.1.0 in development** · Documentation review, 17 December 2026

The review started from [c35692e](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/c35692e). Its [Pages deployment](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/49920246430) succeeded. The new documentation workflow checks the revision shown in each workflow run. Its scope excludes scientific accuracy and end-to-end execution.

## Phase 2 evidence review · 17 December 2026

For [2b4fe49](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/2b4fe494ad4044bec202d9b7312439412033479c), both [documentation and citation checks](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/50102205655) and [Pages deployment](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/50102205880) passed. The public homepage referenced that revision. GitHub Actions used an Ubuntu runner for documentation checks. This does not establish platform support for the analysis software.

## Local documentation checks · 17 December 2026

| Check | Result | Scope |
| --- | --- | --- |
| Documentation checker | Passed | 78 local references in HTML and Markdown, including HTML fragment targets. External URLs and Markdown heading anchors were not tested. |
| Presentation assets | Passed | JavaScript syntax in the site and dashboard directories. All four templates include the citation panel. |
| Citation metadata | Passed | CFF validation with cffconvert 2.0.0 and synchronization with the embedded copy via the citation checker. |
| GitHub configuration | Parsed | PyYAML 6.0.2 read two issue forms and two workflows. Both workflows subsequently passed on GitHub. |

These local checks used Node.js 22 and Python 3.10 on Windows. They did not execute the analysis pipeline.

## Historical benchmarks and version equivalence

### Author confirmation · 17 December 2026

Nicolás Forero Pineda confirmed that the historical benchmarks and the BGA 0.1.0 development candidate reviewed at [2b4fe49](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/2b4fe494ad4044bec202d9b7312439412033479c) used the same analysis core, program versions and reference databases. He identified the visual presentation of the HTML reports as the only difference affecting the reports. This statement documents the author's assessment of equivalence. The review did not independently compare historical installations or rerun the benchmarks.

### Results recorded in the study

The authors' unpublished study materials include two summary tables. The counts below describe rows, which may include overlapping samples. Both tables record elapsed time, peak memory and a process exit status.

| Manuscript source | Rows | Exit status 0 | Elapsed time (min) | Peak memory (GiB) |
| --- | ---: | ---: | ---: | ---: |
| Table 1 · Technical benchmark | 4 | 4/4 | 15.04–17.74 | 6.81–10.91 |
| Table 2 · Biological benchmark | 16 | 16/16 | 5.52–13.30 | 6.55–6.81 |

Ranges are observed minima and maxima, rounded to two decimals. All 20 peak memory values match the original “Maximum resident set size (kbytes)” records in four technical resource logs and 16 biological timing logs. The study's plotting script explicitly interprets those counts as KiB and divides by 1,048,576 to obtain GiB. The logs label the field “kbytes” without specifying a conversion base.

On 17 December 2026, the memory axes in panels 2B and 3B were corrected from “Peak RAM (GB)” to “Peak RAM (GiB)” in the revised TIFFs and manuscript copy. The numerical values and scales were unchanged. Pixel comparisons found no differences outside the label areas. The embedded TIFFs matched the corrected files byte for byte.

The manuscript describes a single compute node with 18 CPU cores and 84 GB of RAM under SLURM. Each technical configuration has one observation. These ranges cannot establish repeatability or predict resource use on other systems.

The biological benchmark covered 16 genomes across seven genera. The manuscript reports agreement on sequence type for 8 of 8 genomes in the comparison subset and on serotype for 3 of 3 genomes in a smaller subset. These are author-reported comparisons with distinct denominators. They do not measure accuracy across all 16 genomes. The editorial review did not recompute the biological metrics.

The metadata workbook linked manuscript IDs to the sample names in both summaries. Elapsed time and peak memory matched for all 20 rows. The 16 genome sizes in Table 2 also matched the biological summary. The four sizes in Table 1 were checked against the workbook only because the technical summary omitted that field.

### Record coverage and provenance

Each summary had unique sample names within its own table. All 16 biological rows and all 4 technical rows had corresponding HTML and final TSV files. The biological directory contained 19 HTML files and 19 final TSV files. Three additional report pairs came from a separate multi-sample dashboard directory. All three input files matched files already represented in the 16-row summary by SHA-256. The additional reports are excluded to avoid double counting. Their output files are not identical copies, and the input match alone does not establish output equivalence.

Table 1 of [Hetland et al. (2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12160537/) lists isolate `NK_H1_002` under BioSample accession `SAMEA113604970` in a Norwegian collection ([DOI 10.1128/mra.00931-24](https://doi.org/10.1128/mra.00931-24)). The study workbook maps this isolate label to the technical benchmark entry `Kpn_Hybrid`. The same label appears in the local filenames. The accession identifies the published sample. The workbook, summary and reviewed logs do not independently identify the exact files used in the benchmark.

Figure 4 depicts the historical individual HTML report. Its displayed generation time (29 July 2026, 20:13), sample ID, input identifier and section headings match the archived HTML. The timestamp belongs to the report. It does not date the screenshot or identify a source commit.

Both summary files have local modification dates of 30 July 2026. The accompanying source archive identifies [afd10dc](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/afd10dc96aa5494188163b823fab931aa1714c0f), dated 6 August 2026. File timestamps cannot prove execution dates. Neither the archive nor the author's confirmation identifies the exact Git commit used for the runs. The dataset's archive date likewise does not establish when the authors first used those data.

A zero exit status describes the recorded process. It cannot establish whether every module completed, whether results agree with a reference, or whether the current revision reproduces those results. The exact source revision for these tables remains unconfirmed. The manuscript, figures and source records are outside this repository.

### Public benchmark records

On 17 December 2026, we checked the 20 unique IDs in column A of the study workbook's Metadata sheet against the European Nucleotide Archive (ENA). The four technical IDs match Table 1 and the sixteen biological IDs match Table 2 in the same order. Nineteen IDs matched the primary accession directly. ENA lists the remaining ID, `NK_H1_002`, as the alias of BioSample `SAMEA113604970`, consistent with the publication cited above.

The row numbers below refer to the Metadata sheet, including its header. A run identifies a sequencing record. A BioSample identifies a sample and may correspond to multiple records. These matches establish the public references. They do not establish the identity of local files or the exact assembly version.

| Row | Benchmark | Workbook ID | ENA record | Record type |
| ---: | --- | --- | --- | --- |
| 2 | Technical | `SRR4046827` | [SRR4046827](https://www.ebi.ac.uk/ena/browser/view/SRR4046827) | Run |
| 3 | Technical | `NK_H1_002` | [SAMEA113604970](https://www.ebi.ac.uk/ena/browser/view/SAMEA113604970) | BioSample |
| 4 | Technical | `ERR13600344` | [ERR13600344](https://www.ebi.ac.uk/ena/browser/view/ERR13600344) | Run |
| 5 | Technical | `SRR7004934` | [SRR7004934](https://www.ebi.ac.uk/ena/browser/view/SRR7004934) | Run |
| 6 | Biological | `SAMEA121851467` | [SAMEA121851467](https://www.ebi.ac.uk/ena/browser/view/SAMEA121851467) | BioSample |
| 7 | Biological | `SAMEA122509945` | [SAMEA122509945](https://www.ebi.ac.uk/ena/browser/view/SAMEA122509945) | BioSample |
| 8 | Biological | `SAMEA122512583` | [SAMEA122512583](https://www.ebi.ac.uk/ena/browser/view/SAMEA122512583) | BioSample |
| 9 | Biological | `SAMEA122512588` | [SAMEA122512588](https://www.ebi.ac.uk/ena/browser/view/SAMEA122512588) | BioSample |
| 10 | Biological | `SAMEA122512590` | [SAMEA122512590](https://www.ebi.ac.uk/ena/browser/view/SAMEA122512590) | BioSample |
| 11 | Biological | `SAMEA122785886` | [SAMEA122785886](https://www.ebi.ac.uk/ena/browser/view/SAMEA122785886) | BioSample |
| 12 | Biological | `SAMEA122785888` | [SAMEA122785888](https://www.ebi.ac.uk/ena/browser/view/SAMEA122785888) | BioSample |
| 13 | Biological | `SAMN55360155` | [SAMN55360155](https://www.ebi.ac.uk/ena/browser/view/SAMN55360155) | BioSample |
| 14 | Biological | `SAMN56446606` | [SAMN56446606](https://www.ebi.ac.uk/ena/browser/view/SAMN56446606) | BioSample |
| 15 | Biological | `SAMN56446622` | [SAMN56446622](https://www.ebi.ac.uk/ena/browser/view/SAMN56446622) | BioSample |
| 16 | Biological | `SAMN56457827` | [SAMN56457827](https://www.ebi.ac.uk/ena/browser/view/SAMN56457827) | BioSample |
| 17 | Biological | `SAMN57150091` | [SAMN57150091](https://www.ebi.ac.uk/ena/browser/view/SAMN57150091) | BioSample |
| 18 | Biological | `SAMN57332324` | [SAMN57332324](https://www.ebi.ac.uk/ena/browser/view/SAMN57332324) | BioSample |
| 19 | Biological | `SAMN60140114` | [SAMN60140114](https://www.ebi.ac.uk/ena/browser/view/SAMN60140114) | BioSample |
| 20 | Biological | `SAMN60158266` | [SAMN60158266](https://www.ebi.ac.uk/ena/browser/view/SAMN60158266) | BioSample |
| 21 | Biological | `SAMN60643761` | [SAMN60643761](https://www.ebi.ac.uk/ena/browser/view/SAMN60643761) | BioSample |

## Internal manuscript review

On 17 December 2026, Nicolás Forero Pineda (Universidad El Bosque, Grupo de investigación RAEH) reported the team's agreement with the scientific and functional revisions to the BGA manuscript. The manuscript had not been submitted to a journal at the time of that confirmation.

This record attributes the confirmation to the author who communicated it. It does not document separate sign-offs by individual coauthors, independent reproduction of the results or a decision to release the software. The historical commit and the provenance of the local hybrid files remain subject to the limitations above.

The [independent functional review](INDEPENDENT_REVIEW.md) remains pending. The [limitations submitted for acceptance](RELEASE_CHECKLIST.md#limitations-submitted-for-acceptance) describe how these evidence gaps affect public claims. The maintainer has yet to record a [release decision](RELEASE_CHECKLIST.md#release-decision) for a specific revision.

### Phase 2 review checklist

- [x] Record author-confirmed equivalence and distinguish it from exact commit identification.
- [x] Reconcile manuscript timing and memory values with both summaries.
- [x] Account for the three additional report pairs and document the local hybrid identifier.
- [x] Reconcile the 20 memory records with the plotting convention and identify the interface in Figure 4.
- [x] Cite the published isolate label and its BioSample accession in the manuscript and validation record.
- [x] Reconcile all 20 workbook IDs with public ENA metadata.
- [ ] Confirm the provenance of the local hybrid files from the original study records or retain the explicit limitation in the supplement.
- [x] Correct the memory labels in panels 2B and 3B and verify the corrected figures in the manuscript copy.
- [ ] Record the historical commit if recoverable. Otherwise retain the explicit limitation in both records.
- [x] Record the team's internal agreement with the manuscript revisions, including the reporting author, date and scope.
- [x] Disclose the pending independent assessment and the limits of the available functional evidence in the [release notes](RELEASE_NOTES.md#evidence-and-limitations).
- [ ] Document any detailed review of the comparison subsets, reference sources and reported metrics, including reviewer, date and unresolved limitations.
- [ ] Record the decision on candidate readiness separately from approval of the historical evidence.

## Evidence from the baseline review

The following observations refer to [b486c212babf](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/b486c212babfe543b76fec54da17e4490920607e). They have not all been repeated on the current revision.

| Area | Observation | Scope |
| --- | --- | --- |
| Python syntax | 20 tracked Python files parsed without syntax errors. | Static checks only. |
| Documentation | 44 local references checked across the two HTML pages. No unresolved local targets or duplicate IDs found. | Baseline pages only. |
| Individual reports | 268 existing status and detail rows matched across three local HTML comparisons. | Presentation fidelity only. No sample files are included here. |
| Offline interface | Edge checks covered widths of 320, 390, 1024 and 1440 pixels. Both report types displayed without external scripts. | Browser-specific checks of existing results. |
| Multi-sample reports | The sample fixture displayed 21 status cells. Table controls and SVG, PNG, TSV and print exports were exercised. | One three-sample example. |
| Public site | GitHub Pages published the baseline successfully. | Site deployment only. |

## Citation review

- The software DOI `10.5281/zenodo.25308095` is reserved and unpublished. It appears in the citation message. The published dataset DOI `10.5281/zenodo.21781105` belongs to the data reference alone.
- The ORCID matches the creator identifier on the [Zenodo dataset record](https://zenodo.org/records/21781105). The author supplied the current affiliation.
- The citation file passed the [official CFF 1.2.0 schema](https://github.com/citation-file-format/citation-file-format/blob/1.2.0/schema.json) check. The local consistency check confirmed version 0.1.0 across the package, report metadata, citation file, site and documentation.
- Edge displayed the four citation formats for both works at 320, 390 and 1440 pixels in the homepage, guide, staged guide and two fictional offline reports. Checks covered clipboard text with a simulated clipboard, blocked clipboard access, the BibTeX and RIS downloads and the software CFF download. Downloaded CFF content matched the source.
- The local Pages build used the baseline revision for testing. The deployed site uses the revision associated with its Pages build. Browser clipboard permissions depend on the user's environment.

## What remains unverified

- The three existing execution-status tests were identified, but no passing result for this candidate was established in this review.
- This review did not run a new performance benchmark, certify end-to-end platform support or independently assess reproducibility or biological accuracy.
- Rendering in other browsers, screen-reader behavior, and import into specific reference managers have not been independently certified.
- Data availability, tool versions and run duration depend on the original records. Missing information must not be interpreted as a negative biological result.

## Interpreting these checks

These observations support a review of the documentation and reporting interface. They do not establish scientific validity or readiness for clinical or diagnostic use. Record the exact release identifier, review date, scope, reviewer and unresolved issues with any future validation evidence.
