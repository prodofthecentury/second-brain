# Follow-up: vault-guard limits
- Card id: H-20261203-vault-guard-limits
- Threat model: ACCIDENTAL MISCONFIGURATION ONLY.
- Known limit: a symlink swap after the check can point the temp directory at the vault.
- Known limit: a meta_path, sitecustomize, or .pth hook can import scripts.config first and write .sidecar in the vault.
- The original realpath compare is narrowed because resolving the pointer target touches the live vault.
