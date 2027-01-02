#!/usr/bin/env Rscript
# CorScor on one data set: top pairs, heat map, permutation null, Table 3 counts, Fig. 5 histograms.
#   run_corscor.R DATA.rds NAME OUT.json [PUBLISHED.json] [B] [SEEDS] [TOP] [TIMING.json] [PAPER_VALUES.json]
# With PAPER_VALUES.json, the pairs it lists for this data set ("pairs": NAME: gap, onoff) are scored too.
# With TIMING.json, one exhaustive search is also timed (three times, the median) and written there: times differ
# from machine to machine, so they stay out of OUT.json.
# SEEDS: seeds of the permutation runs, comma separated; the first is the run reported, the others give its noise.
suppressPackageStartupMessages({library(corscor); library(jsonlite)})
args <- commandArgs(trailingOnly = TRUE)
d <- readRDS(args[1]); name <- args[2]; out <- args[3]
pub <- if (length(args) >= 4 && nzchar(args[4]) && file.exists(args[4])) fromJSON(args[4], simplifyVector = FALSE) else NULL
B <- if (length(args) >= 5) as.integer(args[5]) else 100L
seeds <- if (length(args) >= 6) as.integer(strsplit(args[6], ",")[[1]]) else 1L
ntop <- if (length(args) >= 7) as.integer(args[7]) else 12L
x <- d$x; y <- d$y; p <- ncol(x)
levels <- c(0, 1e-6, 1e-5, 1e-4, 1e-3)
panel <- c(colon = "Colon", brca1 = "BRCA1")[name]
res <- list(name = name, samples = nrow(x), genes = p, pairs = p * (p - 1) / 2, class0 = sum(y == 0), class1 = sum(y == 1),
            B = B, seeds = seeds, alpha = 1.5)

# time of one exhaustive search over all pairs (three correlation matrices and the score), as the paper reports it
# (corscor() calls stats::cor, the routine the paper names; pair_scores() uses a matrix product)
if (length(args) >= 8 && nzchar(args[8])) {
  med <- function(f) median(vapply(1:3, function(i) system.time(f())[["elapsed"]], 0))
  write_json(list(name = name, genes = p,
                  seconds_all_pairs_gap = med(function() corscor(x, y, "gap")),
                  seconds_all_pairs_onoff = med(function() corscor(x, y, "onoff")),
                  seconds_all_pairs_gap_fast = med(function() pair_scores(x, y, "gap")),
                  seconds_all_pairs_onoff_fast = med(function() pair_scores(x, y, "onoff")),
                  machine = Sys.info()[["machine"]]), args[8], digits = NA, auto_unbox = TRUE)
}

for (type in c("gap", "onoff")) {
  fit <- corscor(x, y, type = type)
  tp <- top_pairs(fit, ntop)
  r <- list(method = fit$method, top = tp)
  # the samples of the three best pairs, for the scatterplots (the second gene of a pair is on the horizontal axis)
  r$top_values <- lapply(1:3, function(k) {
    u <- x[, tp$gene2[k]]; v <- x[, tp$gene1[k]]
    list(gene_x = tp$name2[k], gene_y = tp$name1[k], x = u, y = v, class = y,
         pc_lines = lapply(0:1, function(cl) as.list(pc_line(u[y == cl], v[y == cl]))))
  })
  if (type == "gap") {
    g <- top_genes(fit, 50)
    s <- fit$score[g, g]; diag(s) <- 0.5                      # |1 + 1 - 1.5| : a gene with itself
    r_rows <- cor(s)
    variants <- list(
      package = heatmap_order(s),                               # average linkage, sqrt(2 (1 - r)) between rows
      average_one_minus_r = hclust(as.dist(1 - r_rows), "average")$order,
      complete_sqrt = hclust(as.dist(sqrt(abs(2 * (1 - r_rows)))), "complete")$order,
      euclidean_complete = hclust(dist(s))$order,               # the defaults of dist() and hclust()
      euclidean_average = hclust(dist(s), "average")$order,
      one_minus_score_average = hclust(as.dist(max(s) - s), "average")$order)
    r$heatmap <- list(genes = g, labels = d$genes[g], ids = d$ids[g], scores = s, orders = variants)
  }
  if (length(args) >= 9) {
    asked <- fromJSON(args[9])$pairs[[name]][[type]]             # matrix: gene, gene (as printed)
    if (!is.null(asked)) r$asked_pairs <- lapply(seq_len(nrow(asked)), function(k) {
      i <- asked[k, 1]; j <- asked[k, 2]
      list(genes = c(i, j), score = fit$score[i, j], rank = sum(fit$score[upper.tri(fit$score)] > fit$score[i, j]) + 1)
    })
  }
  obs <- fit$score[upper.tri(fit$score)]
  rm(fit); invisible(gc())
  runs <- list()
  for (k in seq_along(seeds)) {
    null <- corscor_null(x, y, type = type, B = B, seed = seeds[k])
    ex <- exceedance(obs, null, levels)
    run <- list(seed = seeds[k], exceedance = ex, null_max = max(null), null_q95 = as.numeric(quantile(null, 0.95)),
                tail_p_top3 = tail_p(tp$score[1:3], null))
    tail <- null[null > run$null_q95]
    run$tail_n <- length(tail)
    if (!is.null(pub) && !is.na(panel)) {
      want <- paste0(panel, ": ", if (type == "gap") "substitution" else "on/off")
      pp <- Filter(function(z) z$title == want, pub$fig5)
      if (length(pp)) run$hist_published_bins <- lapply(pp[[1]]$bars, function(b) list(from = b$from, to = b$to,
        ours = sum(tail > b$from - 1e-9 & tail <= b$to + 1e-9), published = b$count))
    }
    if (k == 1) {
      h <- hist(tail, plot = FALSE)                             # R's default breaks, as a figure made with hist() has
      run$hist_default <- list(breaks = h$breaks, counts = h$counts)
      # the quantile rule behind Table 3 is not stated: counts under two other readings, for the cause
      N <- length(null)
      alt <- function(f) vapply(levels, function(q) sum(obs > f(q)), 0)
      run$exceedance_variants <- list(
        order_statistic_above = alt(function(q) null[max(1, N - floor(q * N))]),
        order_statistic_below = alt(function(q) null[max(1, N - ceiling(q * N))]),
        at_least = vapply(ex$threshold, function(t) sum(obs >= t), 0))
    }
    runs[[k]] <- run
    rm(null); invisible(gc())
  }
  r$runs <- runs
  res[[type]] <- r
}
write_json(res, out, digits = NA, auto_unbox = TRUE, pretty = FALSE, dataframe = "columns")
cat(name, "done\n")
