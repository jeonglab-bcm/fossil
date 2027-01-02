#!/usr/bin/env Rscript
# Fig. 7: power of CorScor and of logistic regression to tell simulated pairs with joint differential expression
# from null pairs. 22 + 40 samples, 100 pairs per level, five levels (1/10 ... 5/10) against the null level 0.
#   simulation.R OUT.json [SEEDS] [NPAIRS]
suppressPackageStartupMessages({library(corscor); library(jsonlite)})
args <- commandArgs(trailingOnly = TRUE)
out <- args[1]
seeds <- if (length(args) >= 2) as.integer(strsplit(args[2], ",")[[1]]) else 1:20
npairs <- if (length(args) >= 3) as.integer(args[3]) else 100L
levels <- (0:5) / 10
score <- function(sim, type) {
  cs <- vapply(seq_len(nrow(sim$pairs)), function(k) {
    f <- corscor(sim$x[, sim$pairs[k, ]], sim$y, type = type); f$score[1, 2] }, 0)
  list(corscor = cs, logreg = predictive_scores(sim$x, sim$y, type, pairs = sim$pairs))
}
one <- function(seed, type, sign = c(1, -1), keep_curves = FALSE, shift = "both") {
  set.seed(seed)
  sc <- lapply(levels, function(l) score(simulate_pairs(npairs, 22, 40, type, strength = l, shift_sign = sign, shift = shift), type))
  r <- list(seed = seed, auc = list(), curves = list())
  for (m in c("corscor", "logreg")) {
    r$auc[[m]] <- vapply(2:6, function(k) auc(sc[[1]][[m]], sc[[k]][[m]]), 0)
    if (keep_curves) r$curves[[m]] <- lapply(2:6, function(k) roc_curve(sc[[1]][[m]], sc[[k]][[m]]))
  }
  r
}
res <- list(levels = levels[-1], npairs = npairs, seeds = seeds)
for (type in c("gap", "onoff")) {
  runs <- lapply(seeds, function(s) one(s, type, keep_curves = s == seeds[1]))
  res[[type]] <- list(runs = runs)
}
# which class means move in the gap case is not stated: the same study with only class 1 moved
res$gap_shift_one <- list(runs = lapply(seeds[seq_len(min(5, length(seeds)))], function(s) one(s, "gap", shift = "one")))
# the direction of the mean shift in the gap case is not stated either: the same study with the shift along the clouds
res$gap_shift_along <- list(runs = lapply(seeds[seq_len(min(5, length(seeds)))], function(s) one(s, "gap", sign = c(1, 1))))
# and a much larger study, to say what the curves converge to
set.seed(1); big <- npairs * 50L
res$expected_auc <- lapply(c(gap = "gap", onoff = "onoff"), function(type) {
  sc <- lapply(levels, function(l) score(simulate_pairs(big, 22, 40, type, strength = l), type))
  lapply(c(corscor = "corscor", logreg = "logreg"), function(m) vapply(2:6, function(k) auc(sc[[1]][[m]], sc[[k]][[m]]), 0))
})
write_json(res, out, digits = NA, auto_unbox = TRUE, dataframe = "columns")
for (type in c("gap", "onoff")) for (m in c("corscor", "logreg"))
  cat(type, m, "mean AUC:", round(rowMeans(vapply(res[[type]]$runs, function(r) r$auc[[m]], numeric(5))), 3), "\n")
cat("gap, one class moved: corscor", round(rowMeans(vapply(res$gap_shift_one$runs, function(r) r$auc$corscor, numeric(5))), 3),
    "logreg", round(rowMeans(vapply(res$gap_shift_one$runs, function(r) r$auc$logreg, numeric(5))), 3), "\n")
cat("gap, shift along: corscor", round(rowMeans(vapply(res$gap_shift_along$runs, function(r) r$auc$corscor, numeric(5))), 3),
    "logreg", round(rowMeans(vapply(res$gap_shift_along$runs, function(r) r$auc$logreg, numeric(5))), 3), "\n")
