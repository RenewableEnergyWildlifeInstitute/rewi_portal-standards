# REWI Camera Trap changelog

## 1.0.0 (unreleased)

- First version, from `docs/design/rewi-camera-trap.md` and the decisions of 2026-12-15:
  based on Camtrap DP 1.0.2 with REWI names and the REWI core tables (crosswalk in
  `docs/crosswalks/camtrap-dp.md`). Protocol definition (requires `baitType` and
  `targetTaxaComplete`); tables `deployments` (linked to `sampling_locations`, ended with a
  `deploymentEndReason`), `media`, `classification_runs` and `identifications` (media- or
  event-level, with reviews as in REWI Passive Acoustic); `camera-rules.yaml` (CT01–CT16);
  the `example-deer-coyote` example (a camera at a fence gap of a solar site and one on a
  paired reference site, a SpeciesNet run, a full manual review, event counts, and a
  deployment ended by battery failure); seven invalid tests.
- `classification_runs` comes from core (it keeps `sensitivity`). CT14 (manual runs name
  the analyst) became core rule D43; CT15–CT17 are now CT14–CT16.
