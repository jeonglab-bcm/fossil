# The models of Huang et al. 2014: the pathway-based genomic model (Table 2, Figs 3 and 4), the
# clinical and combined models (Table 2, Fig. 6), the per-set gene- and pathway-based models
# (Fig. 5), leave-one-out evaluations (Figs S2 and S4), pathway subsampling (Fig. S1) and NKI70
# (Fig. S3).
#   Rscript models.R DATA_DIR PDS_DIR OUT_DIR CORES MODE [COMMITTED_DIR] [NKI70_RDA]
# MODE full: every cross-validation run is computed (about 3 hours on 4 cores).
# MODE check: the penalties of the committed runs (COMMITTED_DIR/models/lambdas.json) are used, and
#   the first CHECK_RUNS runs of each model are recomputed and must equal them.
# Penalty of a model: the median of its runs' optimal penalties, rounded to an integer (PEN_DIGITS;
# Table 2's clinical coefficients come back to six decimals at a penalty of exactly 8). The other
# integers that rule can give under another draw of folds (the rounded medians of 200 bootstrap
# resamples of the runs) are refitted too, and the range of every compared value over them is its
# noise band (models.json "noise").
suppressPackageStartupMessages({library(pdscox); library(survival); library(jsonlite)})
invisible(Sys.setlocale("LC_COLLATE", "C"))  # group order ("LN+" before "LN-") must not depend on the locale
a <- commandArgs(TRUE)
dd <- a[1]; pd <- a[2]; out <- a[3]; cores <- as.integer(a[4]); mode <- a[5]
committed <- if (length(a) >= 6) a[6] else NA
nki_rda <- if (length(a) >= 7) a[7] else NA
RUNS <- 250; S1_RUNS <- 25; S1_REPS <- 18; CHECK_RUNS <- 2; PEN_DIGITS <- 0; BOOT <- 200
dir.create(file.path(out, "curves"), recursive = TRUE, showWarnings = FALSE)
dir.create(file.path(out, "models"), recursive = TRUE, showWarnings = FALSE)

sets <- c("miller", "pawitan", "ivshina", "desmedt")
D <- lapply(setNames(sets, sets), function(s) readRDS(file.path(dd, paste0(s, ".rds"))))
for (s in sets) {
  cl <- D[[s]]$clin
  # Two Miller patients have a relapse status but no time; the paper counts their time as 0.
  cl$time[is.na(cl$time)] <- 0
  if (!is.null(cl$p53)) cl$p53[is.na(cl$p53)] <- 0
  D[[s]]$clin <- cl
}
read_pds <- function(s) {
  t <- read.csv(file.path(pd, paste0(s, ".csv")), check.names = FALSE)
  m <- as.matrix(t[, -(1:2)]); rownames(m) <- t$pathway
  t(m)
}
P <- lapply(setNames(sets, sets), read_pds)
common <- Reduce(intersect, lapply(P, colnames))
genes_all <- rownames(D$miller$expr)

