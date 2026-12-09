# PMC2724427 figure reproduction

The simulation study of Nemes, Jonasson, Genell and Steineck (2009) run again in full, and Table 1,
Figs 1 to 3 and every claim in the text compared with the paper. The study is the package
[`../package`](../package) (`logitbias`); the pipeline calls it and holds no second copy.

## Results

<!-- table from results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-TABLE-->
3 exact, 4 agrees, 5 partly, 6 differs, 1 not attempted; 8 open causes.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Table 1, continuous variable (intercept and n⁻¹: estimate, SE, t, p) | partly | 2 of 8 fields as printed, 1 more within noise | The intercept is the population draw: 2.011 lies inside the range of our 21 populations (1.962 to 2.023; ours 1.966), so that field is within noise. The n⁻¹ slope and both SEs are not: b1 is 26.7 to 30.0 over 20 populations (ours 29.0) against 23.9, and the SEs are about 1.6 times the paper's because our per-size means scatter more. That scatter comes from sizes where no sample is left out: from n > 370 alone our residual variance is already 1.21 times the whole of the paper's, so no rule for separated samples can close it. For comparison, the analytic first-order bias of our population (not a number from our run) is 23.8 for the continuous and -10.7 for the discrete coefficient; our simulated b1 of 29.0 lies well above that analytic value, because of the higher-order terms at small n. A population with x of SD 1 comes closer (b1 25.2, SE 0.307) but contradicts Additional file 1's SD 0.7 and its P(x>2.5) = 0.2375. |
| Table 1, discrete variable (intercept and n⁻¹: estimate, SE, t, p) | partly | 1 of 8 fields as printed, 1 more within noise | The intercept is the population draw: -0.898 lies inside the range of our 21 populations (-0.956 to -0.855), so that field is within noise. The slope does not come back: -1.9 here and -2.4 to -5.7 over 20 populations against -9.524, with SEs 2 to 3 times the paper's. Leaving out separated samples pulls the small-n means of the discrete coefficient toward zero; keeping the fits R does not warn about pushes them far away (b1 -67). The SEs cannot come back by any such rule: from the sizes where no sample is left out (n > 370) alone our residual variance is 2.26 times the whole of the paper's, and every population of the stated design gives a discrete SD above the continuous one (1.15 to 1.28 times at n = 1000) where the paper's SEs imply 0.91 times. The analytic first-order bias of our population is -10.7 (not a number from our run). |
| Text: R² of the OLS fit, 0.963 (continuous) and 0.836 (discrete) | partly | 0 of 2 fields as printed, 1 more within noise | Ours 0.940 and 0.034 against 0.963 and 0.836; over 20 populations 0.926 to 0.955 and 0.04 to 0.22, so the continuous value is within noise and the discrete is not. The R squared of the fit to all estimates is 0.015 and below 0.001, so the paper fitted the means. Our per-size means scatter more around the curve than the paper's, most for the discrete coefficient, and the scatter at sizes where no sample is left out already exceeds the paper's. Under R's warning rule the discrete R squared is 0.759, so the discrete value depends strongly on the rule for separated samples. A population with x of SD 1 gives 0.960 and 0.566. Follows table1. |
| Claims recomputed from the paper's own numbers (SE = estimate / t in Table 1; P(x>2.5) of Additional file 1) | differs | 4 of 7 come back from the paper's own numbers; not back: Table 1, discrete Intercept: SE = estimate / t (paper 0.00065, recomputed 0.00066); not back: Methods: Table 1's continuous intercept is the population value 2 within 2 of its SEs (paper 2.011 (SE 0.00072), recomputed +15.3 SE from 2); not back: Methods: Table 1's discrete intercept is the population value -0.9 within 2 of its SEs (paper -0.898 (SE 0.00065), recomputed +3.1 SE from -0.9) | In Table 1 the discrete intercept's printed estimate and t (-0.898, -1369.34) imply an SE of 0.000656, printed as 0.00065 (cut, not rounded). The paper's statement that the intercept is an unbiased estimate of the population value does not hold at Table 1's own precision: 2.011 lies 15.3 SEs from 2 and -0.898 lies 3.1 SEs from -0.9. The intercept also carries the population draw, which Table 1's SE leaves out (over our 21 populations the continuous intercept spans 1.962 to 2.023), so the gap does not by itself show a bias. The other three SEs and P(x>2.5) come back. |
| The paper against itself: Fig. 2's headings and Table 1's curve 2.011 + 23.9/n | differs | 1 of 6 Fig. 2 headings lie within 2 SE of Table 1's curve 2.011 + 23.9/n; n=100 2.262 against 2.250 (2 SE 0.049), n=150 2.129 against 2.170 (2 SE 0.034), n=300 2.051 against 2.091 (2 SE 0.022), n=500 2.019 against 2.059 (2 SE 0.017), n=750 2.011 against 2.043 (2 SE 0.014), n=1000 2.003 against 2.035 (2 SE 0.011) | Fig. 2's headings are means of 1,000 estimates at six sizes; Table 1's curve 2.011 + 23.9/n gives the means it implies. With the Monte Carlo SE of each heading taken from the SD read off the published panel (0.177 at n = 1000), the headings at n = 300 to 1000 lie 3.6 to 5.6 SEs below the curve (2.003 at n = 1000 against 2.035, 2 SE 0.011), the one at n = 150 2.4 SEs, and only n = 100 within 2 SEs. Fig. 2 and Table 1 do not agree within their Monte Carlo error. Fig. 3's medians, read off the published boxes, are also higher than the medians of the published Fig. 2 densities (2.069 against 1.996 at n = 1000, about 7 SEs of the difference of two medians), so Fig. 3 does not draw the estimates Fig. 2 draws. |
| Additional file 1: P(x>2.5) = 0.2375, in our population | agrees | 0 of 1 fields as printed, 1 more within noise |  |
| Abstract and Results: estimates biased away from zero, odds ratios away from one | partly | 5 of 6 fields as printed | The continuous mean is farther from zero than our population's coefficient (1.971) at all 281 sizes; it is above the paper's population value 2 at 156 of 281. Both slopes b1 point away from zero, and the fitted odds ratios at n = 100 lie farther from one than at large n for both exposures. The discrete mean is farther from zero than our population's -0.840 at 257 of 281 sizes; it is closer at n = 100 to 120, where leaving out separated samples pulls it toward zero, and at 19 larger sizes (170 and 535 to 1500). Each of those 24 gaps is within 2 Monte Carlo SEs of the mean. Under R's warning rule n = 100 to 120 move away from zero, but 19 sizes (305, and the same 18 from 535 up) stay closer to zero, within noise of the population value, so the 'every size' field fails under that rule as well. |
| Results: the fit is better for the continuous than for the discrete variable | exact | 1 of 1 fields as printed |  |
| Results and Fig. 2: the sampling distribution is skewed at small n and grows symmetric | exact | 2 of 2 fields as printed |  |
| Results and Fig. 3: extreme estimates become rarer as n grows | exact | 3 of 3 fields as printed |  |
| Methods: kernel regression derivatives confirm the convergence rate | partly | 2 of 4 fields as printed | The continuous coefficient's kernel derivative has the sign of -b1/n² everywhere and falls as n to the power -2.07. The discrete check fails under our rule (sign changes, log-log slope -1.28): our discrete means have almost no 1/n trend (b1 -1.9, R² 0.03, see table1.discrete). Under R's warning rule the slope falls in the band (-2.43) but the sign still changes at a quarter of the sizes; with every fit kept neither holds. No rule we tried passes both discrete fields. |
| Discussion: maximum likelihood is risky under n = 100 and adequate above 500 (Long 1997) | not attempted | not attempted | A citation of Long (1997), not a result of the paper. |
| Fig. 1, continuous variable | differs | 0.22% within 2 px (pass 1.8%, best control 1.3%) | The panel does not come back. Compared in data units, our fitted curve lies within 2 px of the published centre line in 0.2% of columns, below a wrong input (the bias ×1.1 control, 1.3%); its median offset is -0.039, and from n = 400 on our curve runs 0.035 to 0.043 below the published one, so 162 of our 281 means (all below) fall outside the published axes. The paper's own Table 1 curve scores 39% on the same measure. Our curve sits lower because our population's coefficient is lower (intercept 1.966 against 2.011) and its slope differs (29.0 against 23.9). Moving our series to Table 1's intercept scores 7.5%; the population with x of SD 1 scores 26% (median offset -0.0006). These are hypothesis runs, not agreement, and SD 1 is not the setting Additional file 1 states. |
| Fig. 1, discrete variable | differs | 0.00% within 2 px (pass 1.2%, best control 0.7%) | The panel does not come back. In data units no column of our fitted curve lies within 2 px of the published centre line (median offset +0.054); 267 of our 281 means fall outside the published axes, 14 above them near n = 100 to 500. Our population's discrete coefficient is -0.840 (Table 1 -0.898) and our means have almost no 1/n trend (see table1.discrete). Moving our series to Table 1's intercept, or the population with x of SD 1, also scores 0%. The README shows our series on its own range (output/figs/fig1_own_range.png). |
| Fig. 2, densities at n = 100, 150, 300, 500, 750 and 1000 | differs | 13.11% within 2 px (pass 17.7%, best control 17.2%) | Our densities are wider and lower. Read off the published panels, the SD of the published density at n = 1000 is 0.177 (peak 2.31) against 0.252 for ours (peak 1.68), and 1.3 to 1.5 times wider at every size; over 21 populations our sample SD at n = 1000 is 0.25 to 0.27. Our curves also run past the published x limits: 1 to 15 estimates per panel (0.1% to 1.8% of the density mass) fall outside them (comparison.json, outside_axes). Panel by panel our score is below a wrong input at n = 100, 300 and 750 and below a near miss at n = 150, 500 and 1000 (comparison.json, per_panel). A kernel bandwidth 0.8 or 1.25 times ours does not help. A population with x of SD 1 (SD 0.20) or 1.2 (SD 0.18) narrows them; SD 1 raises the pooled score from 13% to 54%, but it is not the setting Additional file 1 states. |
| Fig. 2, the mean in each panel heading | agrees | 0 of 6 fields as printed, 6 more within noise | Each heading is a mean of 1,000 random estimates and is printed to three decimals, so it cannot come back exactly. All six headings lie within the noise band of our 21 populations (the width of their range, 0.06 to 0.17 by size); at five of the six sizes our populations' means also span the paper's heading, and at n = 150 the paper's 2.129 is 0.006 below our lowest. Fig. 2's headings disagree with Table 1's curve beyond their Monte Carlo error (text.figures_vs_table1), so they come from a run whose means sit closer to ours than Table 1's curve does. |
| Fig. 3, box plots at the same six sizes | differs | 39.96% within 2 px (pass 47.5%, best control 47.0%) | Our boxes are taller and our medians lower. Read off the published boxes, the IQR at n = 1000 is 0.235 against our 0.322 (1.37 times), and 1.3 to 1.5 times at every size; the published medians are 2.069 to 2.193, above the medians of the published Fig. 2 densities (text.figures_vs_table1), while ours are 1.98 to 2.15. 21 of our estimates fall below the published y axis (9 at n = 100, lowest -1.19; 12 at n = 150, lowest -0.21) and are drawn clipped (comparison.json, outside_axes). The control shifted up by 1% of the axis scores better than ours, so the level is part of the gap. A population with x of SD 1 raises the score from 40% to 61%. |
| simulate_population() against the R lines of Additional file 1 | agrees | simulate_population(seed = 2724427) is identical to the R lines of Additional file 1 run on the same seed (100,000 rows: x, z and y all equal) |  |
| R package logitbias and its tutorial | agrees | logitbias 0.1.0: R CMD check Status: OK; tests 23 passed, 0 failed, 0 warnings, 0 skipped; tutorial rendered, TUTORIAL.md unchanged, 1 figures |  |
<!--/RESULTS-TABLE-->

