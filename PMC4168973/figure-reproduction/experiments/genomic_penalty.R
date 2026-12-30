# Table 2, genomic model: does another penalty give the paper's 15 pathways and its Fig. 4 values?
#   Rscript genomic_penalty.R DATA_DIR OUTPUT_DIR > genomic_penalty.txt
# (DATA_DIR: output of prepare_data.R; OUTPUT_DIR: the pipeline's output/, for pds/ and models/lambdas.json)
suppressMessages({library(pdscox); library(survival); library(penalized); library(jsonlite)})
a <- commandArgs(TRUE); dd <- a[1]; O <- a[2]
L <- fromJSON(file.path(O, "models/lambdas.json"))
cat("medians of the 250 cross-validated penalties:", paste(sapply(names(L)[!grepl("^S1", names(L))], function(n) sprintf("%s %.2f", n, median(L[[n]]))), collapse = "; "), "\n")
sets <- c("miller", "pawitan", "ivshina", "desmedt")
D <- lapply(setNames(sets, sets), function(s) { d <- readRDS(file.path(dd, paste0(s, ".rds"))); d$clin$time[is.na(d$clin$time)] <- 0; d })
P <- lapply(setNames(sets, sets), function(s) { t <- read.csv(file.path(O, "pds", paste0(s, ".csv")), check.names = FALSE); m <- as.matrix(t[, -(1:2)]); rownames(m) <- t$pathway; t(m) })
paper15 <- c("KEGG_MELANOGENESIS","BIOCARTA_SRCRPTP_PATHWAY","BIOCARTA_AKAP13_PATHWAY","BIOCARTA_RARRXR_PATHWAY","BIOCARTA_VIP_PATHWAY","KEGG_FATTY_ACID_METABOLISM","BIOCARTA_G1_PATHWAY","KEGG_LINOLEIC_ACID_METABOLISM","KEGG_LYSOSOME","BIOCARTA_P53_PATHWAY","BIOCARTA_PYK2_PATHWAY","BIOCARTA_GABA_PATHWAY","BIOCARTA_FEEDER_PATHWAY","BIOCARTA_RNA_PATHWAY","BIOCARTA_IL5_PATHWAY")
cl <- D$miller$clin
cat("paper: 15 pathways; Miller p 6.25e-12 AUC 0.80; Pawitan 3.91e-5, 0.73; Ivshina 1.52e-4, 0.67; Desmedt 3.73e-4, 0.65\n")
for (lam in c(median(L$genomic), 4, 3, 2, 1.5, 1)) {
  f <- suppressWarnings(penalized(Surv(cl$time, cl$event), penalized = P$miller, lambda1 = lam, trace = FALSE))
  b <- coefficients(f, "penalized"); b <- b[b != 0]
  pi <- prognostic_index(b, P$miller); cut <- share_cutoff(pi, .25)
  r <- sapply(sets, function(s) { e <- evaluate_model(prognostic_index(b, P[[s]]), D[[s]]$clin$time, D[[s]]$clin$event, cut); sprintf("%s p %.2g AUC %.3f", s, e$p, e$auc) })
  cat(sprintf("penalty %.2f: %d pathways (%d of the paper's 15); %s\n", lam, length(b), sum(names(b) %in% paper15), paste(r, collapse = "; ")))
}