committed_lambdas <- if (mode == "check") fromJSON(file.path(committed, "models", "lambdas.json")) else list()
lambda_log <- list(); check_log <- list()
fit <- function(name, x, time, event, runs = RUNS, seed = 1) {
  if (mode == "check" && !is.null(committed_lambdas[[name]])) {
    lam <- committed_lambdas[[name]]
    # Of the 72 subsampling models (Fig. S1), the first of each fraction is checked.
    if (!grepl("^S1_", name) || grepl("_01$", name)) {
      k <- seq_len(min(CHECK_RUNS, length(lam)))
      re <- cv_lambdas(x, time, event, runs = length(lam), seed = seed, which = k, cores = cores)
      check_log[[name]] <<- list(runs = length(k), equal = isTRUE(all.equal(re, lam[k], tolerance = 1e-8)))
    }
  } else {
    # Optional cache (environment variable LAMBDA_CACHE): a model's runs are saved once computed,
    # so an interrupted full run resumes; the runs are seeded, so the cache does not change them.
    cache <- Sys.getenv("LAMBDA_CACHE")
    cf <- if (nzchar(cache)) file.path(cache, paste0(name, ".rds"))
    if (!is.null(cf) && file.exists(cf)) {
      lam <- readRDS(cf)
    } else {
      lam <- cv_lambdas(x, time, event, runs = runs, seed = seed, cores = cores)
      if (!is.null(cf)) { dir.create(cache, showWarnings = FALSE, recursive = TRUE); saveRDS(lam, cf) }
    }
  }
  lambda_log[[name]] <<- lam
  m <- cox_lasso(x, time, event, lambdas = lam, digits = PEN_DIGITS)
  # the penalties the rule gives for other draws of the runs: rounded medians of bootstrap resamples
  # (the random stream of the rest of the script is left as it was)
  alt <- local({
    old <- if (exists(".Random.seed", envir = globalenv())) get(".Random.seed", envir = globalenv())
    on.exit(if (!is.null(old)) assign(".Random.seed", old, envir = globalenv()))
    set.seed(20140929)
    sort(unique(round(vapply(seq_len(BOOT), function(i) stats::median(sample(lam, replace = TRUE)), 0), PEN_DIGITS)))
  })
  m$alternatives <- union(m$lambda, alt)
  if (!grepl("^S1_", name))
    penalty_log[[name]] <<- list(median = stats::median(lam), mean = mean(lam), used = m$lambda,
                                 range = range(lam), alternatives = sort(m$alternatives))
  m
}
# The same model at another penalty
fit_at <- function(x, time, event, penalty) cox_lasso(x, time, event, lambdas = penalty)
# Collect a compared value over a model's alternative penalties: noise[[key]] is the vector of values
noise <- list(); penalty_log <- list()
add_noise <- function(key, value) noise[[key]] <<- c(noise[[key]], if (is.null(value) || is.na(value)) NA_real_ else value)
ev <- function(pi, cl, cutoff) {
  e <- evaluate_model(pi, cl$time, cl$event, cutoff)
  list(p = e$p, auc = e$auc, n_high = e$n_high, group = e$group, roc = e$roc)
}
km_out <- function(e, cl, file) {
  f <- survfit(Surv(cl$time, cl$event) ~ e$group)
  # one group only (a model that keeps no feature gives every patient the same index): no strata
  st <- if (is.null(f$strata)) rep(as.character(e$group[1]), length(f$time)) else
    rep(sub("^[^=]*=", "", names(f$strata)), f$strata)
  write.csv(data.frame(group = st, time = f$time, surv = f$surv, n_censor = f$n.censor, n_event = f$n.event),
            file.path(out, "curves", file), row.names = FALSE)
}
roc_out <- function(e, file) write.csv(e$roc, file.path(out, "curves", file), row.names = FALSE)
summ <- function(e) list(p = e$p, auc = e$auc, n_high = e$n_high)
res <- list()

## Genomic model (Table 2, Figs 3 and 4): Miller PDS, unstandardized (0 to 1)
cl <- D$miller$clin
xg <- P$miller[, common]
gm <- fit("genomic", xg, cl$time, cl$event)
pi_tr <- prognostic_index(gm$coefficients, xg)
cut_g <- share_cutoff(pi_tr, 0.25)
uni <- univariate_cox(xg[, names(gm$coefficients), drop = FALSE], cl$time, cl$event)
res$genomic <- list(lambda = gm$lambda, coefficients = as.list(gm$coefficients), cutoff = cut_g,
                    hr = as.list(setNames(exp(gm$coefficients), names(gm$coefficients))),
                    univariate_p = as.list(setNames(uni$p, uni$feature)), sets = list())
