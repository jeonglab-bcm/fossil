#!/usr/bin/env Rscript
# Additional data file 3 (Golub), on/off pairs: does another correlation put the 12 published pairs on top?
# One-off hypothesis test, not part of the default pipeline run.
#   golub_onoff_correlation.R golub.rds     (golub.rds of PREPARE)
d <- readRDS(commandArgs(TRUE)[1]); x <- d$x; y <- d$y
pub <- rbind(c(2854,1268),c(2427,716),c(3359,1991),c(3387,1268),c(3260,1000),c(2678,1026),c(1000,886),c(1109,324),c(3554,1000),c(3381,869),c(3081,1030),c(2958,1887))
for (m in c("spearman", "pearson", "kendall")) {
  s <- abs(cor(x[y == 1, ], method = m) - cor(x[y == 0, ], method = m))
  v <- s[upper.tri(s)]
  ps <- s[pub]
  rk <- vapply(ps, function(z) sum(v > z + 1e-12) + 1, 0)
  cat(sprintf("%-8s best score %.3f | published pairs: scores %s | ranks %s | among the 12 best: %d\n", m, max(v),
              paste(sprintf("%.2f", ps), collapse = " "), paste(rk, collapse = " "), sum(rk <= 12)))
}
