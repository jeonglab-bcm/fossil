// Reproduce PMC545783 (Wille et al. 2004, "Sparse graphical Gaussian modeling of the isoprenoid gene
// network in Arabidopsis thaliana", Genome Biology 5:R92). The authors' code was never released; the
// method is the package PMC545783/package (ggm3), written from the paper's text (see README.md).
//
// Run from the repository root:
//   nextflow run PMC545783/figure-reproduction/main.nf --outdir results [--full] [--sources DIR]
//
// Default (CI, about 5 minutes on 4 cores, 11 on the runner): download the paper's PDF, its two expression files and the yeast
// galactose data, read the published points, curves and edges from the PDF's vector figures, run
// the three models on the isoprenoid data and the galactose application, draw every panel on the
// published one and score it, build results.json, check the package, and compare the run with the
// committed outputs. The two long computations are rerun in part and compared with the committed
// full runs: the first 3 of the 100 bootstrap replicates of the conventional model, and the first
// 2 of the 100 simulated graphs of each gamma.
// --full: recompute all 100 bootstrap replicates and all 600 simulated graphs (about 2.5 hours on
//   4 cores).
// --sources DIR: reuse a local copy of the downloads instead of fetching them.

params.outdir = 'results'
params.python = 'python3'
params.sources = null
params.full = false
params.boot = 100
params.graphs = 100
params.jobs = 2

params.pipe = "${projectDir}/pipeline"
params.committed = "${projectDir}/output"
params.published = "${projectDir}/published"
params.pkgsrc = "${projectDir}/../package/src"
params.pkg = "${projectDir}/../package"

process FETCH {
    output:
    path 'downloads'
    script:
    """
    bash ${params.pipe}/fetch_inputs.sh downloads ${params.sources ?: ''}
    """
}

process READ_PUBLISHED {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path downloads
    output:
    path 'published_values.json'
    script:
    """
    ${params.python} -I ${params.pipe}/read_published.py ${downloads}/oa/PMC545783.1.pdf published_values.json
    """
}

process BOOTSTRAP {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path downloads
    output:
    path 'bootstrap.json'
    script:
    def mode = params.full ? "--boot ${params.boot}" : "--check ${params.committed}/bootstrap.json --first 3"
    """
    PYTHONPATH=${params.pkgsrc} ${params.python} ${params.pipe}/bootstrap.py \\
        ${downloads}/oa/gb-2004-5-11-r92-s1.txt bootstrap.json --jobs ${params.jobs} ${mode}
    """
}

process SIMULATE {
    publishDir "${params.outdir}", mode: 'copy'
    output:
    path 'simulation.json'
    script:
    def mode = params.full ? "--graphs ${params.graphs}" : "--check ${params.committed}/simulation.json --first 2"
    """
    PYTHONPATH=${params.pkgsrc} ${params.python} ${params.pipe}/simulate.py simulation.json --jobs ${params.jobs} ${mode}
    """
}

// The same simulation from another seed, without the conventional model: how far two runs of our
// own code lie apart, which is the scale for the distance of our curves from the published ones.
process SIMULATE_OTHER_SEED {
    publishDir "${params.outdir}", mode: 'copy'
    output:
    path 'simulation_seed2.json'
    script:
    def mode = params.full ? "--graphs ${params.graphs}" : "--check ${params.committed}/simulation_seed2.json --first 2"
    """
    PYTHONPATH=${params.pkgsrc} ${params.python} ${params.pipe}/simulate.py simulation_seed2.json \\
        --seed 2005 --no-standard --jobs ${params.jobs} ${mode}
    """
}

process ANALYZE {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path downloads
    path bootstrap
    output:
    path 'analysis.json'
    script:
    """
    PYTHONPATH=${params.pkgsrc} ${params.python} ${params.pipe}/analyze.py \\
        ${downloads}/oa/gb-2004-5-11-r92-s1.txt ${downloads}/oa/gb-2004-5-11-r92-s2.txt ${bootstrap} analysis.json
    """
}

process GALACTOSE {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path downloads
    output:
    path 'galactose.json'
    script:
    """
    PYTHONPATH=${params.pkgsrc} ${params.python} ${params.pipe}/galactose.py \\
        ${downloads}/gal/gal.5936x20.mrna galactose.json
    """
}

process COMPARE {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path analysis
    path simulation
    path published_values
    path other_seed
    output:
    path 'comparison.json'
    path 'figures'
    script:
    """
    ${params.python} ${params.pipe}/compare.py ${analysis} ${simulation} ${published_values} ${params.published} figures ${other_seed}
    mv figures/comparison.json comparison.json
    """
}

process PACKAGE {
    publishDir "${params.outdir}", mode: 'copy'
    output:
    path 'package.json'
    script:
    """
    ${params.python} ${params.pipe}/check_package.py ${params.pkg} --json package.json || true
    """
}

process RESULTS {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path analysis
    path simulation
    path galactose
    path published_values
    path comparison
    path figures
    path package_json
    output:
    path 'results.json'
    script:
    """
    ${params.python} ${params.pipe}/build_results.py ${projectDir}/results_notes.json ${analysis} ${simulation} \\
        ${galactose} ${published_values} ${comparison} ${package_json} results.json
    mkdir -p root/figure-reproduction/output root/package/tutorial
    cp -r ${figures} root/figure-reproduction/output/figures
    cp ${params.pkg}/tutorial/TUTORIAL.md root/package/tutorial/
    ${params.python} ${params.pipe}/check_results.py results.json --write --root root
    """
}

process CHECK {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path results
    path figures
    path comparison
    path analysis
    path simulation
    path bootstrap
    path galactose
    path published_values
    path package_json
    path other_seed
    output:
    path 'report.md'
    script:
    """
    mkdir -p run root/figure-reproduction/output root/package/tutorial
    cp ${results} ${comparison} ${analysis} ${simulation} ${bootstrap} ${galactose} ${published_values} ${package_json} ${other_seed} run/
    cp -r ${figures} run/figures
    cp -r ${figures} root/figure-reproduction/output/figures
    cp ${params.pkg}/tutorial/TUTORIAL.md root/package/tutorial/
    ${params.python} ${params.pipe}/check_reproduction.py ${results} run ${params.committed} report.md root \\
        ${projectDir}/../results.json
    """
}

process BUILD_PAGE {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path results
    path figures
    output:
    path 'site'
    script:
    """
    mkdir -p site
    ${params.python} ${params.pipe}/build_page.py ${results} ${figures} ${params.published} site/index.html
    """
}

workflow {
    downloads = FETCH()
    published_values = READ_PUBLISHED(downloads)
    bootstrap = BOOTSTRAP(downloads)
    simulation = SIMULATE()
    other_seed = SIMULATE_OTHER_SEED()
    analysis = ANALYZE(downloads, bootstrap)
    galactose = GALACTOSE(downloads)
    (comparison, figures) = COMPARE(analysis, simulation, published_values, other_seed)
    package_json = PACKAGE()
    results = RESULTS(analysis, simulation, galactose, published_values, comparison, figures, package_json)
    CHECK(results, figures, comparison, analysis, simulation, bootstrap, galactose, published_values, package_json, other_seed)
    BUILD_PAGE(results, figures)
}