for (s in sets) {
  e <- ev(prognostic_index(gm$coefficients, P[[s]][, common]), D[[s]]$clin, cut_g)
  res$genomic$sets[[s]] <- summ(e)
  km_out(e, D[[s]]$clin, sprintf("fig4_%s.csv", s)); roc_out(e, sprintf("fig4E_%s.csv", s))
}
# The paper's 15 pathways and coefficients (Table 2)
paper_coef <- c(KEGG_MELANOGENESIS = 1.075908, BIOCARTA_SRCRPTP_PATHWAY = 0.914698,
  BIOCARTA_AKAP13_PATHWAY = 0.828364, BIOCARTA_RARRXR_PATHWAY = 0.670795, BIOCARTA_VIP_PATHWAY = 0.635108,
  KEGG_FATTY_ACID_METABOLISM = 0.520653, BIOCARTA_G1_PATHWAY = 0.520446,
  KEGG_LINOLEIC_ACID_METABOLISM = 0.368615, KEGG_LYSOSOME = 0.300587, BIOCARTA_P53_PATHWAY = 0.239062,
  BIOCARTA_PYK2_PATHWAY = 0.158405, BIOCARTA_GABA_PATHWAY = 0.139229, BIOCARTA_FEEDER_PATHWAY = 0.110334,
  BIOCARTA_RNA_PATHWAY = 0.037978, BIOCARTA_IL5_PATHWAY = 0.012039)
# Sensitivity to the rounding of the penalty (never agreement): the same model at the unrounded median
res$genomic$unrounded_penalty <- local({
  m <- fit_at(xg, cl$time, cl$event, stats::median(lambda_log$genomic))
  pa <- prognostic_index(m$coefficients, xg); ca <- share_cutoff(pa, 0.25)
  list(lambda = m$lambda, n_pathways = length(m$coefficients),
       paper_pathways = sum(names(m$coefficients) %in% names(paper_coef)),
       sets = lapply(setNames(sets, sets), function(s) summ(ev(prognostic_index(m$coefficients, P[[s]][, common]), D[[s]]$clin, ca))))
})
res$genomic$paper_pathways <- sum(names(gm$coefficients) %in% names(paper_coef))
res$genomic$n_pathways <- length(gm$coefficients)
gm_alt <- lapply(gm$alternatives, function(l) if (l == gm$lambda) gm else fit_at(xg, cl$time, cl$event, l))
for (m in gm_alt) {
  pa <- prognostic_index(m$coefficients, xg); ca <- share_cutoff(pa, 0.25)
  aucs <- c()
  for (s in sets) {
    e <- ev(prognostic_index(m$coefficients, P[[s]][, common]), D[[s]]$clin, ca)
    add_noise(sprintf("genomic.%s.p", s), e$p); add_noise(sprintf("genomic.%s.auc", s), e$auc)
    aucs[s] <- e$auc
  }
  add_noise("genomic.mean_test_auc", mean(aucs[c("pawitan", "ivshina", "desmedt")]))
  add_noise("genomic.n_pathways", length(m$coefficients))
}
# Sensitivity variant (never agreement): the paper's 15 pathways and coefficients on our PDS
pc <- paper_coef[names(paper_coef) %in% common]
pi_pp <- prognostic_index(pc, xg); cut_pp <- share_cutoff(pi_pp, 0.25)
res$variant_paper_coefficients <- list(pathways_present = length(pc),
  univariate_p = as.list(setNames(univariate_cox(xg[, names(pc)], cl$time, cl$event)$p, names(pc))),
  sets = lapply(setNames(sets, sets), function(s) summ(ev(prognostic_index(pc, P[[s]][, common]), D[[s]]$clin, cut_pp))))

