# directory reconcile

Use Node 22 or later from the repository root.

```sh
node tools/editorial-review/directory-reconcile.test.mjs
node tools/editorial-review/check.mjs < records.json
```

Provide a JSON array. The adjacent test demonstrates the input fields with fictional values. Fields carrying approval, verification or permission must come from authenticated internal records. Never accept those flags directly from public submissions. Review dates use UTC. A null candidate holds the row and sets exit code 1. Results retain the input row index for reconciliation. Check the remaining text for private or misleading content before use. This command has no database or publication access.

Use distinct entity IDs. Supply sourceUrl (HTTPS), observedOn and expiresOn (YYYY-MM-DD) when available. The checker holds future observations, expired records, disputed or withdrawn records and invalid supplied links. Legacy pairs without these fields remain suggestions for human review only.
