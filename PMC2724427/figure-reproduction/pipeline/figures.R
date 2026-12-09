# Redraw Figs 1-3 of Nemes et al. (2009) on the published pixel grid, and the negative controls.
#   Rscript figures.R CALIB_CSV PER_N_CSV SAMPLES_CSV OUTDIR [HYP_PER_N_CSV HYP_SAMPLES_CSV [OTHER_POP_CSV]]
# OTHER_POP_CSV (term, n, mean, intercept, inv_n): the per-size means and Table 1's curve of another
# population of the same design (seed 1), drawn as hypotheses/fig1_seed1.png: the population draw,
# which is Fig. 1's noise band, not a control.
# Each panel's plot region is put on the published panel box, with the axis limits fitted to the
# published tick marks (calibrate.py), so a value lands on the pixel where the paper drew it.
# Writes OUTDIR/fig1_ours.png, fig2_ours.png, fig3_ours.png, fig1_own_range.png (Fig. 1 on our own
# y range), and OUTDIR/controls/<fig>_<name>.png (Fig. 1's wrong input, other_exposure, is the other
# exposure's means and curve put on this exposure's scale: multiplied by the ratio of the two fitted
# intercepts, so each panel shows the other condition's relative bias; the t1_* controls are the
# paper's own curve from Table 1 with the same kinds of error, drawn as the curve alone: the other
# exposure's Table 1 curve put on this scale, the bias taken out, b1 x1.1 and x0.9, shifted by 1% of
# the axis range; they land inside the published axes, where most controls built on our series do not);
# OUTDIR/axes_ours.csv (each panel's axis limits as drawn, par("usr")) and fig3_groups.txt (the box
# names in their order), for the items' layout.
# Hypothesis renders (scored by compare.py, never as agreement) go to OUTDIR/hypotheses/:
# fig1_population.png, our series moved by the difference between Table 1's intercepts and ours
# (the population draw); and, given a second run, fig*_xsd1.png from it (x with SD 1).
# Titles, axis titles and tick labels are placed where the published ones are (sizes and margin
# lines measured on the published figures, element by element, to within 1 to 3 px); compare.py
# scores the ink inside the boxes.
suppressPackageStartupMessages(library(logitbias))
a <- commandArgs(TRUE)
cal <- read.csv(a[1])
s <- read.csv(a[2])
smp <- read.csv(a[3])
out <- a[4]
dir.create(file.path(out, "controls"), showWarnings = FALSE, recursive = TRUE)
dir.create(file.path(out, "hypotheses"), showWarnings = FALSE, recursive = TRUE)
font <- "Liberation Sans"
# The axis limits each panel of the main renders was drawn with, read back from par("usr"), for the
# items' layout in results.json (written to OUTDIR/axes_ours.csv)
USR <- new.env()
logging <- TRUE
usr_log <- function(id) if (logging) assign(id, par("usr"), envir = USR)

dev_open <- function(file, id, pointsize = 12) {
  r <- cal[cal$id == id, ]
  png(file, width = r$W, height = r$H, type = "cairo", family = font, res = 72, pointsize = pointsize,
      bg = "white")
  plot.new()
}
panel <- function(id) {
  r <- cal[cal$id == id, ]
  par(fig = c(0, 1, 0, 1), new = TRUE, xaxs = "i", yaxs = "i",
      plt = c((r$x0 + 0.5) / r$W, (r$x1 + 0.5) / r$W, 1 - (r$y1 + 0.5) / r$H, 1 - (r$y0 + 0.5) / r$H))
  list(xlim = c(r$xusr0, r$xusr1), ylim = c(r$yusr0, r$yusr1))
}

