suppressPackageStartupMessages({library(corscor); library(jsonlite)})
pub <- fromJSON(commandArgs(TRUE)[2], simplifyVector = FALSE)
levels <- c(0, 1e-6, 1e-5, 1e-4, 1e-3)
paper <- list(colon.gap = c(1446, 2204, 5917, 11260, 22701), colon.onoff = c(0, 1, 11, 167, 1924), brca1.gap = c(7, 45, 444, 2473, 12488), brca1.onoff = c(4, 8, 69, 584, 5063))
for (nm in c("colon", "brca1")) { d <- readRDS(file.path(commandArgs(TRUE)[1], paste0(nm, ".rds"))); x <- d$x; y <- d$y
  for (type in c("gap", "onoff")) {
    obs <- pair_scores(x, y, type)
    bars <- Filter(function(z) z$title == paste0(c(colon = "Colon", brca1 = "BRCA1")[nm], ": ", if (type == "gap") "substitution" else "on/off"), pub$fig5)[[1]]$bars
    pb <- sapply(bars, `[[`, "count"); from <- sapply(bars, `[[`, "from"); to <- sapply(bars, `[[`, "to")
    show <- function(label, null) { q <- quantile(null, 0.95); tail <- null[null > q]
      ours <- mapply(function(a, b) sum(tail > a - 1e-9 & tail <= b + 1e-9), from, to)
      n <- vapply(levels, function(l) sum(obs > if (l == 0) max(null) else quantile(null, 1 - l, names = FALSE)), 0)
      cat(sprintf("%-6s %-5s %-18s q95 %.4f bars L1 %6.0f first %6.0f/%6.0f | table3 %s\n", nm, type, label, q, sum(abs(ours * length(obs) / length(null) - pb)) , ours[1] * length(obs) / length(null), pb[1], paste(n, collapse = " "))) }
    cat(sprintf("%-6s %-5s paper table3 %s ; first bar from %.4f\n", nm, type, paste(paper[[paste(nm, type, sep = ".")]], collapse = " "), from[1]))
    set.seed(1); show("averaged, sizes kept", corscor_null(x, y, type, B = 100))
    set.seed(1); acc <- 0; pool <- list()
    for (b in 1:100) { repeat { yy <- rbinom(length(y), 1, mean(y)); if (min(table(factor(yy, 0:1))) >= 3) break }; acc <- acc + sort(pair_scores(x, yy, type)) }
    show("averaged, free labels", acc / 100)
    set.seed(1); show("pooled 20, sizes kept", unlist(lapply(1:20, function(b) pair_scores(x, sample(y), type))))
  } }
