# literature-monitor

Automated literature monitoring pipeline for the [Metabioinfomics Lab](https://www.metabioinfomicslab.it/). Fetches recent preprints from bioRxiv and publications from PubMed, scores them against configurable keyword sets, and produces a ranked Markdown report — highlighting high-interest papers based on usage stats, Altmetric scores, and version activity.

Covers research topics including anaerobic digestion, genome-scale metabolic modelling, metagenomics, single-cell omics, volatile fatty acids, and CO₂ valorisation.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Usage

```bash
# Default: last 14 days
.venv/bin/python monitor.py

# Custom time window
.venv/bin/python monitor.py --days 7

# Custom output directory
.venv/bin/python monitor.py --days 30 --output reports/
```

Reports are saved to `reports/YYYY-MM-DD.md`. All keywords and thresholds are in `config.yaml`.
