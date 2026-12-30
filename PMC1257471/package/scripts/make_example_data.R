#!/usr/bin/env Rscript
# Synthetic example data for corscor, with two planted gene pairs whose scores are known from the design.
#   Rscript scripts/make_example_data.R inst/extdata
# Nothing here calls the package: the expected scores are written from the formulas below.
#
# 24 samples (12 of class 0, 12 of class 1) and 10 genes.
# gapA, gapB (gap/substitution): within each class the two genes have mean 0, sum of squares 1 and Pearson
#   correlation r = 0.9 exactly (gapB = r u + sqrt(1 - r^2) v with u, v centred, orthogonal, of length 1). Class 1 is
#   then moved by +d on gapA and -d on gapB with d = sqrt(1/3), so that the between-class sum of squares, m d^2 / 2
#   with m = 12, is 2, as large as the within-class one. Hence
#     rho = (2 r - 2) / (2 + 2) = (r - 1) / 2 = -0.05   and   S = |0.9 + 0.9 - 1.5 * (-0.05)| = 1.875.
# onA, onB (on/off): in each class onA holds the numbers 1..12 (plus a constant, different by class, that no rank
#   sees). In class 0 onB is onA with neighbours swapped (2 1 4 3 ...): 12 rank differences of 1, so Spearman's
#   rho0 = 1 - 6 * 12 / (12 * 143) = 1 - 72/1716. In class 1 onB is that order reversed: rho1 = -(1 - 72/1716).
#   S = |rho1 - rho0| = 2 - 144/1716 = 1.916083916...
# n1 .. n6: independent standard normal noise (seed 20051006, the paper's publication date).
out <- commandArgs(trailingOnly = TRUE)[1]
m <- 12; r <- 0.9; d <- sqrt(1 / 3)
unit <- function(z) { z <- z - mean(z); z / sqrt(sum(z^2)) }
orth <- function(z, u) { z <- z - mean(z); z <- z - sum(z * u) * u; z / sqrt(sum(z^2)) }
set.seed(20051006)
gapA <- gapB <- onA <- onB <- numeric(2 * m)
for (k in 0:1) {
  idx <- k * m + seq_len(m)
  u <- unit(rnorm(m)); v <- orth(rnorm(m), u)
  gapA[idx] <- u + k * d
  gapB[idx] <- r * u + sqrt(1 - r^2) * v - k * d
  a <- sample(m)                                   # onA: 1..12 in a random sample order
  swapped <- a + ifelse(a %% 2 == 1, 1, -1)        # neighbours swapped
  onA[idx] <- a + 3 * k
  onB[idx] <- if (k == 0) swapped else m + 1 - swapped
}
noise <- matrix(round(rnorm(2 * m * 6), 4), 2 * m, 6, dimnames = list(NULL, paste0("n", 1:6)))
x <- cbind(gapA = gapA, gapB = gapB, onA = onA, onB = onB, noise)
x <- x[, c("n1", "gapA", "n2", "onA", "n3", "gapB", "n4", "n5", "onB", "n6")]
rownames(x) <- sprintf("s%02d", seq_len(2 * m))
write.csv(format(x, digits = 15, trim = TRUE), file.path(out, "example_expression.csv"), quote = FALSE)
write.csv(data.frame(sample = rownames(x), class = rep(c("normal", "tumour"), each = m)),
          file.path(out, "example_classes.csv"), quote = FALSE, row.names = FALSE)
rs <- 1 - 6 * m / (m * (m^2 - 1))
expected <- data.frame(
  type = c("gap", "onoff"), gene1 = c("gapA", "onA"), gene2 = c("gapB", "onB"),
  rho = c((r - 1) / 2, NA), rho0 = c(r, rs), rho1 = c(r, -rs),
  score = c(abs(2 * r - 1.5 * (r - 1) / 2), 2 * rs))
write.csv(format(expected, digits = 12, trim = TRUE), file.path(out, "expected_scores.csv"), quote = FALSE, row.names = FALSE)
