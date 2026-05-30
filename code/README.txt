Supplementary Software 1: Cascade simulation code

This file package contains custom Python scripts used to run the cascade
spreading simulations reported in the manuscript "Cooperative and competitive
cascade dynamics reveal multiscale maturation of human neonatal brain networks".

Contents

spreading_code/single_seed.py
- Single-seed cascade simulations and subject-level threshold/adoption-time
  matrices.

spreading_code/single_seed_threshold.py
- Single-seed adoption-time simulations at a fixed threshold.

spreading_code/double_seed_coo.py
- Cooperative two-seed cascade simulations and cooperative acceleration
  measures.

spreading_code/double_seed_com.py
- Competitive two-seed cascade simulations, including diversity, conformity and
  competitiveness measures.

spreading_code/threshold_statistic.ipynb
- Notebook used for threshold-summary checks.

Privacy and reproducibility notes

Local computer paths have been replaced with placeholder paths in the uploaded
scripts. Before running the scripts, set base_path or base_folder to a local
folder containing one subfolder per subject, with each subject folder containing
the required connectivity matrix file. The original dHCP imaging data are not
redistributed in this software package.

This package documents the custom cascade-simulation code. Downstream scripts
for statistical modelling, prediction, figure generation and transcriptomic
annotation are available from the corresponding authors upon reasonable request.

Software environment

The scripts were developed for Python 3 and use standard scientific Python
packages listed in requirements.txt.
