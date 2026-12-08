"""Typed capability, policy, workload, and admission decision models."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal, get_args

MemoryKind = Literal["unified", "discrete_vram", "system_ram"]
InterconnectKind = Literal["lan", "tailscale", "infiniband", "loopback"]
WorkloadType = Literal["inference", "batch", "distributed_finetune"]
DataHandlingMode = Literal["ephemeral_local", "no_persist", "shared_pool_storage"]

_VALID_MEMORY_KINDS = frozenset(get_args(MemoryKind))
_VALID_INTERCONNECTS = frozenset(get_args(InterconnectKind))
_VALID_WORKLOAD_TYPES = frozenset(get_args(WorkloadType))
_VALID_DATA_HANDLING = frozenset(get_args(DataHandlingMode))


def _require_bool(data: dict[str, Any], key: str) -> bool:
    val = data[key]
    if not isinstance(val, bool):
        raise ValueError(f"{key} must be a JSON boolean, got {type(val).__name__}")
    return val


def _require_number(data: dict[str, Any], key: str) -> float:
    val = data[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{key} must be a number, got {type(val).__name__}")
    out = float(val)
    if not math.isfinite(out):
        raise ValueError(f"{key} must be finite")
    return out


def _require_id(data: dict[str, Any], key: str) -> str:
    val = data[key]
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{key} must be a non-empty JSON string")
    return val


def _require_int(data: dict[str, Any], key: str) -> int:
    val = data[key]
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"{key} must be an integer, got {type(val).__name__}")
    return val


def _require_str_tuple(
    data: dict[str, Any], key: str, *, default: tuple[str, ...] | None = None
) -> tuple[str, ...]:
    if key not in data:
        if default is not None:
            return default
        raise KeyError(key)
    val = data[key]
    if not isinstance(val, list) or not all(isinstance(item, str) and item.strip() for item in val):
        raise ValueError(f"{key} must be a JSON list of non-empty strings")
    return tuple(val)


class Provenance(StrEnum):
    """Distinguishes observed/measured hardware facts from operator estimates."""

    MEASURED = "measured"
    ESTIMATED = "estimated"


class RejectionCode(StrEnum):
    """Machine-readable causes explaining why a node refused a workload."""

    NODE_OFFLINE = "node_offline"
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
    """Memory budget for a node.

    `available_gib` is the baseline pool-usable memory budget before subtracting
    active pool reservations (`NodeCapabilities.allocated_memory_gib`).
    """

    total_gib: float
    available_gib: float
    kind: MemoryKind
    provenance: Provenance = Provenance.MEASURED

    def __post_init__(self) -> None:
        if not math.isfinite(self.total_gib) or self.total_gib <= 0:
            raise ValueError("total_gib must be finite and positive")
        if (
            not math.isfinite(self.available_gib)
            or self.available_gib < 0
            or self.available_gib > self.total_gib
        ):
            raise ValueError("available_gib must be finite and within [0, total_gib]")
        if self.kind not in _VALID_MEMORY_KINDS:
            raise ValueError(f"Invalid memory kind: {self.kind!r}")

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
            total_gib=_require_number(data, "total_gib"),
            available_gib=_require_number(data, "available_gib"),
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
        if self.interconnect not in _VALID_INTERCONNECTS:
            raise ValueError(f"Invalid interconnect: {self.interconnect!r}")
        if self.bandwidth_mbps is not None and (
            not math.isfinite(self.bandwidth_mbps) or self.bandwidth_mbps <= 0
        ):
            raise ValueError("bandwidth_mbps must be finite and positive when set")

    def to_dict(self) -> dict[str, Any]:
        return {
            "trust_zones": list(self.trust_zones),
            "interconnect": self.interconnect,
            "bandwidth_mbps": self.bandwidth_mbps,
            "provenance": self.provenance.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> NetworkSpec:
        bw = None
        if data.get("bandwidth_mbps") is not None:
            bw = _require_number(data, "bandwidth_mbps")
        return cls(
            trust_zones=_require_str_tuple(data, "trust_zones"),
            interconnect=data["interconnect"],
            bandwidth_mbps=bw,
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
        if not isinstance(self.accepting_jobs, bool):
            raise ValueError("accepting_jobs must be a bool")
        for wt in self.allowed_workload_types:
            if wt not in _VALID_WORKLOAD_TYPES:
                raise ValueError(f"Invalid allowed workload type: {wt!r}")
        for dm in self.data_handling_modes:
            if dm not in _VALID_DATA_HANDLING:
                raise ValueError(f"Invalid data_handling_mode: {dm!r}")
        if isinstance(self.max_concurrent_jobs, bool) or self.max_concurrent_jobs < 0:
            raise ValueError("max_concurrent_jobs must be an integer >= 0")
        if self.max_job_memory_gib is not None and (
            not math.isfinite(self.max_job_memory_gib) or self.max_job_memory_gib <= 0
        ):
            raise ValueError("max_job_memory_gib must be finite and positive when set")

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
        cap = None
        if data.get("max_job_memory_gib") is not None:
            cap = _require_number(data, "max_job_memory_gib")
        allowed_types: Any = _require_str_tuple(data, "allowed_workload_types")
        handling_modes: Any = _require_str_tuple(
            data,
            "data_handling_modes",
            default=("ephemeral_local", "no_persist"),
        )
        return cls(
            accepting_jobs=_require_bool(data, "accepting_jobs"),
            allowed_workload_types=allowed_types,
            allowed_model_licenses=_require_str_tuple(data, "allowed_model_licenses", default=()),
            max_concurrent_jobs=_require_int(data, "max_concurrent_jobs"),
            max_job_memory_gib=cap,
            data_handling_modes=handling_modes,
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
        if isinstance(self.active_jobs, bool) or self.active_jobs < 0:
            raise ValueError("active_jobs must be >= 0")
        if not math.isfinite(self.allocated_memory_gib) or self.allocated_memory_gib < 0:
            raise ValueError("allocated_memory_gib must be finite and >= 0")

    def free_memory_gib(self) -> float:
        """Remaining allocatable memory (`memory.available_gib - allocated_memory_gib`)."""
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
        active = _require_int(data, "active_jobs") if "active_jobs" in data else 0
        alloc = (
            _require_number(data, "allocated_memory_gib")
            if "allocated_memory_gib" in data
            else 0.0
        )
        estimates = data.get("operator_estimates", {})
        if not isinstance(estimates, dict):
            raise ValueError("operator_estimates must be a JSON object")
        return cls(
            node_id=_require_id(data, "node_id"),
            display_name=str(data["display_name"]),
            owner=str(data["owner"]),
            os=str(data["os"]),
            accelerator=str(data["accelerator"]),
            memory=MemorySpec.from_dict(data["memory"]),
            runtimes={str(k): str(v) for k, v in data["runtimes"].items()},
            network=NetworkSpec.from_dict(data["network"]),
            policy=OwnerPolicy.from_dict(data["policy"]),
            active_jobs=active,
            allocated_memory_gib=alloc,
            hardware_facts={str(k): str(v) for k, v in data.get("hardware_facts", {}).items()},
            operator_estimates={
                str(k): _require_number(estimates, k) for k in estimates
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
        if self.workload_type not in _VALID_WORKLOAD_TYPES:
            raise ValueError(f"Invalid workload_type: {self.workload_type!r}")
        if self.data_handling not in _VALID_DATA_HANDLING:
            raise ValueError(f"Invalid data_handling: {self.data_handling!r}")
        if not math.isfinite(self.min_memory_gib) or self.min_memory_gib < 0:
            raise ValueError("min_memory_gib must be finite and >= 0")
        if self.min_bandwidth_mbps is not None and (
            not math.isfinite(self.min_bandwidth_mbps) or self.min_bandwidth_mbps <= 0
        ):
            raise ValueError("min_bandwidth_mbps must be finite and positive when set")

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
        bw = None
        if data.get("min_bandwidth_mbps") is not None:
            bw = _require_number(data, "min_bandwidth_mbps")
        return cls(
            job_id=_require_id(data, "job_id"),
            workload_type=data["workload_type"],
            runtime=str(data["runtime"]),
            min_memory_gib=_require_number(data, "min_memory_gib"),
            required_trust_zone=str(data["required_trust_zone"]),
            data_handling=data["data_handling"],
            model_id=data.get("model_id"),
            model_license=data.get("model_license"),
            min_bandwidth_mbps=bw,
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
