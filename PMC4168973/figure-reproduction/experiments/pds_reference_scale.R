# Two readings of the input of pathifier that the paper does not settle, tested on the 15 pathways of
# Table 2 (Miller): (a) the reference group: none (the pipeline) or the patients without relapse;
# (b) the scale: the GEO series matrix of GSE3494 holds natural logs of MAS5 signals scaled to 500
# (the mean of all values is ln 500), while the paper speaks of log2 values, and pathifier's filters
# (min_exp 4, min_std 0.4) depend on the scale.
#   Rscript pds_reference_scale.R DATA_DIR CORES > pds_reference_scale.txt
suppressMessages({library(pathifier); library(limma); library(parallel); library(survival)})
a <- commandArgs(TRUE); cores <- as.integer(a[2])
paper <- c(KEGG_MELANOGENESIS=0.00188, BIOCARTA_SRCRPTP_PATHWAY=1.01e-7, BIOCARTA_AKAP13_PATHWAY=0.00351, BIOCARTA_RARRXR_PATHWAY=9.58e-6,
 BIOCARTA_VIP_PATHWAY=2.15e-5, KEGG_FATTY_ACID_METABOLISM=2.53e-6, BIOCARTA_G1_PATHWAY=2.66e-6, KEGG_LINOLEIC_ACID_METABOLISM=3.55e-4,
 KEGG_LYSOSOME=2.2e-6, BIOCARTA_P53_PATHWAY=8.74e-4, BIOCARTA_PYK2_PATHWAY=1.29e-4, BIOCARTA_GABA_PATHWAY=0.0162,
 BIOCARTA_FEEDER_PATHWAY=0.0218, BIOCARTA_RNA_PATHWAY=7.67e-5, BIOCARTA_IL5_PATHWAY=0.00895)
d <- readRDS(file.path(a[1], "miller.rds")); G <- readRDS(file.path(a[1], "genesets.rds")); cl <- d$clin; cl$time[is.na(cl$time)] <- 0
cat(sprintf("mean of all values %.3f (ln 500 = %.3f, log2 500 = %.3f)\n\n", mean(d$expr), log(500), log2(500)))
run <- function(x, normals = NULL) {
  x <- normalizeBetweenArrays(x, method = "quantile")
  S <- mclapply(names(paper), function(p) { set.seed(1)
    r <- tryCatch(quantify_pathways_deregulation(x, rownames(x), G[p], p, normals = normals, attempts = 100, logfile = "/dev/null", min_exp = 4, min_std = 0.4), error = function(e) NULL)
    if (!is.null(r) && length(r$scores)) as.vector(r$scores[[1]]) else rep(NA_real_, ncol(x)) }, mc.cores = cores, mc.preschedule = FALSE)
  vapply(S, function(v) if (all(is.na(v))) NA_real_ else -log10(summary(coxph(Surv(cl$time, cl$event) ~ v))$coefficients[1, 5]), 0)
}
R <- cbind("[1] paper" = -log10(paper),
           "[2] pipeline" = run(d$expr),
           "[3] non-relapse reference" = run(d$expr, cl$event == 0),
           "[4] as log2" = run(d$expr / log(2)),
           "[5] as log2, non-relapse reference" = run(d$expr / log(2), cl$event == 0),
           "[6] signals (exp of the values)" = run(exp(d$expr)))
cat("-log10 univariate Cox p of the paper's 15 pathways on Miller\n"); cat(paste(colnames(R), collapse = "; "), "\n")
T <- R; colnames(T) <- sub(" .*", "", colnames(R)); print(round(T, 2))
cat("\nagainst the paper's values [1]:\n")
for (j in 2:ncol(R)) cat(sprintf("%-36s p < 0.05: %2d of 15; within a factor 10 of the printed p: %2d; Spearman correlation %.2f; sum of gaps %.1f\n",
  colnames(R)[j], sum(R[, j] > -log10(0.05), na.rm = TRUE), sum(abs(R[, j] - R[, 1]) <= 1, na.rm = TRUE),
  cor(R[, 1], R[, j], method = "spearman", use = "pair"), sum(abs(R[, j] - R[, 1]), na.rm = TRUE)))