## Fig. 3: the paper's 15 pathways (Table 2) on our Miller PDS; two clusters; median-PDS correlation
f3 <- t(P$miller[, names(pc)])
g3 <- two_clusters(f3)
pam <- read.csv(file.path(dd, "pam50_genes.csv"))$symbol
pam_in <- intersect(pam, genes_all)
g1 <- two_clusters(D$miller$expr[pam_in, ])
pam_x <- D$miller$expr[pam_in, ]
pam_z <- t(scale(t(pam_x)))
cm50 <- function(m, f = median, method = "pearson") cor(apply(m, 2, f), cl$event, method = method)
res$fig3 <- list(chisq_pds_groups = chisq.test(table(g3, cl$event))$p.value,
                 cor_median_pds = cor(apply(f3, 2, median), cl$event),
                 cor_median_pam50 = cor(apply(pam_x, 2, median), cl$event),
                 # variants of the two correlations (hypothesis tests for fig3.values, never agreement)
                 variants = list(
                   pam50_genes = length(pam_in), pam50_missing = setdiff(pam, genes_all),
                   pam50_spearman = cm50(pam_x, method = "spearman"), pam50_mean = cm50(pam_x, mean),
                   pam50_median_of_standardized_genes = cm50(pam_z), pam50_mean_of_standardized_genes = cm50(pam_z, mean),
                   pam50_kendall = cm50(pam_x, method = "kendall"),
                   pam50_squared = cm50(pam_x)^2,
                   pds_spearman = cor(apply(f3, 2, median), cl$event, method = "spearman"),
                   pds_mean = cor(apply(f3, 2, mean), cl$event),
                   pds_squared = cor(apply(f3, 2, median), cl$event)^2,
                   pds_orientation_free = cor(apply(abs(f3 - 0.5), 2, median), cl$event),
                   # the clustering under other linkages and distances (experiments/fig3_clusters.R)
                   chisq_pds_groups_ward = chisq.test(table(cutree(hclust(dist(t(f3)), "ward.D2"), 2), cl$event))$p.value,
                   chisq_pds_groups_average = chisq.test(table(cutree(hclust(dist(t(f3)), "average"), 2), cl$event))$p.value))
# Three of the nine PAM50 genes that are not on our gene list are there under their current symbols
pam_alias <- c(CDCA1 = "NUF2", KNTC2 = "NDC80", ORC6L = "ORC6")
pam_more <- unique(c(pam_in, intersect(unname(pam_alias), genes_all)))
pam_y <- D$miller$expr[pam_more, ]
res$fig3$variants$pam50_with_current_symbols <- list(
  genes = length(pam_more), cor_median = cm50(pam_y),
  chisq_groups = suppressWarnings(chisq.test(table(two_clusters(pam_y), cl$event))$p.value))
res$fig1a <- list(pam50_genes_on_array = length(pam_in), chisq_pam50_groups = chisq.test(table(g1, cl$event))$p.value)
ours3 <- t(P$miller[, names(gm$coefficients), drop = FALSE])
if (nrow(ours3) >= 2) {
  g3o <- two_clusters(ours3)
  res$fig3_our_pathways <- list(chisq_pds_groups = chisq.test(table(g3o, cl$event))$p.value,
                                cor_median_pds = cor(apply(ours3, 2, median), cl$event))
}

## Clinical and combined models (Table 2, Fig. 6). Each set is standardized on its own.
## Patients with a missing clinical feature are left out (222 of Miller's 236 remain): on these
## complete cases, at a penalty of 8, Table 2's four clinical coefficients come back to all six
## printed decimals; with missing values filled by the median they do not at any penalty
## (experiments/clinical_penalty.txt).
clin_feats <- c("er", "pgr", "p53", "grade", "node", "size_mm", "age")
ccm <- complete.cases(cl[, clin_feats])
clc <- cl[ccm, ]
xc <- clinical_matrix(clc, clin_feats)
cm <- fit("clinical", xc, clc$time, clc$event)
cut_c <- share_cutoff(prognostic_index(cm$coefficients, xc), 0.25)
xb <- cbind(standardize(xg[ccm, ]), xc)
bm <- fit("combined", xb, clc$time, clc$event)
cut_b <- share_cutoff(prognostic_index(bm$coefficients, xb), 0.25)
iv <- D$ivshina$clin
iv_feats <- intersect(clin_feats, colnames(iv))
cci <- complete.cases(iv[, iv_feats])
ivc <- iv[cci, ]
xall_iv <- clinical_matrix(ivc, iv_feats)
xb_iv <- cbind(standardize(P$ivshina[cci, common]), xall_iv)
# a model that uses a feature Ivshina does not have (PgR) cannot be applied to it
on_iv <- function(m, x) if (all(names(m$coefficients) %in% colnames(x))) prognostic_index(m$coefficients, x)
miss_c <- setdiff(names(cm$coefficients), colnames(xall_iv)); miss_b <- setdiff(names(bm$coefficients), colnames(xb_iv))
pi_c_iv <- on_iv(cm, xall_iv); pi_b_iv <- on_iv(bm, xb_iv)
e_list <- list(
  genomic_miller = ev(pi_tr, cl, cut_g),
  genomic_ivshina = ev(prognostic_index(gm$coefficients, P$ivshina[, common]), iv, cut_g),
  combined_miller = ev(prognostic_index(bm$coefficients, xb), clc, cut_b),
  combined_ivshina = if (!is.null(pi_b_iv)) ev(pi_b_iv, ivc, cut_b),
  clinical_miller = ev(prognostic_index(cm$coefficients, xc), clc, cut_c),
  clinical_ivshina = if (!is.null(pi_c_iv)) ev(pi_c_iv, ivc, cut_c))
