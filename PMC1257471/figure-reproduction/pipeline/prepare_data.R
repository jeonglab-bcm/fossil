#!/usr/bin/env Rscript
# Prepare the expression matrices as the paper describes them.
#   prepare_data.R DOWNLOADS OUTDIR
# Writes OUTDIR/<name>.rds (x: samples x genes, y: 0/1, genes: labels, ids) and OUTDIR/datasets.json.
suppressPackageStartupMessages(library(corscor))
args <- commandArgs(trailingOnly = TRUE)
dl <- args[1]; out <- args[2]
here <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))))
dir.create(out, showWarnings = FALSE, recursive = TRUE)
info <- list()

symbol_table <- function(file) {
  t <- read.delim(file.path(here, "annotation", file), colClasses = "character", quote = "")
  n <- tapply(t$symbol, t$id, function(s) length(unique(s)))
  t <- t[t$id %in% names(n)[n == 1], ]        # only ids that map to one gene symbol
  setNames(t$symbol, t$id)
}

## Colon (Alon et al. 1999): 2,000 genes x 62 tissues; log10, then each array to mean 0 and variance 1.
raw <- readChar(file.path(dl, "I2000.html"), file.size(file.path(dl, "I2000.html")), useBytes = TRUE)
v <- suppressWarnings(as.numeric(strsplit(gsub("<[^>]*>", " ", raw), "[[:space:]]+")[[1]]))
v <- v[!is.na(v)]
stopifnot(length(v) == 2000 * 62)
I <- matrix(v, nrow = 2000, byrow = TRUE)                       # genes x tissues
tis <- as.numeric(grep("^-?[0-9]+$", trimws(readLines(file.path(dl, "tissues.html"), warn = FALSE)), value = TRUE))
stopifnot(length(tis) == 62)
y <- as.integer(tis < 0)                                        # negative sign: tumour
nm <- readLines(file.path(dl, "names.html"), warn = FALSE, encoding = "latin1")
nm <- nm[grepl("\t", nm, useBytes = TRUE)]
stopifnot(length(nm) == 2000)
f <- strsplit(nm, "\t", useBytes = TRUE)
acc <- trimws(vapply(f, function(z) if (length(z) > 1) z[2] else z[1], ""))
acc[acc == ""] <- trimws(vapply(f, `[`, "", 1))[acc == ""]
sym <- symbol_table("alon_accession_symbols.tsv")
lab <- ifelse(is.na(sym[acc]), acc, sym[acc])
x <- standardize_arrays(t(log10(I)))
colnames(x) <- lab
saveRDS(list(x = x, y = y, genes = lab, ids = acc, class_names = c("normal", "tumour")), file.path(out, "colon.rds"))
info$colon <- list(samples = nrow(x), genes = ncol(x), class0 = sum(y == 0), class1 = sum(y == 1),
                   preparation = "log10, each array to mean 0 and variance 1 across genes")
dett <- file.path(dl, "colon.rda")
if (file.exists(dett)) {                                        # the first author's own prepared file, for a check
  e <- new.env(); load(dett, envir = e)
  cx <- e$colon.x; cy <- e$colon.y
  cx <- unname(as.matrix(cx))
  # his file has the tissues in another order: pair each of our arrays with the nearest of his
  m <- vapply(seq_len(nrow(x)), function(i) which.min(colSums((t(cx) - x[i, ])^2)), 1L)
  info$colon$dettling_file <- list(dims = dim(cx), arrays_paired_one_to_one = length(unique(m)) == nrow(x),
                                   classes_equal = all(cy[m] == y),
                                   max_abs_difference = max(abs(cx[m, ] - unname(x))))
}

