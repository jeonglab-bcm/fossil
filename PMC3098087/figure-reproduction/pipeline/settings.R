# Every simulation setting of the reproduction (PMC3098087, Blagus and Lusa 2010).
# Each setting is one call of multds::simulation_settings(); its name sets its random seeds.
suppressPackageStartupMessages(library(multds))

K19 <- round(seq(0.05, 0.95, by = 0.05), 2)
K_RIGHT <- c(round(seq(0.05, 0.5, by = 0.05), 2), 0.95)   # Fig. 3 right panels
MU_GRID <- c(0, round(seq(0.1, 2, by = 0.1), 1), 3)        # Fig. 4 (read from the figure)
NINE <- classifier_names()
ALL <- classifier_names(thr = TRUE)
CHEAP <- c("1-NN", "3-NN", "5-NN", "DLDA", "DQDA", "PLR")
bal <- function(n) list(id = paste0("bal", n), ntest = n, k1test = 0.5)
# Centring. The paper centres the samples "if not otherwise stated", and the captions of Figs 1, 2
# (null case), 4 and 6 say so; the alternative-case settings of Fig. 3 and of the files that reuse
# them (Fig. 5, Additional files 3-6, 8, 10, 11) state no normalization, and with pDE = p centring
# the samples removes the whole class difference, while the paper's Fig. 3 right panels keep it. We
# run those settings without centring (an assumption found by search; the centred runs are kept as
# the hypothesis family "hyp"). Fig. 4 / Additional file 7 centre samples or variables as stated,
# Additional file 9 centres the variables after over-sampling as stated.
ALT_CENTER <- "none"
# PAM after over-sampling keeps the class prior of the original training set (the population share
# pi of Eq. 3; found by search: with the prior of the over-sampled set PAM loses its bias, the
# paper's does not). Down-sizing and MultDS use the prior of the balanced set, as pamr does.

