#!/usr/bin/env bash
# This script EXPLAINS the installation steps rather than performing them.
# It prints what to do - it does not change anything on its own.
set -uo pipefail

echo "=== Job Hunt app - installation guide ==="
echo
echo "Step 1: Clone your private copy of this repo onto the machine that"
echo "    will run it (laptop, home server, NAS):"
echo "    git clone <your-private-repo-ssh-url> job-hunt-starter"
echo "    cd job-hunt-starter/job-hunt-app"
echo
echo "Step 2: Create your local secrets configuration:"
echo "    cp .env.example .env"
echo "    # edit .env: ANTHROPIC_API_KEY, GITHUB_REPO, etc."
echo "    mkdir -p secrets"
echo "    # place a repo-scoped GitHub deploy key (private half) at:"
echo "    #   secrets/github_deploy_key"
echo "    chmod 600 secrets/github_deploy_key"
echo
echo "Step 3: Fill in config/preferences.yaml and every file in profile/"
echo "    with your own details. The resume builder may only use facts"
echo "    written in profile/, so be complete and accurate."
echo
echo "Step 4: Build the Docker image:"
echo "    docker compose build"
echo
echo "Step 5: Run the health check:"
echo "    bash scripts/healthcheck.sh"
echo
echo "Step 6: Run a dry run and inspect the output:"
echo "    docker compose run --rm job-hunt --dry-run"
echo "    cat output/reports/daily/\$(date +%Y-%m-%d).md"
echo
echo "Step 7: Only once the dry run looks right, schedule scripts/run.sh"
echo "    daily (cron, DSM Task Scheduler, ...) - see the comment at the"
echo "    top of scripts/run.sh. Run it by hand once first."
