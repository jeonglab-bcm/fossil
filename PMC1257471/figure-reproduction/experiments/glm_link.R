suppressPackageStartupMessages(library(corscor))
d <- readRDS(commandArgs(TRUE)[1]); x <- d$x; y <- d$y; p <- ncol(x)  # brca1.rds of PREPARE
l0 <- sum(y) * log(mean(y)) + sum(1 - y) * log(1 - mean(y))
for (type in c("gap", "onoff")) {
  s <- pair_scores(x, y, type); pm <- predictive_scores(x, y, type)
  ok <- pm > -1e-6 & pm <= -l0 + 1e-6
  cat(type, "all", round(cor(s, pm), 4), " without the", sum(!ok), "invalid:", round(cor(s[ok], pm[ok]), 4), " clipped to [0, 13.76]:", round(cor(s, pmin(pmax(pm, 0), -l0)), 4),
      " max of valid", round(max(pm[ok]), 3), "\n")
  if (type == "gap") {
    k <- order(pm, decreasing = TRUE)[1:3]; ij <- pair_index(p, k); print(cbind(ij, round(pm[k], 4), round(s[k], 3)))
    one <- corscor:::.logit_loglik(x, y, cbind(1:p, 1:p), 1L)
    cat("one-gene logliks: min", min(one), " below l0-1e-6:", sum(one < l0 - 1e-6), " values", round(sort(one)[1:5], 3), "\n")
    both <- corscor:::.logit_loglik(x, y, ij, 2L); print(round(cbind(both, one[ij[, 1]], one[ij[, 2]]), 4))
    bad <- which(pm < -1e-6); ijb <- pair_index(p, bad); print(cbind(ijb, round(pm[bad], 2), round(corscor:::.logit_loglik(x, y, ijb, 2L), 2), round(one[ijb[, 1]], 2), round(one[ijb[, 2]], 2)))
  }
}
