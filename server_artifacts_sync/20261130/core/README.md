# Core campaign fleet artifact reconciliation

This is a provenance-preserving non-model artifact sync for the completed `core` synchronization suite. Remote copies were checked on MtechDEServer1 (`mtech`), V100-server (`v100`), IIITD/L40 (`iiitd`), and gpu2/H100 (`h100`). The campaign-state archive at `campaign_archive/20261127/kakarot_campaign_state` had matching file contents on all four hosts and Kakarot after excluding bundled `.tar` files, model files, dataset arrays, and caches.

Three 20-round learning-rate calibration prefixes absent from Kakarot were copied into their canonical result directories: LR 0.005 from IIITD/L40, LR 0.01 from Mtech, and LR 0.02 from gpu2/H100. Their recorded `paused` status at round 19 is the expected calibration-prefix terminal state.

V100 held a failed OOM attempt for `S14N10-seed42-k9-A05-M3`, while Kakarot holds its completed successful result. The V100 failure and an archived prior attempt for `S14-seed42-k3-A02-M1` are kept in separate folders here; neither replaces a successful canonical result. The V100 OOM status is preserved as received.

All copied files were compared by checksum. Model weights/checkpoints (`.pt`, `.pth`, `.ckpt`), dataset arrays (`.npz`, `.npy`), bundled archives (`.tar`), virtual environments, and caches were excluded. `SHA256SUMS.txt` inventories the files included in this sync and identifies gzip representations where used.

A Mtech incoming configuration staging file for `S14-seed42-t05-A03-M2` was preserved separately under `MtechDEServer1/staging_attempts/`; it was not substituted for the canonical configuration.
