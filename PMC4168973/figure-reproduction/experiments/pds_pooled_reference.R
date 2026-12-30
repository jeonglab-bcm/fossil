# Leakage test on the paper's own design. The Methods merge the four data sets ("to minimize batch
# effects across different data sets, we used the CONOR package with the Bayesian method", which is
# ComBat's empirical Bayes adjustment) before the pathway scores. pathifier scores every sample by
# its distance, along the pathway's principal curve, from a reference group (argument 'normals');
# the paper names none and its data hold tumours only. Of the variants tried on the 15 pathways of
# Table 2 (pds_batch_mapping.txt), the one that comes nearest the printed p-values scores the four
# batch-corrected sets together with the patients WITHOUT relapse as the reference. Scores made
# that way carry the outcome they are later used to predict, in the training set and in every test
# set. This scores all 403 pathways that way and refits the paper's models on those scores.
#   Rscript pds_pooled_reference.R DATA_DIR CORES SVA_R CACHE_DIR > pds_pooled_reference.txt
# (DATA_DIR: output of prepare_data.R; SVA_R: the R/ folder of sva 3.50.0's source, see
#  pds_batch_mapping.R; CACHE_DIR keeps the scores.) Cross-validation: 40 runs per model (the
#  pipeline: 250).
suppressMessages({library(pdscox); library(pathifier); library(limma); library(parallel); library(survival); library(penalized)
                  library(matrixStats); library(BiocParallel)})
a <- commandArgs(TRUE); dd <- a[1]; cores <- as.integer(a[2]); cache <- a[4]; RUNS <- 40
for (f in c("helper.R", "ComBat.R")) source(file.path(a[3], f))
paper <- c(KEGG_MELANOGENESIS=0.00188, BIOCARTA_SRCRPTP_PATHWAY=1.01e-7, BIOCARTA_AKAP13_PATHWAY=0.00351, BIOCARTA_RARRXR_PATHWAY=9.58e-6,
 BIOCARTA_VIP_PATHWAY=2.15e-5, KEGG_FATTY_ACID_METABOLISM=2.53e-6, BIOCARTA_G1_PATHWAY=2.66e-6, KEGG_LINOLEIC_ACID_METABOLISM=3.55e-4,
 KEGG_LYSOSOME=2.2e-6, BIOCARTA_P53_PATHWAY=8.74e-4, BIOCARTA_PYK2_PATHWAY=1.29e-4, BIOCARTA_GABA_PATHWAY=0.0162,
 BIOCARTA_FEEDER_PATHWAY=0.0218, BIOCARTA_RNA_PATHWAY=7.67e-5, BIOCARTA_IL5_PATHWAY=0.00895)
sets <- c("miller", "pawitan", "ivshina", "desmedt")
D <- lapply(setNames(sets, sets), function(s) { d <- readRDS(file.path(dd, paste0(s, ".rds"))); d$clin$time[is.na(d$clin$time)] <- 0; d })
G <- readRDS(file.path(dd, "genesets.rds"))
batch <- rep(sets, vapply(D, function(d) ncol(d$expr), 0))
ev <- unlist(lapply(D, function(d) d$clin$event)); tm <- unlist(lapply(D, function(d) d$clin$time))
# each set quantile-normalized; the natural-log sets brought to log2; ComBat without covariates
X <- do.call(cbind, lapply(sets, function(s) { x <- normalizeBetweenArrays(D[[s]]$expr, method = "quantile"); if (s != "desmedt") x / log(2) else x }))
X <- suppressMessages(ComBat(X, batch = batch, par.prior = TRUE))
score <- function(paths, normals, file = NULL) {
  if (!is.null(file) && file.exists(file)) return(readRDS(file))
  S <- mclapply(paths, function(p) { set.seed(1)
    r <- tryCatch(quantify_pathways_deregulation(X, rownames(X), G[p], p, normals = normals, attempts = 100, logfile = "/dev/null",
                                                 min_exp = 4, min_std = 0.4), error = function(e) NULL)
    if (!is.null(r) && length(r$scores)) as.vector(r$scores[[1]]) else NULL }, mc.cores = cores, mc.preschedule = FALSE)
  names(S) <- paths; S <- S[!vapply(S, is.null, TRUE)]
  M <- t(do.call(rbind, S)); if (!is.null(file)) saveRDS(M, file); M
}
uni <- function(M, rows) apply(M[rows, , drop = FALSE], 2, function(v) summary(coxph(Surv(tm[rows], ev[rows]) ~ v))$coefficients[1, 5])
mil <- batch == "miller"

