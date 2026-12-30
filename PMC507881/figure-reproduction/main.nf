// Reproduce PMC507881 (Kato, Hata, Banerjee, Futcher and Zhang 2004, "Identifying combinatorial regulation of
// transcription factors and binding motifs"). The authors' program was never released; the method is the package
// PMC507881/package (combireg), written from the paper and the archived methods pages of its website.
//
// Run from the repository root, with the pinned requirements and the package installed:
//   pip install -r PMC507881/figure-reproduction/requirements.txt ./PMC507881/package
//   nextflow run PMC507881/figure-reproduction/main.nf --outdir results [--sources DIR]
//
// Every step runs every time (about 2 minutes): the downloads (the article, Lee 2002's ChIP p-values, two SGD
// genome releases, Cho 1998's expression data), each checked by SHA-256; Tables 1 and 2 and the numbers of the
// text read again from the article and checked against the committed copy; the whole method on the paper's data;
// the same with one unstated setting changed at a time (four variants); every printed value compared; the claims
// tested; the package check; results.json; the results page; and the check of the fresh run against the committed
// outputs. The values read from the archived website are the committed published/*.json: the Wayback Machine is
// not queried by the pipeline (pipeline/fetch_inputs.sh --wayback fetches the pages for a check by hand).

params.outdir = 'results'
params.python = 'python3'
params.sources = null

params.pipe = "${projectDir}/pipeline"
params.published = "${projectDir}/published"
params.paper = "${projectDir}/.."

process FETCH {
    output:
    path 'downloads'
    script:
    """
    bash ${params.pipe}/fetch_inputs.sh downloads ${params.sources ? '--sources ' + params.sources : ''}
    """
}

process ARTICLE_VALUES {
    input:
    path downloads
    output:
    path 'article/article_values.json'
    script:
    """
    ${params.python} ${params.pipe}/extract_published.py ${downloads}/PMC507881.1.txt - article --check ${params.published}
    """
}

process ANALYZE {
    publishDir "${params.outdir}/figure-reproduction/output", mode: 'copy'
    input:
    path downloads
    output:
    path 'analysis.json'
    script:
    """
    ${params.python} ${params.pipe}/analyze.py ${downloads} ${params.published} analysis.json
    """
}

process VARIANT {
    input:
    path downloads
    each variant
    output:
    path "analysis_${variant}.json"
    script:
    """
    ${params.python} ${params.pipe}/analyze.py ${downloads} ${params.published} analysis_${variant}.json --variant ${variant}
    """
}

process COMPARE {
    publishDir "${params.outdir}/figure-reproduction/output", mode: 'copy'
    input:
    path analysis
    path variants, stageAs: 'variants/*'
    path article
    output:
    path 'comparison.json'
    path 'tables.csv'
    script:
    """
    ${params.python} ${params.pipe}/compare.py ${params.published} ${analysis} variants comparison.json --csv tables.csv
    """
}

process CLAIMS {
    publishDir "${params.outdir}/figure-reproduction/output", mode: 'copy'
    input:
    path analysis
    path comparison
    output:
    path 'claims.json'
    script:
    """
    ${params.python} ${params.pipe}/claims.py ${analysis} ${comparison} claims.json
    """
}

process PACKAGE {
    publishDir "${params.outdir}/figure-reproduction/output", mode: 'copy'
    output:
    path 'package.json'
    script:
    // The fresh environment takes the pinned versions too.
    """
    export UV_CONSTRAINT=${projectDir}/requirements.txt PIP_CONSTRAINT=${projectDir}/requirements.txt
    ${params.python} ${params.pipe}/check_package.py ${params.paper}/package --json package.json
    """
}

process RESULTS {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path analysis
    path comparison
    path tables
    path claims
    path pkg
    output:
    path 'results.json'
    path 'site'
    path 'report.md'
    path 'check.json'
    path 'results_check.json'
    script:
    """
    out=run/figure-reproduction/output
    mkdir -p \$out
    cp ${analysis} ${comparison} ${tables} ${claims} ${pkg} \$out/
    cp ${params.published}/published_values.json \$out/
    ${params.python} ${params.pipe}/env_versions.py env.json
    ${params.python} ${params.pipe}/build_results.py \$out run/results.json --environment env.json
    cp run/results.json results.json
    ${params.python} ${params.pipe}/make_results_check.py \$out results_check.json
    cp results_check.json run/results_check.json
    ${params.python} ${params.pipe}/build_page.py run/results.json \$out site
    cp -r site run/site
    ${params.python} ${params.pipe}/check_reproduction.py run ${params.paper} check.json report.md || true
    """
}

process CHECK {
    input:
    path check
    script:
    """
    ${params.python} -c "import json, sys; c = json.load(open('${check}')); print('passed' if c['passed'] else 'FAILED: ' + ', '.join(k for k, v in c.items() if isinstance(v, dict) and not v['passed'])); sys.exit(0 if c['passed'] else 1)"
    """
}

workflow {
    downloads = FETCH()
    article = ARTICLE_VALUES(downloads)
    analysis = ANALYZE(downloads)
    variants = VARIANT(downloads, channel.of('noclip', 'clip_all', 'bg_ge', 'const_log')).collect()
    (comparison, tables) = COMPARE(analysis, variants, article)
    claims = CLAIMS(analysis, comparison)
    pkg = PACKAGE()
    (results, site, report, check, rcheck) = RESULTS(analysis, comparison, tables, claims, pkg)
    CHECK(check)
}
