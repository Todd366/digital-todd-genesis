# Digital Todd Genesis — Clean Core Baseline

## Baseline

- Timestamp: 2026-07-29T06:47:41Z
- Branch: stabilisation/clean-core-v1
- HEAD: 8554ea217849d32565fdf840c042f43b20c8d8b6
- Remote: https://github.com/Todd366/digital-todd-genesis.git

## Purpose

This document records the repository state before structural cleanup.

No application architecture has been deleted or consolidated by this phase.

## Current Status

This phase is an inventory and evidence-gathering checkpoint.

The following areas are explicitly under review:

- Runtime entry points
- Import reachability
- Duplicate capabilities
- Persistence boundaries
- Git tracking boundaries
- Backup boundaries
- Test coverage
- Configuration
- Architectural domain ownership

## Important Recovery Boundary

The repository currently ignores the `backups/` directory according to the existing `.gitignore`.

Therefore:

- Local backups may exist outside Git history.
- GitHub should NOT automatically be assumed to contain all recovery backups.
- Recovery architecture must explicitly distinguish Git history from local/offline backups.

## No-Deletions Rule

During this phase, no application modules are being deleted or archived solely on the basis of reachability.

Classification precedes deletion.

## Classification Vocabulary

Each subsystem will eventually be classified as one of:

- CANONICAL
- ACTIVE
- EXPERIMENTAL
- LEGACY
- HISTORICAL
- GENERATED
- RECOVERABLE
- ORPHAN
- UNKNOWN

## Next Review

The next architectural review should examine the generated audit files under:

`data/audit/clean_core_v1/`

before any major deletion, merger, or runtime consolidation.

