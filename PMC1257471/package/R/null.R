#' Permutation null distribution of the scores
#'
#' The paper's "permutation-based empirical Bayes analysis": the phenotype labels are scrambled
#' `B` times, every pair is scored on each scrambled data set, the scores of each data set are
#' ranked, and the null distribution is the average within rank over the `B` data sets.
#'
#' @inheritParams corscor
#' @param B number of permutations (the paper uses 100).
#' @param seed optional seed for the permutations.
#' @return numeric vector of length p(p-1)/2, sorted increasingly.
#' @export
corscor_null <- function(x, y, type = c("gap", "onoff"), alpha = 1.5, method = NULL, B = 100, seed = NULL) {
  type <- match.arg(type)
  chk <- .check_xy(x, y); x <- chk$x; y <- chk$y
  if (is.null(method)) method <- .default_method(type)
  if (!is.null(seed)) set.seed(seed)
  acc <- numeric(ncol(x) * (ncol(x) - 1) / 2)
  ut <- which(upper.tri(matrix(0, ncol(x), ncol(x))))
  for (b in seq_len(B)) {
    acc <- acc + sort(.pair_scores(x, sample(y), type, alpha, method, ut), na.last = TRUE, method = "radix")
  }
  acc / B
}

#' Pairs beyond quantiles of the null distribution
#'
#' Table 3 of the paper: for each level q, the number of observed scores above the value that a
#' share q of the null scores exceed, and its ratio to the number expected (q times the number
#' of pairs). Level 0 counts the scores above the largest null score.
#'
#' @param scores observed scores of all pairs (`pair_scores`).
#' @param null null distribution (`corscor_null`).
#' @param levels the levels q.
#' @return data frame: `level`, `threshold`, `n`, `expected`, `ratio`.
#' @export
exceedance <- function(scores, null, levels = c(0, 1e-6, 1e-5, 1e-4, 1e-3)) {
  null <- sort(null)
  N <- length(null)
  thr <- vapply(levels, function(q) if (q == 0) null[N] else as.numeric(quantile(null, 1 - q, names = FALSE)), 0)
  n <- vapply(thr, function(t) sum(scores > t, na.rm = TRUE), 0)
  expected <- levels * sum(!is.na(scores))
  data.frame(level = levels, threshold = thr, n = n, expected = expected,
             ratio = ifelse(expected > 0, n / expected, NA_real_))
}

#' Share of null scores above observed scores
#'
#' The `tail.p` of the paper's Figure 5.
#'
#' @param values observed scores.
#' @param null null distribution (`corscor_null`).
#' @return for each value, the share of null scores that exceed it.
#' @export
tail_p <- function(values, null) {
  null <- sort(null)
  N <- length(null)
  (N - findInterval(values, null)) / N
}
