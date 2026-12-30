// Reproduce PMC1257471 (Dettling, Gabrielson and Parmigiani 2005, "Searching for differentially expressed gene
// combinations", Genome Biology 6:R88). The authors' R package corscor is lost; the method is the R package
// PMC1257471/package (corscor), written again from the paper's text.
//
// Run from the repository root, in the repository's CI image (R 4.3.3 with jsonlite, testthat, knitr and rmarkdown;
// Python with requirements.txt):
//   nextflow run PMC1257471/figure-reproduction/main.nf --outdir results [--sources DIR]
//
// Everything is recomputed on every run (about 15 minutes on 4 cores): download the inputs and check their SHA-256;
// read the published values out of the article's vector figures; install corscor; prepare the colon, BRCA1 and
// Golub data; score all pairs, the permutation nulls (3 seeds; 2 for Golub) and the heat maps; the
// logistic-regression scores of all pairs; the simulation (20 runs); compare with the paper and draw Figs 2 to 7 on
// the published frames; check the package; write results.json and the results page; check the run against the
// committed outputs.

params.outdir = 'results'
params.python = 'python3'
params.rscript = 'Rscript'
params.sources = null

params.pipe = "${projectDir}/pipeline"
params.published = "${projectDir}/published"
params.committed = "${projectDir}/output"
params.notes = "${projectDir}/results_notes.json"
params.pkg = "${projectDir}/../package"

process FETCH {
    output:
    path 'downloads'
    script:
    """
    bash ${params.pipe}/fetch_inputs.sh downloads ${params.sources ? '--sources ' + params.sources : ''}
    """
}

process PUBLISHED {
    input:
    path downloads
    output:
    path 'published_values.json'
    script:
    """
    ${params.python} ${params.pipe}/extract_published.py ${downloads}/article.pdf published_values.json > extract.log
    """
}

process INSTALL {
    output:
    path 'rlib'
    script:
    """
    mkdir rlib
    cp -r ${params.pkg} pkgsrc
    R CMD INSTALL --no-test-load --library=rlib pkgsrc > install.log 2>&1 || { cat install.log; exit 1; }
    """
}

process PREPARE {
    input:
    path downloads
    path rlib
    output:
    path 'data', emit: data
    path 'datasets.json', emit: json
    script:
    """
    R_LIBS=rlib ${params.rscript} ${params.pipe}/prepare_data.R ${downloads} data > prepare.log
    cp data/datasets.json .
    """
}

// All pairs, the heat map and the permutation nulls of one data set. The time of one search is measured here
// for colon and BRCA1; it goes to a file of its own, which the check against the committed outputs leaves out.
process CORSCOR {
    tag "${name}"
    input:
    tuple val(name), val(seeds), val(timed)
    path data
    path published
    path rlib
    output:
    path "${name}.json", emit: json
    path "timing_${name}.json", emit: timing, optional: true
    script:
    """
    R_LIBS=rlib ${params.rscript} ${params.pipe}/run_corscor.R ${data}/${name}.rds ${name} ${name}.json ${published} 100 ${seeds} 12 \
        "${timed ? 'timing_' + name + '.json' : ''}" ${params.pipe}/paper_values.json
    """
}

process PREDICTIVE {
    tag "${name}"
    input:
    val name
    path data
    path published
    path rlib
    output:
    path "pred_${name}.json", emit: json
    path "timing_pred_${name}.json", emit: timing
    script:
    """
    R_LIBS=rlib ${params.rscript} ${params.pipe}/predictive.R ${data}/${name}.rds ${name} pred_${name}.json ${published} timing_pred_${name}.json
    """
}

process SIMULATION {
    input:
    path rlib
    output:
    path 'sim.json'
    script:
    """
    R_LIBS=rlib ${params.rscript} ${params.pipe}/simulation.R sim.json
    """
}

process EXTRA {
    input:
    path data
    path rlib
    output:
    path 'sample_size.json'
    path 'checks.json'
    script:
    """
    R_LIBS=rlib ${params.rscript} ${params.pipe}/sample_size.R ${data}/colon.rds sample_size.json
    R_LIBS=rlib ${params.rscript} ${params.pipe}/checks.R ${data} checks.json
    """
}

// Compare with the paper and draw the figures; gather every output in one folder (the layout of the committed output/)
process COMPARE {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path jsons
    output:
    path 'output', emit: out
    script:
    """
    mkdir output
    cp ${jsons} output/
    ${params.python} ${params.pipe}/compare.py ${params.pipe}/paper_values.json output ${params.published} > output/compare.log
    """
}

process PACKAGE {
    publishDir "${params.outdir}", mode: 'copy'
    output:
    path 'package.json'
    script:
    """
    bash ${params.pipe}/check_r_package.sh ${params.pkg} package.json
    test -s package.json
    """
}

process RESULTS {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path out
    path pkg
    path rlib
    output:
    path 'results.json'
    script:
    """
    R_LIBS=rlib ${params.rscript} ${params.pipe}/env_versions.R env.json
    ${params.python} ${params.pipe}/env_versions_py.py env.json
    ${params.python} ${params.pipe}/build_results.py ${params.notes} ${out}/comparison.json results.json \
        --package ${pkg} --inputs ${params.pipe}/fetch_inputs.sh --env env.json --date \$(date -u +%F)
    ${params.python} ${params.pipe}/check_results.py results.json --write --root ${projectDir}/..
    """
}

process PAGE {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path results
    path out
    output:
    path 'site', emit: site
    path 'report.md'
    script:
    """
    ${params.python} ${params.pipe}/build_page.py ${results} ${out} ${params.published} site
    ${params.python} ${params.pipe}/check_results.py ${results} --markdown --root ${projectDir}/.. > report.md || true
    """
}

process CHECK {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path results
    path out
    output:
    path 'check.json'
    script:
    """
    mkdir fresh && cp -r ${out}/* fresh/ && cp ${results} fresh/
    ${params.python} ${params.pipe}/check_reproduction.py fresh ${params.committed} ${projectDir}/.. check.json
    """
}

workflow {
    dl = FETCH()
    pub = PUBLISHED(dl)
    lib = INSTALL()
    prep = PREPARE(dl, lib)
    runs = channel.of(['colon', '1,2,3', true], ['brca1', '1,2,3', true], ['golub', '1,2', false])
    cs = CORSCOR(runs, prep.data.first(), pub.first(), lib.first())
    pm = PREDICTIVE(channel.of('colon', 'brca1'), prep.data.first(), pub.first(), lib.first())
    sim = SIMULATION(lib)
    ex = EXTRA(prep.data, lib)
    all = cs.json.mix(cs.timing, pm.json, pm.timing, sim, ex[0], ex[1], pub, prep.json).collect()
    cmp = COMPARE(all)
    pk = PACKAGE()
    res = RESULTS(cmp.out, pk, lib)
    PAGE(res, cmp.out)
    CHECK(res, cmp.out)
}
