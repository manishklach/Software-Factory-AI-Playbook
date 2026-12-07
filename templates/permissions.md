# Agent permission matrix

Workflow / policy owner / version: ___

| Principal and tenant | Delegated actor | Operation | Target and conditions | Credential audience and lifetime | Allow or deny | Audit fields |
| --- | --- | --- | --- | --- | --- | --- |
| Example reviewer in tenant A | Intake assistant | Read case | Assigned case in A | Case service, session bounded | Allow | Decision ID, case ID, actor, policy version |
| ___ | ___ | ___ | ___ | ___ | ___ | ___ |

Unlisted operation behavior: deny. Source of entitlement updates: ___. Revocation deadline: ___. Service outage behavior: ___. Emergency disable owner: ___.

Record test identity, expected outcome, observed outcome and downstream call count for each allowed, cross-tenant, expired and out-of-scope scenario.
