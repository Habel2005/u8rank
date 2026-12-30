# v0.1.0 release candidate

This checklist records the pre-release validation and publication procedure. The existing remote is private. An external consumer needs repository access while that remains true.

## Validate

Run `make test` and `make fuzz` with Python 3.13, Go and Node 24. The existing [GitHub Actions run](https://github.com/Habel2005/u8rank/actions/runs/52725185418) passed on 9ac7904. Its workflow still runs these targets. The local candidate passed the same commands and `go test -race ./...` on macOS. Require a fresh hosted run on the candidate before tagging. No hosted run was triggered during preparation.

The precandidate [source hashes](benchmarks/results/machine.json) identify the original measurements at 9ac7904. Go import paths and demo assets changed since then. The alphabet, JS and Python codec, Go block math, UR1 frame implementation and answer vectors are unchanged.

## Distribution

Run `sh scripts/release.sh` to cross-compile pure Go CLI binaries into `dist/v0.1.0` with trimmed paths, stripped symbols, no VCS embedding and disabled cgo. Check `shasum -a 256 -c SHA256SUMS` there. Targets are Darwin, Linux and Windows for amd64 and arm64. Only the Darwin arm64 executable was tested natively. These are unsigned binaries. No signing, Apple notarization or package registry is involved. Distribute the license and notices with the binaries.

After approval, review the candidate diff, push to main, check the workflow, then tag the verified commit as v0.1.0 and attach the binaries, checksums, source and license to the GitHub release. Verify a clean remote install with no local replacement. Keep visibility a separate owner decision.

## Pages

`python3.13 scripts/demo.py` builds standalone `docs/demo.html` and the Pages files `docs/index.html` and `docs/images.html`. The .nojekyll marker allows static serving. The gallery and main page link relatively. No base URL, CDN, backend, analytics or deployment workflow is required. After separate approval, serve main's /docs folder if the repository plan and desired audience permit it. Check visibility before enabling a public site.

## Additional experiments

`make compression` uses the existing benchmark dependencies and refreshes the synthetic corpus, compression CSV, settings and plot. See [transport results](RESEARCH.md#compression-and-browser-validation). The optional browser check needs installed Chrome and a test-only Playwright Core installation. It runs offline after setup and rewrites browser.json. It uses only generated data.

```sh
npm install --prefix .cache/browser --ignore-scripts --no-audit --no-fund playwright-core@1.56.1
NODE_PATH="$PWD/.cache/browser/node_modules" node benchmarks/browser.cjs
```

Review documentation tables after reruns because native image encoders, browser caches and timings vary.

The candidate passed an external Go consumer test using both a local replacement and a file-based Go module proxy with an isolated module cache. The latter verified versioned go get and go install without a replacement. GitHub tag discovery and remote authentication remain untested. See [local test output](benchmarks/results/candidate-tests.txt).