## BRCA1 (Hedenfalk et al. 2001): 3,226 clones x 22 tumours, ratios as released (two decimals).
e <- new.env(); load(gzfile(file.path(dl, "hedenfalk.rda.gz")), envir = e)
R <- round(exp(e$hedenfalk), 2)                                 # the file holds log ratios; the release has 2 decimals
stopifnot(max(abs(log(R) - e$hedenfalk)) < 1e-9, dim(R) == c(22, 3226))
d <- trimws(e$hedenfalk.genedescription); id <- as.character(e$hedenfalk.imagecloneid)
ys <- as.integer(as.character(e$hedenfalk.mutation) == "BRCA1")
sym <- symbol_table("hedenfalk_clone_symbols.tsv")
unnamed <- d %in% c("ESTs", "EST", "")
group_key <- function(rule) switch(rule,
  # clones the release names are averaged by name; clones it leaves unnamed, by gene symbol when they have one
  paper = ifelse(unnamed, ifelse(is.na(sym[id]), paste0("IMAGE:", id), paste0("symbol:", sym[id])), d),
  by_name = ifelse(unnamed, paste0("IMAGE:", id), d),
  by_clone = paste0("IMAGE:", id),
  none = paste0("row", seq_along(d)))
average <- function(key) {
  g <- match(key, unique(key))
  m <- vapply(seq_len(max(g)), function(k) { w <- which(g == k); if (length(w) == 1) R[, w] else rowMeans(R[, w, drop = FALSE]) }, numeric(22))
  # 12 significant digits: averages of two-decimal ratios that are equal on paper stay equal (ties in the ranks)
  list(x = signif(m, 12), first = match(seq_len(max(g)), g))
}
variants <- list()
for (rule in c("paper", "by_name", "by_clone", "none")) {
  a <- average(group_key(rule))
  labs <- ifelse(is.na(sym[id[a$first]]), paste0("IMAGE:", id[a$first]), sym[id[a$first]])
  xb <- a$x; colnames(xb) <- labs
  obj <- list(x = xb, y = ys, genes = labs, ids = id[a$first], class_names = c("no BRCA1 mutation", "BRCA1 mutation"))
  variants[[rule]] <- ncol(xb)
  saveRDS(obj, file.path(out, if (rule == "paper") "brca1.rds" else paste0("brca1_", rule, ".rds")))
}
info$brca1 <- list(samples = 22, genes = variants$paper, class0 = sum(ys == 0), class1 = sum(ys == 1), clones = 3226,
                   preparation = "released ratios; clones averaged by name, unnamed clones by gene symbol; 12 significant digits",
                   genes_by_rule = variants)

## Leukemia (Golub et al. 1999) as the first author distributed it: 72 x 3,571.
lf <- file.path(dl, "leukemia.rda")
if (file.exists(lf)) {
  e <- new.env(); load(lf, envir = e)
  xl <- unname(as.matrix(e$lx.original)); yl <- as.integer(e$ly.original)
  colnames(xl) <- as.character(seq_len(ncol(xl)))
  saveRDS(list(x = xl, y = yl, genes = colnames(xl), ids = colnames(xl), class_names = c("ALL", "AML")), file.path(out, "golub.rds"))
  info$golub <- list(samples = nrow(xl), genes = ncol(xl), class0 = sum(yl == 0), class1 = sum(yl == 1),
                     preparation = "the first author's own prepared file (leukemia.rda), unchanged")
}

q <- function(v) if (is.character(v)) paste0('"', v, '"') else if (is.logical(v)) tolower(as.character(v)) else format(v, digits = 15)
js <- function(l, ind = "") {
  if (!is.list(l)) return(if (length(l) == 1) q(l) else paste0("[", paste(vapply(l, q, ""), collapse = ", "), "]"))
  paste0("{\n", paste0(ind, " \"", names(l), "\": ", vapply(l, js, "", ind = paste0(ind, " ")), collapse = ",\n"), "\n", ind, "}")
}
writeLines(js(info), file.path(out, "datasets.json"))
cat(readLines(file.path(out, "datasets.json")), sep = "\n")
