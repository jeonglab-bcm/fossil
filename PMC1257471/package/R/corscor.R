#' corscor: correlation scoring for gene pairs with joint differential expression
#'
#' The method of Dettling M, Gabrielson E, Parmigiani G (2005) Searching for differentially
#' expressed gene combinations. Genome Biology 6:R88, doi:10.1186/gb-2005-6-10-r88, written
#' again from the paper's text (the authors' package of the same name is lost).
#'
#' @name corscor-package
#' @aliases corscor-package
#' @keywords internal
"_PACKAGE"

.check_xy <- function(x, y) {
  x <- as.matrix(x)
  if (!is.numeric(x)) stop("x must be a numeric matrix with samples in rows and genes in columns")
  if (anyNA(x)) stop("x has missing values; remove or impute them first")
  if (length(y) != nrow(x)) stop("y must have one entry per row (sample) of x")
  y <- as.integer(as.factor(y)) - 1L
  if (anyNA(y) || length(unique(y)) != 2L) stop("y must have exactly two classes")
  if (min(table(y)) < 3L) stop("each class needs at least 3 samples to estimate a correlation")
  if (ncol(x) < 2L) stop("x needs at least two genes (columns)")
  list(x = x, y = y)
}

.default_method <- function(type) if (type == "gap") "pearson" else "spearman"

.score <- function(rho, rho0, rho1, type, alpha) {
  if (type == "gap") abs(rho0 + rho1 - alpha * rho) else abs(rho1 - rho0)
}

#' Score every gene pair
#'
#' Computes the three correlation matrices of the paper (all samples, class 0, class 1) and the
#' score of every gene pair: Equation (1), |rho0 + rho1 - alpha * rho|, for the gap/substitution
#' case, and Equation (2), |rho1 - rho0|, for the on/off case.
#'
#' @param x numeric matrix, samples in rows and genes in columns.
#' @param y phenotype of each sample, two classes (the first level is class 0).
#' @param type "gap" (gap/substitution, Equation 1) or "onoff" (Equation 2).
#' @param alpha weight of the overall correlation in Equation (1); the paper uses 1.5.
#' @param method "pearson" or "spearman"; by default Pearson for "gap" and Spearman for "onoff",
#'   as in the paper.
#' @return An object of class "corscor": a list with the symmetric matrices `score`, `rho`,
#'   `rho0` and `rho1` (the diagonal of `score` is NA), and `type`, `alpha`, `method`, `n`.
#' @examples
#' x <- as.matrix(read.csv(example_path("example_expression.csv"), row.names = 1))
#' y <- read.csv(example_path("example_classes.csv"))$class
#' fit <- corscor(x, y, type = "gap")
#' top_pairs(fit, 3)
#' @export
corscor <- function(x, y, type = c("gap", "onoff"), alpha = 1.5, method = NULL) {
  type <- match.arg(type)
  chk <- .check_xy(x, y); x <- chk$x; y <- chk$y
  if (is.null(method)) method <- .default_method(type)
  method <- match.arg(method, c("pearson", "spearman"))
  rho <- suppressWarnings(cor(x, method = method))
  rho0 <- suppressWarnings(cor(x[y == 0L, , drop = FALSE], method = method))
  rho1 <- suppressWarnings(cor(x[y == 1L, , drop = FALSE], method = method))
  score <- .score(rho, rho0, rho1, type, alpha)
  diag(score) <- NA_real_
  structure(list(score = score, rho = rho, rho0 = rho0, rho1 = rho1, type = type, alpha = alpha,
                 method = method, n = c(sum(y == 0L), sum(y == 1L)), genes = colnames(x)),
            class = "corscor")
}

#' @export
print.corscor <- function(x, ...) {
  p <- ncol(x$score)
  cat(sprintf("CorScor, %s scores (%s correlation%s): %d genes, %d pairs, %d + %d samples\n",
              if (x$type == "gap") "gap/substitution" else "on/off", x$method,
              if (x$type == "gap") sprintf(", alpha = %g", x$alpha) else "", p, p * (p - 1) / 2, x$n[1], x$n[2]))
  print(top_pairs(x, 5), row.names = FALSE)
  invisible(x)
}

#' The scores of all pairs as one vector
#'
#' The scores of the p(p-1)/2 pairs in the order of `pair_index(p)` (the upper triangle of the
#' score matrix, column by column), without keeping the matrices.
#'
#' @inheritParams corscor
#' @return numeric vector of length p(p-1)/2, rounded to 10 decimals.
#' @examples
#' x <- as.matrix(read.csv(example_path("example_expression.csv"), row.names = 1))
#' y <- read.csv(example_path("example_classes.csv"))$class
#' s <- pair_scores(x, y, "onoff")
#' pair_index(ncol(x), which.max(s))
#' @export
pair_scores <- function(x, y, type = c("gap", "onoff"), alpha = 1.5, method = NULL) {
  type <- match.arg(type)
  chk <- .check_xy(x, y); x <- chk$x; y <- chk$y
  if (is.null(method)) method <- .default_method(type)
  .pair_scores(x, y, type, alpha, method)
}

