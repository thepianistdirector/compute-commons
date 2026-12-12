"""Cooperative control plane: authenticated node registry & bounded admission."""

from __future__ import annotations

import hmac
import math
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
    WorkloadSpec,
)


class DuplicateJob(ValueError):
    """A job ID identifies one immutable submission, even after rejection."""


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
    capacity_conflict: bool = False


@dataclass(frozen=True)
class JobRecord:
    """Capture registry exclusions at placement, independent of later node reports."""

    job_id: str
    workload: WorkloadSpec
    status: JobStatus
    assigned_node_id: str | None
    placement_decisions: tuple[AdmissionDecision, ...]
    stale_nodes: tuple[str, ...]
    created_at: float
    updated_at: float
    result: dict[str, Any] | None = None
    error: str | None = None
    capacity_conflict_nodes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        decisions = [d.to_dict() for d in self.placement_decisions]
        for decision in decisions:
            if decision["node_id"] in self.capacity_conflict_nodes:
                decision["reasons"].insert(
                    0,
                    {
                        "code": "capacity_conflict",
                        "message": "Reported load and reservations exceed node limits. "
                        "Register consistent capacity before accepting more jobs.",
                    },
                )
            if decision["node_id"] in self.stale_nodes:
                decision["reasons"].insert(
                    0,
                    {
                        "code": "stale_heartbeat",
                        "message": "Heartbeat expired before placement.",
                    },
                )
        return {
            "job_id": self.job_id,
            "workload": self.workload.to_dict(),
            "status": self.status.value,
            "assigned_node_id": self.assigned_node_id,
            "placement_decisions": decisions,
            "stale_nodes": list(self.stale_nodes),
            "capacity_conflict_nodes": list(self.capacity_conflict_nodes),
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
        if not math.isfinite(heartbeat_ttl_seconds) or heartbeat_ttl_seconds <= 0:
            raise ValueError("heartbeat_ttl_seconds must be positive")
        self._node_tokens = dict(node_tokens)
        self._heartbeat_ttl = float(heartbeat_ttl_seconds)
        self._clock = clock
        self._lock = threading.RLock()
        self._nodes: dict[str, RegisteredNode] = {}
        self._jobs: dict[str, JobRecord] = {}

    def _authenticate(self, token: str | None, node_id: str) -> None:
        expected = self._node_tokens.get(node_id)
        if (
            not token
            or not token.isascii()
            or not expected
            or not hmac.compare_digest(token, expected)
        ):
            raise PermissionError(f"Authentication failed for node '{node_id}'")

    def _is_online(self, reg: RegisteredNode, now: float) -> bool:
        return (now - reg.last_heartbeat) <= self._heartbeat_ttl

    def register_node(self, token: str | None, capabilities: NodeCapabilities) -> NodeCapabilities:
        """Report external occupancy only. Returned snapshots include our reservations.

        Registration replaces the external report, never the live job ledger.
        Do not echo aggregate snapshots back as external load. A conflicting
        report suspends new placements until a consistent registration arrives.
        """
        with self._lock:
            self._authenticate(token, capabilities.node_id)
            now = self._clock()
            reservations = [
                job.workload.min_memory_gib
                for job in self._jobs.values()
                if job.assigned_node_id == capabilities.node_id and job.status == JobStatus.ASSIGNED
            ]
            capabilities = replace(
                capabilities,
                active_jobs=capabilities.active_jobs + len(reservations),
                allocated_memory_gib=capabilities.allocated_memory_gib + math.fsum(reservations),
            )
            if (
                capabilities.active_jobs > capabilities.policy.max_concurrent_jobs
                or capabilities.allocated_memory_gib > capabilities.memory.available_gib
            ):
                # Keep the ledger for completion and cancellation. The previous
                # capacity is no longer a safe basis for new assignments.
                previous = self._nodes.get(capabilities.node_id)
                if previous is not None:
                    previous.capacity_conflict = True
                raise ValueError("Node limits cannot cover existing reservations")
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
        """Record owner intent and return effective availability.

        A heartbeat cannot resolve an occupancy conflict. See list_nodes for the
        owner policy and capacity_conflict flag. Register a consistent report to resume.
        """
        with self._lock:
            self._authenticate(token, node_id)
            reg = self._nodes.get(node_id)
            if reg is None:
                raise KeyError(f"Node '{node_id}' is not registered")
            if accepting_jobs is not None:
                reg.capabilities = replace(
                    reg.capabilities,
                    policy=replace(reg.capabilities.policy, accepting_jobs=accepting_jobs),
                )
            reg.last_heartbeat = self._clock()
            # Report effective availability without changing the owner's intent.
            if reg.capacity_conflict:
                caps = reg.capabilities
                return replace(caps, policy=replace(caps.policy, accepting_jobs=False))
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
                entry["capacity_conflict"] = reg.capacity_conflict
                entry["heartbeat_age_seconds"] = round(max(0.0, now - reg.last_heartbeat), 3)
                items.append(entry)
            return items

    def submit_job(self, workload: WorkloadSpec) -> JobRecord:
        with self._lock:
            if workload.job_id in self._jobs:
                raise DuplicateJob(f"Duplicate job_id: {workload.job_id!r}")
            now = self._clock()

            online = []
            excluded = []
            stale = []
            conflicts = []
            for node_id, reg in self._nodes.items():
                expired = not self._is_online(reg, now)
                if expired:
                    stale.append(node_id)
                if reg.capacity_conflict:
                    conflicts.append(node_id)
                if expired or reg.capacity_conflict:
                    excluded.append(reg.capabilities)
                else:
                    online.append(reg.capabilities)
            pool = evaluate_pool(online, workload)
            decisions = list(pool.decisions)
            for node in excluded:
                # Snapshot owner and workload reasons independently of registry state.
                decisions.append(
                    replace(
                        evaluate_admission(node, workload), admitted=False, headroom_memory_gib=0.0
                    )
                )
            selected = pool.selected_node_id
            if selected is not None:
                reg = self._nodes[selected]
                caps = reg.capabilities
                reg.capabilities = replace(
                    caps,
                    active_jobs=caps.active_jobs + 1,
                    allocated_memory_gib=caps.allocated_memory_gib + workload.min_memory_gib,
                )
            record = JobRecord(
                job_id=workload.job_id,
                workload=workload,
                status=JobStatus.ASSIGNED if selected is not None else JobStatus.REJECTED,
                assigned_node_id=selected,
                placement_decisions=tuple(sorted(decisions, key=lambda d: d.node_id)),
                stale_nodes=tuple(stale),
                capacity_conflict_nodes=tuple(conflicts),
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
                raise PermissionError(f"Node '{node_id}' is not assigned to job '{job_id}'")
            if record.status != JobStatus.ASSIGNED:
                return record
            self._release_capacity(node_id, record.workload.min_memory_gib)
            record = replace(
                record,
                status=JobStatus.FAILED if error else JobStatus.COMPLETED,
                result=result,
                error=error,
                updated_at=self._clock(),
            )
            self._jobs[job_id] = record
            return record

    def cancel_job(self, job_id: str) -> JobRecord:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                raise KeyError(f"Unknown job '{job_id}'")
            if record.status == JobStatus.ASSIGNED and record.assigned_node_id is not None:
                self._release_capacity(record.assigned_node_id, record.workload.min_memory_gib)
                record = replace(record, status=JobStatus.CANCELLED, updated_at=self._clock())
                self._jobs[job_id] = record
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