clin_of <- list(genomic_miller = cl, genomic_ivshina = iv, combined_miller = clc, combined_ivshina = ivc,
                clinical_miller = clc, clinical_ivshina = ivc)
for (k in names(e_list)) if (!is.null(e_list[[k]])) {
  km_out(e_list[[k]], clin_of[[k]], sprintf("fig6_%s.csv", k)); roc_out(e_list[[k]], sprintf("fig6G_%s.csv", k))
}
res$clinical <- list(lambda = cm$lambda, coefficients = as.list(cm$coefficients),
                     hr = as.list(exp(cm$coefficients)), missing_in_ivshina = miss_c,
                     patients = nrow(clc), patients_ivshina = nrow(ivc),
                     missing_by_feature = as.list(colSums(is.na(cl[, clin_feats]))))
res$combined <- list(lambda = bm$lambda, coefficients = as.list(bm$coefficients),
                     hr = as.list(exp(bm$coefficients)), missing_in_ivshina = miss_b,
                     genomic_pathways_kept = sum(names(gm$coefficients) %in% names(bm$coefficients)),
                     genomic_pathways = length(gm$coefficients),
                     clinical_selected = intersect(clin_feats, names(bm$coefficients)), patients = nrow(clc))
res$fig6 <- lapply(Filter(Negate(is.null), e_list), summ)
# noise: the clinical and combined models at their alternative penalties
for (l in cm$alternatives) {
  m <- if (l == cm$lambda) cm else fit_at(xc, clc$time, clc$event, l)
  for (f in c("node", "size_mm", "grade", "p53")) add_noise(paste0("clinical.coef.", f), unname(m$coefficients[f]))
  pm <- prognostic_index(m$coefficients, xc); cc_ <- share_cutoff(pm, 0.25)
  e <- ev(pm, clc, cc_); add_noise("clinical.miller.p", e$p); add_noise("clinical.miller.auc", e$auc)
  pv <- on_iv(m, xall_iv)
  if (!is.null(pv)) { e <- ev(pv, ivc, cc_); add_noise("clinical.ivshina.p", e$p); add_noise("clinical.ivshina.auc", e$auc) }
}
for (l in bm$alternatives) {
  m <- if (l == bm$lambda) bm else fit_at(xb, clc$time, clc$event, l)
  pm <- prognostic_index(m$coefficients, xb); cb_ <- share_cutoff(pm, 0.25)
  e <- ev(pm, clc, cb_); add_noise("combined.miller.p", e$p); add_noise("combined.miller.auc", e$auc)
  pv <- on_iv(m, xb_iv)
  if (!is.null(pv)) { e <- ev(pv, ivc, cb_); add_noise("combined.ivshina.p", e$p); add_noise("combined.ivshina.auc", e$auc) }
}
# Hypothesis tests for table2.clinical and fig6.values (never agreement): the earlier input (all
# 236 patients, missing values filled with the median) and the unrounded penalty
xc_fill <- clinical_matrix(cl, clin_feats)
tab_c <- function(m) as.list(m$coefficients[c("node", "size_mm", "grade", "p53")])
res$clinical$variants <- list(
  unrounded_penalty = c(list(lambda = stats::median(lambda_log$clinical)),
                        tab_c(fit_at(xc, clc$time, clc$event, stats::median(lambda_log$clinical)))),
  penalty_7_99 = tab_c(fit_at(xc, clc$time, clc$event, 7.99)),
  penalty_8_01 = tab_c(fit_at(xc, clc$time, clc$event, 8.01)),
  runs_by_rounded_penalty = as.list(table(round(lambda_log$clinical))),
  mean_penalty = mean(lambda_log$clinical),
  all_patients_median_fill_penalty_8 = tab_c(fit_at(xc_fill, cl$time, cl$event, 8)),
  miller_p_by_number_of_higher_risk = local({
    pm <- prognostic_index(cm$coefficients, xc); o <- order(-pm)
    setNames(lapply(50:62, function(n) { g <- rep("lower", length(pm)); g[o[seq_len(n)]] <- "higher"
      logrank_p(clc$time, clc$event, g) }), 50:62) }),
  miller_all_patients_median_fill = summ(local({ pm <- prognostic_index(cm$coefficients, xc_fill)
    ev(pm, cl, share_cutoff(pm, 0.25)) })),
  ivshina_all_patients_median_fill = if (!is.null(pi_c_iv)) summ(local({
    xi <- clinical_matrix(iv, iv_feats); ev(prognostic_index(cm$coefficients, xi), iv, cut_c) })),
  ivshina_own_3rd_quartile = if (!is.null(pi_c_iv)) summ(ev(pi_c_iv, ivc, share_cutoff(pi_c_iv, 0.25))),
  ivshina_without_miller_tumours = if (!is.null(pi_c_iv)) local({
    k <- !(ivc$tumour %in% cl$tumour); c(list(patients = sum(k)), summ(ev(pi_c_iv[k], ivc[k, ], cut_c))) }))

