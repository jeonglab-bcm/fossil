#' Simulate gene pairs for the paper's power analysis
#'
#' For "gap": in each class the two genes are bivariate normal with unit variances and
#' correlation `rho`, and the class means are moved by `strength` standard deviations on both
#' axes, in opposite directions on the two axes, so that the two clouds lie side by side along
#' parallel axes. With `shift = "both"` class 1 moves by `+strength` and class 0 by `-strength`
#' (the centres end up `2 * strength` apart on each axis); with `shift = "one"` only class 1
#' moves. The paper does not say which; "both" gives the curves of its figure 7. For "onoff":
#' no shift, correlation `+strength` in class 0 and `-strength` in class 1.
#'
#' @param npairs number of gene pairs.
#' @param n0,n1 samples per class (the paper: 22 and 40).
#' @param type "gap" or "onoff".
#' @param strength the amount of joint differential expression: the mean shift (gap) or the
#'   absolute correlation (on/off); 0 is the null case.
#' @param rho within-class correlation in the gap case (the paper: 0.6).
#' @param shift_sign signs of the shift of class 1 on the two axes in the gap case.
#' @param shift "both" or "one": which class means move in the gap case.
#' @return list with `x` (matrix of n0 + n1 rows and 2 * npairs columns; pair k is columns
#'   2k - 1 and 2k), `y` and `pairs`.
#' @export
simulate_pairs <- function(npairs = 100, n0 = 22, n1 = 40, type = c("gap", "onoff"), strength = 0.5, rho = 0.6,
                           shift_sign = c(1, -1), shift = c("both", "one")) {
  type <- match.arg(type)
  shift <- match.arg(shift)
  if (!is.numeric(strength) || length(strength) != 1 || is.na(strength)) stop("strength must be one number")
  if (type == "onoff" && abs(strength) > 1) stop("in the on/off case strength is a correlation, between -1 and 1")
  if (n0 < 3 || n1 < 3) stop("each class needs at least 3 samples")
  side <- if (shift == "both") 2 * y0(n0, n1) - 1 else y0(n0, n1)
  n <- n0 + n1
  y <- rep(c(0L, 1L), c(n0, n1))
  x <- matrix(0, n, 2 * npairs)
  for (k in seq_len(npairs)) {
    r <- if (type == "gap") rep(rho, n) else ifelse(y == 0L, strength, -strength)
    a <- rnorm(n); b <- rnorm(n)
    g1 <- a
    g2 <- r * a + sqrt(1 - r^2) * b
    if (type == "gap") {
      g1 <- g1 + shift_sign[1] * strength * side
      g2 <- g2 + shift_sign[2] * strength * side
    }
    x[, 2 * k - 1] <- g1
    x[, 2 * k] <- g2
  }
  list(x = x, y = y, pairs = cbind(2 * seq_len(npairs) - 1L, 2L * seq_len(npairs)))
}

#' ROC curve of a score separating pairs with joint differential expression from null pairs
#'
#' @param null scores of the null pairs.
#' @param alt scores of the pairs with joint differential expression.
#' @return data frame with `fpf` and `tpf`, from (0, 0) to (1, 1), one step per distinct score.
#' @export
roc_curve <- function(null, alt) {
  cut <- sort(unique(c(null, alt)), decreasing = TRUE)
  data.frame(fpf = c(0, vapply(cut, function(t) mean(null >= t), 0)),
             tpf = c(0, vapply(cut, function(t) mean(alt >= t), 0)))
}

#' Area under a ROC curve
#'
#' @inheritParams roc_curve
#' @return the probability that a pair with joint differential expression scores above a null
#'   pair (ties count one half).
#' @export
auc <- function(null, alt) {
  r <- rank(c(null, alt))
  (sum(r[length(null) + seq_along(alt)]) - length(alt) * (length(alt) + 1) / 2) / (length(null) * length(alt))
}

y0 <- function(n0, n1) rep(c(0L, 1L), c(n0, n1))
