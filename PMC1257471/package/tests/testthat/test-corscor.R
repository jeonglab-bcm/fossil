x <- as.matrix(read.csv(example_path("example_expression.csv"), row.names = 1))
y <- read.csv(example_path("example_classes.csv"))$class
expected <- read.csv(example_path("expected_scores.csv"))

test_that("the planted gap/substitution pair has the score its design gives", {
  fit <- corscor(x, y, "gap")
  top <- top_pairs(fit, 1)
  e <- expected[expected$type == "gap", ]
  expect_equal(sort(c(top$name1, top$name2)), sort(c(e$gene1, e$gene2)))
  expect_equal(top$score, e$score, tolerance = 1e-9)
  expect_equal(c(top$rho, top$rho0, top$rho1), c(e$rho, e$rho0, e$rho1), tolerance = 1e-9)
})

test_that("the planted on/off pair has the score its design gives", {
  fit <- corscor(x, y, "onoff")
  top <- top_pairs(fit, 1)
  e <- expected[expected$type == "onoff", ]
  expect_equal(sort(c(top$name1, top$name2)), sort(c(e$gene1, e$gene2)))
  expect_equal(top$score, e$score, tolerance = 1e-9)
  expect_equal(c(top$rho0, top$rho1), c(e$rho0, e$rho1), tolerance = 1e-9)
  expect_equal(fit$method, "spearman")
})

test_that("the equations of the paper, on numbers worked by hand", {
  # Table 1 of the paper, colon pair 1: rho 0.19, rho0 0.84, rho1 0.53 gives 1.085
  expect_equal(corscor:::.score(0.19, 0.84, 0.53, "gap", 1.5), 1.085)
  # Table 2, colon pair 1: rho0 0.54, rho1 -0.67 gives 1.21
  expect_equal(corscor:::.score(NA, 0.54, -0.67, "onoff", 1.5), 1.21)
})

test_that("pair_scores equals the score matrix, in the order of pair_index", {
  for (type in c("gap", "onoff")) {
    fit <- corscor(x, y, type)
    ij <- pair_index(ncol(x))
    expect_equal(pair_scores(x, y, type), fit$score[ij], tolerance = 1e-9)
  }
  expect_equal(nrow(pair_index(10)), 45)
  expect_equal(pair_index(10, 45), cbind(i = 9L, j = 10L))
})

test_that("the null distribution is sorted, reproducible and blind to the labels' order", {
  n1 <- corscor_null(x, y, "gap", B = 20, seed = 1)
  n2 <- corscor_null(x, y, "gap", B = 20, seed = 1)
  expect_identical(n1, n2)
  expect_length(n1, 45)
  expect_false(is.unsorted(n1))
  # the planted pair is far beyond every null score; noise pairs are not
  ex <- exceedance(pair_scores(x, y, "gap"), n1, levels = c(0, 0.1))
  expect_gt(max(pair_scores(x, y, "gap")), 4 * max(n1))
  expect_gte(ex$n[1], 1)
  expect_equal(ex$expected, c(0, 4.5))
  expect_equal(tail_p(c(-1, 10), n1), c(1, 0))
})

test_that("exceedance counts follow from the definitions on a toy case", {
  null <- 1:100 / 100
  ex <- exceedance(c(0.5, 0.995, 1.5, 2), null, levels = c(0, 0.01))
  expect_equal(ex$threshold[1], 1)
  expect_equal(ex$n, c(2, 3))
  expect_equal(ex$ratio[2], 3 / 0.04)
})

test_that("the logistic regressions agree with stats::glm", {
  set.seed(4)
  z <- cbind(x[, c("n1", "n2", "n3")], n7 = rnorm(24))
  cls <- as.integer(factor(y)) - 1L
  ll <- function(f) as.numeric(logLik(glm(f, family = binomial, data = data.frame(cls = cls, a = z[, 1], b = z[, 2]))))
  gap <- ll(cls ~ a + b) - (ll(cls ~ a) + ll(cls ~ b)) / 2
  onoff <- ll(cls ~ a * b) - ll(cls ~ a + b)
  expect_equal(predictive_scores(z, y, "gap", pairs = cbind(1, 2)), gap, tolerance = 1e-8)
  expect_equal(predictive_scores(z, y, "onoff", pairs = cbind(1, 2)), onoff, tolerance = 1e-8)
  expect_length(predictive_scores(z, y, "gap"), 6)
})

test_that("a gene given twice is dropped from the regression, as glm drops it", {
  z <- cbind(a = x[, "n1"], b = x[, "n1"], c = x[, "n2"])
  cls <- as.integer(factor(y)) - 1L
  ll <- function(f) as.numeric(logLik(suppressWarnings(glm(f, family = binomial, data = data.frame(cls = cls, a = z[, 1], b = z[, 2])))))
  expect_equal(predictive_scores(z, y, "gap", pairs = cbind(1, 2)), 0, tolerance = 1e-9)
  expect_equal(predictive_scores(z, y, "onoff", pairs = cbind(1, 2)), ll(cls ~ a * b) - ll(cls ~ a + b), tolerance = 1e-8)
})

