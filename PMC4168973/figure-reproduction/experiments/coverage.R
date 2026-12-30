# The gene coverage sentence of the Discussion: "over 4500 genes were enlisted in the pathways, and
# among them over 3200 genes are probably expressed (averaged log 2 expression intensities >7) ...
# the raw U133A array has results of over 14,000 genes within which over 10,000 genes are probably
# expressed". Which reading of the data gives these counts?
#   Rscript coverage.R DOWNLOADS DATA_DIR      (the pipeline's downloads and prepared data)
suppressMessages(library(pdscox))
a <- commandArgs(TRUE); dl <- a[1]; dd <- a[2]
G <- readRDS(file.path(dd, "genesets.rds")); pg <- unique(unlist(G))
cat("genes in the 403 sets:", length(pg), "\n\n")
cat("1. Scale of the values (series matrix as downloaded; gene = geometric mean of its probes)\n")
for (s in c("miller", "pawitan", "ivshina", "desmedt")) {
  x <- readRDS(file.path(dd, paste0(s, ".rds")))$expr
  cat(sprintf("  %-8s mean of all values %.3f, median %.3f, largest %.2f   (ln 500 = %.3f, log2 500 = %.3f)\n",
              s, mean(x), median(x), max(x), log(500), log2(500)))
}
cat("  The three Uppsala/Stockholm sets have the mean of a natural log of MAS5 signals scaled to 500;\n",
    " GSE7390 (Desmedt) is on a log2 scale.\n\n")
count <- function(m, label) {
  on <- intersect(pg, names(m))
  cat(sprintf("  %-58s genes %5d, mean > 7: %5d; in the sets %4d, mean > 7: %4d\n", label, length(m), sum(m > 7), length(on), sum(m[on] > 7)))
}
cat("2. Counts with mean > 7 (the paper: over 14,000 genes, over 10,000 expressed; over 3200 of the pathway genes)\n")
for (s in c("miller", "pawitan", "ivshina", "desmedt")) {
  x <- readRDS(file.path(dd, paste0(s, ".rds")))$expr; m <- rowMeans(x)
  count(m, paste(s, "values as downloaded"))
  if (s != "desmedt") count(m / log(2), paste(s, "values as log2 (divided by ln 2)"))
}
cat("\n3. Other readings on Miller (GSE3494), values as downloaded and as log2\n")
m <- read_series_matrix(file.path(dl, "GSE3494-GPL96_series_matrix.txt.gz"))$expr
lines <- readLines(file.path(dl, "GPL96.annot.gz")); b <- grep("^!platform_table_begin", lines); e <- grep("^!platform_table_end", lines)
tab <- read.delim(text = lines[(b + 1):(e - 1)], check.names = FALSE, stringsAsFactors = FALSE, quote = "")
sym <- setNames(tab[["Gene symbol"]], tab[["ID"]])[rownames(m)]
pm <- rowMeans(m, na.rm = TRUE)
cat(sprintf("  probes %d; with a symbol %d; symbols, probes of one gene only %d; symbols, every gene of a multi-gene probe %d\n",
            length(pm), sum(sym != ""), length(unique(sym[sym != "" & !grepl("///", sym)])),
            length(unique(unlist(strsplit(sym[sym != ""], " /// "))))))
for (sc in c(1, 1 / log(2))) {
  lab <- if (sc == 1) "as downloaded" else "as log2"
  cat(sprintf("  probes with mean > 7, %s: %d of %d\n", lab, sum(pm * sc > 7), length(pm)))
  one <- sym != "" & !grepl("///", sym)
  count(tapply(pm[one] * sc, sym[one], max), paste("gene = its highest probe,", lab))
  long <- do.call(rbind, lapply(which(sym != ""), function(i) data.frame(g = strsplit(sym[i], " /// ")[[1]], v = pm[i] * sc)))
  count(tapply(long$v, long$g, mean), paste("multi-gene probes kept, mean of probes,", lab))
}
cat("\n4. The cutoff on the values as downloaded that leaves 10,000 genes: ")
x <- rowMeans(readRDS(file.path(dd, "miller.rds"))$expr); cat(sprintf("%.3f (7 log2 units = %.3f natural-log units)\n", sort(x, decreasing = TRUE)[10000], 7 * log(2)))
