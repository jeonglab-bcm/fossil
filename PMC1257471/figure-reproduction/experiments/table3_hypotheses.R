#!/usr/bin/env Rscript
# Table 3, colon columns: counts under other readings of the data preparation and of the permutation scheme.
# One-off hypothesis tests behind the cause of table3 (not part of the default pipeline run).
#   hypotheses_table3.R DOWNLOADS OUT.json
suppressPackageStartupMessages({library(corscor); library(jsonlite)})
args <- commandArgs(trailingOnly = TRUE); dl <- args[1]; out <- args[2]
raw <- readChar(file.path(dl, "I2000.html"), file.size(file.path(dl, "I2000.html")), useBytes = TRUE)
v <- suppressWarnings(as.numeric(strsplit(gsub("<[^>]*>", " ", raw), "[[:space:]]+")[[1]])); v <- v[!is.na(v)]
I <- t(matrix(v, nrow = 2000, byrow = TRUE))
tis <- as.numeric(grep("^-?[0-9]+$", trimws(readLines(file.path(dl, "tissues.html"), warn = FALSE)), value = TRUE))
y <- as.integer(tis < 0)
levels <- c(0, 1e-6, 1e-5, 1e-4, 1e-3)
prep <- list(paper = standardize_arrays(log10(I)), raw_intensities = I, log10_only = log10(I),
             standardized_without_log = standardize_arrays(I))
res <- list(levels = levels, published = list(gap = c(1446, 2204, 5917, 11260, 22701), onoff = c(0, 1, 11, 167, 1924)))
count <- function(x, type, method = NULL, B = 100, null_y = NULL) {
  obs <- pair_scores(x, y, type, method = method)
  set.seed(1)
  null <- if (is.null(null_y)) corscor_null(x, y, type, method = method, B = B) else null_y(x, type, method, B)
  list(n = exceedance(obs, null, levels)$n, top = max(obs), null_q95 = as.numeric(quantile(null, 0.95)))
}
for (nm in names(prep)) for (type in c("gap", "onoff")) res[[paste(nm, type, sep = ".")]] <- count(prep[[nm]], type)
# the other correlation in each score
res[["paper.gap.spearman"]] <- count(prep$paper, "gap", "spearman")
res[["paper.onoff.pearson"]] <- count(prep$paper, "onoff", "pearson")
# labels drawn independently for each array (class sizes not kept)
free <- function(x, type, method, B) { acc <- 0
  for (b in seq_len(B)) { repeat { yy <- rbinom(length(y), 1, mean(y)); if (min(table(factor(yy, 0:1))) >= 3) break }
    acc <- acc + sort(pair_scores(x, yy, type, method = method)) }
  acc / B }
for (type in c("gap", "onoff")) res[[paste0("paper.", type, ".labels_drawn_freely")]] <- count(prep$paper, type, null_y = free)
# fewer and more permutations
for (B in c(10, 1000)) res[[paste0("paper.gap.B", B)]] <- count(prep$paper, "gap", B = B)
# the pooled permutation scores instead of the average within rank (thresholds from 20 permutations pooled)
pooled <- function(type) { obs <- pair_scores(prep$paper, y, type); set.seed(1)
  pool <- unlist(lapply(1:20, function(b) pair_scores(prep$paper, sample(y), type)))
  vapply(levels, function(q) sum(obs > if (q == 0) max(pool) else quantile(pool, 1 - q, names = FALSE)), 0) }
for (type in c("gap", "onoff")) res[[paste0("paper.", type, ".pooled")]] <- list(n = pooled(type))
write_json(res, out, digits = NA, auto_unbox = TRUE, pretty = TRUE)
for (k in names(res)[-(1:2)]) cat(sprintf("%-36s", k), res[[k]]$n, "\n")
