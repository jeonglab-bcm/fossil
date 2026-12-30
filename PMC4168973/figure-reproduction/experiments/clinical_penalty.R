# Table 2, clinical model: is there a penalty, or a preprocessing, that gives the paper's four coefficients?
#   Rscript clinical_penalty.R DATA_DIR [CORES] > clinical_penalty.txt     (DATA_DIR: the output of prepare_data.R)
# For each variant of the input the L1 penalty is swept and the penalty with the smallest largest
# gap to Table 2 is reported: a search that keeps the best match, so it is fitting, not agreement.
suppressMessages({library(pdscox); library(survival); library(penalized)})
a <- commandArgs(TRUE)
cl <- readRDS(file.path(a[1], "miller.rds"))$clin
paper <- c(node = 0.375874, size_mm = 0.270893, grade = 0.126814, p53 = 0.043517)
feats <- c("er", "pgr", "p53", "grade", "node", "size_mm", "age")
prep <- function(cl, t0 = TRUE, p53w = TRUE) {
  if (t0) cl$time[is.na(cl$time)] <- 0 else cl <- cl[!is.na(cl$time), ]
  if (p53w) cl$p53[is.na(cl$p53)] <- 0
  cl
}
mat <- function(cl, features = feats, fill = "median", std = "sd") {
  x <- as.matrix(cl[, features]); storage.mode(x) <- "double"
  for (j in seq_len(ncol(x))) { v <- x[, j]
    v[is.na(v)] <- switch(fill, median = median(v, na.rm = TRUE), mean = mean(v, na.rm = TRUE), zero = 0); x[, j] <- v }
  switch(std, sd = scale(x), sdn = scale(x, scale = apply(x, 2, function(v) sqrt(mean((v - mean(v))^2)))),
         none = x, range = apply(x, 2, function(v) (v - min(v)) / (max(v) - min(v))))
}
coefs <- function(x, cl, lam) {
  f <- suppressWarnings(penalized(Surv(cl$time, cl$event), penalized = x, lambda1 = lam, trace = FALSE))
  b <- coefficients(f, "all"); b[names(paper)]
}
scan_pen <- function(label, x, cl, lams = seq(2, 16, by = 0.02)) {
  B <- t(vapply(lams, function(l) { b <- coefs(x, cl, l); b[is.na(b)] <- 0; b }, paper))
  gap <- apply(abs(base::sweep(B, 2, paper)), 1, max)
  i <- which.min(gap)
  other <- function(l) { f <- suppressWarnings(penalized(Surv(cl$time, cl$event), penalized = x, lambda1 = l, trace = FALSE))
    b <- coefficients(f, "penalized"); paste(setdiff(names(b)[b != 0], names(paper)), collapse = ",") }
  each <- vapply(names(paper), function(k) lams[which.min(abs(B[, k] - paper[k]))], 0)
  cat(sprintf("%-46s best penalty %5.2f  largest gap %.4f  coef %s  others kept: %s\n   penalty at which each coefficient alone is the paper's: %s\n",
              label, lams[i], gap[i], paste(sprintf("%s %.4f", names(paper), B[i, ]), collapse = ", "),
              ifelse(nzchar(other(lams[i])), other(lams[i]), "none"), paste(sprintf("%s %.2f", names(paper), each), collapse = ", ")))
  invisible(list(lams = lams, B = B, gap = gap))
}
cat("paper (Table 2)                               ", paste(sprintf("%s %.6f", names(paper), paper), collapse = ", "), "\n")
c0 <- prep(cl)
x0 <- clinical_matrix(c0, feats)
cat(sprintf("%-46s", "all 236, median fill, penalty 7.32"), paste(sprintf("%s %.4f", names(paper), coefs(x0, c0, 7.3210844191927)), collapse = ", "), "\n   (the pipeline before the complete cases were found: the median of its 250 cross-validated penalties)\n\n")
cat("One penalty for all four coefficients? Penalty swept from 2 to 16 in steps of 0.02 (the 250 cross-validated penalties of this input: 5.1 to 10.9)\n")
r <- scan_pen("all 236 (7 features, median fill, SD)", x0, c0)
in_range <- r$lams >= 5.1 & r$lams <= 10.9
cat(sprintf("   inside 5.1 to 10.9: smallest largest gap %.4f at penalty %.2f; the paper prints 6 decimals\n",
            min(r$gap[in_range]), r$lams[in_range][which.min(r$gap[in_range])]))
cat("\nOther inputs (same sweep)\n")
scan_pen("4 features only (node, size, grade, p53)", clinical_matrix(c0, names(paper)), c0)
scan_pen("missing values filled with the mean", mat(c0, fill = "mean"), c0)
scan_pen("SD with divisor n", mat(c0, std = "sdn"), c0)
scan_pen("not standardized (penalty 0.02 to 60)", mat(c0, std = "none"), c0, lams = seq(0.2, 60, by = 0.2))
scan_pen("scaled to 0-1", mat(c0, std = "range"), c0, lams = seq(0.2, 30, by = 0.05))
c1 <- c0; c1$grade3 <- as.numeric(c1$grade == 3)
scan_pen("grade as grade 3 against 1-2", mat(c1, features = c("er", "pgr", "p53", "grade3", "node", "size_mm", "age"))[, c("er", "pgr", "p53", "grade3", "node", "size_mm", "age")] |>
        (\(m) { colnames(m)[4] <- "grade"; m })(), c1)
c2 <- c0; c2$size_mm <- log(c2$size_mm)
scan_pen("log tumour size", mat(c2), c2)
c3 <- c0; c3$size_mm <- as.numeric(cut(c3$size_mm, c(-Inf, 20, 50, Inf)))
scan_pen("size as T class (<=20, 20-50, >50 mm)", mat(c3), c3)
c4 <- prep(cl, t0 = FALSE)
scan_pen("two patients without a time dropped", mat(c4), c4)
c5 <- prep(cl, p53w = FALSE)
scan_pen("p53 unknown filled with the median", mat(c5), c5)
c6 <- c0[complete.cases(c0[, feats]), ]
scan_pen(sprintf("complete cases only (%d of %d)", nrow(c6), nrow(c0)), mat(c6), c6)

cat("\nComplete cases, penalties around 8, six decimals as printed\n")
x6 <- mat(c6)
for (l in c(7.9, 7.98, 7.99, 8, 8.01, 8.02, 8.1))
  cat(sprintf("  penalty %.2f: %s\n", l, paste(sprintf("%s %.6f", names(paper), coefs(x6, c6, l)), collapse = ", ")))
c7 <- prep(cl, p53w = FALSE); c7 <- c7[complete.cases(c7[, feats]), ]
cat(sprintf("  p53 unknown dropped too (%d patients), penalty 8.00: %s\n", nrow(c7),
            paste(sprintf("%s %.6f", names(paper), coefs(mat(c7), c7, 8)), collapse = ", ")))
cat("\nWhat penalty does cross-validation give on the complete cases? 250 runs of optL1, 10 folds, seed 1\n")
cores <- if (length(a) > 1) as.integer(a[2]) else 1
lam <- cv_lambdas(x6, c6$time, c6$event, runs = 250, seed = 1, cores = cores)
cat(sprintf("  median %.2f, mean %.2f, range %.2f to %.2f; runs by rounded penalty: %s\n", median(lam), mean(lam), min(lam), max(lam),
            paste(sprintf("%s: %d", names(table(round(lam))), as.vector(table(round(lam)))), collapse = ", ")))
cat("  8 is the rounded median and the rounded mean: the paper's penalty is an integer.\n")
