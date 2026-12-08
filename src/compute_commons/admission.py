"""Deterministic admission evaluation and transparent pool placement."""

from __future__ import annotations

from collections.abc import Sequence

from compute_commons.models import (
    AdmissionDecision,
    NodeCapabilities,
    PoolPlacementResult,
    Provenance,
    RejectionCode,
    RejectionDetail,
    WorkloadSpec,
)


def _combined_provenance(node: NodeCapabilities) -> str:
    if (
        node.memory.provenance == Provenance.MEASURED
        and node.network.provenance == Provenance.MEASURED
    ):
        return Provenance.MEASURED.value
    return Provenance.ESTIMATED.value


def evaluate_admission(node: NodeCapabilities, workload: WorkloadSpec) -> AdmissionDecision:
    """Evaluate whether a node can admit a workload without consuming resources.

    Collects every failing constraint so operators receive complete refusal causes.
    """
    reasons: list[RejectionDetail] = []
    policy = node.policy
    free_mem = node.free_memory_gib()

    if not policy.accepting_jobs:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.NODE_WITHDRAWN,
                message=f"Node '{node.node_id}' is withdrawn from accepting new jobs by its owner.",
                required="accepting_jobs=true",
                actual="accepting_jobs=false",
            )
        )

    if workload.workload_type not in policy.allowed_workload_types:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.WORKLOAD_TYPE_DISALLOWED,
                message=(
                    f"Owner policy on '{node.node_id}' disallows workload type "
                    f"'{workload.workload_type}'."
                ),
                required=workload.workload_type,
                actual=",".join(policy.allowed_workload_types) or "none",
            )
        )

    if workload.runtime not in node.runtimes:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.RUNTIME_UNSUPPORTED,
                message=(
                    f"Node '{node.node_id}' does not advertise runtime '{workload.runtime}'."
                ),
                required=workload.runtime,
                actual=",".join(sorted(node.runtimes)) or "none",
            )
        )

    requires_model_license = (
        workload.workload_type in ("inference", "distributed_finetune")
        or workload.model_id is not None
        or workload.model_license is not None
    )
    if requires_model_license:
        if (
            workload.model_license is None
            or workload.model_license not in policy.allowed_model_licenses
        ):
            reasons.append(
                RejectionDetail(
                    code=RejectionCode.MODEL_LICENSE_DISALLOWED,
                    message=(
                        f"Model license '{workload.model_license or 'unspecified'}' is not "
                        f"allowed by owner policy on '{node.node_id}'."
                    ),
                    required=workload.model_license or "explicit allowed license",
                    actual=",".join(policy.allowed_model_licenses) or "none",
                )
            )

    if workload.data_handling not in policy.data_handling_modes:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.DATA_HANDLING_DISALLOWED,
                message=(
                    f"Data-handling mode '{workload.data_handling}' is disallowed on "
                    f"'{node.node_id}'."
                ),
                required=workload.data_handling,
                actual=",".join(policy.data_handling_modes) or "none",
            )
        )

    if workload.required_trust_zone not in node.network.trust_zones:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.TRUST_ZONE_MISMATCH,
                message=(
                    f"Node '{node.node_id}' is not in required trust zone "
                    f"'{workload.required_trust_zone}'."
                ),
                required=workload.required_trust_zone,
                actual=",".join(node.network.trust_zones),
            )
        )

    if node.active_jobs >= policy.max_concurrent_jobs:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.AT_CONCURRENCY_LIMIT,
                message=(
                    f"Node '{node.node_id}' is at concurrency limit "
                    f"({node.active_jobs}/{policy.max_concurrent_jobs})."
                ),
                required=f"active_jobs < {policy.max_concurrent_jobs}",
                actual=str(node.active_jobs),
            )
        )

    if workload.min_memory_gib > free_mem:
        reasons.append(
            RejectionDetail(
                code=RejectionCode.INSUFFICIENT_MEMORY,
                message=(
                    f"Node '{node.node_id}' has {free_mem:.2f} GiB free {node.memory.kind}, "
                    f"below required {workload.min_memory_gib:.2f} GiB."
                ),
                required=f"{workload.min_memory_gib:.2f} GiB",
                actual=f"{free_mem:.2f} GiB",
            )
        )

    if (
        policy.max_job_memory_gib is not None
        and workload.min_memory_gib > policy.max_job_memory_gib
    ):
        reasons.append(
            RejectionDetail(
                code=RejectionCode.POLICY_MEMORY_CAP_EXCEEDED,
                message=(
                    f"Workload requires {workload.min_memory_gib:.2f} GiB, exceeding owner "
                    f"per-job cap of {policy.max_job_memory_gib:.2f} GiB on '{node.node_id}'."
                ),
                required=f"<= {policy.max_job_memory_gib:.2f} GiB",
                actual=f"{workload.min_memory_gib:.2f} GiB",
            )
        )

    if workload.min_bandwidth_mbps is not None:
        actual_bw = node.network.bandwidth_mbps
        if actual_bw is None or actual_bw < workload.min_bandwidth_mbps:
            actual_str = f"{actual_bw:.1f} Mbps" if actual_bw is not None else "unknown"
            reasons.append(
                RejectionDetail(
                    code=RejectionCode.INSUFFICIENT_BANDWIDTH,
                    message=(
                        f"Node '{node.node_id}' interconnect bandwidth ({actual_str}) "
                        f"is below required {workload.min_bandwidth_mbps:.1f} Mbps."
                    ),
                    required=f"{workload.min_bandwidth_mbps:.1f} Mbps",
                    actual=actual_str,
                )
            )

    admitted = len(reasons) == 0
    headroom = max(0.0, free_mem - workload.min_memory_gib) if admitted else 0.0
    return AdmissionDecision(
        node_id=node.node_id,
        job_id=workload.job_id,
        admitted=admitted,
        reasons=tuple(reasons),
        headroom_memory_gib=headroom,
        evaluated_facts_provenance=_combined_provenance(node),
    )


def evaluate_pool(
    nodes: Sequence[NodeCapabilities], workload: WorkloadSpec
) -> PoolPlacementResult:
    """Evaluate all nodes in a pool and deterministically select the best admitted node.

    Tie-breaking favors least loaded nodes first, then tightest sufficient memory
    headroom (preserving large-memory machines for larger models), then node_id.
    """
    node_map: dict[str, NodeCapabilities] = {}
    for n in nodes:
        if n.node_id in node_map:
            raise ValueError(f"Duplicate node_id in pool: {n.node_id!r}")
        node_map[n.node_id] = n
    decisions = tuple(evaluate_admission(node, workload) for node in nodes)
    admitted = [d for d in decisions if d.admitted]
    if not admitted:
        return PoolPlacementResult(
            job_id=workload.job_id,
            selected_node_id=None,
            decisions=decisions,
        )

    admitted.sort(
        key=lambda d: (
            node_map[d.node_id].active_jobs,
            d.headroom_memory_gib,
            d.node_id,
        )
    )
    return PoolPlacementResult(
        job_id=workload.job_id,
        selected_node_id=admitted[0].node_id,
        decisions=decisions,
    )