## Fig. 5: gene- and pathway-based models trained on each set, cutoff at the set's relapse share
pi5 <- list()
for (s in sets) {
  c5 <- D[[s]]$clin; share <- mean(c5$event == 1)
  xp <- P[[s]][, common]
  pm <- if (s == "miller") gm else fit(paste0("pathway_", s), xp, c5$time, c5$event)
  xgn <- t(D[[s]]$expr)
  gn <- fit(paste0("gene_", s), xgn, c5$time, c5$event)
  pip <- prognostic_index(pm$coefficients, xp); pig <- prognostic_index(gn$coefficients, xgn)
  ep <- ev(pip, c5, share_cutoff(pip, share)); eg <- ev(pig, c5, share_cutoff(pig, share))
  km_out(ep, c5, sprintf("fig5_%s_pathway.csv", s)); km_out(eg, c5, sprintf("fig5_%s_gene.csv", s))
  roc_out(ep, sprintf("fig5I_%s_pathway.csv", s)); roc_out(eg, sprintf("fig5I_%s_gene.csv", s))
  res$fig5[[s]] <- list(pathway = c(summ(ep), n_features = length(pm$coefficients)),
                        gene = c(summ(eg), n_features = length(gn$coefficients)))
  pi5[[s]] <- list(pathway = pip, gene = pig)
  for (mm in list(list("pathway", pm, xp), list("gene", gn, xgn))) for (l in mm[[2]]$alternatives) {
    m <- if (l == mm[[2]]$lambda) mm[[2]] else fit_at(mm[[3]], c5$time, c5$event, l)
    pa <- prognostic_index(m$coefficients, mm[[3]]); e <- ev(pa, c5, share_cutoff(pa, share))
    add_noise(sprintf("fig5.%s_%s.p", s, mm[[1]]), e$p); add_noise(sprintf("fig5.%s_%s.auc", s, mm[[1]]), e$auc)
  }
}

