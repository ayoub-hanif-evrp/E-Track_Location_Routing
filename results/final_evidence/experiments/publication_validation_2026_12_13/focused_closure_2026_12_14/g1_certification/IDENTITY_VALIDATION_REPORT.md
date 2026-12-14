# Identity validation report (FC2)

Prior residual compared `resolved_physical_identity_sha256` to B3 `physical_preparation_sha256`
(preparation fingerprint). These are **different constructions** — inequality was expected and
must not be forced equal.

FC1 demonstrates fresh predecessor/successor non-infra identity equality under the current
protocol and residual physical identity continuity for all seven unlock pairs, with B3 action
replay certification (auth + discrete + continuous + HOS + delta-site charge).
