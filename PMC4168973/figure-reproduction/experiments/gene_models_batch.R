# Fig. 5, gene-based models: do the paper's normalization (limma, each data set) and batch
# correction across the four data sets (CONOR's empirical Bayes method, i.e. ComBat) change them?
# The pipeline gives the gene models the gene values as prepared, without either step. Each set's
# gene model is refitted on those values, on the quantile-normalized values and on the
# ComBat-corrected values, with the same cross-validation.
#   Rscript gene_models_batch.R DATA_DIR CORES SVA_R > gene_models_batch.txt
# (SVA_R: the R/ folder of sva 3.50.0's source, see pds_batch_mapping.R.) 40 cross-validation runs
# per model (the pipeline: 250), penalty = their median rounded to an integer, as in the pipeline.
suppressMessages({library(pdscox); library(limma); library(survival); library(matrixStats); library(BiocParallel)})
a <- commandArgs(TRUE); dd <- a[1]; cores <- as.integer(a[2]); RUNS <- 40
for (f in c("helper.R", "ComBat.R")) source(file.path(a[3], f))
sets <- c("miller", "pawitan", "ivshina", "desmedt")
D <- lapply(setNames(sets, sets), function(s) { d <- readRDS(file.path(dd, paste0(s, ".rds"))); d$clin$time[is.na(d$clin$time)] <- 0; d })
batch <- rep(sets, vapply(D, function(d) ncol(d$expr), 0))
Q <- lapply(D, function(d) normalizeBetweenArrays(d$expr, method = "quantile"))
C <- suppressMessages(ComBat(do.call(cbind, Q), batch = batch, par.prior = TRUE))
paper <- list(miller = "1.75e-9, 0.78", pawitan = "2.18e-7, 0.77", ivshina = "5.66e-7, 0.70", desmedt = "8.84e-12, 0.76")
one <- function(x, cl) {
  lam <- cv_lambdas(x, cl$time, cl$event, runs = RUNS, seed = 1, cores = cores)
  m <- cox_lasso(x, cl$time, cl$event, lambdas = lam, digits = 0)
  if (!length(m$coefficients)) return(sprintf("penalty %g: no gene kept", m$lambda))
  pi <- prognostic_index(m$coefficients, x); e <- evaluate_model(pi, cl$time, cl$event, share_cutoff(pi, mean(cl$event)))
  sprintf("penalty %g: %d genes, p %.2g, AUC %.3f", m$lambda, length(m$coefficients), e$p, e$auc)
}
for (s in sets) {
  cl <- D[[s]]$clin
  cat(sprintf("%-8s paper: p and AUC %s\n", s, paper[[s]]))
  cat(sprintf("         as the pipeline:         %s\n", one(t(D[[s]]$expr), cl)))
  cat(sprintf("         quantile-normalized:     %s\n", one(t(Q[[s]]), cl)))
  cat(sprintf("         ComBat-corrected values: %s\n", one(t(C[, batch == s]), cl)))
}