## Figs S2 and S4: leave one out, no refit
loo <- list()
for (s in sets) for (m in c("pathway", "gene")) {
  c5 <- D[[s]]$clin
  loo[[paste("S2", s, m, sep = "_")]] <- loo_evaluate(pi5[[s]][[m]], c5$time, c5$event)
}
# each prognostic index with the patients it is defined for (the clinical and combined models: the
# complete cases)
pis4 <- list(miller = list(pathway = list(pi_tr, cl), combined = list(prognostic_index(bm$coefficients, xb), clc),
                           clinic = list(prognostic_index(cm$coefficients, xc), clc)))
if (!is.null(pi_b_iv) && !is.null(pi_c_iv))
  pis4$ivshina <- list(pathway = list(prognostic_index(gm$coefficients, P$ivshina[, common]), iv),
                       combined = list(pi_b_iv, ivc), clinic = list(pi_c_iv, ivc))
for (s in names(pis4)) for (m in names(pis4[[s]]))
  loo[[paste("S4", s, m, sep = "_")]] <- loo_evaluate(pis4[[s]][[m]][[1]], pis4[[s]][[m]][[2]]$time, pis4[[s]][[m]][[2]]$event)
loo_df <- do.call(rbind, lapply(names(loo), function(k) cbind(key = k, loo[[k]])))
write.csv(loo_df, file.path(out, "curves", "loo.csv"), row.names = FALSE)
# NA when a model keeps no feature (its index is constant, so no LOO test has a p-value)
tt <- function(a, b) {
  a <- a[is.finite(a)]; b <- b[is.finite(b)]
  if (length(a) < 2 || length(b) < 2 || sd(c(a, b)) == 0) NA_real_ else t.test(a, b)$p.value
}
res$loo <- list()
for (s in sets) {
  A <- loo[[paste("S2", s, "pathway", sep = "_")]]; B <- loo[[paste("S2", s, "gene", sep = "_")]]
  res$loo[[paste0("S2_", s)]] <- list(
    pathway_median_mlog10p = median(-log10(A$p)), gene_median_mlog10p = median(-log10(B$p)),
    pathway_median_auc = median(A$auc), gene_median_auc = median(B$auc),
    t_p_mlog10p = tt(-log10(A$p), -log10(B$p)), t_p_auc = tt(A$auc, B$auc))
}
for (s in names(pis4)) {
  L <- lapply(c(pathway = "pathway", combined = "combined", clinic = "clinic"), function(m) loo[[paste("S4", s, m, sep = "_")]])
  res$loo[[paste0("S4_", s)]] <- c(
    lapply(L, function(d) list(median_mlog10p = median(-log10(d$p)), median_auc = median(d$auc))),
    list(t_p_combined_vs_pathway_auc = tt(L$combined$auc, L$pathway$auc),
         t_p_pathway_vs_clinic_auc = tt(L$pathway$auc, L$clinic$auc),
         t_p_combined_vs_pathway_mlog10p = tt(-log10(L$combined$p), -log10(L$pathway$p)),
         t_p_pathway_vs_clinic_mlog10p = tt(-log10(L$pathway$p), -log10(L$clinic$p))))
}

## Fig. S1: random 1/2 to 1/16 of the pathways, 18 draws each, S1_RUNS cross-validation runs each
set.seed(20140929)
draws <- list()
for (fr in c(2, 4, 8, 16)) for (r in seq_len(S1_REPS))
  draws[[sprintf("%d_%d", fr, r)]] <- sort(sample(common, floor(length(common) / fr)))
