# PMC2724427: Bias in odds ratios by logistic regression modelling and sample size (Nemes et al. 2009)

Nemes S, Jonasson JM, Genell A, Steineck G. Bias in odds ratios by logistic regression modelling and
sample size. *BMC Medical Research Methodology* 9:56 (2009).
[doi:10.1186/1471-2288-9-56](https://doi.org/10.1186/1471-2288-9-56),
[PMC2724427](https://pmc.ncbi.nlm.nih.gov/articles/PMC2724427/), issue
[jeonglab-bcm/fossil#72](https://github.com/jeonglab-bcm/fossil/issues/72).

The paper is © 2009 Nemes et al; licensee BioMed Central Ltd, open access under the Creative Commons
Attribution License 2.0 (<https://creativecommons.org/licenses/by/2.0>). This folder does not contain
the paper, its full text or its Additional file 1; `figure-reproduction/published/` holds its three
figures, unchanged, with that notice.

The paper shows by simulation that logistic regression pushes coefficients away from zero in small
samples, by about `b1/n`. It draws a population of 100,000 with one continuous exposure (true
coefficient 2) and one discrete exposure (-0.9), takes 1,000 samples at each size from 100 to 1500
in steps of 5, fits a logistic regression to each, and fits the mean coefficient against `1/n`
(Table 1, Fig. 1). Additional file 1 gives the R lines that draw the population; the rest of the
code was never published. We rebuilt the study as the R package [`package/`](package/)
(`logitbias`), ran it in full, and ran it again on 20 more populations to see how far a rerun moves.

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | The Nextflow pipeline: the study, the seed spread, the hypothesis tests, Figs 1 to 3 redrawn on the published pixel grid, the comparison with Table 1 and the text, and the check against the committed outputs. |
| [`package/`](package/) | `logitbias`, the study as an installable R package, with example data, tests and a [rendered tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every figure, table and claim of the paper, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

Results page: <https://jeonglab-bcm.github.io/fossil/PMC2724427/>

## Results

<!-- summary and table from results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-SUMMARY-->
2 exact, 4 agrees, 7 partly, 6 differs, 1 not attempted; 10 open causes.

For a person (`check_results.py --markdown`):

- text.r2: claims hold (c4) but the cause of the gap is open; a person decides
- text.fit_better_continuous: claims hold (c4, c7) but the cause of the gap is open; a person decides
- fig2: claims hold (c5, c10) but the cause of the gap is open; a person decides
- fig3: claims hold (c6, c10) but the cause of the gap is open; a person decides

| Item | Verdict | Measure |
| --- | --- | --- |
| Table 1, continuous variable (intercept and n⁻¹: estimate, SE, t, p) | partly | 2 of 8 fields as printed, 1 more within noise |
| Table 1, discrete variable (intercept and n⁻¹: estimate, SE, t, p) | partly | 1 of 8 fields as printed, 1 more within noise |
| Text: R² of the OLS fit, 0.963 (continuous) and 0.836 (discrete) | partly | 0 of 2 fields as printed, 1 more within noise |
| Claims recomputed from the paper's own numbers (SE = estimate / t in Table 1; P(x>2.5) of Additional file 1; the text's R² from Table 1's t and the 281 sizes; Table 1's intercepts against the population values 2 and -0.9) | differs | 4 of 9 come back from the paper's own numbers; not back: Table 1, discrete Intercept: SE = estimate / t (paper 0.00065, recomputed 0.00066); not back: Text: R² of the continuous fit from Table 1's t (86.48) and the 281 sizes the Methods state, R² = t² / (t² + 279) (paper 0.963, recomputed 0.964); not back: Text: R² of the discrete fit from Table 1's t (-37.92) and the 281 sizes the Methods state, R² = t² / (t² + 279) (paper 0.836, recomputed 0.838); not back: Methods: Table 1's continuous intercept is an unbiased estimate of the population value 2 (Additional file 1), within 2 of Table 1's SE (0.00072) (paper 2, recomputed 2.011, +15.3 SE from it); not back: Methods: Table 1's discrete intercept is an unbiased estimate of the population value -0.9 (Additional file 1), within 2 of Table 1's SE (0.00065) (paper -0.9, recomputed -0.898, +3.1 SE from it) |
| Table 1's intercepts lie within the coefficients of populations of Additional file 1's design; and on our run, our curve's intercept against our population's coefficient (Methods: the intercept is an unbiased estimate of the population value) | partly | 0 of 4 fields as printed, 2 more within noise |
| The paper against itself: Fig. 2's headings against Table 1's curve 2.011 + 23.9/n, and Fig. 3's medians against Fig. 2's densities | differs | 1 of 6 Fig. 2 headings lie within 2 SE of Table 1's curve 2.011 + 23.9/n; n=100 2.262 against 2.250 (2 SE 0.049), n=150 2.129 against 2.170 (2 SE 0.034), n=300 2.051 against 2.091 (2 SE 0.022), n=500 2.019 against 2.059 (2 SE 0.017), n=750 2.011 against 2.043 (2 SE 0.014), n=1000 2.003 against 2.035 (2 SE 0.011). 1 of 6 Fig. 3 medians lie within 2 SE of the medians of the Fig. 2 densities; n=1000 2.069 against 1.996 (7.4 SE of the difference) |
| Additional file 1: P(x>2.5) = 0.2375, in our population | agrees | 0 of 1 fields as printed, 1 more within noise |
| Abstract and Results: estimates biased away from zero, odds ratios away from one | partly | 7 of 8 fields as printed |
| Results: the fit is better for the continuous than for the discrete variable | partly | 1 of 3 fields as printed, 1 more within noise |
| Results and Fig. 2: the sampling distribution is skewed at small n and grows symmetric | exact | 2 of 2 fields as printed |
| Results and Fig. 3: extreme estimates become rarer as n grows | exact | 3 of 3 fields as printed |
| Methods: kernel regression derivatives confirm the convergence rate | partly | 2 of 4 fields as printed |
| Discussion: maximum likelihood is risky under n = 100 and adequate above 500 (Long 1997) | not attempted | not attempted |
| Fig. 1, continuous variable | differs | 0.22% within 2 px (pass 29.3%, best control 28.8%) |
| Fig. 1, discrete variable | differs | 0.00% within 2 px (pass 22.0%, best control 21.5%) |
| Fig. 2, densities at n = 100, 150, 300, 500, 750 and 1000 | differs | 13.11% within 2 px (pass 17.7%, best control 17.2%) |
| Fig. 2, the mean in each panel heading | agrees | 0 of 6 fields as printed, 6 more within noise |
| Fig. 3, box plots at the same six sizes | differs | 39.96% within 2 px (pass 47.5%, best control 47.0%) |
| simulate_population() against the R lines of Additional file 1 | agrees | simulate_population(seed = 2724427) is identical to the R lines of Additional file 1 run on the same seed (100,000 rows: x, z and y all equal) |
| R package logitbias and its tutorial | agrees | logitbias 0.1.0: R CMD check Status: OK; tests 23 passed, 0 failed, 0 warnings, 0 skipped; tutorial rendered, TUTORIAL.md unchanged, 1 figures |
<!--/RESULTS-SUMMARY-->

<!--CLAIMS-LINE-->
The main claim holds in part: both slopes b1 point away from zero, the continuous mean lies farther from zero than our population's coefficient (1.971) at all 281 sizes (above the paper's value 2 at 156), and skewness falls with n; the discrete mean lies farther from zero at 257 of 281 sizes and, pooled over all sizes, by 21 Monte Carlo SEs, and the 24 other sizes are within 2 Monte Carlo SEs of the population value. The means approach the population value only in part: the distance shrinks with n, but the limits of our curves lie 3.7 and 9.3 SEs from our population's coefficients. Table 1's slopes and SEs, the discrete R squared, Fig. 1 and the figures' spreads do not come back (the continuous R squared, 0.963 against our 0.940, is within the width of our populations' range, though above all 21 of them); those causes are open: the paper's per-size means scatter less than any of the 21 populations we drew, under our rule for separated samples, and the scatter at sizes where no sample is left out already exceeds the paper's; the published spread at n = 1000 needs twice the information any population of Additional file 1's design carries. The discrete R squared depends strongly on that rule (0.034 under ours, 0.759 under R's warning rule). The intercepts move with the population draw.
<!--/CLAIMS-LINE-->

Two claims rest on thresholds we chose, not on numbers in the paper: c7 ("discrete exposures
necessitate larger sample sizes") reads as the smallest n at which the SD of the estimates is at
most a quarter of the population coefficient, and c10 ("much lower than the standard error") as a
fitted bias |b1|/n at most half the SD of the estimates. Both also hold at a fifth and a third
(c7: continuous n = 465, discrete beyond 1500; c10: largest ratio 0.30). c7's test uses the SDs of
our run, which no item holds because the paper prints none.

The Methods say Table 1's intercept is an unbiased estimate of the population value. The paper's
own numbers do not support that sentence unless "population value" means the fitted coefficient of
the paper's finite population of 100,000, which was not deposited: against the generating values 2
and -0.9, Table 1's intercepts lie 15.3 and 3.1 of its own SEs away (`text.arithmetic`). On our
run our curve's intercepts lie 3.7 and 9.3 SE from our population's coefficients over all sizes,
and within 2 SE when fitted on the sizes where no sample is left out (`text.intercept_population`).

## Kept local, not in the repository

`PMC2724427/sources/` (git-ignored) holds the paper's full text (Europe PMC XML), Additional file 1
and the figure files. `figure-reproduction/pipeline/fetch_inputs.sh` downloads Additional file 1 and
the figures again and checks their SHA-256. The study simulates its own data, so there is no dataset
to download; the package's example data are synthetic.

## Session

`session/ledger.json` and `session/conversation.md` record the Claude Code session that made this
reproduction. It began with one prompt asking to install the Paper2Agent skills, then the kickoff
prompt; no other message was typed by a person. The ledger also counts as prompts the automated
notifications of background runs and of the pull request's CI.
