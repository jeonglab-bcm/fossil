#' First principal component of two variables as a line
#'
#' The dashed lines of the paper's scatterplots: the direction of largest variance of the points
#' of one class, through their mean.
#'
#' @param u,v the two variables.
#' @return c(intercept, slope) of v on u along the first principal component.
#' @export
pc_line <- function(u, v) {
  e <- eigen(stats::cov(cbind(u, v)), symmetric = TRUE)$vectors[, 1]
  slope <- e[2] / e[1]
  c(intercept = mean(v) - slope * mean(u), slope = slope)
}

#' Scatterplot of a gene pair with its marginal distributions
#'
#' The display of the paper's Figures 2 and 4: the samples of the two classes (red circles for
#' class 0, blue triangles for class 1), the first principal component of each class as a dashed
#' line, and each gene's values again in a strip along its axis.
#'
#' @param x numeric matrix, samples in rows and genes in columns.
#' @param y phenotype, two classes.
#' @param i,j the two genes (column indices or names); gene i is on the horizontal axis.
#' @param main title.
#' @param col colours of class 0 and class 1.
#' @param strip share of the axis range used by each marginal strip.
#' @return invisibly, the two principal-component lines.
#' @export
plot_pair <- function(x, y, i, j, main = NULL, col = c("red", "blue"), strip = 0.13) {
  chk <- .check_xy(x, y); y <- chk$y
  u <- chk$x[, i]; v <- chk$x[, j]
  nm <- colnames(chk$x)
  lab <- function(k) if (is.character(k)) k else if (is.null(nm)) paste("Gene", k) else nm[k]
  ru <- range(u); rv <- range(v)
  xlim <- c(ru[1] - (strip + 0.08) * diff(ru), ru[2] + 0.04 * diff(ru))
  ylim <- c(rv[1] - (strip + 0.08) * diff(rv), rv[2] + 0.04 * diff(rv))
  pch <- c(1, 17)[y + 1L]; cl <- col[y + 1L]
  plot(u, v, xlim = xlim, ylim = ylim, xaxs = "i", yaxs = "i", pch = pch, col = cl, xlab = lab(i), ylab = lab(j),
       main = if (is.null(main)) paste(lab(i), "and", lab(j)) else main)
  lines <- lapply(0:1, function(k) pc_line(u[y == k], v[y == k]))
  for (k in 1:2) abline(lines[[k]][1], lines[[k]][2], lty = 2, col = col[k])
  xs <- xlim[1] + strip * diff(xlim); ys <- ylim[1] + strip * diff(ylim)
  rect(xlim[1], ylim[1], xlim[2], ys, col = "white", border = NA)
  rect(xlim[1], ylim[1], xs, ylim[2], col = "white", border = NA)
  abline(h = ys); abline(v = xs)
  points(u, rep(ylim[1] + strip * diff(ylim) / 2, length(u)), pch = pch, col = cl)
  points(rep(xlim[1] + strip * diff(xlim) / 2, length(v)), v, pch = pch, col = cl)
  box()
  invisible(lines)
}

#' Order of genes in the heat map
#'
#' Hierarchical clustering of the rows of a symmetric score matrix: average linkage on the
#' Euclidean distance between the standardized rows, sqrt(2 (1 - r)) with r the Pearson
#' correlation of two rows, in the order `stats::hclust` returns. The paper says only
#' "hierarchical clustering"; this rule gives the order of all 50 genes in both of its heat
#' maps (Figure 3).
#'
#' @param s symmetric matrix of scores among the chosen genes, with its diagonal filled in.
#' @return the order of the rows.
#' @export
heatmap_order <- function(s) {
  s <- as.matrix(s)
  if (nrow(s) != ncol(s)) stop("s must be a square matrix")
  if (anyNA(s)) stop("s has missing values; fill in the diagonal first")
  if (nrow(s) < 3) return(seq_len(nrow(s)))
  hclust(as.dist(sqrt(abs(2 * (1 - cor(s))))), method = "average")$order
}

#' Heat map of the scores among the genes of the top pairs
#'
#' The display of the paper's Figure 3: the scores of all pairs among the first `n` genes
#' involved in the top-ranked pairs, black for low and white for high, genes ordered by
#' hierarchical clustering (`heatmap_order`).
#'
#' @param object a "corscor" object.
#' @param n number of genes.
#' @param genes gene indices to show instead of the top `n`.
#' @param diagonal the value drawn on the diagonal: by default the score a gene has with itself.
#' @param cex.lab size of the gene labels.
#' @return invisibly, a list with the gene indices in drawn order (`genes`, top to bottom) and
#'   the matrix as drawn (`scores`).
#' @export
plot_heatmap <- function(object, n = 50, genes = NULL, diagonal = NULL, cex.lab = 0.5) {
  stopifnot(inherits(object, "corscor"))
  if (is.null(genes)) genes <- top_genes(object, n)
  s <- object$score[genes, genes, drop = FALSE]
  if (is.null(diagonal)) diagonal <- .score(1, 1, 1, object$type, object$alpha)
  diag(s) <- diagonal
  o <- heatmap_order(s)
  s <- s[o, o]; genes <- genes[o]
  k <- length(genes)
  nm <- if (is.null(object$genes)) as.character(genes) else object$genes[genes]
  op <- par(mar = c(5, 5, 2, 1)); on.exit(par(op))
  image(seq_len(k), seq_len(k), t(s[k:1, , drop = FALSE]), col = gray(seq(0, 1, length.out = 64)), axes = FALSE, xlab = "", ylab = "")
  axis(1, seq_len(k), nm, las = 2, cex.axis = cex.lab, tick = FALSE, line = -0.5)
  axis(2, seq_len(k), rev(nm), las = 2, cex.axis = cex.lab, tick = FALSE, line = -0.5)
  box()
  invisible(list(genes = genes, scores = s))
}
