
# Combined, deduplicated master list of all 55 packages (CRAN + Bioconductor)
all_packages <- unique(c(
  # Original list
  "reshape2", "vegan", "dplyr", "ade4", "pcaPP", "caret",
  "randomForest", "pROC", "MLmetrics", "tidyverse", "ggplot2",
  "ggrepel", "gplots", "adegraphics", "writexl", "compositions",
  "sfsmisc", "MASS", "metafor", "readxl", "robustbase",
  "doParallel", "foreach", "igraph", "tidyr", "psych", "effsize",
  
  # Additional clustering package
  "clusterSim",
  
  # Companion microbiome, CoDA, multivariate & ML packages
  "phyloseq", "ALDEx2", "ANCOMBC", "microbiome", "zCompositions",
  "factoextra", "FactoMineR", "cluster", "ranger", "xgboost",
  "glmnet", "patchwork", "pheatmap", "ComplexHeatmap", "data.table",
  
  # Metagenomic repositories, containers & meta-analysis tools
  "curatedMetagenomicData", "ExperimentHub", "MGnifyR",
  "TreeSummarizedExperiment", "SummarizedExperiment",
  "mia", "miaViz", "Maaslin2", "MMUPHin", "SIAMCAT",
  "lefser", "metagenomeSeq"
))

# 1. Install all missing CRAN packages in one batch
missing_cran <- all_packages[!(all_packages %in% installed.packages()[, "Package"])]
if (length(missing_cran) > 0) {
  install.packages(missing_cran, dependencies = TRUE)
}

# 2. Catch all remaining Bioconductor packages (or failed CRAN installs) via BiocManager
still_missing <- all_packages[!(all_packages %in% installed.packages()[, "Package"])]
if (length(still_missing) > 0) {
  if (!requireNamespace("BiocManager", quietly = TRUE)) {
    install.packages("BiocManager")
  }
  BiocManager::install(still_missing, update = FALSE, ask = FALSE)
}

# 3. Verify installation and report any packages that failed
loaded_status <- suppressPackageStartupMessages(
  sapply(all_packages, require, character.only = TRUE)
)

cat("\n--- Installation Summary ---\n")
cat("Successfully loaded:", sum(loaded_status), "of", length(all_packages), "packages.\n")

if (any(!loaded_status)) {
  cat("\nFailed to install/load:\n")
  print(names(loaded_status)[!loaded_status])
} else {
  cat("All packages installed and loaded successfully!\n")
}



# --- Data Manipulation & Utilities ---
library(tidyverse)
library(dplyr)
library(tidyr)
library(reshape2)
library(data.table)
library(readxl)
library(writexl)
library(parallel)
library(doParallel)
library(foreach)

# --- Visualization ---
library(ggplot2)
library(ggrepel)
library(gplots)
library(adegraphics)
library(patchwork)
library(pheatmap)
library(ComplexHeatmap)

# --- Multivariate, Clustering & Compositional Data (CoDA) ---
library(vegan)
library(ade4)
library(pcaPP)
library(compositions)
library(zCompositions)
library(clusterSim)
library(cluster)
library(factoextra)
library(FactoMineR)
library(robustbase)
library(MASS)
library(sfsmisc)
library(psych)
library(effsize)
library(igraph)

# --- Machine Learning & Modeling ---
library(caret)
library(randomForest)
library(ranger)
library(xgboost)
library(glmnet)
library(pROC)
library(MLmetrics)

# --- Metagenomics, Microbiome & Meta-Analysis ---
library(metafor)
library(phyloseq)
library(ALDEx2)
library(ANCOMBC)
library(microbiome)
library(curatedMetagenomicData)
library(ExperimentHub)
library(MGnifyR)
library(TreeSummarizedExperiment)
library(SummarizedExperiment)
library(mia)
library(miaViz)
library(Maaslin2)
library(MMUPHin)
library(SIAMCAT)
library(lefser)
library(metagenomeSeq)


