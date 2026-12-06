.PHONY: snapshot snapshot-dry-run check-original play-local

# Zip the current state of the project (committed or not) into
# snapshots/snapshot-NN.zip, leaving out secrets and junk files.
snapshot:
	@bash scripts/snapshot.sh

# Show what `make snapshot` would include, without writing anything.
snapshot-dry-run:
	@DRY_RUN=1 bash scripts/snapshot.sh

# Fail loudly if anything in original-version/ differs from the frozen tag.
check-original:
	@if git diff --quiet original-frozen -- original-version && [ -z "$$(git status --porcelain -- original-version)" ]; then \
		echo "OK: original-version matches the original-frozen tag."; \
	else \
		echo "CHANGED: original-version differs from original-frozen:"; \
		git status --short -- original-version; \
		git diff --stat original-frozen -- original-version; \
		exit 1; \
	fi

# Play the original in this terminal and record it for the standard playthrough (D15).
# usage: make play-local ROUTE=A|B|C [RUN=2]
play-local:
	@ROUTE="$(ROUTE)" RUN="$(RUN)" bash scripts/play-local.sh
