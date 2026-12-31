# Do the paper's batch correction or its probe-to-gene mapping bring back its pathway scores?
# The Methods: probes mapped to genes "using R package biomaRt ... RefSeq IDs as the intermediates",
# and "to minimize batch effects across different data sets, we used the CONOR package with the
# Bayesian method" (CONOR's "eb" method is ComBat's empirical Bayes adjustment, without covariates).
# The pipeline maps with the GEO annotation of GPL96 (probes of one gene only) and scores each data
# set on its own. For each variant the 15 pathways of Table 2 are scored on Miller and their
# univariate Cox p-values compared with the printed ones (-log10).
#   Rscript pds_batch_mapping.R DOWNLOADS DATA_DIR CORES SVA_R > pds_batch_mapping.txt
# sva is not in the pipeline's environment and does not install there (its dependencies need system
# libraries), so ComBat is sourced: SVA_R is the R/ folder of sva 3.50.0's source
# (https://bioconductor.org/packages/3.18/bioc/src/contrib/sva_3.50.0.tar.gz, sha256 a11f635f...037f9f5c),
# whose ComBat.R and helper.R need only matrixStats and BiocParallel.
suppressMessages({library(pdscox); library(pathifier); library(limma); library(parallel); library(survival)
                  library(matrixStats); library(BiocParallel)})
a <- commandArgs(TRUE); dl <- a[1]; dd <- a[2]; cores <- as.integer(a[3])
for (f in c("helper.R", "ComBat.R")) source(file.path(a[4], f))
paper <- c(KEGG_MELANOGENESIS=0.00188, BIOCARTA_SRCRPTP_PATHWAY=1.01e-7, BIOCARTA_AKAP13_PATHWAY=0.00351, BIOCARTA_RARRXR_PATHWAY=9.58e-6,
 BIOCARTA_VIP_PATHWAY=2.15e-5, KEGG_FATTY_ACID_METABOLISM=2.53e-6, BIOCARTA_G1_PATHWAY=2.66e-6, KEGG_LINOLEIC_ACID_METABOLISM=3.55e-4,
 KEGG_LYSOSOME=2.2e-6, BIOCARTA_P53_PATHWAY=8.74e-4, BIOCARTA_PYK2_PATHWAY=1.29e-4, BIOCARTA_GABA_PATHWAY=0.0162,
 BIOCARTA_FEEDER_PATHWAY=0.0218, BIOCARTA_RNA_PATHWAY=7.67e-5, BIOCARTA_IL5_PATHWAY=0.00895)
sets <- c("miller", "pawitan", "ivshina", "desmedt")
D <- lapply(setNames(sets, sets), function(s) readRDS(file.path(dd, paste0(s, ".rds"))))
G <- readRDS(file.path(dd, "genesets.rds")); cl <- D$miller$clin; cl$time[is.na(cl$time)] <- 0
score <- function(x, keep = seq_len(ncol(x)), normals = NULL) {
  S <- mclapply(names(paper), function(p) { set.seed(1)
    r <- tryCatch(quantify_pathways_deregulation(x, rownames(x), G[p], p, normals = normals, attempts = 100, logfile = "/dev/null",
                                                 min_exp = 4, min_std = 0.4), error = function(e) NULL)
    if (!is.null(r) && length(r$scores)) as.vector(r$scores[[1]])[keep] else rep(NA_real_, length(keep)) }, mc.cores = cores, mc.preschedule = FALSE)
  vapply(S, function(v) if (all(is.na(v))) NA_real_ else -log10(summary(coxph(Surv(cl$time, cl$event) ~ v))$coefficients[1, 5]), 0)
}
qn <- function(x) normalizeBetweenArrays(x, method = "quantile")
R <- list(paper = -log10(paper))
R[["pipeline"]] <- score(qn(D$miller$expr))

## Batch correction across the four data sets (ComBat, no covariates), each set quantile-normalized first
batch <- rep(sets, vapply(D, function(d) ncol(d$expr), 0))
combat <- function(scale_log2) {
  X <- do.call(cbind, lapply(sets, function(s) { x <- qn(D[[s]]$expr); if (scale_log2 && s != "desmedt") x / log(2) else x }))
  suppressMessages(ComBat(X, batch = batch, par.prior = TRUE))
}
mil <- which(batch == "miller")
cb <- combat(FALSE)
R[["ComBat over the four sets, Miller scored alone"]] <- score(cb[, mil])
R[["ComBat, the four sets scored together"]] <- score(cb, keep = mil)
cb2 <- combat(TRUE)
R[["ComBat, natural-log sets as log2 first, Miller alone"]] <- score(cb2[, mil])
ev_all <- unlist(lapply(D, function(d) d$clin$event))
R[["ComBat (log2), four sets together, non-relapse reference"]] <- score(cb2, keep = mil, normals = ev_all == 0)

## Probe-to-gene mapping
m <- read_series_matrix(file.path(dl, "GSE3494-GPL96_series_matrix.txt.gz"))$expr[, cl$sample]
lines <- readLines(file.path(dl, "GPL96.annot.gz")); b <- grep("^!platform_table_begin", lines); e <- grep("^!platform_table_end", lines)
tab <- read.delim(text = lines[(b + 1):(e - 1)], check.names = FALSE, stringsAsFactors = FALSE, quote = "")
sym <- setNames(tab[["Gene symbol"]], tab[["ID"]])[rownames(m)]
one <- sym != "" & !grepl("///", sym)
long <- do.call(rbind, lapply(which(sym != ""), function(i) data.frame(probe = names(sym)[i], symbol = strsplit(sym[i], " /// ")[[1]])))
R[["multi-gene probes kept (every gene of the probe)"]] <- score(qn(probes_to_genes(m, long)))
am <- rowsum(m[one, ], sym[one]) / as.vector(table(sym[one])[rownames(rowsum(m[one, ], sym[one]))])
R[["gene = arithmetic mean of its probes"]] <- score(qn(am))
top <- tapply(seq_along(sym)[one], sym[one], function(i) i[which.max(rowMeans(m[i, , drop = FALSE]))])
mx <- m[top, ]; rownames(mx) <- names(top)
R[["gene = its highest probe"]] <- score(qn(mx))
R[["probes quantile-normalized before the mapping"]] <- score(probes_to_genes(qn(m), data.frame(probe = names(sym)[one], symbol = sym[one])))

T <- do.call(cbind, R)
cat("-log10 univariate Cox p of the paper's 15 pathways on Miller\n")
for (j in seq_len(ncol(T))) cat(sprintf("[%d] %s\n", j, colnames(T)[j]))
colnames(T) <- sprintf("[%d]", seq_len(ncol(T))); print(round(T, 2))
cat("\nsummary against the paper's values [1]:\n")
for (j in 2:ncol(T)) cat(sprintf("%-5s pathways with p < 0.05: %2d of 15; within one order of magnitude of the printed p: %2d; Spearman correlation %.2f; sum of gaps %.1f\n",
  colnames(T)[j], sum(T[, j] > -log10(0.05), na.rm = TRUE), sum(abs(T[, j] - T[, 1]) <= 1, na.rm = TRUE),
  cor(T[, 1], T[, j], method = "spearman", use = "pair"), sum(abs(T[, j] - T[, 1]), na.rm = TRUE)))