test_that("the heat map order keeps genes with the same scores together", {
  s <- matrix(0.1, 6, 6)
  s[1:3, 1:3] <- 0.9; s[4:6, 4:6] <- 0.8; diag(s) <- 0.5
  s <- s[c(1, 4, 2, 5, 3, 6), c(1, 4, 2, 5, 3, 6)]            # the two groups interleaved
  o <- heatmap_order(s)
  expect_setequal(o, 1:6)
  expect_true(setequal(o[1:3], c(1, 3, 5)) || setequal(o[1:3], c(2, 4, 6)))
  expect_error(heatmap_order(matrix(c(1, NA, NA, 1), 2)), "missing values")
  expect_error(heatmap_order(matrix(1, 2, 3)), "square")
})

test_that("simulated pairs have the stated design", {
  set.seed(2)
  sim <- simulate_pairs(npairs = 400, n0 = 22, n1 = 40, type = "onoff", strength = 0.5)
  expect_equal(dim(sim$x), c(62, 800))
  r0 <- mean(sapply(1:400, function(k) cor(sim$x[sim$y == 0, 2 * k - 1], sim$x[sim$y == 0, 2 * k])))
  r1 <- mean(sapply(1:400, function(k) cor(sim$x[sim$y == 1, 2 * k - 1], sim$x[sim$y == 1, 2 * k])))
  expect_equal(r0, 0.5, tolerance = 0.05)
  expect_equal(r1, -0.5, tolerance = 0.05)
  gap <- simulate_pairs(npairs = 400, type = "gap", strength = 0.5)
  d <- colMeans(gap$x[gap$y == 1, ]) - colMeans(gap$x[gap$y == 0, ])
  expect_equal(mean(d[seq(1, 800, 2)]), 1, tolerance = 0.05)    # both classes move: centres 2 x 0.5 apart
  expect_equal(mean(d[seq(2, 800, 2)]), -1, tolerance = 0.05)
  one <- simulate_pairs(npairs = 400, type = "gap", strength = 0.5, shift = "one")
  expect_equal(mean((colMeans(one$x[one$y == 1, ]) - colMeans(one$x[one$y == 0, ]))[seq(1, 800, 2)]), 0.5, tolerance = 0.05)
  expect_equal(auc(c(1, 2, 3), c(4, 5, 6)), 1)
  expect_equal(auc(c(1, 2, 3), c(1, 2, 3)), 0.5)
  roc <- roc_curve(c(1, 2), c(2, 3))
  expect_equal(roc$fpf[c(1, nrow(roc))], c(0, 1))
  expect_equal(roc$tpf[c(1, nrow(roc))], c(0, 1))
})

test_that("bad input is refused with a message that says why", {
  expect_error(corscor(x, y[-1], "gap"), "one entry per row")
  expect_error(corscor(x, rep("a", 24), "gap"), "exactly two classes")
  expect_error(corscor(x, c(rep("a", 22), "b", "b"), "gap"), "at least 3 samples")
  expect_error(corscor(x[, 1, drop = FALSE], y, "gap"), "at least two genes")
  bad <- x; bad[1, 1] <- NA
  expect_error(corscor(bad, y, "gap"), "missing values")
  expect_error(corscor(matrix("a", 24, 3), y), "numeric")
  expect_error(predictive_scores(x, y, "gap", pairs = cbind(1, 11)), "outside")
  expect_error(simulate_pairs(type = "onoff", strength = 2), "between -1 and 1")
  expect_error(example_path("nothing.csv"), "no example file")
})

test_that("a gene that does not vary gives NA, not an error, and is never a top pair", {
  z <- cbind(x, flat = 1)
  fit <- corscor(z, y, "gap")
  expect_true(all(is.na(fit$score["flat", ])))
  expect_false(any(top_pairs(fit, 45)$name2 == "flat"))
  expect_equal(nrow(top_pairs(fit, 100)), 45)
})

test_that("displays return what they draw", {
  f <- tempfile(fileext = ".pdf"); pdf(f); on.exit({dev.off(); unlink(f)})
  fit <- corscor(x, y, "gap")
  l <- plot_pair(x, y, "gapA", "gapB")
  expect_length(l, 2)
  u <- x[y == "normal", "gapA"]; v <- x[y == "normal", "gapB"]
  expect_equal(unname(pc_line(u, 2 * u + 1)), c(1, 2))
  h <- plot_heatmap(fit, n = 6)
  expect_length(h$genes, 6)
  expect_equal(dim(h$scores), c(6, 6))
  expect_setequal(top_genes(fit, 2), c(2, 6))
  expect_equal(rowMeans(standardize_arrays(x)), setNames(rep(0, 24), rownames(x)), tolerance = 1e-12)
})