s1 <- NULL
for (fr in c(2, 4, 8, 16)) for (r in seq_len(S1_REPS)) {
  keep <- draws[[sprintf("%d_%d", fr, r)]]
  nm <- sprintf("S1_%d_%02d", fr, r)
  m1 <- fit(nm, xg[, keep], cl$time, cl$event, runs = S1_RUNS, seed = 1000 * fr + r)
  pi1 <- prognostic_index(m1$coefficients, xg[, keep])
  e1 <- ev(pi1, cl, share_cutoff(pi1, 0.25))
  s1 <- rbind(s1, data.frame(fraction = paste0("1/", fr), rep = r, n_pathways = length(keep),
                             n_selected = length(m1$coefficients), p = e1$p, auc = e1$auc,
                             # how many of the full model's pathways the draw contains
                             full_model_pathways_in_draw = sum(names(gm$coefficients) %in% keep)))
}
write.csv(s1, file.path(out, "curves", "figS1.csv"), row.names = FALSE)
res$s1 <- list(median_auc = as.list(tapply(s1$auc, s1$fraction, median)[c("1/2", "1/4", "1/8", "1/16")]),
               auc_range = range(s1$auc),
               t_p_half_vs_quarter = tt(s1$auc[s1$fraction == "1/2"], s1$auc[s1$fraction == "1/4"]),
               # Does a draw's AUC follow how many of the full model's pathways it contains?
               full_model_pathways = length(gm$coefficients),
               median_full_model_pathways_in_draw = as.list(tapply(s1$full_model_pathways_in_draw, s1$fraction, median)[c("1/2", "1/4", "1/8", "1/16")]),
               spearman_auc_with_full_model_pathways_in_draw = suppressWarnings(cor(s1$auc, s1$full_model_pathways_in_draw, method = "spearman")),
               spearman_within_fraction = as.list(vapply(c("1/2", "1/4", "1/8", "1/16"), function(f)
                 suppressWarnings(cor(s1$auc[s1$fraction == f], s1$full_model_pathways_in_draw[s1$fraction == f], method = "spearman")), 0)))

## Fig. S3: NKI70 on Miller
if (!is.na(nki_rda) && file.exists(nki_rda)) {
  env <- new.env(); load(nki_rda, envir = env)
  sg <- env$sig.gene70
  sig <- data.frame(symbol = as.character(sg$HUGO.gene.symbol), good_profile = sg$average.good.prognosis.profile)
  nk <- nki70_score(D$miller$expr, sig)
  g <- factor(ifelse(nk$poor, "higher", "lower"), levels = c("lower", "higher"))
  r <- roc_auc(nk$score, cl$event)
  roc_out(list(roc = r$curve), "figS3_nki70.csv"); roc_out(e_list$genomic_miller, "figS3_pathway.csv")
  res$nki70 <- list(genes = length(nk$genes), signature_genes = nrow(sig), signature_symbols = length(unique(na.omit(sig$symbol))),
                    n_poor = sum(nk$poor), p = logrank_p(cl$time, cl$event, g),
                    auc = r$auc, auc_binary = roc_auc(as.numeric(nk$poor), cl$event)$auc)
  # Variants (hypothesis tests for figS3.nki70, never agreement): correlation, standardization and
  # the cutoff on minus the correlation (-0.3: genefu; -0.4: van de Vijver et al. 2002)
  v <- list()
  for (method in c("spearman", "pearson")) for (std in c(TRUE, FALSE)) {
    sc <- nki70_score(D$miller$expr, sig, method = method, standardize = std)$score
    for (cutoff in c(-0.5, -0.4, -0.3, -0.2, -0.1, 0)) {
      poor <- sc >= cutoff
      gg <- factor(ifelse(poor, "higher", "lower"), levels = c("lower", "higher"))
      v[[length(v) + 1]] <- list(correlation = method, genes_standardized = std, cutoff = cutoff, n_poor = sum(poor),
                                 p = logrank_p(cl$time, cl$event, gg), auc_score = roc_auc(sc, cl$event)$auc,
                                 auc_binary = if (length(unique(poor)) > 1) roc_auc(as.numeric(poor), cl$event)$auc else NA)
    }
  }
  res$nki70$variants <- v
}

res$pathways_scored <- lapply(P, ncol); res$pathways_common <- length(common)
res$penalties <- penalty_log
res$noise <- lapply(noise, function(v) v)
write_json(res, file.path(out, "models.json"), auto_unbox = TRUE, pretty = TRUE, digits = NA, na = "null")
write_json(lambda_log, file.path(out, "models", "lambdas.json"), digits = NA)
write_json(check_log, file.path(out, "lambda_check.json"), auto_unbox = TRUE, pretty = TRUE)
