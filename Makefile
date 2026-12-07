.PHONY: snapshot snapshot-dry-run check-original play-local bot bot-matrix serve-terminal site serve-site docker-build docker-run deploy-terminal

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

# Play a temp copy of a version along a standard-playthrough route (tools/route_bot.py, D33).
# usage: make bot DIR=<folder> ROUTE=<A|B|C> SEED=<n>   ·   make bot-matrix DIR=<folder>
bot:
	@test -n "$(DIR)" -a -n "$(ROUTE)" -a -n "$(SEED)" || { echo "usage: make bot DIR=<folder> ROUTE=<A|B|C> SEED=<n>"; exit 2; }
	python3 tools/route_bot.py --dir "$(DIR)" --route "$(ROUTE)" --seed "$(SEED)"

bot-matrix:
	@test -n "$(DIR)" || { echo "usage: make bot-matrix DIR=<folder>"; exit 2; }
	python3 tools/route_bot.py --dir "$(DIR)" --matrix

# Run the browser terminal locally. Open http://localhost:7681/?arg=original
serve-terminal:
	ttyd -p 7681 -W -a -m 10 \
		-t disableLeaveAlert=true -t disableReconnect=true -t fontSize=14 \
		-t titleFixed="The Forgotten Island" \
		python3 server/launch.py

# Copy in the files the static site needs that live outside site/.
site:
	@mkdir -p site/downloads
	@cp original-version/main.py site/downloads/the-forgotten-island-original.py
	@echo "site/ is ready to serve or deploy."

# Serve the start screen locally. Open http://localhost:8000
serve-site: site
	python3 -m http.server 8000 --directory site

# Build the terminal-server image and run it locally on http://localhost:7681
docker-build:
	docker build -t forgotten-island-term .

docker-run: docker-build
	docker run --rm -p 7681:8080 forgotten-island-term

# Deploy the terminal server to Fly.io (the owner runs this, not Claude Code).
deploy-terminal:
	fly deploy --ha=false
