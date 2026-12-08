"""Typed capability, policy, workload, and admission decision models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal

MemoryKind = Literal["unified", "discrete_vram", "system_ram"]
InterconnectKind = Literal["lan", "tailscale", "infiniband", "loopback"]
WorkloadType = Literal["inference", "batch", "distributed_finetune"]
DataHandlingMode = Literal["ephemeral_local", "no_persist", "shared_pool_storage"]


class Provenance(StrEnum):
    """Distinguishes observed/measured hardware facts from operator estimates."""

    MEASURED = "measured"
    ESTIMATED = "estimated"


class RejectionCode(StrEnum):
    """Machine-readable causes explaining why a node refused a workload."""

    NODE_WITHDRAWN = "node_withdrawn"
    WORKLOAD_TYPE_DISALLOWED = "workload_type_disallowed"
    RUNTIME_UNSUPPORTED = "runtime_unsupported"
    MODEL_LICENSE_DISALLOWED = "model_license_disallowed"
    DATA_HANDLING_DISALLOWED = "data_handling_disallowed"
    TRUST_ZONE_MISMATCH = "trust_zone_mismatch"
    AT_CONCURRENCY_LIMIT = "at_concurrency_limit"
    INSUFFICIENT_MEMORY = "insufficient_memory"
    POLICY_MEMORY_CAP_EXCEEDED = "policy_memory_cap_exceeded"
    INSUFFICIENT_BANDWIDTH = "insufficient_bandwidth"


@dataclass(frozen=True)
class MemorySpec:
    total_gib: float
    available_gib: float
    kind: MemoryKind
    provenance: Provenance = Provenance.MEASURED

    def __post_init__(self) -> None:
        if self.total_gib <= 0:
            raise ValueError("total_gib must be positive")
        if self.available_gib < 0 or self.available_gib > self.total_gib:
            raise ValueError("available_gib must be within [0, total_gib]")

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_gib": self.total_gib,
            "available_gib": self.available_gib,
            "kind": self.kind,
            "provenance": self.provenance.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MemorySpec:
        return cls(
            total_gib=float(data["total_gib"]),
            available_gib=float(data["available_gib"]),
            kind=data["kind"],
            provenance=Provenance(data.get("provenance", "measured")),
        )


@dataclass(frozen=True)
class NetworkSpec:
    trust_zones: tuple[str, ...]
    interconnect: InterconnectKind
    bandwidth_mbps: float | None = None
    provenance: Provenance = Provenance.MEASURED

    def __post_init__(self) -> None:
        if not self.trust_zones:
            raise ValueError("trust_zones must not be empty")
        if self.bandwidth_mbps is not None and self.bandwidth_mbps <= 0:
            raise ValueError("bandwidth_mbps must be positive when set")

    def to_dict(self) -> dict[str, Any]:
        return {
            "trust_zones": list(self.trust_zones),
            "interconnect": self.interconnect,
            "bandwidth_mbps": self.bandwidth_mbps,
            "provenance": self.provenance.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> NetworkSpec:
        bw = data.get("bandwidth_mbps")
        return cls(
            trust_zones=tuple(data["trust_zones"]),
            interconnect=data["interconnect"],
            bandwidth_mbps=float(bw) if bw is not None else None,
            provenance=Provenance(data.get("provenance", "measured")),
        )


@dataclass(frozen=True)
class OwnerPolicy:
    accepting_jobs: bool
    allowed_workload_types: tuple[WorkloadType, ...]
    allowed_model_licenses: tuple[str, ...]
    max_concurrent_jobs: int
    max_job_memory_gib: float | None = None
    data_handling_modes: tuple[DataHandlingMode, ...] = ("ephemeral_local", "no_persist")

    def __post_init__(self) -> None:
        if self.max_concurrent_jobs < 0:
            raise ValueError("max_concurrent_jobs must be >= 0")
        if self.max_job_memory_gib is not None and self.max_job_memory_gib <= 0:
            raise ValueError("max_job_memory_gib must be positive when set")

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepting_jobs": self.accepting_jobs,
            "allowed_workload_types": list(self.allowed_workload_types),
            "allowed_model_licenses": list(self.allowed_model_licenses),
            "max_concurrent_jobs": self.max_concurrent_jobs,
            "max_job_memory_gib": self.max_job_memory_gib,
            "data_handling_modes": list(self.data_handling_modes),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OwnerPolicy:
        cap = data.get("max_job_memory_gib")
        return cls(
            accepting_jobs=bool(data["accepting_jobs"]),
            allowed_workload_types=tuple(data["allowed_workload_types"]),
            allowed_model_licenses=tuple(data.get("allowed_model_licenses", ())),
            max_concurrent_jobs=int(data["max_concurrent_jobs"]),
            max_job_memory_gib=float(cap) if cap is not None else None,
            data_handling_modes=tuple(
                data.get("data_handling_modes", ("ephemeral_local", "no_persist"))
            ),
        )


@dataclass(frozen=True)
class NodeCapabilities:
    node_id: str
    display_name: str
    owner: str
    os: str
    accelerator: str
    memory: MemorySpec
    runtimes: dict[str, str]
    network: NetworkSpec
    policy: OwnerPolicy
    active_jobs: int = 0
    allocated_memory_gib: float = 0.0
    hardware_facts: dict[str, str] = field(default_factory=dict)
    operator_estimates: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.node_id.strip():
            raise ValueError("node_id must be non-empty")
        if self.active_jobs < 0:
            raise ValueError("active_jobs must be >= 0")
        if self.allocated_memory_gib < 0:
            raise ValueError("allocated_memory_gib must be >= 0")

    def free_memory_gib(self) -> float:
        return max(0.0, self.memory.available_gib - self.allocated_memory_gib)

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "display_name": self.display_name,
            "owner": self.owner,
            "os": self.os,
            "accelerator": self.accelerator,
            "memory": self.memory.to_dict(),
            "runtimes": dict(self.runtimes),
            "network": self.network.to_dict(),
            "policy": self.policy.to_dict(),
            "active_jobs": self.active_jobs,
            "allocated_memory_gib": self.allocated_memory_gib,
            "hardware_facts": dict(self.hardware_facts),
            "operator_estimates": dict(self.operator_estimates),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> NodeCapabilities:
        return cls(
            node_id=str(data["node_id"]),
            display_name=str(data["display_name"]),
            owner=str(data["owner"]),
            os=str(data["os"]),
            accelerator=str(data["accelerator"]),
            memory=MemorySpec.from_dict(data["memory"]),
            runtimes={str(k): str(v) for k, v in data["runtimes"].items()},
            network=NetworkSpec.from_dict(data["network"]),
            policy=OwnerPolicy.from_dict(data["policy"]),
            active_jobs=int(data.get("active_jobs", 0)),
            allocated_memory_gib=float(data.get("allocated_memory_gib", 0.0)),
            hardware_facts={str(k): str(v) for k, v in data.get("hardware_facts", {}).items()},
            operator_estimates={
                str(k): float(v) for k, v in data.get("operator_estimates", {}).items()
            },
        )


@dataclass(frozen=True)
class WorkloadSpec:
    job_id: str
    workload_type: WorkloadType
    runtime: str
    min_memory_gib: float
    required_trust_zone: str
    data_handling: DataHandlingMode
    model_id: str | None = None
    model_license: str | None = None
    min_bandwidth_mbps: float | None = None

    def __post_init__(self) -> None:
        if not self.job_id.strip():
            raise ValueError("job_id must be non-empty")
        if self.min_memory_gib < 0:
            raise ValueError("min_memory_gib must be >= 0")
        if self.min_bandwidth_mbps is not None and self.min_bandwidth_mbps <= 0:
            raise ValueError("min_bandwidth_mbps must be positive when set")

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "workload_type": self.workload_type,
            "runtime": self.runtime,
            "min_memory_gib": self.min_memory_gib,
            "required_trust_zone": self.required_trust_zone,
            "data_handling": self.data_handling,
            "model_id": self.model_id,
            "model_license": self.model_license,
            "min_bandwidth_mbps": self.min_bandwidth_mbps,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkloadSpec:
        bw = data.get("min_bandwidth_mbps")
        return cls(
            job_id=str(data["job_id"]),
            workload_type=data["workload_type"],
            runtime=str(data["runtime"]),
            min_memory_gib=float(data["min_memory_gib"]),
            required_trust_zone=str(data["required_trust_zone"]),
            data_handling=data["data_handling"],
            model_id=data.get("model_id"),
            model_license=data.get("model_license"),
            min_bandwidth_mbps=float(bw) if bw is not None else None,
        )


@dataclass(frozen=True)
class RejectionDetail:
    code: RejectionCode
    message: str
    required: str | None = None
    actual: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code.value,
            "message": self.message,
            "required": self.required,
            "actual": self.actual,
        }


@dataclass(frozen=True)
class AdmissionDecision:
    node_id: str
    job_id: str
    admitted: bool
    reasons: tuple[RejectionDetail, ...]
    headroom_memory_gib: float
    evaluated_facts_provenance: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "job_id": self.job_id,
            "admitted": self.admitted,
            "reasons": [r.to_dict() for r in self.reasons],
            "headroom_memory_gib": self.headroom_memory_gib,
            "evaluated_facts_provenance": self.evaluated_facts_provenance,
        }


@dataclass(frozen=True)
class PoolPlacementResult:
    job_id: str
    selected_node_id: str | None
    decisions: tuple[AdmissionDecision, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "selected_node_id": self.selected_node_id,
            "decisions": [d.to_dict() for d in self.decisions],
        }
