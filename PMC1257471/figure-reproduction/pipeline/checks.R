#!/usr/bin/env Rscript
# Code checks on the paper's data: the fast scores (matrix product) against the scores from stats::cor, the routine
# the paper names.
#   checks.R DATA_DIR OUT.json
suppressPackageStartupMessages({library(corscor); library(jsonlite)})
args <- commandArgs(trailingOnly = TRUE)
res <- list()
for (name in c("colon", "brca1")) {
  d <- readRDS(file.path(args[1], paste0(name, ".rds")))
  for (type in c("gap", "onoff")) {
    fit <- corscor(d$x, d$y, type)
    res[[paste(name, type, sep = "_")]] <- list(
      pairs = ncol(d$x) * (ncol(d$x) - 1) / 2,
      within_1e9 = max(abs(pair_scores(d$x, d$y, type) - fit$score[upper.tri(fit$score)])) < 1e-9)
  }
}
write_json(res, args[2], digits = NA, auto_unbox = TRUE)
