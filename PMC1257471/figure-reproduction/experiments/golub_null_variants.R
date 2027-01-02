#!/usr/bin/env Rscript
# Additional data file 3 (Golub), the two tables: counts of pairs beyond the null quantiles under other
# readings of the permutation scheme. One-off hypothesis test, not part of the default pipeline run.
#   golub_null_variants.R golub.rds     (golub.rds of PREPARE)
suppressPackageStartupMessages(library(corscor))
d <- readRDS(commandArgs(TRUE)[1]); x <- d$x; y <- d$y
levels <- c(0, 1e-6, 1e-5, 1e-4, 1e-3)
paper <- list(gap = c(194, 395, 1077, 14370, 106948), onoff = c(136, 476, 1566, 6342, 30017))
for (type in c("gap", "onoff")) {
  obs <- pair_scores(x, y, type)
  show <- function(label, null) {
    n <- vapply(levels, function(l) sum(obs > if (l == 0) max(null) else quantile(null, 1 - l, names = FALSE)), 0)
    cat(sprintf("%-5s %-28s %s\n", type, label, paste(n, collapse = " ")))
  }
  cat(sprintf("%-5s %-28s %s\n", type, "paper", paste(paper[[type]], collapse = " ")))
  set.seed(1); acc <- 0
  for (b in 1:100) acc <- acc + sort(pair_scores(x, sample(y), type))
  show("averaged, class sizes kept", acc / 100)
  set.seed(1); acc <- 0
  for (b in 1:100) { repeat { yy <- rbinom(length(y), 1, mean(y)); if (min(table(factor(yy, 0:1))) >= 3) break }
    acc <- acc + sort(pair_scores(x, yy, type)) }
  show("averaged, free labels", acc / 100)
  set.seed(1); show("pooled 20, class sizes kept", unlist(lapply(1:20, function(b) pair_scores(x, sample(y), type))))
}
