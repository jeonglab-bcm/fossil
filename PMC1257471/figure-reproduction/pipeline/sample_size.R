#!/usr/bin/env Rscript
# "When we arbitrarily restricted the colon dataset to the same size as the BRCA1 dataset, the score values were in
# the same range (data not shown)": the permutation null of the colon data cut down to BRCA1's 15 + 7 samples.
#   sample_size.R COLON.rds OUT.json [SEEDS] [B]
# For each seed, 15 samples of class 0 and 7 of class 1 are drawn, and the null distribution computed on them.
suppressPackageStartupMessages({library(corscor); library(jsonlite)})
args <- commandArgs(trailingOnly = TRUE)
d <- readRDS(args[1])
seeds <- if (length(args) >= 3) as.integer(strsplit(args[3], ",")[[1]]) else 1:3
B <- if (length(args) >= 4) as.integer(args[4]) else 100L
runs <- lapply(seeds, function(s) {
  set.seed(s)
  keep <- sort(c(sample(which(d$y == 0), 15), sample(which(d$y == 1), 7)))
  r <- list(seed = s, samples = keep)
  for (type in c("gap", "onoff")) {
    null <- corscor_null(d$x[keep, ], d$y[keep], type = type, B = B)
    r[[type]] <- list(null_q95 = as.numeric(quantile(null, 0.95)), null_max = max(null),
                      observed_max = max(pair_scores(d$x[keep, ], d$y[keep], type)))
  }
  r
})
write_json(list(class0 = 15, class1 = 7, B = B, runs = runs), args[2], digits = NA, auto_unbox = TRUE)