# ---- Fig. 1: mean coefficient per sample size and the fitted curve beta + b1/n --------------
curve_fit <- fit_bias_curve(s, "means")
coef_of <- function(tm, prm) curve_fit$estimate[curve_fit$term == tm & curve_fit$param == prm]
paper_b0 <- c(x = 2.011, z = -0.898)  # Table 1 intercepts, for the population-draw hypothesis
paper_b1 <- c(x = 23.9, z = -9.524)  # Table 1 slopes, for the controls built on the paper's curve
other <- if (length(a) >= 7) read.csv(a[7]) else NULL
fig1_series <- function(variant = "ours") {
  lapply(c(x = "x", z = "z"), function(tm) {
    d <- s[s$term == tm, ]
    b0 <- coef_of(tm, "intercept"); b1 <- coef_of(tm, "inv_n")
    m <- d$mean
    lim <- cal[cal$id == if (tm == "x") "fig1.continuous" else "fig1.discrete", ]
    span <- lim$yusr1 - lim$yusr0
    m <- switch(variant,
      ours = m, seed1 = m, other_exposure = m,
      t1_other_exposure = m, t1_no_bias = m, t1_bias_x1.1 = m, t1_bias_x0.9 = m, t1_shift_up = m, t1_shift_down = m,
      no_bias = m - b1 / d$n,
      every_fit_kept = d$mean_all,
      warning_rule = d$mean_warning,
      bias_x1.1 = m + 0.1 * b1 / d$n,
      bias_x0.9 = m - 0.1 * b1 / d$n,
      shift_up = m + 0.01 * span,
      shift_down = m - 0.01 * span,
      population = m + paper_b0[[tm]] - b0)
    k <- switch(variant, no_bias = 0, bias_x1.1 = 1.1, bias_x0.9 = 0.9, 1)
    sh <- switch(variant, shift_up = 0.01 * span, shift_down = -0.01 * span,
                 population = paper_b0[[tm]] - b0, 0)
    if (startsWith(variant, "t1_")) {
      # controls built on the paper's own curve from Table 1 (curve only: the paper gives no means),
      # which land inside the published axes where controls built on our series do not
      p0 <- paper_b0[[tm]]; p1 <- paper_b1[[tm]]
      to <- if (tm == "x") "z" else "x"
      m <- rep(NA_real_, length(d$n))
      cv <- switch(variant,
        t1_other_exposure = p0 + (p0 / paper_b0[[to]]) * paper_b1[[to]] / d$n,
        t1_no_bias = p0 + 0 * d$n,
        t1_bias_x1.1 = p0 + 1.1 * p1 / d$n,
        t1_bias_x0.9 = p0 + 0.9 * p1 / d$n,
        t1_shift_up = p0 + p1 / d$n + 0.01 * span,
        t1_shift_down = p0 + p1 / d$n - 0.01 * span)
    } else if (variant == "seed1") {
      o <- other[other$term == tm, ]
      o <- o[match(d$n, o$n), ]
      m <- o$mean
      cv <- o$intercept + o$inv_n / d$n
    } else if (variant == "other_exposure") {
      to <- if (tm == "x") "z" else "x"
      d_o <- s[s$term == to, ]
      k_o <- b0 / coef_of(to, "intercept")
      m <- k_o * d_o$mean[match(d$n, d_o$n)]
      cv <- b0 + k_o * coef_of(to, "inv_n") / d$n
    } else if (variant %in% c("every_fit_kept", "warning_rule")) {
      d2 <- d; d2$mean <- m
      f2 <- fit_bias_curve(d2, "means")
      cv <- f2$estimate[1] + f2$estimate[2] / d$n
    } else {
      cv <- b0 + k * b1 / d$n + sh
    }
    list(n = d$n, m = m, curve = cv)
  })
}
# Text sizes and positions measured on the published figure (element bounding boxes): the published
# margins are 18 px a line, so pointsize 15 at 72 dpi gives R's default line positions.
# cex.main_x: the continuous title alone, measured 231 px wide at 1.59 against the published 225
ST1 <- list(pointsize = 15, cex.main = 1.59, cex.main_x = 1.575, cex.lab = 1.58, cex.axis = 1.2, tcl = -0.5, main_line = NA,
            xtick_line = 1.11, ytick_line = 0.9, xlab_line = 3.11, ylab_line = 2.89)
