#!/usr/bin/env Rscript
# Fig. 6: CorScor against the logistic-regression scores of Equations (4) and (5), for every gene pair.
#   predictive.R DATA.rds NAME OUT.json PUBLISHED.json TIMING.json [NCHECK]
# The logistic regressions use the logit link of R 2.1.1, the release of June 2005 (eta cut at -log(eps) = 36.04);
# from R 2.2.0 (October 2005) on the link is compiled and cuts at 30. The two give the same score for all but the
# few hundred pairs whose fit does not converge. The same scores with the limit of 30 are kept as a variant, and
# checked against stats::glm of the R that runs this script.
suppressPackageStartupMessages({library(corscor); library(jsonlite)})
args <- commandArgs(trailingOnly = TRUE)
d <- readRDS(args[1]); name <- args[2]; out <- args[3]
pub <- fromJSON(args[4], simplifyVector = FALSE)$fig6
ncheck <- if (length(args) >= 6) as.integer(args[6]) else 1000L
x <- d$x; y <- d$y; p <- ncol(x)
old <- -log(.Machine$double.eps)
l0 <- sum(y) * log(mean(y)) + sum(1 - y) * log(1 - mean(y))      # log-likelihood with no gene
res <- list(name = name, genes = p, pairs = p * (p - 1) / 2, null_loglik = l0, link_limit = old)
timing <- list(name = name)
# the published picture: 50 x 50 cells whose centres run from 0 to the largest printed tick label of each axis
grid <- function(u, v, umax, vmax, n = 50) {
  cell <- function(z, zmax) floor(z / (zmax / (n - 1)) + 0.5) + 1L
  cu <- cell(u, umax); cv <- cell(v, vmax)
  inside <- cu >= 1 & cu <= n & cv >= 1 & cv <= n
  list(counts = matrix(tabulate((cv[inside] - 1L) * n + cu[inside], n * n), n, n),   # [corscor cell, predictive cell]
       outside = sum(!inside))
}
glm_score <- function(ij, type) suppressWarnings(vapply(seq_len(nrow(ij)), function(k) {
  df <- data.frame(y = y, u = x[, ij[k, 1]], v = x[, ij[k, 2]])
  ll <- function(f) as.numeric(logLik(glm(f, binomial, df)))
  if (type == "gap") ll(y ~ u + v) - (ll(y ~ u) + ll(y ~ v)) / 2 else ll(y ~ u * v) - ll(y ~ u + v)
}, 0))
set.seed(20050919)
chk <- sort(sample.int(p * (p - 1) / 2, ncheck))
for (type in c("gap", "onoff")) {
  panel <- paste0(c(colon = "Colon", brca1 = "BRCA1")[name], ": ", if (type == "gap") "substitution" else "on/off")
  pp <- Filter(function(z) z$title == panel, pub)[[1]]
  s <- pair_scores(x, y, type)
  t0 <- proc.time()[["elapsed"]]
  pm <- predictive_scores(x, y, type, limit = old)
  timing[[paste0("seconds_", type)]] <- proc.time()[["elapsed"]] - t0
  pm30 <- predictive_scores(x, y, type)                              # the link of R 2.2.0 and later
  # stats::glm on a sample of pairs and on the 50 lowest and 50 highest scores, where fits fail to converge
  o <- order(pm30)
  k <- unique(c(chk, o[1:50], rev(o)[1:50]))
  dif <- abs(pm30[k] - glm_score(pair_index(p, k), type))
  valid <- pm > -1e-6 & pm < -l0 + 1e-6
  top <- order(s, decreasing = TRUE)[1:100]
  rk <- rank(-pm)[top]
  g <- grid(s, pm, max(unlist(pp$x_tick_labels)), if (name == "brca1" && type == "onoff") -l0 else max(unlist(pp$y_tick_labels)))
  res[[type]] <- list(
    cor = cor(s, pm), cor_spearman = cor(s, pm, method = "spearman"),
    corscor_max = max(s), predictive_max = max(pm), predictive_min = min(pm),
    predictive_max_valid = max(pm[valid]), not_converged = sum(!valid), cor_without_not_converged = cor(s[valid], pm[valid]),
    limit30 = list(cor = cor(s, pm30), predictive_max = max(pm30), predictive_min = min(pm30),
                   not_converged = sum(!(pm30 > -1e-6 & pm30 < -l0 + 1e-6))),
    counts = g$counts, outside_published_axes = g$outside,
    glm_check = list(pairs = length(k), within_1e6 = sum(dif < 1e-6 * pmax(1, abs(pm30[k])))),
    # where CorScor's 100 best pairs stand in the predictive ranking
    top100_corscor_predictive_rank_median = median(rk), top100_corscor_in_predictive_top100 = sum(rk <= 100),
    top100_corscor_in_predictive_top1000 = sum(rk <= 1000))
  cat(name, type, "cor", round(res[[type]]$cor, 4), "limit 30:", round(res[[type]]$limit30$cor, 4), "glm check", res[[type]]$glm_check$within_1e6,
      "of", length(k), "\n")
}
write_json(res, out, digits = NA, auto_unbox = TRUE)
write_json(timing, args[5], digits = NA, auto_unbox = TRUE)
