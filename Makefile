# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT

PYTHON ?= python3

.PHONY: sync validate validate-live scan-secrets render-preview prepare-brand-favicon render-site check-drift check-rights-sources clean
.PHONY: verify-regressions verify-offline verify-generated

sync:
	$(PYTHON) scripts/sync-wordpress-posts.py
	$(PYTHON) scripts/export-google-sheet.py

validate:
	$(PYTHON) scripts/validate-mirror.py --offline

validate-live:
	$(PYTHON) scripts/validate-mirror.py --live

scan-secrets:
	$(PYTHON) scripts/scan-public-safety.py

verify-regressions:
	$(PYTHON) scripts/check-requirement-lock.py
	$(PYTHON) -m py_compile scripts/*.py tests/*.py
	$(PYTHON) -m unittest discover -s tests -v

verify-offline:
	$(PYTHON) scripts/validate-mirror.py --offline --no-report
	$(PYTHON) scripts/scan-public-safety.py --no-report

verify-generated: render-site
	git diff --exit-code HEAD -- docs data
	@untracked=$$(git ls-files --others -- docs data) && \
		if [ -n "$$untracked" ]; then \
			printf 'Unexpected untracked generated files:\n%s\n' "$$untracked" >&2; \
			exit 1; \
		fi

render-preview:
	$(PYTHON) scripts/render-preview.py

prepare-brand-favicon:
	$(PYTHON) scripts/prepare-brand-favicon.py

render-site: prepare-brand-favicon
	$(PYTHON) scripts/render-site.py

check-drift:
	$(PYTHON) scripts/check-canonical-drift.py
	$(PYTHON) scripts/external_source_monitor.py

check-rights-sources:
	$(PYTHON) scripts/external_source_monitor.py

clean:
	rm -rf .preview .cache .tmp __pycache__ scripts/__pycache__
