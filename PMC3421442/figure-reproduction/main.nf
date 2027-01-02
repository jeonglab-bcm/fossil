// Reproduce PMC3421442 (Gottlieb, Stein, Oron, Ruppin and Sharan 2012, "INDI: a computational framework for
// inferring drug interactions and their associated recommendations"). The authors' code was never released;
// the method is the package PMC3421442/package (indi-ddi), rebuilt from the paper's text and run on the
// paper's own supplement: seven similarity matrices and the two interaction matrices of 807 drugs.
//
// Run from the repository root, with the pinned requirements and the package installed:
//   pip install -r PMC3421442/figure-reproduction/requirements.txt ./PMC3421442/package
//   nextflow run PMC3421442/figure-reproduction/main.nf --outdir results [--extract] [--sources DIR]
//
// Everything runs each time: about 7 minutes on 4 cores, 3 GB of memory at most per task.
// --extract: also download the Supplementary Information PDF, take its embedded pictures of Figs S1, S6 and S7
//   (pdfimages, poppler-utils) and check that they equal the committed copies under published/.
// --sources DIR: use local copies of the downloads.

params.pipe = "${projectDir}/pipeline"
params.committed = "${projectDir}/output"
params.paper = "${projectDir}/.."

process FETCH {
    output:
    path 'data'
    script:
    """
    bash ${params.pipe}/fetch_inputs.sh data ${params.extract ? '--paper' : ''} ${params.sources ? '--sources ' + params.sources : ''}
    """
}

// The published pictures: Figs S1, S6 and S7 are the 1st, 6th and 7th image embedded in the supplement's PDF.
process PUBLISHED {
    input:
    path data
    output:
    path 'published_checked.txt'
    script:
    if (params.extract)
        """
        mkdir fresh && pdfimages -png ${data}/msb201226-s1.pdf fresh/img
        for pair in figS1:000 figS6:005 figS7:006; do ${params.python} -c "
import sys, numpy as np
from PIL import Image
name, n = '\$pair'.split(':')
a = np.array(Image.open(f'fresh/img-{n}.png').convert('RGB')); b = np.array(Image.open(f'${projectDir}/published/{name}.png').convert('RGB'))
sys.exit(0 if a.shape == b.shape and (a == b).all() else 1)" || { echo "the picture \$pair of the PDF differs from published/"; exit 1; }; done
        echo "published/ equals the pictures in msb201226-s1.pdf" > published_checked.txt
        """
    else
        """
        echo "not checked (run with --extract)" > published_checked.txt
        """
}

process FEATURES {
    input:
    path data
    output:
    path 'features'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/features.py ${data} features
    """
}

process CROSSVAL {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path data
    path features
    output:
    path 'crossval.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/crossval.py ${data} ${features} crossval.json
    """
}

process NONREDUNDANT {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path data
    output:
    path 'nonredundant.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/nonredundant.py ${data} nonredundant.json
    """
}

// The hypotheses about the gaps: other negative sets, symmetric features, a longer fit, the test fold hidden.
process VARIANTS {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path data
    path features
    output:
    path 'variants.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/variants.py ${data} ${features} variants.json --hide-runs 3
    """
}

// A test of the data: does each interaction matrix lose its signal when its drugs are relabelled at random?
process ALIGNMENT {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path data
    output:
    path 'alignment.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/alignment.py ${data} alignment.json
    """
}

process SUPPLEMENT {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path data
    output:
    path 'supplement.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/supplement.py ${data} supplement.json
    """
}

process PREDICT {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path data
    path features
    path crossval
    output:
    path 'predict.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/predict.py ${data} ${features} ${crossval} predict.json
    """
}

process FIGURES {
    publishDir "${params.outdir}/output", mode: 'copy'
    input:
    path crossval
    path nonredundant
    output:
    path 'fig*.png'
    path 'figures.json'
    script:
    """
    PYTHONPATH=${params.pipe} ${params.python} ${params.pipe}/figures.py ${projectDir}/published ${crossval} ${nonredundant} .
    """
}

process PACKAGE {
    publishDir "${params.outdir}/output", mode: 'copy'
    output:
    path 'package.json'
    script:
    // The fresh environment takes the pinned versions too: a newer NumPy warns about the CPU features named in
    // nextflow.config, and the warning would end up in the tutorial's output.
    """
    export UV_CONSTRAINT=${projectDir}/requirements.txt PIP_CONSTRAINT=${projectDir}/requirements.txt
    ${params.python} ${params.pipe}/check_package.py ${params.paper}/package --json package.json
    """
}

process RESULTS {
    publishDir "${params.outdir}", mode: 'copy'
    input:
    path outputs
    output:
    path 'results.json'
    path 'site'
    path 'report.md'
    path 'check.json'
    path 'results_check.json'
    path 'values.json'
    script:
    """
    mkdir -p run/output
    cp ${outputs} run/output/
    ${params.python} ${params.pipe}/env_versions.py env.json
    ${params.python} ${params.pipe}/build_results.py run/output ${projectDir}/results_notes.json results.json --environment env.json
    ${params.python} ${params.pipe}/check_results.py results.json --write --root ${params.paper} > /dev/null
    cp run/output/values.json values.json
    cp results.json run/results.json
    ${params.python} ${params.pipe}/make_results_check.py run/output results_check.json
    cp results_check.json run/results_check.json
    ${params.python} ${params.pipe}/build_page.py results.json run/output ${projectDir}/published site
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
    data = FETCH()
    PUBLISHED(data)
    features = FEATURES(data)
    cv = CROSSVAL(data, features)
    nr = NONREDUNDANT(data)
    variants = VARIANTS(data, features)
    align = ALIGNMENT(data)
    sup = SUPPLEMENT(data)
    pred = PREDICT(data, features, cv)
    (figpngs, figjson) = FIGURES(cv, nr)
    pkg = PACKAGE()
    all = cv.mix(nr, variants, align, sup, pred, figpngs.flatten(), figjson, pkg).collect()
    (results, site, report, check, rcheck, values) = RESULTS(all)
    CHECK(check)
}