fig1 <- function(file, ser, own_range = FALSE) {
  dev_open(file, "fig1.continuous", ST1$pointsize)
  for (tm in c("x", "z")) {
    id <- if (tm == "x") "fig1.continuous" else "fig1.discrete"
    p <- panel(id)
    if (own_range) {  # the y axis spans our own series (most of it lies outside the published axes)
      r <- range(ser[[tm]]$m, ser[[tm]]$curve)
      p$ylim <- r + c(-0.04, 0.04) * diff(r)
    }
    plot(ser[[tm]]$n, ser[[tm]]$m, xlim = p$xlim, ylim = p$ylim, cex = 0.8, axes = FALSE, ann = FALSE)
    box()
    axis(1, cex.axis = ST1$cex.axis, mgp = c(3, ST1$xtick_line, 0), tcl = ST1$tcl)
    axis(2, cex.axis = ST1$cex.axis, mgp = c(3, ST1$ytick_line, 0), tcl = ST1$tcl)
    title(main = if (tm == "x") "Continuous variable" else "Discrete variable",
          cex.main = if (tm == "x") ST1$cex.main_x else ST1$cex.main,
          line = ST1$main_line)
    title(xlab = "Sample Size", cex.lab = ST1$cex.lab, line = ST1$xlab_line)
    if (tm == "x") title(ylab = "Log Odds Ratio", cex.lab = ST1$cex.lab, line = ST1$ylab_line)
    usr_log(id)
    lines(ser[[tm]]$n, ser[[tm]]$curve, lwd = 2)
  }
  invisible(dev.off())
}
fig1(file.path(out, "fig1_ours.png"), fig1_series("ours"))
for (v in c("other_exposure", "no_bias", "every_fit_kept", "warning_rule", "bias_x1.1", "bias_x0.9", "shift_up", "shift_down",
            "t1_other_exposure", "t1_no_bias", "t1_bias_x1.1", "t1_bias_x0.9", "t1_shift_up", "t1_shift_down")) {
  fig1(file.path(out, "controls", paste0("fig1_", v, ".png")), fig1_series(v))
}

# ---- Fig. 2: density of the continuous coefficient at six sample sizes ---------------------
sizes <- c(100, 150, 300, 500, 750, 1000)
neighbour <- c(`100` = 150, `150` = 100, `300` = 500, `500` = 300, `750` = 1000, `1000` = 750)
est_at <- function(n) { v <- smp[smp$n == n & smp$status == "ok", "x"]; v }
# Measured on the published figure: 12.7 px a margin line, as R's mfrow = c(2, 3) gives at
# pointsize 16 (cex 0.66)
ST2 <- list(pointsize = 11.2, cex = 1, cex.main = 1.15, cex.lab = 1.15, cex.axis = 1.18, tcl = -0.5, main_line = 1.95,
            xtick_line = 1, ytick_line = 0.82, xlab_line = 2.95, ylab_line = 2.75)
fig2 <- function(file, variant = "ours") {
  dev_open(file, "fig2.n100", ST2$pointsize)
  for (k in seq_along(sizes)) {
    n <- sizes[k]
    id <- paste0("fig2.n", n)
    p <- panel(id)
    v <- if (variant == "neighbour_n") est_at(neighbour[[as.character(n)]]) else est_at(n)
    bwadj <- switch(variant, bw_x1.25 = 1.25, bw_x0.8 = 0.8, 1)
    d <- density(v, adjust = bwadj)
    span <- diff(p$xlim)
    if (variant == "shift_right") d$x <- d$x + 0.01 * span
    if (variant == "shift_left") d$x <- d$x - 0.01 * span
    par(cex = ST2$cex)
    plot(d, xlim = p$xlim, ylim = p$ylim, axes = FALSE, ann = FALSE)
    box()
    axis(1, cex.axis = ST2$cex.axis, mgp = c(3, ST2$xtick_line, 0), tcl = ST2$tcl)
    axis(2, cex.axis = ST2$cex.axis, mgp = c(3, ST2$ytick_line, 0), tcl = ST2$tcl)
    # the heading is the mean of the estimates this panel draws (moved with the curve in the shift controls)
    hm <- mean(v) + switch(variant, shift_right = 0.01 * span, shift_left = -0.01 * span, 0)
    title(main = bquote(beta * "= " * .(as.character(round(hm, 3)))), font.main = 1,
          cex.main = ST2$cex.main, line = ST2$main_line)
    title(xlab = paste0("n=", n), cex.lab = ST2$cex.lab, line = ST2$xlab_line)
    if (k %in% c(1, 4)) title(ylab = "Density", cex.lab = ST2$cex.lab, line = ST2$ylab_line)
    if (variant == "ours") usr_log(id)
    # the reference line at 2, put on the centre of the pixel column it falls in, so it is drawn one
    # pixel wide and black like the published line rather than antialiased across two columns
    xd <- grconvertX(2, "user", "device")
    abline(v = grconvertX(floor(xd) + 0.5, "device", "user"), lwd = 96 / 72)  # one pixel at 72 dpi
  }
  invisible(dev.off())
}
fig2(file.path(out, "fig2_ours.png"))
for (v in c("neighbour_n", "bw_x1.25", "bw_x0.8", "shift_right", "shift_left")) {
  fig2(file.path(out, "controls", paste0("fig2_", v, ".png")), v)
}

