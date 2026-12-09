# Hypothesis runs for the gaps in Table 1 and the figures: the study rerun with one setting
# changed, everything else as in the main run (same population seed, same samples).
#   Rscript hypotheses.R OUT_JSON --fitter glm|lrm [--x-sd SD] [--seed S] [--cores C]
# --fitter lrm: each sample fitted by Newton-Raphson as the Design/rms library's lrm.fit does it
#   (start at the intercept-only fit, at most 12 iterations, step halving when -2 log L rises,
#   converged when -2 log L changes by less than 0.025; a fit that does not converge, or whose
#   information matrix is singular, fails and is left out). In separated samples it stops at a
#   moderately large coefficient where glm.fit runs on until a fitted probability reaches 0 or 1.
# --fitter glm: logitbias::fit_logistic, the main run's rule (any fit at the boundary left out).
# --x-sd: standard deviation of x in the population (Additional file 1: 0.7).
# Writes Table 1 (fit to the per-size means), the six sizes of Figs 2 and 3, and the counts.
suppressPackageStartupMessages(library(logitbias))
args <- commandArgs(TRUE)
out <- args[1]
opt <- function(name, default) { i <- match(name, args); if (is.na(i)) default else args[i + 1] }
fitter <- opt("--fitter", "glm")
x_sd <- as.numeric(opt("--x-sd", "0.7"))
seed <- as.integer(opt("--seed", "2724427"))
cores <- as.integer(opt("--cores", "1"))
sizes <- seq(100, 1500, 5)
reps <- 1000

lrm_like <- function(X, y, maxit = 12, eps = 0.025, tol = 1e-7) {
  m <- mean(y)
  if (m <= 0 || m >= 1) return(list(coefficients = rep(NA_real_, ncol(X)), status = "failed"))
  b <- c(qlogis(m), rep(0, ncol(X) - 1))
  obj <- function(b) { e <- drop(X %*% b); -2 * sum(y * e - log1p(exp(e))) }
  o <- obj(b)
  for (it in seq_len(maxit)) {
    p <- plogis(drop(X %*% b))
    info <- crossprod(X * (p * (1 - p)), X)
    d <- tryCatch(solve(info, crossprod(X, y - p), tol = tol), error = function(e) NULL)
    if (is.null(d)) return(list(coefficients = b, status = "failed"))
    d <- drop(d)
    nb <- b + d
    no <- obj(nb)
    h <- 0
    while (!is.finite(no) || no > o) {  # step halving
      h <- h + 1
      if (h > 25) return(list(coefficients = b, status = "failed"))
      d <- d / 2
      nb <- b + d
      no <- obj(nb)
    }
    conv <- abs(o - no) < eps
    b <- nb
    o <- no
    if (conv) return(list(coefficients = b, status = "ok"))
  }
  list(coefficients = b, status = "failed")
}

pop <- simulate_population(100000, seed = seed, x_sd = x_sd)
X <- cbind(1, pop$x, pop$z)
y <- pop$y
N <- nrow(pop)
one <- function(n) {
  RNGkind("Mersenne-Twister", "Inversion", "Rejection")
  set.seed(as.integer((as.numeric(seed) * 10007 + n) %% 2147483647))
  est <- matrix(NA_real_, reps, 2)
  st <- character(reps)
  for (r in seq_len(reps)) {
    i <- sample(N, n)
    f <- if (fitter == "lrm") lrm_like(X[i, ], y[i]) else fit_logistic(X[i, ], y[i])
    est[r, ] <- f$coefficients[2:3]
    st[r] <- f$status
  }
  ok <- st == "ok"
  do.call(rbind, lapply(1:2, function(j) {
    v <- est[ok, j]
    data.frame(n = n, term = c("x", "z")[j], mean = mean(v), sd = sd(v), var = var(v), median = median(v),
               q1 = quantile(v, 0.25, names = FALSE), q3 = quantile(v, 0.75, names = FALSE), used = sum(ok),
               dropped = sum(!ok))
  }))
}
res <- parallel::mclapply(sizes, one, mc.cores = cores)
s <- do.call(rbind, res)
tab <- fit_bias_curve(s, "means")
six <- s[s$n %in% c(100, 150, 300, 500, 750, 1000), ]
j <- function(d) paste0("[", paste(apply(d, 1, function(r) paste0("{", paste(sprintf('"%s": %s', names(d),
  ifelse(is.na(suppressWarnings(as.numeric(r))), sprintf('"%s"', trimws(r)), trimws(r))), collapse = ", "), "}")),
  collapse = ",\n  "), "]")
writeLines(sprintf('{"fitter": "%s", "x_sd": %s, "seed": %d,\n "dropped": %d,\n "table1": %s,\n "six_sizes": %s}',
                   fitter, x_sd, seed, sum(s$dropped[s$term == "x"]), j(tab), j(six)), out)
cat(fitter, x_sd, "done\n")
