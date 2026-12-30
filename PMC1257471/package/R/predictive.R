#' Log-likelihood of logistic regressions on one or two genes
#'
#' Fits, for each row of `pairs`, a logistic regression of the phenotype on gene i (`model = 1`),
#' on genes i and j (`model = 2`) or on genes i and j and their product (`model = 3`), and
#' returns Equation (3) of the paper, sum(y log p + (1 - y) log(1 - p)). The fit follows
#' `stats::glm.fit` (same start, same stopping rule), in compiled code.
#'
#' @param x numeric matrix, samples in rows and genes in columns.
#' @param y phenotype, two classes.
#' @param pairs two-column matrix of gene indices.
#' @param model 1, 2 or 3 (see above).
#' @param maxit,epsilon the limits of `glm.control`.
#' @param limit see `predictive_scores`.
#' @return numeric vector, one log-likelihood per row of `pairs`.
#' @keywords internal
.logit_loglik <- function(x, y, pairs, model, maxit = 25L, epsilon = 1e-8, limit = 30) {
  storage.mode(x) <- "double"
  .Call(corscor_logit, x, as.integer(y), as.integer(pairs[, 1]), as.integer(pairs[, 2]), as.integer(model),
        as.integer(maxit), as.numeric(epsilon), as.numeric(limit))
}

#' Predictive-modelling scores of gene pairs
#'
#' The logistic-regression scores the paper compares CorScor with. For "gap", Equation (4):
#' the log-likelihood of the model with both genes minus the mean log-likelihood of the two
#' one-gene models. For "onoff", Equation (5): the log-likelihood of the model with both genes
#' and their product minus that of the model with both genes.
#'
#' @inheritParams corscor
#' @param pairs two-column matrix of gene indices; all pairs (in the order of `pair_index`) by
#'   default.
#' @param limit where the logit link is cut off. 30, the default, is what `stats::glm` does
#'   since R 2.2.0: beyond eta = +-30 the fitted probability is eps / (1 + eps) or 1 / (1 + eps).
#'   With `-log(.Machine$double.eps)` (36.04) the link is that of R up to 2.1.1, the R of the
#'   paper's time: eta is cut at that value. The two differ only for fits that do not converge.
#' @return numeric vector, one score per pair. A fit that does not converge (classes that the
#'   genes separate, or nearly) can give a score outside the range a converged fit allows, as
#'   it does in `stats::glm`.
#' @examples
#' x <- as.matrix(read.csv(example_path("example_expression.csv"), row.names = 1))
#' y <- read.csv(example_path("example_classes.csv"))$class
#' predictive_scores(x, y, "gap", pairs = cbind(1, 2))
#' @export
predictive_scores <- function(x, y, type = c("gap", "onoff"), pairs = NULL, limit = 30) {
  type <- match.arg(type)
  chk <- .check_xy(x, y); x <- chk$x; y <- chk$y
  p <- ncol(x)
  if (is.null(pairs)) pairs <- pair_index(p)
  pairs <- matrix(as.integer(pairs), ncol = 2)
  if (any(pairs < 1L | pairs > p)) stop("pairs holds a gene index outside 1..", p)
  both <- .logit_loglik(x, y, pairs, 2L, limit = limit)
  if (type == "gap") {
    one <- .logit_loglik(x, y, cbind(seq_len(p), seq_len(p)), 1L, limit = limit)
    both - (one[pairs[, 1]] + one[pairs[, 2]]) / 2
  } else {
    .logit_loglik(x, y, pairs, 3L, limit = limit) - both
  }
}
