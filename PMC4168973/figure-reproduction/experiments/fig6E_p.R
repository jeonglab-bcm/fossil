# Fig. 6E: our clinical model's Kaplan-Meier curves are the published ones (99.7% within 2 px), but the
# log-rank p of those two groups is 8.6e-11 and the panel prints 2.21e-10. Which test or cutoff gives it?
#   Rscript fig6E_p.R DATA_DIR > fig6E_p.txt     (DATA_DIR: output of prepare_data.R)
suppressMessages({library(pdscox); library(survival); library(penalized)})
a <- commandArgs(TRUE)
M <- readRDS(file.path(a[1], "miller.rds"))$clin; M$time[is.na(M$time)] <- 0; M$p53[is.na(M$p53)] <- 0
feats <- c("er", "pgr", "p53", "grade", "node", "size_mm", "age")
cc <- M[complete.cases(M[, feats]), ]; x <- scale(as.matrix(cc[, feats]))
f <- suppressWarnings(penalized(Surv(cc$time, cc$event), penalized = x, lambda1 = 8, trace = FALSE))
b <- coefficients(f, "penalized"); b <- b[b != 0]; pi <- drop(x[, names(b)] %*% b)
g <- pi > quantile(pi, .75); cat("high", sum(g), "\n")
S <- Surv(cc$time, cc$event)
pv <- function(d) pchisq(d$chisq, 1, lower.tail = FALSE)
cat("survdiff rho 0:", pv(survdiff(S ~ g)), " rho 1:", pv(survdiff(S ~ g, rho = 1)), " rho 0.5:", pv(survdiff(S ~ g, rho = .5)), "\n")
cx <- summary(coxph(S ~ g)); cat("cox LRT", cx$logtest[3], "wald", cx$waldtest[3], "score", cx$sctest[3], "\n")
cx <- summary(coxph(S ~ pi)); cat("cox on PI: LRT", cx$logtest[3], "wald", cx$waldtest[3], "score", cx$sctest[3], "\n")
for (q in c(.7, .72, .74, .745, .75, .755, .76, .77, .78)) { gg <- pi > quantile(pi, q); cat(q, sum(gg), pv(survdiff(S ~ gg)), "\n") }
gg <- pi >= quantile(pi, .75); cat(">= ", sum(gg), pv(survdiff(S ~ gg)), "\n")
k <- cc$time > 0; cat("time>0 only:", sum(k), pv(survdiff(S[k] ~ g[k])), "\n")
d <- survdiff(S ~ g); cat("chisq", d$chisq, " 1-pchisq with df 2:", pchisq(d$chisq, 2, lower.tail = FALSE), "\n")
cat("paper 2.21e-10 -> chisq", qchisq(2.21e-10, 1, lower.tail = FALSE), "\n")
cat("ties at cutoff:", sum(abs(pi - quantile(pi, .75)) < 1e-9), "\n")
wtest <- function(time, event, g, w = c("logrank", "gehan", "tarone")) { w <- match.arg(w)
  ut <- sort(unique(time[event == 1])); O <- E <- V <- 0
  for (t in ut) { n <- sum(time >= t); n1 <- sum(time >= t & g); d <- sum(time == t & event == 1); d1 <- sum(time == t & event == 1 & g)
    wt <- switch(w, logrank = 1, gehan = n, tarone = sqrt(n))
    O <- O + wt * d1; E <- E + wt * d * n1 / n; if (n > 1) V <- V + wt^2 * d * (n1 / n) * (1 - n1 / n) * (n - d) / (n - 1) }
  pchisq((O - E)^2 / V, 1, lower.tail = FALSE) }
cat("manual logrank", wtest(cc$time, cc$event, g), "gehan", wtest(cc$time, cc$event, g, "gehan"), "tarone", wtest(cc$time, cc$event, g, "tarone"), "\n")
z <- which(cc$time == 0); cat("time-0 patients in the complete cases:", length(z), " in higher-risk group:", g[z], "\n")
for (i in z) cat("  without patient", i, ":", pv(survdiff(S[-i] ~ g[-i])), "\n")