cat("1. Control on the 15 pathways of Table 2: is it the outcome in the reference that brings them nearer?\n")
cat("   -log10 univariate Cox p on Miller; reference = the non-relapse patients, or as many patients drawn at random (seed 1)\n")
S15 <- score(names(paper), ev == 0, file.path(cache, "pooled15_nonrelapse.rds"))
set.seed(1); rnd <- sample(ev == 0)
R15 <- score(names(paper), rnd, file.path(cache, "pooled15_random.rds"))
T <- cbind(paper = -log10(paper), nonrelapse = NA, random = NA)
T[colnames(S15), "nonrelapse"] <- -log10(uni(S15, mil)); T[colnames(R15), "random"] <- -log10(uni(R15, mil))
print(round(T, 2))
for (j in 2:3) cat(sprintf("   %-11s p < 0.05: %2d of 15; within a factor 10 of the printed p: %2d; Spearman correlation with the printed values %.2f\n",
  colnames(T)[j], sum(T[, j] > -log10(.05), na.rm = TRUE), sum(abs(T[, j] - T[, 1]) <= 1, na.rm = TRUE), cor(T[, 1], T[, j], method = "spearman", use = "pair")))

S <- score(names(G), ev == 0, file.path(cache, "pooled_nonrelapse.rds"))
cat(sprintf("\n2. All pathways scored that way: %d; univariate p < 0.001 on Miller for %d of them\n", ncol(S), sum(uni(S, mil) < 1e-3)))
fit <- function(M, rows, lam) { f <- suppressWarnings(penalized(Surv(tm[rows], ev[rows]), penalized = M[rows, , drop = FALSE], lambda1 = lam, trace = FALSE))
  b <- coefficients(f, "penalized"); b[b != 0] }
cat("\n3. The genomic model fitted on Miller's scores, cutoff at Miller's 3rd quartile, applied to the test sets\n")
cat("   paper: 15 pathways; Miller p 6.25e-12, AUC 0.80; Pawitan 3.91e-5, 0.73; Ivshina 1.52e-4, 0.67; Desmedt 3.73e-4, 0.65\n")
lam <- cv_lambdas(S[mil, ], tm[mil], ev[mil], runs = RUNS, seed = 1, cores = cores)
cat(sprintf("   cross-validated penalties: median %.2f (%.2f to %.2f)\n", median(lam), min(lam), max(lam)))
for (l in unique(c(median(lam), round(median(lam))))) {
  b <- fit(S, mil, l); pi <- prognostic_index(b, S); cut <- share_cutoff(pi[mil], .25)
  r <- vapply(sets, function(s) { k <- batch == s; e <- evaluate_model(pi[k], tm[k], ev[k], cut); sprintf("%s p %.2g AUC %.3f", s, e$p, e$auc) }, "")
  cat(sprintf("   penalty %.2f: %d pathways (%d of the paper's 15: %s); %s\n", l, length(b), sum(names(b) %in% names(paper)),
              paste(sub("^(KEGG|BIOCARTA)_", "", intersect(names(b), names(paper))), collapse = ", "), paste(r, collapse = "; ")))
}
cat("\n4. Each data set's own pathway model, cut at its relapse share (Fig. 5)\n")
cat("   paper: Miller p 2.85e-11, AUC 0.80; Pawitan 2.66e-12, 0.85; Ivshina 5.77e-13, 0.74; Desmedt 5.12e-36, 0.92\n")
for (s in sets) {
  k <- batch == s
  lam <- cv_lambdas(S[k, ], tm[k], ev[k], runs = RUNS, seed = 1, cores = cores)
  for (l in unique(c(median(lam), round(median(lam))))) {
    b <- fit(S, k, l)
    if (!length(b)) { cat(sprintf("   %-8s penalty %.2f: no pathway kept\n", s, l)); next }
    pi <- prognostic_index(b, S[k, , drop = FALSE]); e <- evaluate_model(pi, tm[k], ev[k], share_cutoff(pi, mean(ev[k])))
    cat(sprintf("   %-8s penalty %.2f: %d pathways, p %.2g, AUC %.3f\n", s, l, length(b), e$p, e$auc))
  }
}
