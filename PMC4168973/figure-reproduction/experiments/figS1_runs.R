# Fig. S1: the pipeline gives each of the 72 subsampled models 25 cross-validation runs, the paper
# 250. Does that flatten the curve? The first two draws of each fraction are refitted with 250 runs.
#   Rscript figS1_runs.R DATA_DIR PDS_DIR LAMBDAS_JSON CORES > figS1_runs.txt
# (DATA_DIR: output of prepare_data.R; PDS_DIR: output/pds; LAMBDAS_JSON: output/models/lambdas.json)
suppressMessages({library(pdscox); library(survival); library(jsonlite)})
a <- commandArgs(TRUE)
cl <- readRDS(file.path(a[1], "miller.rds"))$clin; cl$time[is.na(cl$time)] <- 0
t <- read.csv(file.path(a[2], "miller.csv"), check.names = FALSE)
xg <- t(as.matrix(t[, -(1:2)])); colnames(xg) <- t$pathway
L <- fromJSON(a[3]); cores <- as.integer(a[4])
common <- colnames(xg)
set.seed(20140929)   # the draws of models.R
draws <- list()
for (fr in c(2, 4, 8, 16)) for (r in 1:18) draws[[sprintf("%d_%d", fr, r)]] <- sort(sample(common, floor(length(common) / fr)))
one <- function(x, lam) {
  m <- cox_lasso(x, cl$time, cl$event, lambdas = lam, digits = 0)
  pi <- prognostic_index(m$coefficients, x)
  e <- evaluate_model(pi, cl$time, cl$event, share_cutoff(pi, 0.25))
  sprintf("median penalty %5.2f, used %2.0f, %2d pathways, AUC %.3f", median(lam), m$lambda, length(m$coefficients), e$auc)
}
cat("draw      25 runs (pipeline)                                    250 runs\n")
d25 <- d250 <- NULL
for (fr in c(2, 4, 8, 16)) for (r in 1:2) {
  keep <- draws[[sprintf("%d_%d", fr, r)]]; x <- xg[, keep]
  l25 <- L[[sprintf("S1_%d_%02d", fr, r)]]
  l250 <- cv_lambdas(x, cl$time, cl$event, runs = 250, seed = 1000 * fr + r, cores = cores)
  cat(sprintf("1/%-2d #%d   %s   %s\n", fr, r, one(x, l25), one(x, l250)))
}
