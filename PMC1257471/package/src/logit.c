/* Logistic regression for many small models at once: the log-likelihood of the fit of y on one gene, on two genes,
 * or on two genes and their product, by iteratively reweighted least squares as R's glm.fit does it
 * (start mu = (y + 0.5) / 2, stop when |dev - dev_old| / (|dev| + 0.1) < epsilon, at most maxit steps).
 * Written from the description of the method; no code of R or of the paper's authors is copied. */
#include <R.h>
#include <Rinternals.h>
#include <R_ext/Rdynload.h>
#include <math.h>
#include <float.h>

/* No fused multiply-add: a logistic regression that does not converge (classes that two genes separate) is
 * sensitive to the last bit, and without contraction the same operations are done on x86-64 and on arm64. */
#pragma STDC FP_CONTRACT OFF
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC optimize ("fp-contract=off")
#endif

#define MAXP 4

/* The logit link as R computes it. limit 30: eta beyond +-30 gives mu = eps / (1 + eps) or 1 / (1 + eps) and
 * d mu / d eta = eps (R's compiled link). Any other limit: eta is cut at +-limit before mu = e / (1 + e), and
 * d mu / d eta = eps from the limit on (the link written in R that R used until its version 2.4). */
static double LIMIT = 30;

static double linkinv(double eta) {
    if (LIMIT == 30) {
        double t = eta < -30 ? DBL_EPSILON : (eta > 30 ? 1 / DBL_EPSILON : exp(eta));
        return t / (1 + t);
    }
    double e = exp(eta < -LIMIT ? -LIMIT : (eta > LIMIT ? LIMIT : eta));
    return e / (1 + e);
}

static double mu_eta(double eta) {
    if (fabs(eta) >= LIMIT && !(LIMIT == 30 && fabs(eta) == 30)) return DBL_EPSILON;
    double e = exp(eta);
    return e / ((1 + e) * (1 + e));
}

static double deviance(const int *y, const double *mu, int n) {
    double d = 0;
    for (int i = 0; i < n; i++) d += -2 * log(y[i] ? mu[i] : 1 - mu[i]);
    return d;
}

/* Least squares of b on the columns of a (n x p, column-major, overwritten) by Householder QR.
 * A column that is numerically a combination of the earlier ones (what is left of it after they are taken out is
 * below 1e-11 of its length) is left out and gets the coefficient 0, as in the least squares behind glm.fit. */
static void lsq(double *a, double *b, int n, int p, double *coef) {
    int kept[MAXP], r = 0;
    double len[MAXP];
    for (int j = 0; j < p; j++) {
        double s = 0;
        for (int i = 0; i < n; i++) s += a[(size_t)j * n + i] * a[(size_t)j * n + i];
        len[j] = sqrt(s);
        coef[j] = 0;
    }
    for (int j = 0; j < p && r < n; j++) {
        double *aj = a + (size_t)j * n, s = 0;
        for (int i = r; i < n; i++) s += aj[i] * aj[i];
        s = sqrt(s);
        if (!(s > 1e-11 * len[j]) || s == 0) continue;
        double alpha = aj[r] > 0 ? -s : s, v0 = aj[r] - alpha, vv = v0 * v0;
        for (int i = r + 1; i < n; i++) vv += aj[i] * aj[i];
        if (vv > 0) {
            for (int c = j + 1; c <= p; c++) {
                double *col = c < p ? a + (size_t)c * n : b, t = v0 * col[r];
                for (int i = r + 1; i < n; i++) t += aj[i] * col[i];
                t = 2 * t / vv;
                col[r] -= t * v0;
                for (int i = r + 1; i < n; i++) col[i] -= t * aj[i];
            }
        }
        aj[r] = alpha;
        kept[r++] = j;
    }
    for (int k = r - 1; k >= 0; k--) {
        double t = b[k];
        for (int c = k + 1; c < r; c++) t -= a[(size_t)kept[c] * n + k] * coef[kept[c]];
        coef[kept[k]] = t / a[(size_t)kept[k] * n + k];
    }
}

/* One fit: design columns in X (n x p, column-major, first column ones). Returns the log-likelihood. */
static double fit(const double *X, const int *y, int n, int p, int maxit, double eps, double *work) {
    double *mu = work, *eta = mu + n, *z = eta + n, *a = z + n, coef[MAXP], dev, devold;
    for (int i = 0; i < n; i++) {
        mu[i] = (y[i] + 0.5) / 2;
        eta[i] = log(mu[i] / (1 - mu[i]));
    }
    devold = deviance(y, mu, n);
    dev = devold;
    for (int it = 0; it < maxit; it++) {
        for (int i = 0; i < n; i++) {
            double g = mu_eta(eta[i]), w = sqrt(g * g / (mu[i] * (1 - mu[i])));
            z[i] = (eta[i] + (y[i] - mu[i]) / g) * w;
            for (int j = 0; j < p; j++) a[(size_t)j * n + i] = X[(size_t)j * n + i] * w;
        }
        lsq(a, z, n, p, coef);
        for (int i = 0; i < n; i++) {
            double e = 0;
            for (int j = 0; j < p; j++) e += X[(size_t)j * n + i] * coef[j];
            eta[i] = e;
            mu[i] = linkinv(e);
        }
        dev = deviance(y, mu, n);
        if (!R_FINITE(dev)) break;
        if (fabs(dev - devold) / (fabs(dev) + 0.1) < eps) break;
        devold = dev;
    }
    return -dev / 2;
}

/* x: n x p matrix; y: 0/1; gi, gj: 1-based gene indices of each pair; model: 1 one gene (gi), 2 two genes,
 * 3 two genes and their product. Returns the log-likelihood of each fit. */
SEXP corscor_logit(SEXP x, SEXP y, SEXP gi, SEXP gj, SEXP model, SEXP maxit, SEXP eps, SEXP limit) {
    int n = nrows(x), m = asInteger(model), np = LENGTH(gi), p = m + 1;
    const double *xx = REAL(x);
    const int *yy = INTEGER(y), *ii = INTEGER(gi), *jj = INTEGER(gj);
    SEXP out = PROTECT(allocVector(REALSXP, np));
    LIMIT = asReal(limit);
    double *X = (double *) R_alloc((size_t)n * MAXP, sizeof(double));
    double *work = (double *) R_alloc((size_t)n * (3 + MAXP), sizeof(double));
    for (int i = 0; i < n; i++) X[i] = 1;
    for (int k = 0; k < np; k++) {
        const double *a = xx + (size_t)(ii[k] - 1) * n, *b = xx + (size_t)(jj[k] - 1) * n;
        for (int i = 0; i < n; i++) {
            X[n + i] = a[i];
            if (m >= 2) X[2 * (size_t)n + i] = b[i];
            if (m >= 3) X[3 * (size_t)n + i] = a[i] * b[i];
        }
        REAL(out)[k] = fit(X, yy, n, p, asInteger(maxit), asReal(eps), work);
        if ((k & 0xffff) == 0) R_CheckUserInterrupt();
    }
    UNPROTECT(1);
    return out;
}

static const R_CallMethodDef calls[] = {{"corscor_logit", (DL_FUNC) &corscor_logit, 8}, {NULL, NULL, 0}};

void R_init_corscor(DllInfo *dll) {
    R_registerRoutines(dll, NULL, calls, NULL, NULL);
    R_useDynamicSymbols(dll, FALSE);
}