all_settings <- function() {
  s <- list()
  # Replicates: 1,000 as in the paper for the settings behind the printed tables and Fig. 1
  # (null, p = 40; alternative, p = 1000, which is also Fig. 5's first column); 500 for every other
  # setting, to fit the compute budget (200 for Additional file 6 and the hypothesis tests, except
  # the centred p = 1000 and down-sizing tests, which use the counts of the runs they are compared
  # with). The comparison's Monte Carlo tolerance combines our SD and count with the paper's.
  add <- function(family, x) {
    x$family <- family
    x$reps <- if (grepl("^(centred_)?(null_p40|alt20_p1000)_", x$name)) 1000L else
      if (family == "nosel" || (family == "hyp" && !startsWith(x$name, "centred_down"))) 200L else 500L
    s[[x$name]] <<- x
  }
  for (k in K19) {
    # Null case, p = 40, all variables (Fig. 1, Additional file 1, Fig. 2 p = 40).
    add("null", simulation_settings(sprintf("null_p40_k%.2f", k), p = 40, k1train = k, G = 40,
        tests = list(list(id = "match20", ntest = 20, k1test = k), bal(20), bal(500)), methods = ALL))
    for (p in c(1000, 10000))
      add("null", simulation_settings(sprintf("null_p%d_k%.2f", p, k), p = p, k1train = k, G = 40,
          tests = list(bal(20)), methods = ALL))
    # Alternative, pDE = 20, mu2 = 1 (Fig. 3 left, Additional files 3, 4, 11; Fig. 5 first column).
    for (p in c(40, 1000, 10000))
      add("alt20", simulation_settings(sprintf("alt20_p%d_k%.2f", p, k), p = p, p_de = 20, mu2 = 1,
          k1train = k, G = 40, tests = if (p == 1000) list(bal(20), bal(500)) else list(bal(20)),
          center = ALT_CENTER, methods = ALL))
    # Corrections, p = 1000 (Fig. 5, Additional files 8 and 10).
    for (corr in c("over", "down"))
      add("corr", simulation_settings(sprintf("%s_p1000_k%.2f", corr, k), p = 1000, p_de = 20, mu2 = 1,
          k1train = k, G = 40, tests = list(bal(20), bal(500)), correction = corr, center = ALT_CENTER,
          pam_prior = if (corr == "over") "original" else "corrected", methods = NINE))
    add("multds", simulation_settings(sprintf("multds_p1000_k%.2f", k), p = 1000, p_de = 20, mu2 = 1,
        k1train = k, G = 40, tests = list(bal(20), bal(500)), correction = "multds", center = ALT_CENTER,
        methods = CHEAP))
  }
  # No variable selection, G = p = 1000 (Additional file 6; Fig. 5 first column otherwise), 200 replicates.
  for (k in K19)
    add("nosel", simulation_settings(sprintf("nosel_p1000_k%.2f", k), p = 1000, p_de = 20, mu2 = 1,
        k1train = k, G = 1000, tests = list(bal(20)), center = ALT_CENTER, methods = NINE))
  # Over-sampling, then centred variables (Additional file 9), test balanced or as imbalanced as training.
  for (k in K19)
    add("af9", simulation_settings(sprintf("af9_p1000_k%.2f", k), p = 1000, p_de = 20, mu2 = 1, k1train = k, G = 40,
        tests = list(bal(20), list(id = "match20", ntest = 20, k1test = k)), center = "variables",
        correction = "over", pam_prior = "original", methods = NINE))
  # Alternative, pDE = p (Fig. 3 right, Additional file 5).
  for (k in K_RIGHT) for (p in c(40, 1000, 10000))
    add("altall", simulation_settings(sprintf("altall_p%d_k%.2f", p, k), p = p, p_de = p, mu2 = 1,
        k1train = k, G = 40, tests = list(bal(20)), center = ALT_CENTER, methods = NINE))
  # Hypothesis test (not our result): the alternative case of Fig. 3 and Additional files 4 and 5
  # with the samples centred (the paper's default), 200 replicates each, where it matters (p = 40 with
  # pDE = 20; pDE = p); and p = 1000 with pDE = 20 (Fig. 5's first column, Additional files 3 and 11)
  # with 1,000 replicates, as our run.
  for (k in K19) add("hyp", simulation_settings(sprintf("centred_alt20_p1000_k%.2f", k), p = 1000, p_de = 20, mu2 = 1,
      k1train = k, G = 40, center = "samples", tests = list(bal(20), bal(500)), methods = ALL))
  # And down-sizing at k1train 0.1 (the text's "about 0.70"), 500 replicates as our run.
  add("hyp", simulation_settings("centred_down_p1000_k0.10", p = 1000, p_de = 20, mu2 = 1, k1train = 0.1, G = 40,
      tests = list(bal(20), bal(500)), correction = "down", center = "samples", methods = NINE))
  for (k in K19) add("hyp", simulation_settings(sprintf("centred_alt20_p40_k%.2f", k), p = 40, p_de = 20, mu2 = 1,
      k1train = k, G = 40, center = "samples", tests = list(bal(20)), methods = NINE))
  for (k in K_RIGHT) for (p in c(40, 1000, 10000))
    add("hyp", simulation_settings(sprintf("centred_altall_p%d_k%.2f", p, k), p = p, p_de = p, mu2 = 1,
        k1train = k, G = 40, center = "samples", tests = list(bal(20)), methods = NINE))
  # Difference between classes and normalization (Fig. 4, Additional file 7).
  for (ctr in c("samples", "variables")) for (k in c(0.5, 0.6, 0.7, 0.8, 0.9)) for (mu in MU_GRID)
    add("mu", simulation_settings(sprintf("mu_%s_k%.1f_mu%.1f", ctr, k, mu), p = 1000, p_de = 20,
        mu2 = mu, k1train = k, G = 40, center = ctr, tests = list(bal(20)), methods = NINE))
  s
}
