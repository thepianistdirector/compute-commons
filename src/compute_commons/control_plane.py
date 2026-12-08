"""Cooperative control plane: authenticated node registry & bounded admission."""

from __future__ import annotations

import hmac
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from compute_commons.admission import evaluate_admission, evaluate_pool
from compute_commons.models import (
    AdmissionDecision,
    NodeCapabilities,
    RejectionCode,
    RejectionDetail,
    WorkloadSpec,
)


class JobStatus(StrEnum):
    ASSIGNED = "assigned"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class RegisteredNode:
    capabilities: NodeCapabilities
    last_heartbeat: float


@dataclass
class JobRecord:
    job_id: str
    workload: WorkloadSpec
    status: JobStatus
    assigned_node_id: str | None
    placement_decisions: tuple[AdmissionDecision, ...]
    created_at: float
    updated_at: float
    result: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "workload": self.workload.to_dict(),
            "status": self.status.value,
            "assigned_node_id": self.assigned_node_id,
            "placement_decisions": [d.to_dict() for d in self.placement_decisions],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "result": self.result,
            "error": self.error,
        }


class ControlPlane:
    """Thread-safe cooperative pool registry and bounded admission scheduler."""

    def __init__(
        self,
        node_tokens: dict[str, str],
        *,
        heartbeat_ttl_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if heartbeat_ttl_seconds <= 0:
            raise ValueError("heartbeat_ttl_seconds must be positive")
        self._node_tokens = dict(node_tokens)
        self._heartbeat_ttl = float(heartbeat_ttl_seconds)
        self._clock = clock
        self._lock = threading.RLock()
        self._nodes: dict[str, RegisteredNode] = {}
        self._jobs: dict[str, JobRecord] = {}

    def _authenticate(self, token: str | None, node_id: str) -> None:
        expected = self._node_tokens.get(node_id)
        if not token or expected is None or not hmac.compare_digest(token, expected):
            raise PermissionError(f"Authentication failed for node '{node_id}'")

    def _is_online(self, reg: RegisteredNode, now: float) -> bool:
        return (now - reg.last_heartbeat) <= self._heartbeat_ttl

    def register_node(
        self, token: str | None, capabilities: NodeCapabilities
    ) -> NodeCapabilities:
        with self._lock:
            self._authenticate(token, capabilities.node_id)
            now = self._clock()
            existing = self._nodes.get(capabilities.node_id)
            if existing is not None:
                # Preserve currently reserved active_jobs and allocated_memory_gib
                capabilities = replace(
                    capabilities,
                    active_jobs=existing.capabilities.active_jobs,
                    allocated_memory_gib=existing.capabilities.allocated_memory_gib,
                )
            else:
                capabilities = replace(capabilities, active_jobs=0, allocated_memory_gib=0.0)
            self._nodes[capabilities.node_id] = RegisteredNode(
                capabilities=capabilities,
                last_heartbeat=now,
            )
            return capabilities

    def heartbeat(
        self,
        token: str | None,
        node_id: str,
        *,
        accepting_jobs: bool | None = None,
    ) -> NodeCapabilities:
        with self._lock:
            self._authenticate(token, node_id)
            reg = self._nodes.get(node_id)
            if reg is None:
                raise KeyError(f"Node '{node_id}' is not registered")
            reg.last_heartbeat = self._clock()
            if accepting_jobs is not None:
                reg.capabilities = replace(
                    reg.capabilities,
                    policy=replace(reg.capabilities.policy, accepting_jobs=accepting_jobs),
                )
            return reg.capabilities

    def withdraw_node(self, token: str | None, node_id: str) -> NodeCapabilities:
        return self.heartbeat(token, node_id, accepting_jobs=False)

    def list_nodes(self) -> list[dict[str, Any]]:
        with self._lock:
            now = self._clock()
            items: list[dict[str, Any]] = []
            for node_id in sorted(self._nodes):
                reg = self._nodes[node_id]
                entry = reg.capabilities.to_dict()
                entry["online"] = self._is_online(reg, now)
                entry["heartbeat_age_seconds"] = round(max(0.0, now - reg.last_heartbeat), 3)
                items.append(entry)
            return items

    def submit_job(self, workload: WorkloadSpec) -> JobRecord:
        with self._lock:
            if workload.job_id in self._jobs:
                raise ValueError(f"Duplicate job_id: {workload.job_id!r}")
            now = self._clock()

            online_nodes: list[NodeCapabilities] = []
            offline_decisions: list[AdmissionDecision] = []
            for node_id in sorted(self._nodes):
                reg = self._nodes[node_id]
                if self._is_online(reg, now):
                    online_nodes.append(reg.capabilities)
                else:
                    base_dec = evaluate_admission(reg.capabilities, workload)
                    offline_reason = RejectionDetail(
                        code=RejectionCode.NODE_OFFLINE,
                        message=(
                            f"Node '{node_id}' heartbeat expired "
                            f"({now - reg.last_heartbeat:.1f}s > {self._heartbeat_ttl:.1f}s)."
                        ),
                        required=f"heartbeat_age <= {self._heartbeat_ttl:.1f}s",
                        actual=f"{now - reg.last_heartbeat:.1f}s",
                    )
                    offline_decisions.append(
                        AdmissionDecision(
                            node_id=node_id,
                            job_id=workload.job_id,
                            admitted=False,
                            reasons=(offline_reason, *base_dec.reasons),
                            headroom_memory_gib=0.0,
                            evaluated_facts_provenance=base_dec.evaluated_facts_provenance,
                        )
                    )

            pool_result = evaluate_pool(online_nodes, workload)
            all_decisions = tuple(
                sorted((*pool_result.decisions, *offline_decisions), key=lambda d: d.node_id)
            )

            selected = pool_result.selected_node_id
            if selected is None:
                record = JobRecord(
                    job_id=workload.job_id,
                    workload=workload,
                    status=JobStatus.REJECTED,
                    assigned_node_id=None,
                    placement_decisions=all_decisions,
                    created_at=now,
                    updated_at=now,
                )
                self._jobs[workload.job_id] = record
                return record

            reg = self._nodes[selected]
            reg.capabilities = replace(
                reg.capabilities,
                active_jobs=reg.capabilities.active_jobs + 1,
                allocated_memory_gib=reg.capabilities.allocated_memory_gib
                + workload.min_memory_gib,
            )
            record = JobRecord(
                job_id=workload.job_id,
                workload=workload,
                status=JobStatus.ASSIGNED,
                assigned_node_id=selected,
                placement_decisions=all_decisions,
                created_at=now,
                updated_at=now,
            )
            self._jobs[workload.job_id] = record
            return record

    def _release_capacity(self, node_id: str, memory_gib: float) -> None:
        reg = self._nodes.get(node_id)
        if reg is None:
            return
        reg.capabilities = replace(
            reg.capabilities,
            active_jobs=max(0, reg.capabilities.active_jobs - 1),
            allocated_memory_gib=max(0.0, reg.capabilities.allocated_memory_gib - memory_gib),
        )

    def complete_job(
        self,
        token: str | None,
        node_id: str,
        job_id: str,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> JobRecord:
        with self._lock:
            self._authenticate(token, node_id)
            record = self._jobs.get(job_id)
            if record is None:
                raise KeyError(f"Unknown job '{job_id}'")
            if record.assigned_node_id != node_id:
                raise PermissionError(
                    f"Node '{node_id}' is not assigned to job '{job_id}'"
                )
            if record.status != JobStatus.ASSIGNED:
                return record
            self._release_capacity(node_id, record.workload.min_memory_gib)
            record.status = JobStatus.FAILED if error else JobStatus.COMPLETED
            record.result = result
            record.error = error
            record.updated_at = self._clock()
            return record

    def cancel_job(self, job_id: str) -> JobRecord:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                raise KeyError(f"Unknown job '{job_id}'")
            if record.status == JobStatus.ASSIGNED and record.assigned_node_id is not None:
                self._release_capacity(record.assigned_node_id, record.workload.min_memory_gib)
                record.status = JobStatus.CANCELLED
                record.updated_at = self._clock()
            return record

    def get_job(self, job_id: str) -> JobRecord:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                raise KeyError(f"Unknown job '{job_id}'")
            return record

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            return [self._jobs[jid].to_dict() for jid in sorted(self._jobs)]