# ---- Fig. 3: box plots of the continuous coefficient at the six sample sizes ----------------
# Measured on the published figure: 18 px a margin line (pointsize 15 at 72 dpi)
ST3 <- list(pointsize = 15, cex.main = 1.29, cex.lab = 1.29, cex.axis = 1.2, tcl = -0.5, main_line = 1.533, main_dx = -2.5,
            xtick_line = 1.2, ytick_line = 1, ylab_line = 3)
fig3 <- function(file, variant = "ours") {
  dev_open(file, "fig3", ST3$pointsize)
  p <- panel("fig3")
  span <- diff(p$ylim)
  vals <- lapply(sizes, function(n) {
    v <- if (variant == "neighbour_n") est_at(neighbour[[as.character(n)]]) else est_at(n)
    if (variant == "shift_up") v <- v + 0.01 * span
    if (variant == "shift_down") v <- v - 0.01 * span
    if (variant == "spread_x0.9") v <- median(v) + 0.9 * (v - median(v))
    if (variant == "spread_x1.1") v <- median(v) + 1.1 * (v - median(v))
    v
  })
  names(vals) <- paste0("n=", sizes)
  boxplot(vals, xlim = p$xlim, ylim = p$ylim, axes = FALSE, ann = FALSE, col = "white", lwd = 1, medlwd = 3)
  box()
  axis(1, at = seq_along(vals), labels = names(vals), cex.axis = ST3$cex.axis, mgp = c(3, ST3$xtick_line, 0),
       tcl = ST3$tcl)
  axis(2, cex.axis = ST3$cex.axis, mgp = c(3, ST3$ytick_line, 0), tcl = ST3$tcl)
  # the title placed where the published one is (measured: R's default place is 3 px right of it
  # and 1 px low), as mtext at the plot centre moved by main_dx px, on margin line main_line
  mtext("Study Size and Bias when Modelling Odds Ratio", side = 3, line = ST3$main_line, font = 2,
        cex = ST3$cex.main, at = mean(par("usr")[1:2]) + ST3$main_dx * diff(par("usr")[1:2]) / diff(grconvertX(par("usr")[1:2], "user", "device")))
  title(ylab = "Log Odds Ratio", cex.lab = ST3$cex.lab, line = ST3$ylab_line)
  if (variant == "ours") usr_log("fig3")
  if (variant == "ours" && logging) writeLines(names(vals), file.path(out, "fig3_groups.txt"))
  abline(h = 2)
  invisible(dev.off())
}
fig3(file.path(out, "fig3_ours.png"))
for (v in c("neighbour_n", "shift_up", "shift_down", "spread_x0.9", "spread_x1.1")) {
  fig3(file.path(out, "controls", paste0("fig3_", v, ".png")), v)
}
ids <- sort(ls(USR))
write.csv(data.frame(id = ids, t(sapply(ids, function(i) setNames(get(i, envir = USR), c("x0", "x1", "y0", "y1"))))),
          file.path(out, "axes_ours.csv"), row.names = FALSE)
logging <- FALSE
fig1(file.path(out, "fig1_own_range.png"), fig1_series("ours"), own_range = TRUE)
fig1(file.path(out, "hypotheses", "fig1_population.png"), fig1_series("population"))
if (!is.null(other)) fig1(file.path(out, "hypotheses", "fig1_seed1.png"), fig1_series("seed1"))
if (length(a) >= 6) {
  s <- read.csv(a[5])
  smp <- read.csv(a[6])
  curve_fit <- fit_bias_curve(s, "means")
  fig1(file.path(out, "hypotheses", "fig1_xsd1.png"), fig1_series("ours"))
  fig2(file.path(out, "hypotheses", "fig2_xsd1.png"))
  fig3(file.path(out, "hypotheses", "fig3_xsd1.png"))
}
cat("figures written\n")