The study draws its own population, and the paper gives no seed. One run is compared; how far
another population moves each value (20 more populations, seeds 1 to 20) is in
`output/tables.json` and on the results page. The sensitivity and hypothesis runs (the rule for
separated samples, a population with x of SD 1 or 1.2, samples fitted as the Design library's
`lrm` fits them) change one setting each. They test a cause and are never counted as agreement.
Values read off the published Figs 2 and 3 (each density's SD and peak, each box's quartiles and
median) are measured from the pixels through the tick calibration (`pipeline/digitize.py`;
`output/cmp/tables.json`, `read_off_published`).

Fig. 1 on the published axes hides most of our points (162 of 281 continuous and 267 of 281
discrete means fall outside them). The same series on its own y range:

![Fig. 1 of our run on its own y range](output/figs/fig1_own_range.png)

<!--CLAIMS-LINE-->
The main claim holds in part: both slopes b1 point away from zero, the continuous mean lies farther from zero than our population's coefficient (1.971) at all 281 sizes (above the paper's value 2 at 156), and the sampling distribution is skewed at small n and grows symmetric; the discrete mean lies farther from zero at 257 of 281 sizes, and the 24 others are within 2 Monte Carlo SEs of the population value. Table 1's slopes, SEs and R squared values and the figures' spreads do not come back; those causes are open: the paper's per-size means scatter less than any of the 21 populations we drew, under our rule for separated samples, and the scatter at sizes where no sample is left out already exceeds the paper's. The discrete R squared depends strongly on that rule (0.034 under ours, 0.759 under R's warning rule). The intercepts move with the population draw.
<!--/CLAIMS-LINE-->

## What the code does, against the paper

| Paper | Here |
| --- | --- |
| Population of 100,000: x ~ N(2, 0.7); z ~ Bernoulli(0.6) if x > 2.5, else Bernoulli(0.4); θ = 0.1 + 2x − 0.9z; y = 1 if a uniform draw is below plogis(θ) (Additional file 1, its R lines) | the same lines, unchanged, in `logitbias::simulate_population()`; one population, seed 2724427. Checked identical to the lines run as printed (`port`). The supplement's prose reverses its own code for y; we follow the code, which gives the positive coefficient for x |
| Samples drawn by row index without replacement (`simdata[sample(100000, 500),]`) | the same; one seed per sample size, so the result does not depend on the number of cores (`bias_simulation()`) |
| n from 100 to 1500 by 5, 1,000 samples each | the same: 281 sizes, 281,000 fits |
| A logistic regression of y on x and z in each sample (function not named; Additional file 1 points to Harrell's Design library) | `glm.fit`, binomial family, R's default control |
| Separated samples (no finite estimate) not mentioned | left out and counted: a fitted probability within 1e-8 of 0 or 1, or no convergence. All are at n ≤ 370 in our run (1,406 of 281,000). The two other rules (only the fits R warns about; every fit) are sensitivity runs |
| OLS of the coefficient on 1/n (Equation 2); Table 1 | on the 281 per-size means (`fit_bias_curve()`); the fit on all individual estimates is reported beside it |
| Kernel regression with derivatives, "automatically adapted local plug-in bandwidth"; no numbers | `lokern::lokerns` on the per-size means; its derivative against −b1/n² (sign, and log-log slope) |
| Figs 1 to 3 | base R graphics, drawn on the published axes (fitted to the published tick marks) at the published pixel size |
| (not in the paper) | the analytic first-order bias of the estimator (Cordeiro and McCullagh 1991; Firth 1993) for the same population, as an independent value of b1 (`analytic_bias()`) |

## Layout

```text
figure-reproduction/
├── main.nf, nextflow.config, requirements.txt
├── results_notes.json        labels, assumptions, causes and page text (written by hand)
├── results.json              the repository's results-check file (tools/check_results.py)
├── status_note.txt           the words after the counts in the top-level README's status cell
├── pipeline/
│   ├── fetch_inputs.sh       Additional file 1 and the three figures, SHA-256 checked
│   ├── simulate.R            the study with logitbias (main run, seed spread, x SD hypothesis runs)
│   ├── hypotheses.R          the study with samples fitted as lrm fits them (hypothesis run)
│   ├── checks.R              the port check and the kernel-derivative check
│   ├── calibrate.py          the published axes, fitted to their tick marks
│   ├── figures.R             Figs 1 to 3 on the published pixel grid, the controls, the hypothesis renders
│   ├── compare.py            Table 1, the claims, the figure scores and layout; tables.json for the page
│   ├── digitize.py           Fig. 2's densities and Fig. 3's boxes read off the published figures
│   ├── check_package_r.sh    R CMD build, R CMD check, the tutorial rerendered
│   ├── build_results.py      results_notes.json + comparison.json -> ../results.json
│   ├── build_page.py, page_template.html   the results page
│   ├── check_reproduction.py the check step
│   ├── make_results_check.py results.json for tools/check_results.py
│   ├── update_readmes.py     the results tables of the READMEs, from ../results.json
│   ├── env_versions.py       runtime versions into results.json
│   ├── check_results.py, compare_figure.py   copied from Paper2Repro v0.9.1
│   └── compare_runs.py       copied from Paper2Repro v0.5.0
├── published/                the paper's figures (CC BY 2.0) and axes.json, with the licence note
└── output/                   the committed outputs of a full run
    ├── run/                  per_n.csv (every size and coefficient), samples_fig.csv (every estimate
    │                         at the six sizes of Figs 2 and 3), fit.json (Table 1 three ways), checks.json
    ├── seeds/                seed_1.json to seed_20.json (the spread); xsd1/, hyp_xsd1.2.json and
    │                         hyp_lrm.json (the hypothesis runs)
    ├── figs/                 fig1_ours.png, fig2_ours.png, fig3_ours.png, fig1_own_range.png;
    │                         controls/ and hypotheses/ (their renders); axes_ours.csv, fig3_groups.txt
    └── cmp/                  comparison.json, tables.json, fig*_overlay.png; controls/ and
                              hypotheses/ (their overlays)
```

## Run

From the repository root, with R 4.3.3 (Ubuntu 24.04's `r-base-core`, `r-cran-knitr`,
`r-cran-rmarkdown`, `r-cran-testthat`, `pandoc` and `fonts-liberation`), lokern 1.1-12, the
package installed (`R CMD INSTALL PMC2724427/package`), Python 3.13 with `requirements.txt`, Java 21
and Nextflow 26.04.3:

```bash
nextflow run PMC2724427/figure-reproduction/main.nf --outdir results
```

This reruns the whole study and one population of the spread (seed 1), and takes the other 19
populations and the hypothesis run from `output/seeds`; the check step fails if the rerun
population differs from its committed copy. About 5 minutes on 4 cores, downloads included. CI
runs the same command (`.github/workflows/reproduce-pmc2724427.yml`) on every change to the
paper's folder. To rerun all 21 extra studies (about 50 minutes on 4 cores; the workflow's `full`
input):

```bash
nextflow run PMC2724427/figure-reproduction/main.nf --outdir results --full
```

## Pipeline steps

1. `FETCH`: Additional file 1 and the three figure files, SHA-256 checked; the figures must equal `published/`.
2. `SIMULATE`: `simulate.R`, 281,000 logistic fits on 4 cores; then `checks.R` (port check, kernel derivatives).
3. `SEEDS`: the seed spread and the hypothesis runs (only seed 1 without `--full`).
4. `FIGURES`: `calibrate.py` fits the published axes; `figures.R` draws ours, the negative controls and the hypothesis renders.
5. `COMPARE`: every field, claim and figure score; overlays; `tables.json`.
6. `PACKAGE`: `check_package_r.sh` on `../package`.
7. `RESULTS`: `../results.json`, verdicts computed by `check_results.py`.
8. `PAGE`: the results page and `report.md`.
9. `CHECK`: `check_results.py` passes, no verdict changed against the committed `../results.json`, and `compare_runs.py` finds the fresh outputs equal to `output/`. The renders (`fig*_ours.png`, `fig*_overlay.png`) are compared pixel by pixel inside the published panel boxes, the part that is scored; their titles and axis text are drawn with the machine's fonts and differ in antialiasing between machines (on the CI runner about 13,000 pixels of Fig. 1's text, none inside a box). The control, hypothesis and own-range renders are left out of that comparison; their scores are in `comparison.json` and `tables.json`, which are compared.

