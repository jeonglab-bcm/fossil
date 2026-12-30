# Time minet's ARACNE (mutual information matrix + ARACNE) on a genes x conditions TSV.
# Usage: Rscript timing.R IN.tsv REPS   -> prints "mim_seconds aracne_seconds total_seconds" (medians of CPU seconds)
args <- commandArgs(trailingOnly = TRUE)
lib <- Sys.getenv("GECON_RLIB"); if (nzchar(lib)) .libPaths(c(lib, .libPaths()))
suppressPackageStartupMessages(library(minet))
x <- t(as.matrix(read.delim(args[1], row.names = 1, check.names = FALSE)))
reps <- as.integer(args[2])
t1 <- t2 <- numeric(reps)
for (i in seq_len(reps)) {
  # CPU time (user + system) of this process, as for GeCON (Python's process_time): both programs run on one
  # thread, and CPU time does not grow when other jobs share the machine
  a <- sum(system.time(mim <- build.mim(x, estimator = "spearman"))[c("user.self", "sys.self")])
  b <- sum(system.time(net <- aracne(mim))[c("user.self", "sys.self")])
  t1[i] <- a; t2[i] <- b
}
cat(median(t1), median(t2), median(t1 + t2), "\n")
