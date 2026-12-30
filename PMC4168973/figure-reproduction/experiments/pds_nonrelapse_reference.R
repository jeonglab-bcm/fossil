# Leakage test, each data set on its own. pathifier scores each sample by its distance, along the
# pathway's principal curve, from a reference group (argument 'normals'). The paper names no
# reference group and its data sets hold tumours only. If the patients WITHOUT relapse were the
# reference, the scores would carry the outcome they are later used to predict. This scores all 403
# pathways of the training set (Miller) that way and refits the paper's model on those scores.
# (pds_pooled_reference.R does the same for the four sets scored together after batch correction,
# the paper's design.)
#   Rscript pds_nonrelapse_reference.R DATA_DIR OUTPUT_DIR CACHE_DIR CORES > pds_nonrelapse_reference.txt
# (DATA_DIR: output of prepare_data.R; OUTPUT_DIR: the pipeline's output/; CACHE_DIR keeps the
#  scores, about 4 core-hours for Miller. With PDSNR_ALL=1 the three test sets are scored too.)
# Cross-validation: 40 runs per model (the pipeline: 250).
suppressMessages({library(pdscox); library(pathifier); library(limma); library(parallel); library(survival); library(penalized)})
a <- commandArgs(TRUE); dd <- a[1]; O <- a[2]; cache <- a[3]; cores <- as.integer(a[4]); RUNS <- 40
paper <- c(KEGG_MELANOGENESIS=0.00188, BIOCARTA_SRCRPTP_PATHWAY=1.01e-7, BIOCARTA_AKAP13_PATHWAY=0.00351, BIOCARTA_RARRXR_PATHWAY=9.58e-6,
 BIOCARTA_VIP_PATHWAY=2.15e-5, KEGG_FATTY_ACID_METABOLISM=2.53e-6, BIOCARTA_G1_PATHWAY=2.66e-6, KEGG_LINOLEIC_ACID_METABOLISM=3.55e-4,
 KEGG_LYSOSOME=2.2e-6, BIOCARTA_P53_PATHWAY=8.74e-4, BIOCARTA_PYK2_PATHWAY=1.29e-4, BIOCARTA_GABA_PATHWAY=0.0162,
 BIOCARTA_FEEDER_PATHWAY=0.0218, BIOCARTA_RNA_PATHWAY=7.67e-5, BIOCARTA_IL5_PATHWAY=0.00895)
G <- readRDS(file.path(dd, "genesets.rds"))
sets <- c("miller", "pawitan", "ivshina", "desmedt")
D <- lapply(setNames(sets, sets), function(s) { d <- readRDS(file.path(dd, paste0(s, ".rds"))); d$clin$time[is.na(d$clin$time)] <- 0; d })
scores <- function(s) {
  f <- file.path(cache, sprintf("pdsnr_%s.rds", s))
  if (!file.exists(f)) {
    x <- normalizeBetweenArrays(D[[s]]$expr, method = "quantile"); normals <- D[[s]]$clin$event == 0
    S <- mclapply(names(G), function(p) { set.seed(1)
      r <- tryCatch(quantify_pathways_deregulation(x, rownames(x), G[p], p, normals = normals, attempts = 100, logfile = "/dev/null",
                                                   min_exp = 4, min_std = 0.4), error = function(e) NULL)
      if (!is.null(r) && length(r$scores)) as.vector(r$scores[[1]]) else NULL }, mc.cores = cores, mc.preschedule = FALSE)
    names(S) <- names(G); S <- S[!vapply(S, is.null, TRUE)]
    M <- do.call(rbind, S); colnames(M) <- colnames(x); saveRDS(M, f)
  }
  t(readRDS(f))
}
ours <- function(s) { t0 <- read.csv(file.path(O, "pds", paste0(s, ".csv")), check.names = FALSE); m <- t(as.matrix(t0[, -(1:2)])); colnames(m) <- t0$pathway; m }
uni <- function(X, cl) apply(X, 2, function(v) summary(coxph(Surv(cl$time, cl$event) ~ v))$coefficients[1, 5])
fit <- function(X, cl, lam) { f <- suppressWarnings(penalized(Surv(cl$time, cl$event), penalized = X, lambda1 = lam, trace = FALSE)); b <- coefficients(f, "penalized"); b[b != 0] }
P <- list()
for (s in sets) if (file.exists(file.path(cache, sprintf("pdsnr_%s.rds", s))) || s == "miller" || Sys.getenv("PDSNR_ALL") == "1") P[[s]] <- scores(s)

