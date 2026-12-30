"""Write results_notes.json (the hand-written part of results.json). Kept as code so the long
inventory stays readable; run it after editing, then stamp the skill block with skill_version.py."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "results_notes.json"
old = json.loads(OUT.read_text()) if OUT.exists() else {}

S3 = "https://pmc-oa-opendata.s3.amazonaws.com/PMC3098087.1/"
inputs = []
for line in (HERE.parent / "pipeline" / "fetch_inputs.sh").read_text().split("<<LIST\n")[1].split("\nLIST")[0].splitlines():
    sha, name, url, *_ = line.split()
    inputs.append({"name": name, "url": url.replace("$S3/", S3), "sha256": sha})

A = {
    "simulation": [
        {"what": "Each simulated data set is a training set of 80 and separate test sets drawn from the same distributions, with round(80 k1train) Class 1 samples; the paper splits 100 samples into 80 and 20.", "source": "our_choice"},
        {"what": "Random seeds: one per setting and replicate (from the setting's name); the paper's seeds are not given.", "source": "our_choice"},
        {"what": "Replicates: 1,000 per setting, as in the paper, for the null case at p = 40 and the alternative case at p = 1000 (Figs 1 and 5's first column, Additional files 1, 3 and 11); 500 for every other setting and 200 for Additional file 6 and the hypothesis tests (compute budget). The tolerance uses our replicate count and the paper's.", "source": "our_choice"},
        {"what": "Ties: DLDA and DQDA give ties to Class 1 (as sma::stat.diag.da); k-NN breaks ties at random (class::knn); PLR breaks ties at 0.5 at random (as stated).", "source": "our_choice"},
        {"what": "RF: randomForest defaults (500 trees, mtry = sqrt(p)) with classwt = the training class proportions, as stated; RF-THR classifies as Class 1 when the vote share exceeds k1train.", "source": "paper"},
        {"what": "SVM: e1071::svm, linear kernel, scale = FALSE, class.weights = the training class proportions (as stated) and the default cost 1 (not stated).", "source": "our_choice"},
        {"what": "PAM: pamr.train with its default 30 thresholds; the largest threshold with the smallest training error (as stated).", "source": "paper"},
        {"what": "PLR: stepPlr::plr with lambda = 1 (as stated), Class 1 coded 1.", "source": "paper"},
        {"what": "AUC scores: share of neighbour votes (k-NN), difference of the two discriminants (DLDA, DQDA), vote share (RF), decision value (SVM), posterior (PAM), fitted probability (PLR). The paper says only that Hmisc was used.", "source": "our_choice"},
        {"what": "A predictive value has no value in a replicate whose denominator is 0 (PV1 when PA1 = 0 and PA2 = 1). Means are over the replicates where the value exists; a cell the paper prints as NA or NaN counts as equal when some of our replicates have no value.", "source": "our_choice"},
    ],
    "corrections": [
        {"what": "Over-sampling draws the max(n1, n2) - min(n1, n2) replicated minority samples with replacement; down-sizing keeps min(n1, n2) majority samples drawn without replacement.", "source": "our_choice"},
        {"what": "MultDS: 101 down-sized sets, t-test selection of 40 variables inside each, majority vote (as stated). At k1train = 0.5 no sample is left out, so all 101 classifiers are the same.", "source": "paper"},
        {"what": "Variable centering is applied to the training set the classifier is fitted on (after over- or down-sizing, inside each MultDS set) and to the test set separately.", "source": "our_choice"},
        {"what": "Predictive values use the original training proportion (k1train), also after a correction.", "source": "our_choice"},
    ],
    "alt_centring": [
        {"what": "Sample centring: the null case (Figs 1 and 2) and Fig. 4 centre the samples, as their captions say; the alternative-case settings of Fig. 3 and of the files that reuse them (Fig. 5, Additional files 3-6, 8, 10 and 11), whose captions state no normalization, are run without centring, although the Results say the samples were centred 'if not otherwise stated'. With pDE = p, centring the samples removes the whole class difference, while the paper's Fig. 3 right panels keep it.", "source": "found_by_search",
         "sensitivity": "With the samples centred, {nc_fig3_c} of {nc_fig3_cn} of the p = 40 and pDE = p points of Fig. 3 match, {nc_af4_c} of {nc_af4_n} of Additional file 4 and {nc_af5_c} of {nc_af5_n} of Additional file 5 (against {nc_fig3}, {nc_af4} and {nc_af5} without). At p = 1000 with pDE = 20 the printed table goes the other way: with the samples centred {nc_af3_c} of {nc_af3_n} cells of Additional file 3 and {nc_af11_c} of {nc_af11_n} points of Additional file 11 match, against {nc_af3} and {nc_af11} without (1,000 replicates each); one setting is kept for all the alternative-case results. Results that depend on it: Fig. 3, Fig. 5 and Additional files 3-6, 8, 10 and 11."},
    ],
    "pam_over": [
        {"what": "PAM after over-sampling keeps the class prior of the original training set (pi of Eq. 3, the population share, which over-sampling does not change); pamr's default would take the equal shares of the over-sampled set. Down-sizing and MultDS keep pamr's default (the balanced set's shares).", "source": "found_by_search",
         "sensitivity": "With pamr's default prior, PAM after over-sampling loses its bias (Additional file 8, k1train 0.1: PA {pp_af8_a}; Additional file 9, k1train 0.05: PA1 {pp_af9_a}) while the paper's keeps it ({pp_af8_p}, {pp_af9_p}); with the original prior {pp_af8_b} and {pp_af9_b}. The same rule after down-sizing would undo down-sizing for PAM (Additional file 8, k1train 0.2: PA1 {pd_af8_b} against the paper's {pd_af8_p}; pamr's default {pd_af8_a}), so it is not applied there. Results that depend on it: PAM in Additional files 8 and 9 and the over-sampling claim."},
    ],
    "er": [
        {"what": "Data: the BRB-ArrayTools project of Sotiriou et al. (2003) in the NCI BRB data archive; its RawData, ProcessedLog and FilteredAndNormalizedLog arrays are identical (median-centred log ratios); missing values set to 0, as stated.", "source": "our_choice"},
        {"what": "Each of the 500 draws per design takes the training samples and 20 test samples per class without replacement from the ER+ and ER- tumours; class 1 is ER+; predictive values use the training proportion of ER+.", "source": "our_choice"},
        {"what": "Fig. 6 and Additional file 12 draw the designs at their ER+ share (50, 66.7, 80, 85.7, 90% with 5 ER-; 50, 66.7, 75, 81.8% with 10 ER-); each plotted point is matched to the nearest design.", "source": "read_from_figure", "sensitivity": "The nearest design is at least 4 points of ER+ share away from the next; a wrong match would put a point 5 or more points off in x."},
    ],
    "figure_values": [
        {"what": "Published values are read from the vector figures: the paper's markers and the supplements' polyline vertices, mapped through each panel's tick marks (largest tick-fit residual below 0.0002 in y); points within 0.0005 of ours count as equal for reading error.", "source": "our_choice"},
        {"what": "Monte Carlo tolerance: |ours - paper| <= printed + z sqrt(se_ours^2 + se_paper^2), se = SD / sqrt(replicates), with the paper's SD where printed and ours otherwise, the paper's 1,000 (500 for the breast cancer data) replicates, and z the Bonferroni value for a 5% chance of any false miss in the item.", "source": "our_choice"},
    ],
    "mu_grid": [
        {"what": "The mu2 grid of Fig. 4 is 0, 0.1, ..., 2.0 and 3, read from the figure's markers; Methods gives 0.1, 0.2, ..., 1.9, 2, 3 and Results 0, 0.25, ..., 2, 2.5, 3.", "source": "read_from_figure",
         "sensitivity": "All 22 plotted x positions fall within 0.0002 of this grid; neither printed grid fits them (0.25 steps would put 13 of the 22 points off the grid)."},
    ],
    "pi": [
        {"what": "Prediction-interval ends are our 2.5th and 97.5th percentiles over replicates (R's quantile type 7); with a 20-sample test set they move in steps of 0.05, and they count as equal within one step.", "source": "our_choice"},
    ],
    "claims": [
        {"what": "Words such as 'about' are read as within 0.05; each claim's reading is stated in its fields and recomputed from the paper's own values first (text.arithmetic).", "source": "our_choice"},
    ],
}


PARTS = {
    "svm": {"category": "undocumented_setting",
            "summary": "SVM: the paper gives no cost, and its class weights ('the proportion of samples from each class') leave the direction open. With the default cost 1 our SVM is less biased than the paper's in the simulations (Additional file 3, k1train 0.1: PA1 {svm_af3_ours} against 0.03; there the weights change nothing at cost 1). A smaller cost with the stated weights brings Additional file 3 back (cost 0.1: {svm_c01_af3}; 0.03: {svm_c003_af3}) but sends the null case of Fig. 2 to 0 (cost 0.1: {svm_c01_null} against 0.038). On the breast cancer data the stated weights go the wrong way (20 ER+ / 5 ER-, PA ER-: {svm_prop_er} at cost 1 against 0.6); weights inverse to the class sizes with cost 0.1 give {svm_inv_er} there but {svm_inv_er45} at 45 ER+ / 5 ER- (paper 0.49). Weights taken from the original rather than the over-sampled training set change nothing ({svm_over_w}). A wider search (6 costs, 3 weightings, 8 items; output/svm_grid_search.json) finds no setting that improves every item: cost 0.05 with the stated weights fits Additional file 3, inverse weights fit Additional file 13, neither fits Figs 1 and 2. Our run keeps cost 1 with the stated weights.",
            "evidence": ["figure-reproduction/output/hypotheses.json"],
            "hypotheses": [
                {"hypothesis": "SVM: default cost (1) with weights equal to the class proportions, as stated", "test": "Our main run; hypotheses.R grid, cost 1", "result": "rejected"},
                {"hypothesis": "SVM: a smaller cost with the stated weights", "test": "hypotheses.R: costs 0.001-1 on Additional file 3 (k1train 0.1, 0.2) and the null case of Fig. 2 (k1train 0.2)", "result": "inconclusive"},
                {"hypothesis": "SVM: weights inverse to the class proportions", "test": "hypotheses.R: the same grid on the simulations and on 20 ER+ / 5 ER- and 45 ER+ / 5 ER-", "result": "inconclusive"},
                {"hypothesis": "SVM: one cost (1, 0.3, 0.1, 0.05, 0.03, 0.01) and weighting (stated, inverse, none) for all results", "test": "One-off search on 17 simulation settings and 3 breast cancer designs, scored on every SVM point of Figs 1, 2 and Additional files 3, 4, 6, 8, 9, 13 (output/svm_grid_search.json)", "result": "rejected"},
                {"hypothesis": "SVM: e1071 of 2009 (1.5-19, the R 2.8.1 era) treats class.weights differently", "test": "Its svm.R and Rsvm.c match the weights to the level names and scale the cost of each class, as e1071 1.7-14 does", "result": "rejected"}],
            "status": "open"},
    "dqda_auc": {"category": "undocumented_setting",
                 "summary": "DQDA's AUC: lower than the paper's when the simulated training set is very imbalanced (Additional file 3, k1train 0.1: {dqda_auc_ours} against 0.91). The paper does not say which score it ranked. Ranking by the ratio of the two discriminants gives the paper's AUC at every k1train of Additional file 3 ({dqda_ratio}), but on the breast cancer data, where the DQDA discriminants are often negative (the log-variance term), it gives {dqda_er_ratio} at 20 ER+ / 5 ER- and {dqda_er45_ratio} at 45 ER+ / 10 ER- against the paper's 0.86 and 0.92, which the difference (ours) gives ({dqda_er_diff}, {dqda_er45_diff}). No score of the five fits both tables; our run keeps the difference.",
                 "evidence": ["figure-reproduction/output/hypotheses.json (dqda_auc, dqda_auc_er)"],
                 "hypotheses": [
                     {"hypothesis": "DQDA's AUC ranks the ratio of the discriminants", "test": "hypotheses.R: DQDA on the same data, AUC by five scores, Additional file 3 (k1train 0.1-0.5) and Additional file 13 (20/5, 45/10)", "result": "rejected"},
                     {"hypothesis": "DQDA's AUC ranks the predicted class", "test": "The same: 0/1 scores give 0.56 at k1train 0.1", "result": "rejected"},
                     {"hypothesis": "DQDA's AUC ranks the difference of the discriminants (ours)", "test": "Our run: Additional file 13's nine DQDA AUC cells match, Additional file 3 misses at k1train 0.1", "result": "inconclusive"}],
                 "status": "open"},
    "nocenter": {"category": "undocumented_setting",
                 "summary": "Sample centring in the alternative case: we run Fig. 3's settings without centring the samples (an assumption, see the simulation assumptions). Of the p = 40 and pDE = p points, where centring matters, ours match {nc_fig3} of {nc_fig3_n} in Fig. 3, {nc_af4} of {nc_af4_n} in Additional file 4 and {nc_af5} of {nc_af5_n} in Additional file 5; with the samples centred, as the Results' default would have it, {nc_fig3_c}, {nc_af4_c} and {nc_af5_c} (200 replicates). Centring the samples over 40 variables of which half or all are shifted removes most of the class difference. What still misses is the SVM, PAM at pDE = p, and the k1train = 0.95 end at pDE = 20, where the paper's PA1 is a little lower than either of our runs.",
                 "evidence": ["figure-reproduction/output/comparison.json (fig3.hyp_centred, af4.hyp_centred, af5.hyp_centred)"],
                 "hypotheses": [
                     {"hypothesis": "Fig. 3's settings were computed without centring the samples", "test": "Our run against compare.py's centred_* settings (200 replicates) on the p = 40 and pDE = p points", "result": "supported"},
                     {"hypothesis": "The samples were centred, as the Results' default says", "test": "compare.py: the same points against the centred_* settings", "result": "rejected"}],
                 "status": "explained"},
    "center_p1000": {"category": "undocumented_setting",
                     "summary": "Sample centring at p = 1000 with pDE = 20: the paper's results for this one setting do not share one centring. We run the alternative case without centring (the assumption that brings back Fig. 3's p = 40 and pDE = p panels); Fig. 3's p = 1000 panel and Additional file 4's agree ({nc_fig3_p1000} of {nc_fig3_p1000_n} and {nc_af4_p1000} of {nc_af4_p1000_n} points without centring, {nc_fig3_p1000_c} and {nc_af4_p1000_c} with). But Additional files 3 and 11, the same setting as Fig. 5's first column, fit the centred samples: {nc_af3_c} of {nc_af3_n} cells and {nc_af11_c} of {nc_af11_n} points with centring, {nc_af3} and {nc_af11} without (1,000 replicates each). So does the text's down-sizing claim at k1train 0.1 (PA1 about 0.70): 5-NN {dn_5nn} and PLR {dn_plr} without centring, {dnc_5nn} and {dnc_plr} with (500 replicates). The differences are about 0.01 to 0.02 in PA. The paper apparently ran Fig. 3 and Fig. 5 (whose captions both omit the normalization) separately, one without and one with centring; we keep one setting for the whole alternative case.",
                     "evidence": ["figure-reproduction/output/comparison.json (af3.hyp_centred, af11.hyp_centred, fig3.hyp_centred_p1000, af4.hyp_centred_p1000)", "figure-reproduction/output/summary.csv (centred_down_p1000_k0.10)"],
                     "hypotheses": [
                         {"hypothesis": "Additional files 3 and 11 and the down-sizing claim were computed with the samples centred", "test": "compare.py and claims: every cell and point against the centred_alt20_p1000 and centred_down_p1000_k0.10 settings (same replicate counts as ours)", "result": "supported"},
                         {"hypothesis": "Fig. 3 and Additional file 4 were computed with the samples centred at p = 1000 too", "test": "compare.py: their p = 1000, pDE = 20 points against the centred_alt20_p1000 settings", "result": "rejected"},
                         {"hypothesis": "One centring setting fits all alternative-case results", "test": "The two tests above and the p = 40 and pDE = p points of Fig. 3 and Additional files 4 and 5", "result": "rejected"}],
                     "status": "explained"},
    "over_test": {"category": "paper_error",
                  "summary": "Over-sampling, overall PA: Fig. 5's over-sampling PA is the PA of a test set as imbalanced as the training set (k1 PA1 + (1 - k1) PA2 from our class-specific means: {ot_fig5_i} of {ot_fig5_n} points match, against {ot_fig5_b} for the balanced test set the caption implies), while Additional file 8, which repeats the panel for all classifiers, uses the balanced test set ({ot_af8_b} of {ot_af8_n} against {ot_af8_i}). The two figures disagree; we compare with the balanced test set.",
                  "evidence": ["figure-reproduction/output/comparison.json (fig5.hyp_over_test, af8.hyp_over_test)"],
                  "hypotheses": [
                      {"hypothesis": "Fig. 5's over-sampling PA uses a test set as imbalanced as the training set", "test": "compare.py: PA from our class-specific means with k1test = k1train", "result": "supported"}],
                  "status": "explained"},
    "over_order": {"category": "undocumented_setting",
                   "summary": "Over-sampling, DLDA and DQDA: the paper's DLDA and DQDA are hardly changed by over-sampling, ours lose some PA. Selecting the variables on the original training set and fitting on the over-sampled one gives the paper's DLDA and DQDA PA at k1train 0.2 ({ord_dlda_b} and {ord_dqda_b}; paper {ord_dlda_p}, {ord_dqda_p}; ours, selecting on the over-sampled set as the Methods describe, {ord_dlda_a} and {ord_dqda_a}), but it puts 1-NN back on its no-correction value (PA1 {ord_1nn_b}), while the paper's 1-NN does move with over-sampling ({ord_1nn_p}; ours {ord_1nn_a}). Over all k1train (one-off search, 200 replicates) the same change also lowers the match of 3-NN and 5-NN in Additional files 8 and 9 (Additional file 9: 468 of 684 points against 552). No order fits all classifiers; our run follows the Methods.",
                   "evidence": ["figure-reproduction/output/hypotheses.json (over_k0.20, af9_k0.25)"],
                   "hypotheses": [
                       {"hypothesis": "Over-sampling: variables were selected before over-sampling", "test": "hypotheses.R: the same data, selection on the original training set, k1train 0.2; and a one-off rerun of every over-sampling setting", "result": "rejected"},
                       {"hypothesis": "Over-sampling: variables were selected on the over-sampled set, as the Methods describe", "test": "Our main run", "result": "inconclusive"}],
                   "status": "open"},
    "pam_prior": {"category": "undocumented_setting",
                  "summary": "PAM with over-sampling: the paper's PAM stays fully biased after over-sampling (Additional file 8, k1train 0.1: PA {pp_af8_p}; Additional file 9, k1train 0.05: PA1 {pp_af9_p}). With pamr's default prior, the equal class shares of the over-sampled set, ours does not ({pp_af8_a}, {pp_af9_a}); keeping the prior of the original training set, as our run does (an assumption), gives {pp_af8_b} and {pp_af9_b}. The same prior after down-sizing would undo down-sizing (Additional file 8, k1train 0.2: PA1 {pd_af8_b} against {pd_af8_p}), so it is used after over-sampling only.",
                  "evidence": ["figure-reproduction/output/hypotheses.json (over_k0.10, af9_k0.05, down_k0.20)"],
                  "hypotheses": [
                      {"hypothesis": "PAM kept the class prior of the original training set after over-sampling", "test": "hypotheses.R: PAM refitted on the same over-sampled sets with prior = original class shares", "result": "supported"},
                      {"hypothesis": "PAM kept the original prior after down-sizing too", "test": "hypotheses.R: down_k0.20", "result": "rejected"},
                      {"hypothesis": "PAM's threshold chosen by 10-fold CV or as the smallest with minimal training error", "test": "hypotheses.R: the same sets", "result": "rejected"}],
                  "status": "explained"},
    "pam_thr": {"category": "undocumented_setting",
                "summary": "PAM without correction: our PAM is slightly more biased than the paper's near balance in the null case (Fig. 1, k1train 0.45: PA1 {pt_null_a} against 0.27) and at 45 ER+ / 5 ER- (PA ER- {pt_er_a} against 0.53). The paper says the threshold was the one with the smallest training error, not which one of the ties. The smallest tied threshold gives {pt_null_s} and {pt_er_s}; 10-fold CV {pt_null_cv} and {pt_er_cv}; equal class priors {pt_null_e} and {pt_er_e}. None fits both. Without variable selection (Additional file 6) the difference runs the other way: the paper's PAM puts nearly every sample in the majority class (k1train 0.2: PA {pt_af6_p}), ours less so ({pt_af6_a}).",
                "evidence": ["figure-reproduction/output/hypotheses.json (pam_null_k0.45, pam_er_45_5)"],
                "hypotheses": [
                    {"hypothesis": "PAM: the smallest of the thresholds with the smallest training error", "test": "hypotheses.R, null k1train 0.45 and 0.55, ER 45/5", "result": "inconclusive"},
                    {"hypothesis": "PAM: the threshold chosen by 10-fold cross-validation", "test": "The same", "result": "rejected"},
                    {"hypothesis": "PAM: equal class priors", "test": "The same", "result": "rejected"}],
                "status": "open"},
    "pi": {"category": "nondeterminism",
           "summary": "Prediction intervals: a few interval ends miss by two steps of 0.05, nearly all lower ends at the smallest training sets ({pi_fig6} of {pi_fig6_n} ends of Fig. 6 and {pi_af12} of {pi_af12_n} of Additional file 12 match). The lower 2.5th percentile of 500 draws rests on its 13 lowest values, which the paper's draws (unknown seeds) and ours place differently. Other interval definitions fit worse: mean -/+ 1.96 SD matches {pi_fig6_norm} and {pi_af12_norm}, 5th and 95th percentiles {pi_fig6_q90} and {pi_af12_q90}.",
           "evidence": ["figure-reproduction/output/comparison.json (fig6.pi, fig6.pi.normal, fig6.pi.q90, af12, af12.normal, af12.q90)"],
           "hypotheses": [
               {"hypothesis": "The intervals are mean -/+ 1.96 SD", "test": "compare.py: fig6.pi.normal, af12.normal", "result": "rejected"},
               {"hypothesis": "The intervals are 90% (5th and 95th percentiles)", "test": "compare.py: fig6.pi.q90, af12.q90", "result": "rejected"}],
           "status": "open"},
    "sel09": {"category": "unknown",
              "summary": "Selection of the non-null variables (data not shown in the paper): with mu2 = 1.5 our t test keeps all 20 in {sel_shares} of runs at k1train 0.5, 0.6, 0.7, 0.8 and 0.9. 'Almost all simulations' holds up to 0.8, not at 0.9, where the minority class has 8 samples; pooled over the five it is {sel_pooled}. The paper shows no numbers to compare with.",
              "evidence": ["figure-reproduction/output/claims.json (text.fig4_selection)"],
              "hypotheses": [
                  {"hypothesis": "The statement pools the five training imbalances", "test": "Share pooled over k1train 0.5-0.9 in our run", "result": "rejected"},
                  {"hypothesis": "The statement refers to the balanced or mildly imbalanced training sets", "test": "Our run: 0.95 or more up to k1train 0.8", "result": "inconclusive"}],
              "status": "open"},
    "rf_thr": {"category": "unknown",
               "summary": "RF-THR in the null case (data not shown in the paper): the text says the dependence on imbalance diminished but did not disappear; in our run without selection (p = 40, the setting of Fig. 1, which the test uses) RF-THR's PA1 is flat ({rf_thr_ours} at k1train 0.1 and 0.9), so it disappears. Without the class weights it is {rf_thr_nocw}, and with >= at the cutoff {rf_thr_ge}. With selection (Fig. 2's p = 1000 and 10000) it does not disappear: RF-THR's PA1 rises from {rfthr_p1000_1} to {rfthr_p1000_9} and from {rfthr_p10000_1} to {rfthr_p10000_9} (RF: {rf_p1000_1} to {rf_p1000_9}, {rf_p10000_1} to {rf_p10000_9}), so the sentence holds there; the paper does not say which p it means. PLR-THR behaves as the text says.",
               "evidence": ["figure-reproduction/output/hypotheses.json (rf_thr_null)"],
               "hypotheses": [
                   {"hypothesis": "RF-THR without the stated class weights", "test": "hypotheses.R: null case, p = 40, k1train 0.1 and 0.9", "result": "rejected"},
                   {"hypothesis": "RF-THR with >= instead of > at the cutoff", "test": "The same", "result": "{rf_thr_ge_result}"},
                   {"hypothesis": "The sentence describes the null case with selection (Fig. 2, p = 1000 and 10000)", "test": "Our run: RF-THR's PA1 at k1train 0.1 and 0.9 in null_p1000 and null_p10000", "result": "inconclusive"}],
               "status": "open"},
    "pi_multds": {"category": "nondeterminism",
                  "summary": "MultDS at 45 ER+ / 5 ER-: our lower ER+ interval limits sit at 0.60 for most classifiers, one 0.05 step below the paper's 0.65, so 'above 0.60' fails by one step; the ER- half of the statement is not supported by the paper's own Additional file 12 either. The interval ends move in steps of 0.05 and rest on the lowest 13 of 500 draws (see the intervals of Fig. 6).",
                  "evidence": ["figure-reproduction/output/claims.json (text.er_multds_pi)", "figure-reproduction/output/comparison.json (af12)"],
                  "hypotheses": [
                      {"hypothesis": "The intervals are mean -/+ 1.96 SD", "test": "compare.py: af12.normal", "result": "rejected"},
                      {"hypothesis": "The intervals are 90% (5th and 95th percentiles)", "test": "compare.py: af12.q90", "result": "rejected"}],
                  "status": "open"},
    "edge": {"category": "metric_resolution",
             "summary": "Values near 0 or 1: a few points where our replicates are all or nearly all 0 or 1, so the Monte Carlo tolerance is close to 0, and the paper's values differ from ours by less than 0.003.",
             "evidence": ["figure-reproduction/output/comparison.json"], "status": "explained"},
}


def compose(*keys):
    parts = [PARTS[k] for k in keys]
    if len(parts) == 1:
        return parts[0]
    return {"category": parts[0]["category"],
            "summary": " ".join(f"({i + 1}) {p['summary']}" for i, p in enumerate(parts)),
            "evidence": sorted({e for p in parts for e in p.get("evidence", [])}),
            "hypotheses": [h for p in parts for h in p.get("hypotheses", [])],
            "status": "open" if any(p["status"] == "open" for p in parts) else "explained"}


CAUSES = {
    "fig12": compose("svm", "pam_thr", "edge"),
    "nocenter": compose("nocenter"),
    "edge": compose("edge"),
    "fig5": compose("over_test", "over_order", "edge"),
    "af3": compose("svm", "dqda_auc", "center_p1000"),
    "af11": compose("center_p1000"),
    "center_p1000": compose("center_p1000"),
    "af45": compose("nocenter", "svm"),
    "svm": compose("svm"),
    "af8": compose("svm", "pam_prior", "over_order", "over_test"),
    "af9": compose("pam_prior", "svm", "over_order"),
    "er_pi": compose("pi"),
    "pi_multds": compose("pi_multds"),
    "pam_prior": compose("pam_prior"),
    "af6": compose("svm", "pam_thr", "edge"),
    "svm_pam": compose("svm", "pam_thr"),
    "sel09": compose("sel09"),
    "rf_thr": compose("rf_thr"),
    "af12": compose("svm", "pam_thr", "pi"),
    "af13": compose("svm", "pam_thr"),
    "af1": {"category": "paper_error",
            "summary": "Additional file 1 prints the same PA, PA1, PA2, PV1 and PV2 (and SDs) for all nine classifiers; they are PLR's: the paper's own Fig. 1 and Fig. 2 (same settings, p = 40) show other values for the other eight (RF and PAM PA1 near 0 at k1train 0.1, DLDA near 0.2), which our run reproduces. Those cells are listed as paper errors; the AUC columns, which differ by classifier, and PLR's cells are compared.",
            "evidence": ["figure-reproduction/output/published_values.json (af1 against fig1 and fig2)", "figure-reproduction/output/comparison.json"],
            "status": "explained"},
    "af10": {"category": "paper_error",
             "summary": "Additional file 10's caption says the test sets held 500 samples, but its interval ends all sit on a 0.05 grid, which only a 20-sample test set gives. Compared with our 20-sample test sets, {af10_hits} of {af10_n} interval ends match within one step; with 500-sample test sets, {af10_500_hits} of {af10_500_n}.",
             "evidence": ["figure-reproduction/output/comparison.json (af10, af10.ntest500)"],
             "hypotheses": [{"hypothesis": "The intervals come from 20-sample test sets, not 500", "test": "Compare the bar ends with our percentiles for both test sizes", "result": "supported"}],
             "status": "explained"},
}

paper = {"id": "PMC3098087", "title": "Class prediction for high-dimensional class-imbalanced data",
         "citation": "Blagus R, Lusa L. Class prediction for high-dimensional class-imbalanced data. BMC Bioinformatics 11:523 (2010)",
         "doi": "10.1186/1471-2105-11-523", "license": "CC BY 2.0"}


def fig(id_, label, src, sets, **kw):
    d = {"id": id_, "label": label, "kind": "figure", "source": "reconstructed", "method": "values", "from": f"comparison:{src}",
         "assumptions_from": sets, "outputs": kw.pop("outputs", [f"figure-reproduction/output/{src.split('.')[0]}_ours.png", f"figure-reproduction/output/{src.split('.')[0]}_overlay.png"]),
         # figures.py draws our means on a copy of the published picture (its own axes and ticks).
         "layout": {"drawn_on_published": True}}
    d.update(kw)
    return d


def table(id_, label, src, sets, **kw):
    d = {"id": id_, "label": label, "kind": "table", "source": "reconstructed", "method": "values", "from": f"comparison:{src}", "assumptions_from": sets}
    d.update(kw)
    return d


def claim(id_, label, src="reconstructed", sets=("simulation", "claims"), **kw):
    d = {"id": id_, "label": label, "kind": "value", "source": src, "method": "values", "from": f"claims:{id_}", "assumptions_from": list(sets),
         "exceptions_rule": "arithmetic"}
    d.update(kw)
    return d


def none(id_, label, kind, category, summary, evidence):
    return {"id": id_, "label": label, "kind": kind, "source": "none", "method": "none",
            "cause": {"category": category, "summary": summary, "evidence": evidence, "status": "explained"}}


SIM = ["simulation", "figure_values"]
items = [
    fig("fig1", "Fig. 1: null case, p = 40, no selection; PA, PA1, PA2 against k1train (nine classifiers)", "fig1", SIM, cause_from="fig12"),
    fig("fig2", "Fig. 2: null case, G = 40 of p = 40, 1000, 10000; PA1 (nine classifiers)", "fig2", SIM, cause_from="fig12"),
    fig("fig3", "Fig. 3: alternative case, pDE = 20 or p, G = 40; PA1 (1-NN, DLDA, PLR)", "fig3", SIM + ["alt_centring"], cause_from="nocenter"),
    fig("fig4", "Fig. 4: overall PA against mu2, k1train 0.5-0.9, centred samples or variables (1-NN, DLDA, PLR)", "fig4", SIM + ["mu_grid"], cause_from="edge"),
    fig("fig5", "Fig. 5: no correction, over-sampling, down-sizing, MultDS; PA, PA1, PA2 (3-NN, DLDA, PLR)", "fig5", SIM + ["corrections", "alt_centring"], cause_from="fig5"),
    fig("fig6", "Fig. 6: ER status, class-specific PA, no correction and MultDS (3-NN, DLDA, PLR), means", "fig6", ["er", "corrections", "figure_values"], cause_from="er_pi"),
    fig("fig6.pi", "Fig. 6: 95% prediction intervals of the class-specific PA", "fig6.pi", ["er", "corrections", "figure_values", "pi"], cause_from="er_pi"),
    table("af1", "Additional file 1: null case, p = 40, balanced test sets of 20 and 500; PA, PA1, PA2, PV1, PV2, AUC", "af1", SIM, exceptions_rule="af1_plr_columns", cause_from="af1"),
    none("af2", "Additional file 2: eight variable-selection methods under the null and alternative", "figure", "undocumented_setting",
         "The paper does not give the settings of the eight selection methods (SAM, WSS and the others), and the figure's panels are not labelled with them in a way we could match to settings; not attempted.",
         ["Methods: 'We observed this behavior not only for t-test with equal variances but also for other commonly used parametric and non-parametric variable selection methods (Additional File 2)'; no settings are given."]),
    table("af3", "Additional file 3: alternative case, p = 1000, pDE = 20, mu2 = 1, test sets of 20 and 500; all measures", "af3", SIM + ["alt_centring"], cause_from="af3"),
    fig("af4", "Additional file 4: Fig. 3 left for all nine classifiers", "af4", SIM + ["alt_centring"], cause_from="af45"),
    fig("af5", "Additional file 5: Fig. 3 right (pDE = p) for all nine classifiers", "af5", SIM + ["alt_centring"], cause_from="af45"),
    fig("af6", "Additional file 6: no variable selection (G = p = 1000), Fig. 5 first column; PA, PA1, PA2 (nine classifiers)", "af6", SIM + ["alt_centring"], cause_from="af6"),
    fig("af7", "Additional file 7: Fig. 4 for all nine classifiers", "af7", SIM + ["mu_grid"], cause_from="svm"),
    fig("af8", "Additional file 8: Fig. 5 for all nine classifiers (MultDS for six)", "af8", SIM + ["corrections", "alt_centring", "pam_over"], cause_from="af8"),
    fig("af9", "Additional file 9: over-sampling with centred variables, balanced test set; PA, PA1, PA2 (nine classifiers)", "af9", SIM + ["corrections", "pam_over"], cause_from="af9"),
    fig("af10", "Additional file 10: 95% prediction intervals of the overall PA, four corrections (3-NN, DLDA, RF, PLR; MultDS not run for RF)", "af10", SIM + ["corrections", "pi", "alt_centring"], cause_from="af10", cause_always=True),
    fig("af11", "Additional file 11: RF-THR and PLR-THR; PA, PA1, PA2", "af11", SIM + ["alt_centring"], cause_from="af11"),
    fig("af12", "Additional file 12: Fig. 6 for all nine classifiers, 95% prediction intervals (MultDS with centred variables run for 3-NN, DLDA and PLR only)", "af12", ["er", "corrections", "figure_values", "pi"], cause_from="af12"),
    table("af13", "Additional file 13: ER status, no correction; all measures, nine classifiers", "af13", ["er", "figure_values"], cause_from="af13"),
    table("af14", "Additional file 14: ER status, MultDS; all measures, nine classifiers", "af14", ["er", "corrections", "figure_values"], cause_from="svm"),
    claim("text.null_balanced", "Text: null case, PA = 0.5 and AUC = 0.5 with balanced test sets"),
    claim("text.fig2_1nn", "Text: 1-NN, k1train 0.1, G = 40: PA1 0.02 / 0.00, PA2 0.98 / 1.00 (p = 1000 / 10000)"),
    claim("text.selection_bias", "Text: variable selection biases most classifiers further towards the majority class"),
    claim("text.most_sensitive_null", "Text: RF, SVM and PAM most sensitive to imbalance without selection", cause_from="svm"),
    claim("text.dlda_least_sensitive", "Text: DLDA shows the smallest decrease in minority-class PA", sets=("simulation", "claims", "alt_centring")),
    claim("text.fig4_balanced", "Text: balanced training set, PA reaches 1 at mu2 between 1 and 1.5"),
    claim("text.fig4_imbalanced", "Text: highly imbalanced training set needs mu2 >= 2"),
    claim("text.fig4_selection", "Text: all non-null variables selected in almost all runs when mu2 >= 1.5", cause_from="sel09"),
    claim("text.variable_centering", "Text: centring the variables worsens PA on imbalanced data"),
    claim("text.oversampling", "Text: over-sampling changes little; only 3-NN and 5-NN benefit, 1-NN not at all", cause_from="pam_prior", sets=("simulation", "corrections", "claims", "alt_centring", "pam_over")),
    claim("text.downsizing", "Text: down-sizing at k1train 0.1 gives PA about 0.70 in both classes; full data PA1 = 0", cause_from="center_p1000", sets=("simulation", "corrections", "claims", "alt_centring")),
    claim("text.pam_downsizing", "Text: PAM, k1train 0.2, PA1 0.5 to 0.8 with down-sizing", sets=("simulation", "corrections", "claims", "alt_centring")),
    claim("text.downsizing_pi", "Text: down-sizing prediction intervals 0.8-1.0 (k1train 0.5) and 0.50-0.90 (0.10)", sets=("simulation", "corrections", "pi", "claims", "alt_centring")),
    claim("text.multds_flat", "Text: MultDS PA flat for k1train 0.20-0.80", sets=("simulation", "corrections", "claims", "alt_centring")),
    claim("text.multds_k01", "Text: MultDS at k1train 0.1, PA about 0.85, interval 0.7-1.0", sets=("simulation", "corrections", "pi", "claims", "alt_centring")),
    claim("text.multds_vs_down", "Text: MultDS consistently better than down-sizing", sets=("simulation", "corrections", "claims", "alt_centring")),
    claim("text.thr_null", "Text: RF-THR and PLR-THR reduce but do not remove the dependence on imbalance (null case)", cause_from="rf_thr"),
    claim("text.data_counts", "Text: 99 tumours, 7650 probes, ER- 34 / ER+ 65, grade 54 / 45", src="public_data", sets=("er",)),
    claim("text.er_20_5", "Text: ER, 20 ER+ / 5 ER-: PA ER+ > 0.90, PA ER- 0.2-0.6, PV and AUC ranges", sets=("er", "claims"), cause_from="svm_pam"),
    claim("text.er_downsizing", "Text: ER down-sizing, class-specific PA about 0.75 (5 per class) and 0.85 (10 per class)", sets=("er", "corrections", "claims")),
    claim("text.er_oversampling", "Text: ER over-sampling, gap of 0.22 between class-specific PA (DQDA, 20 ER+ / 10 ER-)", sets=("er", "corrections", "claims")),
    claim("text.er_multds_pi", "Text: ER, MultDS lower interval limits above 0.60 for most classifiers; down-sized intervals include 0.50", sets=("er", "corrections", "pi", "claims"), cause_from="pi_multds"),
    claim("text.pam_multds", "Text: ER, PAM benefits the most from MultDS", sets=("er", "corrections", "claims")),
    claim("text.er_variable_centering", "Text: ER, centring the variables increases the bias", sets=("er", "claims")),
    none("text.grade", "Text: grade 1-2 against 3: overall PA about 0.60 and 0.70, minority PA 0.10-0.20", "value", "undocumented_setting",
         "The training and test sizes of the grade problem are not stated and its results are 'data not shown'; not attempted.",
         ["Results: 'Grade of breast cancer was more difficult to predict than ER status (overall PA about 0.60 using the small balanced training set and about 0.70 when using the larger training set, data not shown)'."]),
    none("methods.equations", "Equations 1-6: classification rules and measures", "value", "not_a_result",
         "Definitions, not results: they are implemented in multds (dlda, dqda, evaluate, predictive_values) and checked by the port check and the package tests.",
         ["package/R/classifiers.R", "package/R/metrics.R"]),
    {"id": "text.arithmetic", "label": "Claims in the text recomputed from the paper's own figures and tables", "kind": "code_check", "source": "papers_data", "method": "check", "from": "arithmetic"},
    {"id": "port", "label": "DLDA and DQDA against sma::stat.diag.da (the code the paper used); AUC against Hmisc", "kind": "code_check", "source": "port", "method": "check", "from": "port"},
    {"id": "package", "label": "R package multds and its tutorial", "kind": "code_check", "source": "reconstructed", "method": "check", "from": "package",
     "outputs": ["package/tutorial/TUTORIAL.md"]},
]

PAGE = {
    "lede": "Blagus and Lusa ran their simulations and the breast cancer analysis in R and published them in 2010 without the code. In November 2026 we rebuilt both from the paper (an R package, multds, with the nine classifiers, the three corrections and the measures) and reran the settings the figures and tables need, except MultDS for RF, SVM and PAM (and, with centred variables, for six classifiers), which our compute budget left out. Of {items} results, {exact} are exact, {agrees} agree, {partly} partly agree, {differs} differ and {not_attempted} were not attempted. Two unstated settings were found by search and are used throughout: the alternative-case simulations run without sample centring (which brings Fig. 3 back in full, while Additional files 3 and 11 fit centred samples slightly better), and PAM keeps the original class prior after over-sampling. Every gap has a cause; {open_causes} stay open, chiefly the SVM's unstated cost, PAM's tie rule, DLDA and DQDA after over-sampling, DQDA's AUC score, RF-THR in the null case and the tails of a few prediction intervals.",
    "label_rows": [["fig-fig1", "Figs 1 and 2", ["fig1", "fig2"]], ["fig-fig3", "Fig. 3", ["fig3"]], ["fig-fig4", "Fig. 4", ["fig4"]],
                   ["fig-fig5", "Fig. 5", ["fig5"]], ["fig-fig6", "Fig. 6", ["fig6", "fig6.pi"]],
                   ["tables", "Additional files 1, 3, 13, 14", ["af1", "af3", "af13", "af14"]],
                   ["fig-af4", "Additional files 4 to 12", ["af4", "af5", "af6", "af7", "af8", "af9", "af10", "af11", "af12"]],
                   ["items", "Claims in the text", ["text.null_balanced", "text.selection_bias", "text.oversampling", "text.downsizing", "text.multds_vs_down", "text.er_20_5"]]],
    "tables_caption": "Every cell of the four tables in the additional files: the simulations of Additional files 1 and 3 and the breast cancer tables 13 and 14.",
    "items_caption": "Each result of the paper, with the verdict computed from results.json and, for each one that is not exact, why.",
    "claims_line": "The main conclusions hold in our run: the classifiers are biased towards the majority class, variable selection adds to the bias, over-sampling helps little for most classifiers, and down-sizing and above all multiple down-sizing remove most of the bias, on the simulations and the breast cancer data. The claims that miss come from the SVM, RF-THR in the null case without selection, selection at k1train 0.9, two down-sized values that fit centred samples, and a few interval ends.",
    "came_back": [
        ["The null case", "Figs 1 and 2: every classifier except the SVM and, near balance, PAM came back within Monte Carlo error at p = 40, 1000 and 10000 ({fig1_hits} of {fig1_n} and {fig2_hits} of {fig2_n} points)."],
        ["The corrections", "Down-sizing and MultDS (Fig. 5, Additional files 8 and 10) came back point by point for every classifier we ran except the SVM; Additional file 10's intervals match a 20-sample test set ({af10_hits} of {af10_n} ends), not the 500 its caption says."],
        ["Variable selection and the number of variables", "Fig. 3 came back point by point ({fig3_hits} of {fig3_n}) once its samples are left uncentred, including the panels where every variable differs."],
        ["The thresholds", "RF-THR and PLR-THR (Additional file 11): {af11_hits} of {af11_n} points; the ones that miss sit about 0.01 above the paper's, which centred samples would give (see the centring assumption)."],
        ["The breast cancer data", "The Sotiriou arrays came back from the NCI archive: 99 tumours, 7650 probes, 34 ER- and 65 ER+. Fig. 6 came back {fig6_hits} of {fig6_n} means; Additional file 14 (MultDS) {af14_hits} of {af14_n} cells."],
        ["The code the paper used", "DLDA and DQDA are sma's stat.diag.da; our versions give identical predictions, and our AUC equals Hmisc's."],
    ],
    "buried": [
        "The R scripts. The paper names the packages and released no code; no copy was found.",
        "The SVM's cost and the direction of its class weights. No single setting of 18 tried fits the simulations and the breast cancer tables at once.",
        "PAM's tie rule for the threshold. Our PAM is a little more biased near balance and at 45 ER+ / 5 ER-; neither the smallest tied threshold, cross-validation nor equal priors fits both.",
        "The seeds. A few prediction-interval ends, set by the 13 lowest of 500 draws, land two steps of 0.05 from the paper's.",
    ],
    "matched_intro": "What the paper does not say, what it says that its figures contradict, and what we chose. Each was tested against the paper's own values.",
    "matched": [
        ["Sample centring", "The Results centre the samples 'if not otherwise stated', but Fig. 3's caption, unlike those of Figs 1, 2, 4 and 6, states no normalization, and with pDE = p centring removes the whole class difference. We run the alternative case without it (found by search): Fig. 3 then comes back in full, against few points with centring. Additional files 3 and 11 and one down-sizing claim, at p = 1000, fit centred samples instead, about 0.01 in PA apart; the paper seems to have run Fig. 3 and Fig. 5 separately. We keep one setting."],
        ["PAM after over-sampling", "Keeps the class prior of the original training set (the population share of Eq. 3), found by search: with pamr's default, the equal shares of the over-sampled set, PAM loses the bias the paper's keeps. Not after down-sizing, where it would undo the correction the paper shows."],
        ["Order of over-sampling and selection", "Selecting on the original training set fits the paper's DLDA and DQDA after over-sampling but not its 1-NN, 3-NN or 5-NN; our run follows the Methods (selection on the over-sampled set)."],
        ["Fig. 5's test set", "Its over-sampling PA is that of a test set as imbalanced as the training set; Additional file 8, the same panel for all nine classifiers, uses a balanced one."],
        ["DQDA's AUC", "Ranking the ratio of the two discriminants fits Additional file 3 but not the breast cancer table (Additional file 13), which the difference fits; we keep the difference."],
        ["Additional file 1", "Prints PLR's PA1, PA2 and PV1 for all nine classifiers; those cells are listed as paper slips and the rest compared."],
        ["Tolerance", "The printed precision plus a Bonferroni multiple of the combined Monte Carlo standard error: our SD over our replicate count, plus the paper's SD (ours where it prints none) over the paper's replicate count."],
    ],
    "closing": "Blagus and Lusa, 2010. The simulations and the breast cancer analysis came back in November 2026, from the paper alone.",
}

notes = {
    "paper": paper,
    "run": {"date": "2026-11-17", "pipeline": "PMC3098087/figure-reproduction/main.nf",
            "command": "nextflow run PMC3098087/figure-reproduction/main.nf --outdir results", "inputs": inputs},
    "session": {"ledger": "session/ledger.json"},
    "skill": old.get("skill", {}),
    "assumption_sets": A,
    "causes": CAUSES,
    "items": items,
    "page": PAGE,
}
OUT.write_text(json.dumps(notes, indent=1, ensure_ascii=False) + "\n")
print(f"{OUT}: {len(items)} items")
