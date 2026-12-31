#!/usr/bin/env bash
# Run inside a dedicated x86-64 pilot host, not a shared developer machine.
# The operator provisions an internal Docker network named fossil-pilot with
# only two services: a read-only download allowlist proxy (downloads:3128)
# and an Anthropic gateway (model:8080) that injects authentication and
# enforces an independent, cumulative $50 limit. No key enters this job.
set -euo pipefail
cd "$(dirname "$0")/.."
sdk=b76106e0d4bffe2bc8d5d80725d86e518acc820a
image=$(awk '/^      image: / {print $2}' .github/workflows/reproduce-pmc4079617.yml)
[[ $image =~ ^ghcr.io/jeonglab-bcm/fossil-ci@sha256:[0-9a-f]{64}$ ]]
[[ $(docker network inspect fossil-pilot --format '{{.Internal}}') == true ]]
[[ $(id -u) != 0 ]]
export_dir=$(realpath -e "${1:?supply an empty export directory outside this checkout}")
[[ -d $export_dir && -z $(ls -A "$export_dir") && $export_dir != "$PWD"/* ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" fetch -q --depth=1 https://github.com/jeonglab-bcm/Paper2Repro.git "$sdk"
git -C "$tmp" checkout -q "$sdk" -- scripts/run_reproduction.py skills/paper2agent

# Do not mount the reference checkout, host HOME, Docker socket, or Git credentials.
docker run --rm --platform linux/amd64 --network fossil-pilot \
  --read-only --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:exec,mode=1777 --tmpfs "/home/pilot:exec,uid=$(id -u),gid=$(id -g),mode=0700" \
  -v "$tmp/scripts/run_reproduction.py:/run_paper.py:ro" \
  -v "$tmp/skills/paper2agent:/skill:ro" -v "$export_dir:/work:rw" \
  -e HOME=/home/pilot -e HTTPS_PROXY=http://downloads:3128 -e HTTP_PROXY=http://downloads:3128 \
  -e NO_PROXY=model -e ANTHROPIC_BASE_URL=http://model:8080 -e ANTHROPIC_API_KEY=proxy-only \
  "$image" bash -ec '
    mkdir -p "$HOME/.claude/skills" "$HOME/.claude/projects"
    ln -s /skill "$HOME/.claude/skills/paper2agent"
    python -m venv --system-site-packages "$HOME/sdk"
    source "$HOME/sdk/bin/activate"
    pip install --disable-pip-version-check claude-agent-sdk==0.2.205
    python -I /run_paper.py --paper PMC4079617 --workspace /work --budget 50
  '
python3 -I tools/pilot.py "$export_dir"