cl <- D$miller$clin; S <- P$miller; S0 <- ours("miller")
u1 <- uni(S, cl); u0 <- uni(S0, cl)
cat("1. Miller, the 15 pathways of Table 2: -log10 univariate Cox p\n")
print(round(cbind(paper = -log10(paper), pipeline = -log10(u0[names(paper)]), nonrelapse_reference = -log10(u1[names(paper)])), 2))
cat(sprintf("   p < 0.05: pipeline %d, non-relapse reference %d of 15; within a factor 10 of the printed p: %d and %d\n",
            sum(u0[names(paper)] < .05), sum(u1[names(paper)] < .05), sum(abs(log10(u0[names(paper)] / paper)) <= 1), sum(abs(log10(u1[names(paper)] / paper)) <= 1)))
cat(sprintf("   all %d pathways: univariate p < 0.001 for %d (pipeline scores: %d)\n\n", ncol(S), sum(u1 < 1e-3), sum(u0 < 1e-3)))

cat("2. The genomic model refitted on these scores (paper: 15 pathways; Miller p 6.25e-12, AUC 0.80; Pawitan 3.91e-5, 0.73; Ivshina 1.52e-4, 0.67; Desmedt 3.73e-4, 0.65)\n")
lam <- cv_lambdas(S, cl$time, cl$event, runs = RUNS, seed = 1, cores = cores)
cat(sprintf("   cross-validated penalties: median %.2f (%.2f to %.2f)\n", median(lam), min(lam), max(lam)))
for (l in unique(c(median(lam), round(median(lam))))) {
  b <- fit(S, cl, l); pi <- prognostic_index(b, S); cut <- share_cutoff(pi, .25)
  r <- vapply(names(P), function(s) { e <- evaluate_model(prognostic_index(b, P[[s]][, names(b), drop = FALSE]), D[[s]]$clin$time, D[[s]]$clin$event, cut)
    sprintf("%s p %.2g AUC %.3f", s, e$p, e$auc) }, "")
  cat(sprintf("   penalty %.2f: %d pathways (%d of the paper's 15); %s\n", l, length(b), sum(names(b) %in% names(paper)), paste(r, collapse = "; ")))
}
cat("\n3. Each data set's own pathway model on its own scores, cut at its relapse share (Fig. 5; paper: Miller p 2.85e-11, AUC 0.80; Pawitan 2.66e-12, 0.85; Ivshina 5.77e-13, 0.74; Desmedt 5.12e-36, 0.92)\n")
for (s in names(P)) {
  c5 <- D[[s]]$clin; X <- P[[s]]
  lam <- cv_lambdas(X, c5$time, c5$event, runs = RUNS, seed = 1, cores = cores)
  for (l in unique(c(median(lam), round(median(lam))))) {
    b <- fit(X, c5, l)
    if (!length(b)) { cat(sprintf("   %-8s penalty %.2f: no pathway kept\n", s, l)); next }
    pi <- prognostic_index(b, X); e <- evaluate_model(pi, c5$time, c5$event, share_cutoff(pi, mean(c5$event)))
    cat(sprintf("   %-8s penalty %.2f: %d pathways, p %.2g, AUC %.3f; pathways with univariate p < 0.001: %d of %d\n", s, l, length(b), e$p, e$auc, sum(uni(X, c5) < 1e-3), ncol(X)))
  }
}
