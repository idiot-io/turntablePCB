# Turntable PCB — fabrication bundle
#
# Run from the repository root. Requires KiCad 10's kicad-cli and zip.
# On Windows, run make from Git Bash and point KICAD_CLI at the executable:
#   make KICAD_CLI='C:/Program Files/KiCad/10.0/bin/kicad-cli.exe' fab
#
# Build outputs land in build/ (gitignored). The viewer targets rewrite the
# tracked render assets; no target modifies the board or schematic sources.

KICAD_CLI ?= kicad-cli
PYTHON    ?= python3
BLENDER   ?= blender
BUILD     ?= build

BASE_DIR   := hardware/absolute_turntable
BASE_PCB   := $(BASE_DIR)/absolute_turntable.kicad_pcb
BASE_SCH   := $(BASE_DIR)/absolute_turntable.kicad_sch
WHEEL_DIR  := hardware/wheel_graycode_pcb
WHEEL_PCB  := $(WHEEL_DIR)/wheel_graycode_pcb.kicad_pcb
WHEEL_SVG  := hardware/wheel_quadrature_100mm_diagonal.svg

FAB        := $(BUILD)/fab
FAB_BASE   := $(FAB)/base
FAB_WHEEL  := $(FAB)/wheel

VIEWER_DIR   := $(BASE_DIR)/render
VIEWER_BUILD := $(BUILD)/viewer

# Bundle names carry the commit, plus -dirty when that board's sources have
# uncommitted changes (the Makefile and docs do not count).
GIT_REV     := $(shell git rev-parse --short HEAD 2>/dev/null || echo nogit)
BASE_DIRTY  := $(shell git status --porcelain -- $(BASE_DIR) 2>/dev/null)
WHEEL_DIRTY := $(shell git status --porcelain -- $(WHEEL_DIR) $(WHEEL_SVG) 2>/dev/null)
BASE_ZIP    := base-$(GIT_REV)$(if $(strip $(BASE_DIRTY)),-dirty).zip
WHEEL_ZIP   := wheel-$(GIT_REV)$(if $(strip $(WHEEL_DIRTY)),-dirty).zip

# Base board is hand-soldered, so no paste layers are plotted.
BASE_LAYERS  := F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
# Wheel: code on B.SilkS, guide rings on F.Mask, netless planes both sides.
# B.Mask has no artwork of its own, but the M3 mounting hole opens on *.Mask,
# so the layer is real and must be plotted — fab houses reject bundles without
# a bottom mask.
WHEEL_LAYERS := B.SilkS,F.Mask,B.Mask,F.Cu,B.Cu,Edge.Cuts

# The position CSV uses KiCad's auxiliary origin, so Y is negative. If the
# assembly house wants a positive-Y CPL, transform it before ordering.

SHELL := /bin/sh
.DEFAULT_GOAL := help
.DELETE_ON_ERROR:
.PHONY: help doctor bom fab fab-base fab-wheel viewer viewer-preview clean

ifeq ($(wildcard $(BASE_PCB)),)
$(error run make from the repository root)
endif

help: ## List targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-z][a-z-]*:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

doctor: ## Check kicad-cli, zip, python3 and Blender
	@v=$$("$(KICAD_CLI)" version | head -1); \
	case "$$v" in \
		10.*) printf '  kicad-cli  %s\n' "$$v" ;; \
		*) printf '  kicad-cli  %s (expected 10.x)\n' "$$v"; exit 1 ;; \
	esac
	@command -v zip >/dev/null || { echo '  zip        missing (needed to bundle)'; exit 1; }
	@command -v "$(PYTHON)" >/dev/null || { echo "  $(PYTHON)  missing (needed for viewer)"; exit 1; }
	@if command -v "$(BLENDER)" >/dev/null; then \
		printf '  blender    %s\n' "$$("$(BLENDER)" --version | head -1)"; \
	else \
		echo '  blender    missing (viewer-preview only)'; \
	fi
	@echo '  ok'

$(FAB_BASE) $(FAB_WHEEL):
	@mkdir -p $@

bom: | $(FAB_BASE) ## BOM CSV for the base board
	"$(KICAD_CLI)" sch export bom -o $(FAB_BASE)/bom.csv $(BASE_SCH)

