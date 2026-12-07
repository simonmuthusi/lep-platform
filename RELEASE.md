# Release process

Releases use semantic version tags in the form `vMAJOR.MINOR.PATCH` (for
example, `v1.4.0`). The GitHub Actions workflow runs the quality checks before
publishing a tagged container image.

## Before tagging

- Merge the release changes to `main` after the pull request checks pass.
- Update [CHANGELOG.md](CHANGELOG.md) with the user-facing changes.
- Confirm model migrations are committed and
  `python manage.py makemigrations --check --dry-run` passes.
- Check that the release's database and deployment requirements are compatible
  with the currently deployed application.

## Publish a container release

From a clean checkout of the merged `main` branch, create and push an annotated
version tag:

```bash
git checkout main
git pull --ff-only origin main
git status --short
git tag -a v1.4.0 -m "Release v1.4.0"
git push origin v1.4.0
```

The tag starts CI and publishes the image to GitHub Container Registry as
`ghcr.io/OWNER/REPOSITORY:v1.4.0` and with a commit-SHA tag. Replace the
example tag with the actual version being released. The
workflow does not automatically create a GitHub Release; publish release notes
separately if one is needed.

## Deploy to Vercel

Production deployment is triggered by a push to `main`, not by a version tag.
After the quality and container-build jobs pass, the workflow applies
production migrations, builds the Vercel deployment, deploys it, and runs
`bootstrap_deployment`. See the [Vercel setup and environment
requirements](README.md#vercel-production-deployment) before enabling this job.

Review the GitHub Actions run and the deployed application's health after
release. Do not tag a release if its required checks fail.
