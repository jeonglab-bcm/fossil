# PMC2724427 figure reproduction

The simulation study of Nemes, Jonasson, Genell and Steineck (2009) run again in full, and Table 1,
Figs 1 to 3 and every claim in the text compared with the paper. The study is the package
[`../package`](../package) (`logitbias`); the pipeline calls it and holds no second copy.

## Results

<!-- table from results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-TABLE-->
2 exact, 4 agrees, 7 partly, 6 differs, 1 not attempted; 10 open causes.

For a person (`check_results.py --markdown`):

- text.r2: claims hold (c4) but the cause of the gap is open; a person decides
- text.fit_better_continuous: claims hold (c4, c7) but the cause of the gap is open; a person decides
- fig2: claims hold (c5, c10) but the cause of the gap is open; a person decides
- fig3: claims hold (c6, c10) but the cause of the gap is open; a person decides

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Table 1, continuous variable (intercept and n⁻¹: estimate, SE, t, p) | partly | 2 of 8 fields as printed, 1 more within noise | The intercept is the population draw: 2.011 lies inside the range of our 21 populations (1.962 to 2.023; ours 1.966), so that field is within noise. The n⁻¹ slope and both SEs are not: b1 is 26.7 to 30.0 over 20 populations (ours 29.0) against 23.9, and the SEs are about 1.6 times the paper's because our per-size means scatter more. That scatter comes from sizes where no sample is left out: from n > 370 alone our residual variance is already 1.21 times the whole of the paper's, so no rule for separated samples can close it. Nor can any population of Additional file 1's design: the information bound at n = 1000 is an SD of 0.250 for our population (0.248 to 0.256 for 20 more), our sample SD is 0.253, and the published Fig. 2 spread of 0.177 needs 2.0 times that information. For comparison, the analytic first-order bias of our population (not a number from our run) is 23.8 for the continuous and -10.7 for the discrete coefficient, and our simulated b1 of 29.0 lies above it. A 1/n² term does not account for the excess: with b2/n² added, b1 is 28.8 (SE 1.4) and b2 is 24 (SE 172). Fitted on the larger sizes only, b1 is 27.6 (SE 1.3, 2.9 SE above 23.9) from n > 370 and 25.4 (SE 1.7, within 1 SE of 23.9) from n > 500; so the excess comes from the sizes below 500, but its form is not a 1/n² term. A population with x of SD 1 comes closer (b1 25.2, SE 0.307) but contradicts Additional file 1's SD 0.7 and its P(x>2.5) = 0.2375. |
| Table 1, discrete variable (intercept and n⁻¹: estimate, SE, t, p) | partly | 1 of 8 fields as printed, 1 more within noise | The intercept is the population draw: -0.898 lies inside the range of our 21 populations (-0.956 to -0.855), so that field is within noise. The slope does not come back: -1.9 here and -2.4 to -5.7 over 20 populations against -9.524, with SEs 2 to 3 times the paper's. Leaving out separated samples pulls the small-n means of the discrete coefficient toward zero; keeping the fits R does not warn about pushes them far away (b1 -67). The SEs cannot come back by any such rule: from the sizes where no sample is left out (n > 370) alone our residual variance is 2.26 times the whole of the paper's, and every population of the stated design gives a discrete SD above the continuous one (1.15 to 1.28 times at n = 1000) where the paper's SEs imply 0.91 times. The analytic first-order bias of our population is -10.7 (not a number from our run). Fitted on the larger sizes only, where separated samples no longer act, the discrete b1 is -13.6 (SE 1.4) from n > 370, 2.9 SE beyond the paper's -9.524, and -11.6 (SE 2.0) from n > 500, 1.0 SE beyond it and 0.4 SE from the analytic -10.7 (tables.json, higher_order); the flat slope over all sizes comes from the small sizes. The information bound at n = 1000 gives a discrete SD of 0.304, 1.22 times the continuous 0.250, for our population (tables.json, information). |
| Text: R² of the OLS fit, 0.963 (continuous) and 0.836 (discrete) | partly | 0 of 2 fields as printed, 1 more within noise | Ours 0.940 and 0.034 against 0.963 and 0.836. Over 20 populations the continuous R squared runs 0.926 to 0.955: the paper's 0.963 lies above that range, but within its width (0.029) of our value, so it is within noise. The discrete runs 0.04 to 0.22, and 0.836 is not within noise. The R squared of the fit to all estimates is 0.015 and below 0.001, so the paper fitted the means. Our per-size means scatter more around the curve than the paper's, most for the discrete coefficient, and the scatter at sizes where no sample is left out already exceeds the paper's. Under R's warning rule the discrete R squared is 0.759, so the discrete value depends strongly on the rule for separated samples. A population with x of SD 1 gives 0.960 and 0.566. The paper's values are its adjusted R², cut to three decimals (text.arithmetic); our adjusted R² differs from ours by less than 0.001. Follows table1. |
| Claims recomputed from the paper's own numbers (SE = estimate / t in Table 1; P(x>2.5) of Additional file 1; the text's R² from Table 1's t and the 281 sizes; Table 1's intercepts against the population values 2 and -0.9) | differs | 4 of 9 come back from the paper's own numbers; not back: Table 1, discrete Intercept: SE = estimate / t (paper 0.00065, recomputed 0.00066); not back: Text: R² of the continuous fit from Table 1's t (86.48) and the 281 sizes the Methods state, R² = t² / (t² + 279) (paper 0.963, recomputed 0.964); not back: Text: R² of the discrete fit from Table 1's t (-37.92) and the 281 sizes the Methods state, R² = t² / (t² + 279) (paper 0.836, recomputed 0.838); not back: Methods: Table 1's continuous intercept is an unbiased estimate of the population value 2 (Additional file 1), within 2 of Table 1's SE (0.00072) (paper 2, recomputed 2.011, +15.3 SE from it); not back: Methods: Table 1's discrete intercept is an unbiased estimate of the population value -0.9 (Additional file 1), within 2 of Table 1's SE (0.00065) (paper -0.9, recomputed -0.898, +3.1 SE from it) | Recomputed from the paper's own numbers alone, 4 of 9 come back. In Table 1 the discrete intercept's printed estimate and t (-0.898, -1369.34) imply an SE of 0.000656, printed as 0.00065 (cut, not rounded); the other three SEs and P(x>2.5) come back. The text's R² values do not come back from Table 1's t and the 281 sizes the Methods state: R² = t² / (t² + 279) gives 0.964 (t 86.48) and 0.838 (t -37.92) against the printed 0.963 and 0.836. Read as ordinary R², they would imply 290 and 284 points. The adjusted R² (what R's summary.lm prints beside R²) cut to three decimals, as the discrete intercept's SE is cut, gives 0.963 and 0.836 exactly: the paper printed the adjusted R², cut, and labelled it R². The Methods say the intercept is an unbiased estimate of the population value (2 and -0.9 in Additional file 1 and the Fig. 1 caption); Table 1's own intercepts and SEs put 2.011 at 15.3 SE from 2 and -0.898 at 3.1 SE from -0.9, so the paper's own numbers do not support that sentence unless 'population value' means the fitted coefficient of its finite population of 100,000, which was not deposited and cannot be checked. Table 1's intercepts lie inside the coefficients of our 21 populations of the same design (text.intercept_population, which uses our populations and so is a value item of its own). |
| Table 1's intercepts lie within the coefficients of populations of Additional file 1's design; and on our run, our curve's intercept against our population's coefficient (Methods: the intercept is an unbiased estimate of the population value) | partly | 0 of 4 fields as printed, 2 more within noise | Table 1's intercepts lie within our 21 populations' coefficients (within noise), but on our run the Methods statement fails over all 281 sizes: our curve's intercept lies 3.7 SE below our population's coefficient for the continuous exposure (1.9663 against 1.9705) and 9.3 SE from it for the discrete (-0.8551 against -0.8405; claims c2 and c9). The gap comes from the small sizes, where samples without a finite estimate are left out (the paper does not say how it handled them): fitted on the sizes where no sample is left out (n > 370) the intercepts lie 1.5 SE (1.9680) and 0.7 SE (-0.8393) from our population's coefficients, and on n > 500 0.2 and 0.3 SE (tables.json, higher_order). |
| The paper against itself: Fig. 2's headings against Table 1's curve 2.011 + 23.9/n, and Fig. 3's medians against Fig. 2's densities | differs | 1 of 6 Fig. 2 headings lie within 2 SE of Table 1's curve 2.011 + 23.9/n; n=100 2.262 against 2.250 (2 SE 0.049), n=150 2.129 against 2.170 (2 SE 0.034), n=300 2.051 against 2.091 (2 SE 0.022), n=500 2.019 against 2.059 (2 SE 0.017), n=750 2.011 against 2.043 (2 SE 0.014), n=1000 2.003 against 2.035 (2 SE 0.011). 1 of 6 Fig. 3 medians lie within 2 SE of the medians of the Fig. 2 densities; n=1000 2.069 against 1.996 (7.4 SE of the difference) | The paper's figures and Table 1 do not agree with each other, and the origin is open. Fig. 2's headings are means of 1,000 estimates at six sizes; Table 1's curve 2.011 + 23.9/n gives the means it implies. With the Monte Carlo SE of each heading taken from the SD read off the published panel (0.177 at n = 1000), the headings at n = 300 to 1000 lie 3.6 to 5.6 SEs below the curve (2.003 at n = 1000 against 2.035, 2 SE 0.011), the one at n = 150 2.4 SEs, and only n = 100 within 2 SEs. With our own, wider SDs in place of the read-off ones (0.253 at n = 1000), n = 300 to 1000 still lie 2.4 to 4.0 SEs below. Within one population of the stated design such gaps do not occur (our 21 runs: at most 0.025 at n = 300 to 1000), but between two populations they do: over the 420 ordered pairs of our 21 populations, one population's means against another's curve span every one of the paper's six gaps, and 11% of pairs give a mean gap over n = 150 to 1000 as large as the paper's (-0.037). So Fig. 2 and Table 1 may come from different populations or runs; nothing in the paper says so. Fig. 3's medians, read off the published boxes, lie above the medians of the published Fig. 2 densities at every size, and by more than 2 SEs of the difference of two independent medians at five of six (3.2 to 7.4 SEs; 0.8 at n = 100) (2.069 against 1.996 at n = 1000, SE 0.0099). Different populations do not account for that: only 1 of the 420 pairs gives a mean gap as large as the paper's (0.078), and the gap at n = 150 (0.096) lies outside the range of all pairs. No comparison of Fig. 3 with Table 1 is made here. |
| Additional file 1: P(x>2.5) = 0.2375, in our population | agrees | 0 of 1 fields as printed, 1 more within noise |  |
| Abstract and Results: estimates biased away from zero, odds ratios away from one | partly | 7 of 8 fields as printed | The paper says the bias is 'a systematic one, bias away from null' and gives no per-size statement; 'at every size' is our reading of 'systematic', and the pooled fields test the sentence over all sizes at once. The continuous mean is farther from zero than our population's coefficient (1.971) at all 281 sizes; it is above the paper's population value 2 at 156 of 281. Both slopes b1 point away from zero, and the fitted odds ratios at n = 100 lie farther from one than at large n for both exposures. Pooled over the 281 sizes, the mean lies farther from zero than our population's coefficient by 0.052 (69 Monte Carlo SE) for the continuous and 0.018 (21 SE) for the discrete coefficient. The discrete mean is farther from zero than our population's -0.840 at 257 of 281 sizes; it is closer at n = 100 to 120, where leaving out separated samples pulls it toward zero, and at 19 larger sizes (170 and 535 to 1500). Each of those 24 gaps is within 2 Monte Carlo SEs of the mean. Under R's warning rule n = 100 to 120 move away from zero, but 19 sizes (305, and the same 18 from 535 up) stay closer to zero, within noise of the population value, so the 'every size' field fails under that rule as well. Every one of the 24 sizes is within Monte Carlo noise of the population value, so with 1,000 samples per size the 'every size' field cannot be resolved: it depends on the noise of single sizes, not on a setting. |
| Results: the fit is better for the continuous than for the discrete variable | partly | 1 of 3 fields as printed, 1 more within noise | The comparison holds on our run (R² 0.940 against 0.034), but because our discrete fit is nearly flat (R² 0.034), not because the paper's values come back: the continuous R² is within noise (0.963 against 0.940, within the width of our 21 populations' range, 0.926 to 0.955), the discrete is not (0.836 against 0.034; 0.04 to 0.22 over our populations). The cause of the discrete gap is that of text.r2, open: our per-size means scatter more around the curve than the paper's, most for the discrete coefficient, and the discrete R² depends strongly on the rule for separated samples (0.759 under R's warning rule). |
| Results and Fig. 2: the sampling distribution is skewed at small n and grows symmetric | exact | 2 of 2 fields as printed |  |
| Results and Fig. 3: extreme estimates become rarer as n grows | exact | 3 of 3 fields as printed |  |
| Methods: kernel regression derivatives confirm the convergence rate | partly | 2 of 4 fields as printed | The continuous coefficient's kernel derivative has the sign of -b1/n² everywhere and falls as n to the power -2.07. The discrete check fails under our rule (sign changes, log-log slope -1.28): our discrete means have almost no 1/n trend (b1 -1.9, R² 0.03, see table1.discrete). Under R's warning rule the slope falls in the band (-2.43) but the sign still changes at a quarter of the sizes; with every fit kept neither holds. No rule we tried passes both discrete fields. |
| Discussion: maximum likelihood is risky under n = 100 and adequate above 500 (Long 1997) | not attempted | not attempted | A citation of Long (1997), not a result of the paper. |
| Fig. 1, continuous variable | differs | 0.22% within 2 px (pass 29.3%, best control 28.8%) | The panel does not come back from our population, and its cause is open. Scored in data units, 0.22% of the published panel's columns lie within 2 px of our curve, against a pass mark of 29.3%, and below the wrong input, the other exposure's Table 1 curve put on this scale (11.7%), so the panel differs. The pass mark comes from the paper's own curve shifted up by 1% of the axis (28.8%) and with its bias ×1.1 (27.7%); the paper's own curve scores 39.2% and passes. Our curve runs below the published centre line (median offset -0.039, RMS distance 0.037), and 162 of our 281 means (all below) fall outside the published axes. Two controls built on our series draw nothing inside the axes (the other exposure's means and curve, 0.2% of its columns inside, and the means with the bias taken out, none), so they are listed off the axes and replaced by the same kinds built on Table 1's curve; our other near misses land partly inside (22% to 46% of their columns) and score 0% to 1.3%. Over our 20 other populations of the same design, the panel's noise band, the share runs 0% to 31%: seed 14 (31.0%) passes the pass mark, seed 1 (28.3%) and seed 9 (22.8%) do not, and ours ranks 19th of 21 by RMS distance. Seed 14's b1 is 27.8 against Table 1's 23.9, so the one population that passes the panel misses Table 1. On the ink (supporting detail) ours scores 13.0%, below the ink pass mark of 30.8% and below three of our own near misses. Seed 1's render passes the ink score (55.6%), a hypothesis run, not agreement, as does our series moved to Table 1's intercept (53.3%); both miss the published curve in data units (28.3% and 7.5% of columns), because the ink rewards a cloud of means that overlaps the published one even where the curve misses. That is why the ink does not set the verdict. |
| Fig. 1, discrete variable | differs | 0.00% within 2 px (pass 22.0%, best control 21.5%) | The panel does not come back. Scored in data units, none of the published panel's columns lie within 2 px of our curve (0%), against a pass mark of 22.0%; the two wrong inputs score 0% (the continuous exposure's means and curve put on this scale) and 17.7% (the continuous exposure's Table 1 curve put on this scale), so ours is no better than a wrong input and the panel differs. Our curve runs above the published centre line (median offset +0.054, RMS distance 0.060), and all 267 of our means outside the published axes lie above its upper limit (-0.891); the 14 that stay inside are at n = 125 to 480. Five controls built on our series (bias ×1.1 and ×0.9, shifted up and down, the bias taken out) lie wholly above the axes and measure nothing in this panel, so they are listed off the axes and replaced by the same kinds built on Table 1's curve, which set the pass mark (bias ×1.1, 21.5%); the paper's own curve scores 39.7% and passes. Our population's discrete coefficient is -0.840 (Table 1 -0.898) and our means have almost no 1/n trend (see table1.discrete). Over our 20 other populations, the panel's noise band, the share runs 0% to 8.9% (seed 7), all below the pass mark, and ours has the largest RMS distance of the 21. On the ink (supporting detail) ours scores 0.46%, below the wrong input; the ink passes our series moved to Table 1's intercept (23.0% against the ink's 19.8% mark), a hypothesis run whose curve misses in data units (0%), and seed 1's render scores 5.7% on the ink although its curve runs below the published one (median offset -0.028). The README shows our series on its own range (output/figs/fig1_own_range.png). |
| Fig. 2, densities at n = 100, 150, 300, 500, 750 and 1000 | differs | 13.11% within 2 px (pass 17.7%, best control 17.2%) | Our densities are wider and lower. Read off the published panels, the SD of the published density at n = 1000 is 0.177 (peak 2.31) against 0.252 for ours (peak 1.68), and 1.3 to 1.5 times wider at every size; over 21 populations our sample SD at n = 1000 is 0.25 to 0.27. Our curves also run past the published x limits: 1 to 15 estimates per panel (0.1% to 1.8% of the density mass) fall outside them (comparison.json, outside_axes). Panel by panel our score is below a wrong input at n = 100, 300 and 750 and below a near miss at n = 150, 500 and 1000 (comparison.json, per_panel). A kernel bandwidth 0.8 or 1.25 times ours does not help. A population with x of SD 1 (SD 0.20) or 1.2 (SD 0.18) narrows them; SD 1 raises the pooled score from 13% to 54%, but it is not the setting Additional file 1 states. No population of Additional file 1's design can give the published spread: the information bound at n = 1000 is an SD of 0.248 to 0.256, and 0.177 needs twice that information (tables.json, information). |
| Fig. 2, the mean in each panel heading | agrees | 0 of 6 fields as printed, 6 more within noise | Each heading is a mean of 1,000 random estimates and is printed to three decimals, so it cannot come back exactly. Each of the six headings lies within the noise band of our value: the width of the range of our 21 populations' means at that size (0.06 to 0.17). Five of six also lie inside the range itself; at n = 150 the paper's 2.129 lies 0.006 below our lowest (2.135). The headings sit closer to our means than to Table 1's curve (text.figures_vs_table1). |
| Fig. 3, box plots at the same six sizes | differs | 39.96% within 2 px (pass 47.5%, best control 47.0%) | Our boxes are taller and our medians lower. Read off the published boxes, the IQR at n = 1000 is 0.235 against our 0.322 (1.37 times), and 1.3 to 1.5 times at every size; the published medians are 2.069 to 2.193, above the medians of the published Fig. 2 densities (text.figures_vs_table1), while ours are 1.98 to 2.15. 21 of our estimates fall below the published y axis (9 at n = 100, lowest -1.19; 12 at n = 150, lowest -0.21) and are drawn clipped (comparison.json, outside_axes). The control shifted up by 1% of the axis scores better than ours, so the level is part of the gap. A population with x of SD 1 raises the score from 40% to 61%. No population of Additional file 1's design can give the published spread: the information bound at n = 1000 is an SD of 0.248 to 0.256, and 0.177 needs twice that information (tables.json, information). |
| simulate_population() against the R lines of Additional file 1 | agrees | simulate_population(seed = 2724427) is identical to the R lines of Additional file 1 run on the same seed (100,000 rows: x, z and y all equal) |  |
| R package logitbias and its tutorial | agrees | logitbias 0.1.0: R CMD check Status: OK; tests 23 passed, 0 failed, 0 warnings, 0 skipped; tutorial rendered, TUTORIAL.md unchanged, 1 figures |  |
<!--/RESULTS-TABLE-->

The study draws its own population, and the paper gives no seed. One run is compared; how far
another population moves each value (20 more populations, seeds 1 to 20) is in
`output/cmp/tables.json` and on the results page. The sensitivity and hypothesis runs (the rule for
separated samples, a population with x of SD 1 or 1.2, samples fitted as the Design library's
`lrm` fits them) change one setting each. They test a cause and are never counted as agreement.
Values read off the published Figs 2 and 3 (each density's SD and peak, each box's quartiles and
median) are measured from the pixels through the tick calibration (`pipeline/digitize.py`;
`output/cmp/tables.json`, `read_off_published`).

Fig. 1 is scored in data units (the share of the published panel's columns whose centre line lies
within 2 px of our curve), the sharper comparison Paper2Repro names when the ink score cannot
decide. Its controls are the ones that land inside the published axes: our series' near misses
where they do, and the same kinds of error put on the paper's own Table 1 curve, which itself scores
39% and 40% and passes. The ink score, both ways as for Figs 2 and 3, is kept as supporting detail.

Fig. 1 on the published axes hides most of our points (162 of 281 continuous and 267 of 281
discrete means fall outside them). The same series on its own y range:

![Fig. 1 of our run on its own y range](output/figs/fig1_own_range.png)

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
│   ├── other_population.py   seed 1's per-size means and curve, for Fig. 1's noise-band picture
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
- The paper's pre-publication history could not be searched on the Wayback Machine from this session (the connection was reset); the same reviewer reports and author responses on Springer's peer-review page were read. They show Additional file 1 was written after the first review, at a reviewer's request.
- Our sampling spreads at sizes where no sample is left out (n > 370) are already wider than the paper's whole residual scatter allows, and every population of the stated design gives a discrete spread above the continuous one where the paper's SEs imply the reverse. The information bound says why: at n = 1000 the large-sample SD of the continuous coefficient is 0.248 to 0.256 for every population of Additional file 1's design we drew (ours 0.250, our sample SD 0.253), and the 0.177 read off the published Fig. 2 needs twice that information; reading Additional file 1 another way (intercept -0.1, or its prose's reversed rule for y) does not change that (`output/cmp/tables.json`, `information`). No rule for separated samples, population draw or fitting routine we tried closes Table 1's slopes, SEs and the discrete R squared; those causes are open.