fab-base: bom | $(FAB_BASE) ## Gerbers, drill, position file and BOM for the base board
	@rm -f $(abspath $(FAB))/base-*.zip
	"$(KICAD_CLI)" pcb export gerbers --check-zones --layers $(BASE_LAYERS) -o $(FAB_BASE) $(BASE_PCB)
	"$(KICAD_CLI)" pcb export drill --excellon-separate-th -o $(FAB_BASE)/ $(BASE_PCB)
	"$(KICAD_CLI)" pcb export pos --format csv --units mm --side both --exclude-dnp -o $(FAB_BASE)/pos.csv $(BASE_PCB)
	@big=$$(find $(FAB_BASE) -type f -name '*.g*' -size +20M); \
	if [ -n "$$big" ]; then \
		echo '  oversized gerber — check for dashed zero-width silk polygons:' >&2; \
		echo "$$big" >&2; \
		exit 1; \
	fi
	@printf 'board: base\ngenerated: %s\ngit: %s\ndirty: %s\nkicad: %s\n' \
		"$$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
		"$(GIT_REV)" \
		"$(if $(strip $(BASE_DIRTY)),yes,no)" \
		"$$("$(KICAD_CLI)" version | head -1)" > $(FAB_BASE)/MANIFEST.txt
	@if [ -n "$(strip $(BASE_DIRTY))" ]; then \
		printf 'modified:\n'; \
		printf '%s\n' "$(BASE_DIRTY)" | sed 's/^/  /'; \
	fi >> $(FAB_BASE)/MANIFEST.txt
	@if [ -n "$(strip $(BASE_DIRTY))" ]; then \
		echo '  note:       uncommitted base board changes, zip marked -dirty:'; \
		printf '%s\n' "$(BASE_DIRTY)" | sed 's/^/              /'; \
	fi
	@cd $(FAB_BASE) && zip -qrX $(abspath $(FAB))/$(BASE_ZIP) .
	@echo "  -> $(FAB)/$(BASE_ZIP)"

fab-wheel: | $(FAB_WHEEL) ## Gerbers and drill files for the wheel board
	@rm -f $(abspath $(FAB))/wheel-*.zip
	"$(KICAD_CLI)" pcb export gerbers --check-zones --layers $(WHEEL_LAYERS) -o $(FAB_WHEEL) $(WHEEL_PCB)
	"$(KICAD_CLI)" pcb export drill --excellon-separate-th -o $(FAB_WHEEL)/ $(WHEEL_PCB)
	@printf 'board: wheel\ngenerated: %s\ngit: %s\ndirty: %s\nkicad: %s\n' \
		"$$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
		"$(GIT_REV)" \
		"$(if $(strip $(WHEEL_DIRTY)),yes,no)" \
		"$$("$(KICAD_CLI)" version | head -1)" > $(FAB_WHEEL)/MANIFEST.txt
	@if [ -n "$(strip $(WHEEL_DIRTY))" ]; then \
		printf 'modified:\n'; \
		printf '%s\n' "$(WHEEL_DIRTY)" | sed 's/^/  /'; \
	fi >> $(FAB_WHEEL)/MANIFEST.txt
	@if [ -n "$(strip $(WHEEL_DIRTY))" ]; then \
		echo '  note:       uncommitted wheel changes, zip marked -dirty:'; \
		printf '%s\n' "$(WHEEL_DIRTY)" | sed 's/^/              /'; \
	fi
	@cd $(FAB_WHEEL) && zip -qrX $(abspath $(FAB))/$(WHEEL_ZIP) .
	@echo "  -> $(FAB)/$(WHEEL_ZIP)"

viewer: ## Rebuild the interactive 3D viewer GLBs
	@mkdir -p $(VIEWER_BUILD)
	"$(KICAD_CLI)" pcb export glb --include-silkscreen --include-soldermask -o $(VIEWER_BUILD)/base.glb $(BASE_PCB)
	"$(KICAD_CLI)" pcb export glb --include-silkscreen --include-soldermask -o $(VIEWER_BUILD)/wheel.glb $(WHEEL_PCB)
	$(PYTHON) $(VIEWER_DIR)/build_viewer.py --base $(VIEWER_BUILD)/base.glb --wheel $(VIEWER_BUILD)/wheel.glb --out-dir $(VIEWER_DIR)
	@rev=$$(git rev-parse --short HEAD 2>/dev/null || echo nogit); \
		printf '{"git":"%s","generated":"%s"}\n' "$$rev" "$$(date -u +%Y-%m-%d)" > $(VIEWER_DIR)/viewer.json
	@echo "  -> $(VIEWER_DIR)/white-wheel-*.glb"

viewer-preview: viewer ## Render the README preview (requires Blender)
	"$(BLENDER)" -b -noaudio -P $(VIEWER_DIR)/render_preview.py -- $(VIEWER_DIR)/white-wheel-flipped-b-silk.glb $(VIEWER_DIR)/preview.png
	@echo "  -> $(VIEWER_DIR)/preview.png"

fab: fab-base fab-wheel ## Build both fabrication bundles
	@echo
	@echo "  bundles: $(FAB)/$(BASE_ZIP), $(FAB)/$(WHEEL_ZIP)"

clean: ## Remove build/
	rm -rf $(BUILD)
