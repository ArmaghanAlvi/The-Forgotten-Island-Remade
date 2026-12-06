.PHONY: snapshot snapshot-dry-run

# Zip the current state of the project (committed or not) into
# snapshots/snapshot-NN.zip, leaving out secrets and junk files.
snapshot:
	@bash scripts/snapshot.sh

# Show what `make snapshot` would include, without writing anything.
snapshot-dry-run:
	@DRY_RUN=1 bash scripts/snapshot.sh
