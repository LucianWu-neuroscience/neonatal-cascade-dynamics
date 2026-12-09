# Cooperative and competitive cascade dynamics in neonatal structural brain networks

This repository contains custom cascade-simulation code and non-identifiable source data associated with the manuscript:

**Cooperative and competitive cascade dynamics reveal multiscale maturation of human neonatal structural brain networks**

The study applies single-seed, cooperative two-seed and competitive two-seed cascade models to neonatal structural connectomes reconstructed from diffusion MRI. The released materials support reproducibility of the cascade-simulation framework and selected figure-level results.

## Repository contents

```text
code/
  requirements.txt
  spreading_code/
    single_seed.py
    single_seed_threshold.py
    double_seed_coo.py
    double_seed_com.py
    threshold_statistic.ipynb

source_data/
  Fig2/   Group cascade matrices, regional summaries and paired distributions
  Fig3/   Revised PMA results and fitted curves
  Fig4/   Regional and global birth-group comparison statistics
  Fig5/   Feature-importance summaries and reported correlations
  Fig7/   PC1, PLS1, BrainSMASH, and enrichment and cell-type results
  manuscript_tables/
  supplementary_figures/
  supplementary_tables/
```

## Data availability and privacy

The original neonatal MRI data were obtained from the Developing Human Connectome Project (dHCP; third data release, v3.0) and are available to registered users through the dHCP data portal:

https://data.developingconnectome.org/

Raw dHCP imaging data, subject identifiers and subject-level clinical or demographic tables are not redistributed in this repository. Files containing dHCP-style subject identifiers, local computer paths or individual-level metadata were excluded from this public release. The `source_data/` folder contains group-level, ROI-level or feature-summary files intended to support figure-level reproducibility without exposing direct subject identifiers.

Allen Human Brain Atlas resources used for transcriptomic annotation are publicly available from the Allen Brain Map:

https://human.brain-map.org/

## Software environment

The cascade-simulation scripts were developed for Python 3 and use standard scientific Python packages listed in `code/requirements.txt`.

Install dependencies with:

```bash
pip install -r code/requirements.txt
```

Before running the scripts, set `base_path` or `base_folder` in the relevant script to a local folder containing one subfolder per subject, with each subject folder containing the required structural connectivity matrix file. The input connectivity matrices are derived data and are not included here because access to the source dHCP data is governed by the dHCP data-use agreement.

## Code overview

- `single_seed.py`: single-seed cascade simulations and subject-level threshold/adoption-time matrices.
- `single_seed_threshold.py`: single-seed adoption-time simulations at a fixed threshold.
- `double_seed_coo.py`: cooperative two-seed cascade simulations and cooperative acceleration measures.
- `double_seed_com.py`: competitive two-seed cascade simulations, including diversity, conformity and competitiveness measures.
- `threshold_statistic.ipynb`: notebook used for threshold-summary checks.

## Suggested citation

If you use this code or source data, please cite the associated manuscript once available.

## License

Code is released under the MIT License. Source data are released under the Creative Commons Attribution 4.0 International License (CC BY 4.0), except where original third-party data-use terms apply.
