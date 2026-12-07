# Connector contract

System / sandbox / technical owner / business owner: ___

| Operation | Input schema and authoritative IDs | Required permissions | Expected version | Output and receipt | Rate limit and timeout |
| --- | --- | --- | --- | --- | --- |
| Read ___ | ___ | ___ | ___ | ___ | ___ |
| Write ___ | ___ | ___ | ___ | ___ | ___ |

Sync cursor and checkpoint transaction: ___. Schema change and quarantine path: ___. Deletion and revocation feed: ___. Operation key generation, persistence and downstream deduplication window: ___.

| Failure | Expected handling | Observed evidence |
| --- | --- | --- |
| Invalid schema | Quarantine record and notify owner | ___ |
| Stale target version | Refresh evidence and request a new decision | ___ |
| Throttled read | Respect retry window and bound retries | ___ |
| Write timeout with unknown outcome | Reconcile using stable key or authoritative history | ___ |

Write disable control / in-flight reconciliation procedure / manual operator / recovery verification: ___.
