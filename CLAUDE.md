# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

Automated literature monitoring system for the **Metabioinfomics Lab** (https://www.metabioinfomicslab.it/). The system tracks emerging research and high-interest preprints in microbiology and bioinformatics, with emphasis on anaerobic digestion microbial communities.

Active lab projects to keep in mind: **SIGMA**, **C3AnaeroBi**, and **AI4AD**. See descriptions below.

The output of this system should include a report with short descriptions and links to relevant literature organized according the topics of interest of the lab.

---

## Research Focus & Keywords

### Primary topics
- Genome-scale metabolic models (GEMs) of anaerobic microbial communities
- Anaerobic digestion (AD) plant microbiology
- Metagenomics and metatranscriptomics of AD systems
- Flux balance analysis (FBA) applied to microbial consortia
- Methanogenic archaea ecology and metabolism
- Volatile fatty acids (VFAs) and platform chemical production
- Microbial coalescence in anaerobic environments
- Single-cell omics of anaerobic microbiomes

### Search keyword sets
Use these in boolean combinations when querying APIs:

**Core process**: `anaerobic digestion`, `biogas`, `methane production`  
**Modelling**: `genome-scale model`, `flux balance analysis`, `metabolic reconstruction`, `constraint-based model`  
**Omics**: `metagenomics`, `metatranscriptomics`, `binning`, `MAG` (metagenome-assembled genome), `single-cell`  
**Ecology**: `coalescence`, `microbial community`, `methanogenic archaea`, `syntrophy`  
**Chemistry**: `volatile fatty acids`, `VFA`, `platform chemicals`, `acetate`, `propionate`, `butyrate`  
**Organisms**: `Methanobacterium`, `Methanosarcina`, `Methanosaeta`, `Syntrophomonas`, `Clostridium`
**AI/ML & process control**: `machine learning`, `deep learning`, `LSTM`, `random forest`, `gradient boosting`, `explainable AI`, `digital twin`, `soft sensor`, `fault detection`, `real-time monitoring`, `process control`, `data-driven model`, `methane yield prediction`, `biogas yield prediction`, `feedstock characterization`

---

## Data Sources

### bioRxiv / medRxiv API
Base URL: `https://api.biorxiv.org`

Key endpoints:
- **Date range query**: `GET /details/{server}/{date1}/{date2}/{cursor}/json`  
  `server` = `biorxiv` or `medrxiv`, dates in `YYYY-MM-DD`, cursor paginates by 100
- **Single paper**: `GET /details/{server}/{doi}/na/json`
- **Usage stats**: `GET /usage/{server}/{doi}` — returns abstract views and full-text downloads (use this to detect high-interest preprints)

Response fields per paper: `title`, `authors`, `doi`, `date`, `abstract`, `category`, `version`, `published` (DOI if peer-reviewed, else `"NA"`).

Relevant bioRxiv categories to filter: `microbiology`, `bioinformatics`, `genomics`, `systems biology`, `ecology`.

### PubMed / NCBI Entrez API
Base URL: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/`

- **Search**: `GET esearch.fcgi?db=pubmed&term={query}&retmode=json&retmax=50&sort=pub+date`
- **Fetch abstracts**: `GET efetch.fcgi?db=pubmed&id={pmids}&rettype=abstract&retmode=xml`
- No API key required for low-volume use; add `&api_key=` for >3 req/s.

### Altmetric (attention scores)
- `GET https://api.altmetric.com/v1/doi/{doi}` — returns `score`, `cited_by_tweeters_count`, `readers_count`, `downloads` where available. No key needed for basic lookups.

---

## Detecting High-Interest Preprints

A preprint is considered high-interest if **any** of the following:
1. bioRxiv usage stats show abstract views > 1000 or PDF downloads > 200 within 30 days of posting
2. Altmetric score > 20 within 2 weeks of posting
3. Version count ≥ 3 (indicates community engagement / revision cycles)
4. `published` field transitions from `"NA"` to a DOI (recently accepted to a journal)

Prioritize preprints where `version = "1"` and date is within the last 14 days — these are the freshest findings.

---

## Filtering & Deprioritisation Rules

Apply these rules during scoring to reduce noise:

- **Eukaryote-focused**: discard or heavily penalise papers centred on eukaryotic organisms (plants, fungi, animals, human host). The lab works exclusively with prokaryotic communities.
- **Gut microbiome / food fermentation only**: deprioritise unless the paper introduces a method (binner, annotator, metabolic reconstruction tool) directly transferable to AD systems.
- **Clinical / medical framing**: discard papers where the primary context is disease, therapeutics, or patient cohorts — even if anaerobic bacteria are mentioned.
- **Generic ML with no microbiology link**: deprioritise AI/ML papers that benchmark on standard datasets with no connection to bioprocess or microbial systems.
- **Low keyword specificity**: if a paper matches only broad terms (`microbial community`, `acetate`) with no AD-specific signal, keep it only if the Altmetric or usage score is high.

---

## Running the Pipeline

```bash
# First-time setup
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Run (default: last 14 days)
.venv/bin/python monitor.py

# Custom window
.venv/bin/python monitor.py --days 7
.venv/bin/python monitor.py --days 30 --output reports/
```

Output is saved to `reports/YYYY-MM-DD.md`. All keywords and thresholds are in `config.yaml` — edit that file to tune relevance without touching Python code.

---

## Workflow Design

When building or running the monitoring pipeline, follow this order:

1. **Fetch recent preprints** from bioRxiv (last 7–14 days) filtered to relevant categories
2. **Keyword-score each abstract** against the keyword sets above — count hits, weight core-process and modelling terms higher
3. **Retrieve usage stats** for top-scoring abstracts using the usage endpoint
4. **Cross-check PubMed** for the same keyword set to catch journal publications missed by bioRxiv
5. **Rank and report**: sort by composite score (keyword relevance × attention signal), output title, DOI, date, abstract snippet, and metrics

Output should be human-readable (Markdown table or structured text) and optionally saved to a dated file like `reports/YYYY-MM-DD.md`.

---

## Lab Alignment Notes

- The lab studies all three systems — anaerobic digestion, fermented food, human gut — but **this monitoring project is scoped to AD and anaerobic environments only**. Filter out papers focused solely on gut microbiome or food fermentation unless they introduce methods transferable to AD.
- The lab uses both wet-lab and computational approaches; flag papers that introduce new bioinformatics tools (binners, annotators, metabolic reconstruction pipelines) as high-priority even if keyword score is moderate.
- Coalescence (the merging of microbial communities) is a niche but strategic topic for the lab — do not filter it out even when co-keyword signal is low.


---

## Short Descriptions of Lab Projects

**SIGMA** — *Single-cell Genomics and Metabolic modeling for tailored microbial consortia design* (PI: Laura Treu, €175k, 30 months from Feb 2024). Isolates unculturable anaerobes from AD and biogas-upgrading microbiota using microfluidic single-cell genomics, maps phage-host interactions, and reconstructs metabolic networks via flux balance analysis. Aims to design synthetic microbial consortia for improved CO₂ fixation and biofuel production.

**C3AnaeroBi** — *Biological carbon capture via anaerobic microorganisms* (PI: Laura Treu, €1.6M, 60 months from Mar 2026). Combines single-cell sequencing, phage-microbe interaction analysis, and metabolic flux modelling to understand and engineer anaerobic communities that convert gaseous carbon (CO₂, CO) into biomethane, acetate, and butyrate. Targets ≥10% improvement in gaseous carbon fixation efficiency.

**AI4AD** — Develops an AI-based predictive system to optimize anaerobic digestion of agro-industrial feedstocks, improving biogas and biomethane production through CO₂ conversion with renewable hydrogen. Analyzes real-time process data to predict performance variations and support intelligent control of industrial AD plants, with goals of reducing CO₂ emissions and promoting a circular, low-carbon economy.