# Correlation matrix by a matrix product: the same numbers as stats::cor up to rounding, and much faster for many
# genes, which the permutation null needs. Spearman is Pearson on the ranks (ties get their mean rank), as in cor.
.fast_cor <- function(x, method) {
  if (method == "spearman") x <- apply(x, 2, rank)
  x <- sweep(x, 2, colMeans(x))
  x <- sweep(x, 2, sqrt(colSums(x^2)), "/")
  crossprod(x)
}

.pair_scores <- function(x, y, type, alpha, method, ut = NULL) {
  if (is.null(ut)) ut <- which(upper.tri(matrix(0, ncol(x), ncol(x))))
  s <- .fast_cor(x[y == 0L, , drop = FALSE], method)[ut]
  r1 <- .fast_cor(x[y == 1L, , drop = FALSE], method)[ut]
  if (type == "gap") {
    s <- s + r1
    rm(r1)
    s <- abs(s - alpha * .fast_cor(x, method)[ut])
  } else {
    s <- abs(r1 - s)
  }
  # the matrix product leaves rounding noise in the 16th digit, which differs between BLAS builds; rounded away,
  # scores that are equal (Spearman scores are ratios of whole numbers) are equal on every machine
  round(s, 10)
}

#' Gene indices of the pairs, in the order of `pair_scores`
#'
#' @param p number of genes.
#' @param k optional positions in the pair vector; all pairs by default.
#' @return integer matrix with columns `i` < `j`.
#' @export
pair_index <- function(p, k = NULL) {
  if (is.null(k)) {
    j <- rep.int(2:p, 1:(p - 1))
    i <- sequence(1:(p - 1))
  } else {
    j <- ceiling((1 + sqrt(1 + 8 * k)) / 2)
    j <- ifelse((j - 1) * (j - 2) / 2 >= k, j - 1, j)
    i <- k - (j - 1) * (j - 2) / 2
  }
  cbind(i = as.integer(i), j = as.integer(j))
}

#' The highest-scoring pairs
#'
#' @param object a "corscor" object.
#' @param n number of pairs.
#' @return data frame: rank, the two gene indices (`gene1` < `gene2`) and names, the score and
#'   the three correlations.
#' @export
top_pairs <- function(object, n = 10) {
  stopifnot(inherits(object, "corscor"))
  s <- object$score
  p <- ncol(s)
  v <- s[upper.tri(s)]
  n <- min(n, sum(!is.na(v)))
  k <- order(v, decreasing = TRUE, na.last = NA)[seq_len(n)]
  ij <- pair_index(p, k)
  nm <- if (is.null(object$genes)) as.character(seq_len(p)) else object$genes
  data.frame(rank = seq_len(n), gene1 = ij[, 1], gene2 = ij[, 2], name1 = nm[ij[, 1]], name2 = nm[ij[, 2]],
             score = v[k], rho = object$rho[ij], rho0 = object$rho0[ij], rho1 = object$rho1[ij],
             stringsAsFactors = FALSE)
}

#' The first genes involved in the top-ranked pairs
#'
#' Walks down the ranked pairs and collects genes until `n` are found (the paper's heat maps show
#' the first 50).
#'
#' @param object a "corscor" object.
#' @param n number of genes.
#' @return integer vector of gene indices, in the order they are met.
#' @export
top_genes <- function(object, n = 50) {
  stopifnot(inherits(object, "corscor"))
  p <- ncol(object$score)
  n <- min(n, p)
  v <- object$score[upper.tri(object$score)]
  take <- min(length(v), max(1000L, 20L * n))
  repeat {
    k <- order(v, decreasing = TRUE, na.last = NA)[seq_len(take)]
    g <- unique(as.vector(t(pair_index(p, k))))
    if (length(g) >= n || take >= length(v)) break
    take <- min(length(v), take * 10L)
  }
  g[seq_len(min(n, length(g)))]
}

#' Standardize each array
#'
#' The paper's preparation of the colon data: each array (row of `x`) to mean 0 and variance 1
#' across genes.
#'
#' @param x numeric matrix, samples in rows and genes in columns.
#' @return matrix of the same shape.
#' @export
standardize_arrays <- function(x) {
  x <- as.matrix(x)
  t(scale(t(x)))
}

#' Path of a bundled example file
#'
#' @param name file name in the package's `extdata` folder; without it, the folder's files.
#' @return a path, or the file names.
#' @export
example_path <- function(name = NULL) {
  dir <- system.file("extdata", package = "corscor")
  if (is.null(name)) return(list.files(dir))
  f <- file.path(dir, name)
  if (!file.exists(f)) stop("no example file named ", name, "; available: ", paste(list.files(dir), collapse = ", "))
  f
}
