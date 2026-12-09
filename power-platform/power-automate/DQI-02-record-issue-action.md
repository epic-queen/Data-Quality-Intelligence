# DQI-02 Record Issue Action

Trigger on DQI Issue added or modified. Restrict selected columns to owner, status, resolution, resolved/verified fields to reduce loops.

1. Read previous/current owner and status using the approved Dataverse pattern for your tenant.
2. When owner changes, create Remediation Action type Assignment with actor/time/comment.
3. When status changes, create Action with From Status and To Status.
4. On Resolved, require/verify Resolution Comment; set Resolved On and Resolved By.
5. On Closed, only Manager/Admin path should reach this state; set Verified On/By and Closed On.
6. On Reject, require reason and return to In Progress (or record Rejected then transition according to policy).
7. Add trigger filters/conditions so timestamp updates do not recurse indefinitely.
8. Test assignment, start, resolve, verify, reject, and no-change update separately.