## Limits

- The authors' simulation code is lost. Only the population lines survive. The fitting function, the handling of separated samples, the input of the OLS fit (means or every estimate), the seed and the kernel software are not stated. Our choices are in the table above and in `../results.json`; none was tuned to the paper's numbers.
- One population is compared. The paper's population was never deposited, so its intercepts cannot come back exactly; the spread over 20 populations shows how far they move.
- The figures are compared on the published axes. Points of ours that fall outside them are clipped and counted in `output/cmp/comparison.json`.
- We could not run Harrell's Design library of 2009 (`lrm`), which Additional file 1 mentions: it no longer builds with current R. Its fitting (Newton-Raphson, at most 12 iterations, stopping when -2 log L changes by less than 0.025) is emulated in `hypotheses.R` as a hypothesis run; it moves the slopes far from the paper's.
- The paper's pre-publication history could not be searched on the Wayback Machine from this session (connection refused); the same reviewer reports and author responses on Springer's peer-review page were read. They show Additional file 1 was written after the first review, at a reviewer's request.
- Our sampling spreads at sizes where no sample is left out (n > 370) are already wider than the paper's whole residual scatter allows, and every population of the stated design gives a discrete spread above the continuous one where the paper's SEs imply the reverse. No rule for separated samples, population draw or fitting routine we tried closes Table 1's slopes, SEs and R squared values; those causes are open.
