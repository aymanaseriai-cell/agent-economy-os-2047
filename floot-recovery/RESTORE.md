# Restore source verification — Floot Recovery

The `mirror/` files are the 30 identified project-specific files from the unpublished Recovery editor version `1796753970414`, including landing page, workspace and roadmap, styles, preview-only endpoints and tests. The recovered source checkpoint in the Floot editor is `a03d7eb2-a094-4a38-8660-d3b73f8be1da`.

Run `python3 floot-recovery/verify-source.py` from the checkout. The manifest records the exact server-provided SHA-256 for each file. A separately exported copy of these file paths can be checked with `--root PATH`.

This is not a full Floot project or database backup. Start from a compatible Floot standard scaffold; its generated design-system components, credentials/resource bindings, provider settings, private records and production state are deliberately excluded. Do not run database migrations or reapply a preview over production. Supabase evidence API is nonproduction; the quarantined test table remains subject to the approved provider cleanup. Release remains gated on #98.
